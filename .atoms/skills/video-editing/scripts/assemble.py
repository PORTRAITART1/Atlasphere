#!/usr/bin/env python3
"""Assemble local clips from stdin JSON into a new outputDir. No model or network calls."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from video_assembly import assembly_filters, output_validation, timeline_layout


def command(args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=900)
    if result.returncode:
        raise ValueError(result.stderr[-3000:])
    return result.stdout


def probe(path):
    return json.loads(command(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)]))


def file_hash(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def assemble(request):
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise ValueError("Install ffmpeg and ffprobe first")
    fps = request.get("fps", 24)
    transition = request.get("transitionFrames", 2)
    if not isinstance(transition, int) or isinstance(transition, bool) or transition not in (0, 2, 4, 6):
        raise ValueError("transitionFrames must be 0, 2, 4 or 6")
    clips = [dict(c) for c in request["clips"]]
    probes, sources = [], []
    for i, clip in enumerate(clips):
        local = Path(clip["path"]).expanduser().resolve(strict=True)
        clip["path"] = str(local)
        clip.setdefault("inPoint", 0)
        clip.setdefault("transitionFrames", transition if i else 0)
        clip.setdefault("muted", False)
        if not isinstance(clip["muted"], bool):
            raise ValueError("muted must be boolean")
        metadata = probe(local)
        video = next((s for s in metadata["streams"] if s["codec_type"] == "video"), None)
        if video is None:
            raise ValueError("Source has no video")
        duration = float(video.get("duration") or metadata["format"]["duration"])
        clip.setdefault("outPoint", duration)
        if clip["outPoint"] > duration + 1e-6:
            raise ValueError("Trim exceeds source duration")
        probes.append(metadata)
        sources.append({"path": str(local), "sha256": file_hash(local)})
    timeline_layout(clips, fps)
    side = request.get("resolution", 720)
    aspect = request.get("aspect", "16:9")
    if side not in (720, 1080) or aspect not in ("16:9", "9:16", "1:1"):
        raise ValueError("Use resolution 720/1080 and aspect 16:9/9:16/1:1")
    long = 1280 if side == 720 else 1920
    width, height = {"16:9": (long, side), "9:16": (side, long), "1:1": (side, side)}[aspect]
    filters, layout = assembly_filters(clips, probes, fps, width, height, default_muted=False)
    folder = Path(request["outputDir"]).expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=False)
    receipt = folder / "receipt.json"
    record = {"status": "failed", "clips": clips, "sources": sources, "layout": layout}
    try:
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            output = Path(temp) / "film.mp4"
            args = ["ffmpeg", "-v", "error", "-nostdin", "-filter_complex_threads", "1"]
            for clip in clips:
                args += ["-threads", "2", "-i", clip["path"]]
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
                str(layout["duration"]),
                "-movflags",
                "+faststart",
                str(output),
            ]
            command(args)
            metadata = probe(output)
            video = next(s for s in metadata["streams"] if s["codec_type"] == "video")
            audio = next(s for s in metadata["streams"] if s["codec_type"] == "audio")
            validation = output_validation(
                video, [segment["frames"] for segment in layout["segments"]], fps, layout["totalFrames"]
            )
            record["validation"] = validation
            if validation["errors"]:
                raise ValueError("; ".join(validation["errors"]))
            if abs(float(audio["duration"]) - layout["duration"]) > 1 / fps:
                raise ValueError("Output audio does not cover the planned timeline")
            final = folder / "film.mp4"
            output.rename(final)
            record.update(
                status="success",
                output={
                    "path": str(final),
                    "frames": int(video["nb_frames"]),
                    "duration": float(video["duration"]),
                    "audioDuration": float(audio["duration"]),
                    "sha256": file_hash(final),
                },
            )
    except Exception as exc:
        record["error"] = str(exc)
        raise
    finally:
        receipt.write_text(json.dumps(record, ensure_ascii=False, indent=2))
    return {**record, "receipt": str(receipt)}


if __name__ == "__main__":
    try:
        print(json.dumps(assemble(json.load(sys.stdin)), ensure_ascii=False))
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}, ensure_ascii=False))
        sys.exit(1)
