#!/usr/bin/env python3
"""Render a pinned project timeline using installed ffmpeg and ffprobe. No model calls."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

from project import Record, clip_media, execute, require
from assembly_support import assembly_filters, output_validation, timeline_layout


def command(args: list[str]) -> str:
    """Run a bounded local media command and return its standard output."""
    result = subprocess.run(args, capture_output=True, text=True, timeout=900)
    require(result.returncode == 0, result.stderr[-3000:])
    return result.stdout


def probe(path: str | Path) -> Record:
    """Read actual media metadata using ffprobe."""
    return json.loads(command(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)]))


def source_path(media: Record, project_path: Path, cache: Path, index: int) -> Path:
    """Keep referenced originals durable; only partial downloads are temporary."""
    if media.get("path"):
        local = Path(media["path"]).expanduser()
        if not local.is_absolute():
            local = project_path.parent / local
        if local.is_file():
            return local.resolve()
    require(bool(media.get("url")), "Source file missing and no CDN URL available")
    # Opaque identity keeps signed URLs out of filenames and sidecar metadata.
    identity = hashlib.sha256(json.dumps([media.get("id"), media["url"]]).encode()).hexdigest()
    folder = project_path.parent / "sources"
    folder.mkdir(exist_ok=True)
    target = folder / f"{identity}.mp4"
    if target.is_file():
        return target.resolve()
    partial = cache / f"source-{index}.media"
    with urlopen(media["url"], timeout=60) as response, partial.open("wb") as stream:
        shutil.copyfileobj(response, stream)
    require(any(s["codec_type"] == "video" for s in probe(partial)["streams"]), "Downloaded source has no video")
    # Both directories are under the project. Publish without replacing an
    # original or a concurrent download; the caller cleans only its partial.
    try:
        os.link(partial, target)
    except FileExistsError:
        require(file_hash(target) == file_hash(partial), "Archived source identity changed; keep both for diagnosis")
    return target.resolve()


def schedule(document: Record, preview: bool = False) -> tuple[list[int], int]:
    """Compute output frame counts without stretching source footage."""
    timeline = document.get("timeline")
    require(timeline is not None, "Save a timeline before rendering")
    fps = timeline["fps"]
    layout = timeline_layout(timeline["clips"], fps)
    lengths = [segment["frames"] for segment in layout["segments"]]
    ending = (timeline.get("composition") or {}).get("endCard")
    if ending:
        lengths.append(math.floor(ending["duration"] * fps + 1e-6))
    frames = layout["totalFrames"] + (lengths[-1] if ending else 0)
    target = document.get("story", {}).get("targetDuration")
    require(target is not None, "Save the story and target duration before rendering")
    require(
        preview or abs(frames / fps - target) <= 1 / fps + 1e-6,
        "Timeline duration differs from story target; adjust cuts explicitly, never stretch or loop silently",
    )
    return lengths, frames


def render(project_path: str | Path, export_id: str, preview: bool = False) -> Record:
    """Render a pinned timeline and retain a receipt for registration recovery."""
    require(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Install ffmpeg and ffprobe in the runtime first")
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", export_id), "Use a simple unique export ID")
    project_path = Path(project_path).expanduser().resolve()
    document = execute(project_path, {"operation": "read"})
    require(export_id not in document.get("exports", {}), "Export already exists")
    lengths, frames = schedule(document, preview=preview)
    timeline = document["timeline"]
    fps = timeline["fps"]
    layout = timeline_layout(timeline["clips"], fps)
    base_frames = layout["totalFrames"]
    delivery = None
    if preview:
        represented = {clip["shotId"] for clip in timeline["clips"]}
        delivery = {
            "kind": "preview",
            "contentAcceptance": "not_assessed_by_renderer",
            "targetDuration": document["story"]["targetDuration"],
            "durationDelta": frames / fps - document["story"]["targetDuration"],
            "unrepresentedShotIds": [s["id"] for s in document.get("shots", []) if s["id"] not in represented],
            "coverageBasis": "timeline shotId links only; not verified story coverage or actual internal cuts",
        }
    side = timeline["resolution"]
    long = 1280 if side == 720 else 1920
    width, height = {"16:9": (long, side), "9:16": (side, long), "1:1": (side, side)}[timeline["aspect"]]
    folder = project_path.parent / "exports" / export_id
    folder.mkdir(parents=True, exist_ok=False)
    output = folder / "film.mp4"
    receipt = folder / "receipt.json"
    snapshot = {
        "sourceRevision": document["revision"],
        "story": copy.deepcopy(document.get("story")),
        "shots": copy.deepcopy(document.get("shots")),
        "timeline": copy.deepcopy(timeline),
        "sources": [],
        "assembly": layout,
    }
    snapshot.update({key: copy.deepcopy(document[key]) for key in ("script", "storyboards") if key in document})
    validation = output_validation({}, lengths, fps, frames)
    try:
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            cache = Path(temp)
            args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-filter_complex_threads", "1"]
            probes = []
            for i, clip in enumerate(timeline["clips"]):
                media = clip_media(document, clip)
                local = source_path(media, project_path, cache, i)
                metadata = probe(local)
                video = next((s for s in metadata["streams"] if s["codec_type"] == "video"), None)
                require(video is not None, "Source has no video stream")
                duration = float(video.get("duration") or metadata["format"]["duration"])
                require(
                    clip["outPoint"] <= duration + 1e-6, f"Clip {clip['id']} exceeds actual source duration {duration}"
                )
                probes.append(metadata)
                snapshot["sources"].append(
                    {
                        "clipId": clip["id"],
                        "localPath": str(local),
                        "media": copy.deepcopy(media),
                        "duration": duration,
                        "sha256": file_hash(local),
                    }
                )
                args += ["-threads", "2", "-i", str(local)]
            filters, _ = assembly_filters(timeline["clips"], probes, fps, width, height)
            temporary = cache / "film.mp4"
            args += [
                "-filter_complex",
                ";".join(filters),
                "-map",
                "[v]",
                "-map",
                "[a]",
                "-c:v",
                "libx264",
                "-threads",
                "2",
                "-preset",
                "fast",
                "-crf",
                "20",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-t",
                str(base_frames / fps),
                "-movflags",
                "+faststart",
                str(temporary),
            ]
            command(args)
            if timeline.get("composition"):
                from compose import compose

                temporary = compose(
                    temporary, cache, project_path, timeline, (width, height), snapshot, command, probe, file_hash
                )
            info = probe(temporary)
            video = next(s for s in info["streams"] if s["codec_type"] == "video")
            validation = output_validation(video, lengths, fps, frames)
            require(not validation["errors"], "; ".join(validation["errors"]))
            temporary.rename(output)
        if delivery is not None:
            delivery["durationDelta"] = validation["actualDuration"] - document["story"]["targetDuration"]
        record = {
            "snapshot": snapshot,
            "validation": validation,
            "output": {
                "id": export_id,
                "kind": "video",
                "path": str(output),
                "duration": validation["actualDuration"],
                "frames": validation["actualFrames"],
                "fps": fps,
                "width": width,
                "height": height,
                "sha256": file_hash(output),
            },
        }
        if delivery is not None:
            record["delivery"] = delivery
        receipt.write_text(json.dumps(record, ensure_ascii=False, indent=2))
        try:
            execute(
                project_path,
                {
                    "operation": "record_export",
                    "expectedRevision": document["revision"],
                    "exportId": export_id,
                    "record": record,
                },
            )
        except (ValueError, OSError) as exc:
            # The film and receipt are complete. Keep them recoverable if registration fails.
            return {
                "status": "unrecorded",
                "error": str(exc),
                "receipt": str(receipt),
                "output": record["output"],
                "validation": validation,
                **({"delivery": delivery} if delivery else {}),
            }
        return {
            "status": "success",
            "exportId": export_id,
            "receipt": str(receipt),
            "output": record["output"],
            "validation": validation,
            **({"delivery": delivery} if delivery else {}),
        }
    except Exception as exc:
        receipt.write_text(
            json.dumps(
                {"status": "failed", "error": str(exc), "snapshot": snapshot, "validation": validation},
                ensure_ascii=False,
                indent=2,
            )
        )
        exc.validation = validation
        exc.receipt = str(receipt)
        raise


def file_hash(path: str | Path) -> str:
    """Compute a streaming SHA-256 checksum."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    """Render the requested export and print a compact result."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--export-id", required=True)
    parser.add_argument(
        "--preview",
        action="store_true",
        help="Export available timeline at actual duration without implying acceptance",
    )
    args = parser.parse_args()
    try:
        result = render(args.project, args.export_id, preview=args.preview)
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["status"] == "success" else 1
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as exc:
        print(
            json.dumps(
                {
                    "status": "failed",
                    "error": str(exc),
                    **({"validation": exc.validation, "receipt": exc.receipt} if hasattr(exc, "validation") else {}),
                },
                ensure_ascii=False,
            )
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
