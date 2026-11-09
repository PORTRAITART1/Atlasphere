#!/usr/bin/env python3
"""Archive and register an existing external MP4. Never render, generate or report artifacts."""
from __future__ import annotations

import argparse
import copy
import json
import math
import re
import shutil
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path
from urllib.parse import urlsplit

from project import creative_snapshot, execute, require
from render import command, file_hash


def local_file(value: str | Path) -> Path:
    """Explicit inputs are local files, resolved relative to the caller's directory."""
    require(not urlsplit(str(value)).scheme, "Dependencies must be local file paths, not URLs")
    path = Path(value).expanduser().resolve()
    require(path.is_file() and path.stat().st_size > 0, f"Missing or empty local dependency: {path}")
    return path


def inspect_video(path: Path) -> dict:
    """Measure and decode the archived bytes without asserting timeline/content conformity."""
    info = json.loads(
        command(["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(path)])
    )
    stream = next((s for s in info["streams"] if s.get("codec_type") == "video"), None)
    require(stream is not None, "External file has no video stream")
    frames = int(stream["nb_read_frames"])
    fps = 0.0
    for rate in (stream.get("avg_frame_rate"), stream.get("r_frame_rate")):
        try:
            candidate = float(Fraction(str(rate)))
        except (ValueError, ZeroDivisionError):
            continue
        if math.isfinite(candidate) and candidate > 0:
            fps = candidate
            break
    duration = float(stream.get("duration") or info["format"]["duration"])
    require(
        frames > 0 and math.isfinite(fps) and fps > 0 and math.isfinite(duration) and duration > 0,
        "External video metadata is invalid",
    )
    command(["ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-map", "0:v:0", "-map", "0:a?", "-f", "null", "-"])
    return {
        "duration": duration,
        "frames": frames,
        "fps": fps,
        "width": stream["width"],
        "height": stream["height"],
        "codec": stream.get("codec_name"),
        "timeBase": stream.get("time_base"),
    }


def register_external(project_path, export_id, video, producer, *, sources=(), audio=(), code=()):
    """Preserve a new immutable receipt; a registration conflict never rerenders or deletes it."""
    require(
        isinstance(export_id, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", export_id),
        "Use a simple unique export ID (letters, digits, underscore, hyphen)",
    )
    require(isinstance(producer, str) and bool(producer.strip()), "producer must be a non-empty label")
    require(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg and ffprobe must already be installed")
    project_path = Path(project_path).expanduser().resolve()
    document = execute(project_path, {"operation": "read"})
    require(export_id not in document.get("exports", {}), "Export already exists; choose a new ID")
    original = local_file(video)
    require(original.suffix.lower() == ".mp4", "External video must be an MP4")
    dependencies = [
        (role, local_file(path))
        for role, paths in (("source", sources), ("audio", audio), ("code", code))
        for path in paths
    ]
    exports = project_path.parent / "exports"
    exports.mkdir(exist_ok=True)
    target = exports / export_id
    require(not target.exists(), "Export folder already exists; inspect its receipt or choose a new ID")
    receipt = target / "receipt.json"
    # All probing/decoding happens before publishing. Only this exclusive scratch directory is cleaned.
    with tempfile.TemporaryDirectory(prefix=".external-", dir=exports) as scratch:
        staging = Path(scratch)
        archived = staging / "film.mp4"
        shutil.copyfile(original, archived)
        measured = inspect_video(archived)
        manifest = []
        for index, (role, path) in enumerate(dependencies):
            entry = {"role": role, "path": str(path), "sha256": file_hash(path)}
            if role == "code":
                relative = Path("code") / f"{index:04d}-{path.name}"
                (staging / "code").mkdir(exist_ok=True)
                shutil.copyfile(path, staging / relative)
                require(file_hash(staging / relative) == entry["sha256"], "Code changed while archiving")
                entry["archivedPath"] = str(target / relative)
            manifest.append(entry)
        digest = file_hash(archived)
        snapshot = {
            "sourceRevision": document["revision"],
            **creative_snapshot(document),
            "nodes": copy.deepcopy(document["nodes"]),
            "runs": copy.deepcopy(document["runs"]),
        }
        # Deliberately omit document.timeline: it may not describe the external composition.
        record = {
            "snapshot": snapshot,
            "external": {
                "producer": producer.strip(),
                "registeredAfterRender": True,
                "originalVideoPath": str(original),
                "archivedVideoPath": str(target / "film.mp4"),
                "archivedVideoSha256": digest,
                "dependencies": manifest,
                "dependencyCoverage": "explicit inputs only; transitive dependencies not discovered",
                "provenanceBasis": "project and declared dependencies observed at registration, not a pre-render capture",
                "joinCoverage": "unknown; no external composition timeline supplied",
            },
            "technicalVerification": {
                "method": "ffprobe metadata and full ffmpeg decode of archived MP4",
                "decodePassed": True,
                "measured": measured,
                "timelineVerified": False,
                "contentAcceptance": "unverified",
            },
            "output": {
                "id": export_id,
                "kind": "video",
                "path": str(target / "film.mp4"),
                "sha256": digest,
                **measured,
            },
            "delivery": {"kind": "preview", "contentAcceptance": "unverified"},
        }
        (staging / "receipt.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        # mkdir is the exclusive claim. Never replace another export, even an empty directory.
        target.mkdir()
        for child in staging.iterdir():
            shutil.move(str(child), target / child.name)
    reporting_context = {
        "registrationReportsMedia": False,
        "artifactReported": None,
        "upstreamDeliveryStatus": "unknown",
        "deliveryGuidance": (
            "Registration only archives and records the MP4; it does not determine prior delivery. "
            "Inspect the renderer's delivery_status and receipt, or the original provider's delivery evidence. "
            "Reuse an already reported artifact. If delivery is unknown, resolve that state before reporting; "
            "do not report the archived copy merely because this registration did not report media."
        ),
    }
    try:
        result = execute(
            project_path,
            {
                "operation": "record_export",
                "expectedRevision": document["revision"],
                "exportId": export_id,
                "receiptPath": str(receipt),
            },
        )
    except (ValueError, OSError) as exc:
        return {
            **reporting_context,
            "status": "unrecorded",
            "exportId": export_id,
            "receiptPath": str(receipt),
            "outputPath": str(target / "film.mp4"),
            "error": str(exc),
            "nextAction": "Query summary and exports; if this export is absent, add the current integer "
            "expectedRevision to recovery and register the preserved receipt. Do not rerender.",
            "recovery": {"operation": "record_export", "exportId": export_id, "receiptPath": str(receipt)},
        }
    return {
        **reporting_context,
        "status": "success",
        "exportId": export_id,
        "receiptPath": str(receipt),
        "outputPath": str(target / "film.mp4"),
        "revision": result["revision"],
        "contentAcceptance": "unverified",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--export-id", required=True)
    parser.add_argument("--video", required=True)
    parser.add_argument("--producer", required=True)
    parser.add_argument("--source", action="append", default=[])
    parser.add_argument("--audio", action="append", default=[])
    parser.add_argument("--code", action="append", default=[])
    args = parser.parse_args()
    try:
        result = register_external(
            args.project,
            args.export_id,
            args.video,
            args.producer,
            sources=args.source,
            audio=args.audio,
            code=args.code,
        )
    except (ValueError, OSError, KeyError, StopIteration, ArithmeticError, subprocess.TimeoutExpired) as exc:
        result = {"status": "failed", "error": str(exc)}
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
