#!/usr/bin/env python3
"""Create immutable, timestamped video evidence from a recorded run/output or export. No model calls."""
from __future__ import annotations

from assembly_support import timeline_layout

import argparse
import bisect
import json
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
from project import clip_media, execute, require
from render import file_hash, probe, source_path


def frame_times(source: Path) -> list[float]:
    """Read decoded presentation timestamps; do not infer VFR timestamps from fps."""
    completed = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_frames",
            "-show_entries",
            "frame=best_effort_timestamp_time",
            "-of",
            "json",
            str(source),
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=120,
    )
    frames = json.loads(completed.stdout)["frames"]
    times = [float(f["best_effort_timestamp_time"]) for f in frames]
    require(times and all(math.isfinite(t) for t in times), "Video requires finite frame timestamps")
    require(all(a <= b for a, b in zip(times, times[1:])), "Video timestamps must be ordered")
    return times


def sample_indices(
    times: list[float],
    cuts: list[float] | None = None,
    requested: list[float] | None = None,
    *,
    start=0.0,
    end=None,
    count=16,
    interval=None,
    adjacent=False,
) -> list[int]:
    """Sample a bounded window by real PTS; dense checks paginate rather than drop frames."""
    relative = [t - times[0] for t in times]
    last = len(times) - 1
    require(isinstance(count, int) and 1 <= count <= 256, "Choose 1–256 samples per inspection")
    require(math.isfinite(start) and start >= 0, "Start must be finite and nonnegative")
    require(end is None or (math.isfinite(end) and end >= start), "End must be finite and >= start")
    require(not (adjacent and interval is not None), "Choose interval or adjacent frames")
    if requested is not None:
        require(
            start == 0 and end is None and interval is None and not adjacent,
            "Explicit times cannot be combined with a window or sampling mode",
        )
        require(0 < len(requested) <= 256, "Choose 1–256 explicit times")
        require(all(math.isfinite(t) and t >= 0 for t in requested), "Times must be finite and nonnegative")
        return sorted({min(bisect.bisect_left(relative, t), last) for t in requested})
    require(not adjacent or end is not None, "Adjacent-frame inspection requires an explicit end")
    stop = relative[-1] if end is None else min(end, relative[-1])
    lo, hi = bisect.bisect_left(relative, start), bisect.bisect_right(relative, stop) - 1
    require(lo <= hi, "No decoded frames in requested window")
    if adjacent:
        require(hi - lo + 1 <= 256, "Window exceeds 256 frames; choose a smaller inspection window")
        return list(range(lo, hi + 1))
    if interval is not None:
        require(math.isfinite(interval) and interval > 0, "Interval must be finite and positive")
        steps = math.floor((stop - start) / interval)
        require(steps < 256, "Interval exceeds 256 samples; narrow the window or increase interval")
        targets = [start + i * interval for i in range(steps + 1)] + [stop]
    else:
        targets = (
            [relative[lo]]
            if count == 1
            else [relative[lo] + (relative[hi] - relative[lo]) * i / (count - 1) for i in range(count)]
        )
    indices = {min(hi, bisect.bisect_left(relative, t)) for t in targets}
    for cut in cuts or []:
        if start < cut <= stop:
            after = bisect.bisect_left(relative, cut)
            indices.update(i for i in (after - 1, after) if lo <= i <= hi)
    require(len(indices) <= 256, "Inspection exceeds 256 frames; choose a smaller window")
    return sorted(indices)


def create_sheet(
    project_path,
    evidence_id,
    *,
    run_id=None,
    output_id=None,
    export_id=None,
    node_id=None,
    media_id=None,
    times=None,
    details=False,
    start=0.0,
    end=None,
    count=16,
    interval=None,
    adjacent=False,
):
    """Write only a new evidence folder; never alter a project or registered report."""
    require(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Install ffmpeg/ffprobe in the runtime first")
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", evidence_id), "Use a simple unique evidence ID")
    require(
        sum(bool(x) for x in (export_id, run_id, node_id)) == 1,
        "Select one export, generated run/output, or supplied node/media",
    )
    require(bool(run_id) == bool(output_id), "run-id and output-id must be supplied together")
    require(bool(node_id) == bool(media_id), "node-id and media-id must be supplied together")
    project_path = Path(project_path).expanduser().resolve()
    document = execute(project_path, {"operation": "read"})
    cuts = []
    transitions = []
    join_coverage_known = False
    if export_id:
        record = document.get("exports", {}).get(export_id)
        require(record is not None, "Unknown export ID")
        media = record["output"]
        timeline = record["snapshot"].get("timeline", {})
        join_coverage_known = bool(timeline.get("clips"))
        if join_coverage_known:
            layout = timeline_layout(timeline["clips"], timeline["fps"])
            for segment in layout["segments"][1:]:
                join_start = segment["startFrame"] / timeline["fps"]
                join_end = (segment["startFrame"] + segment["overlapFrames"]) / timeline["fps"]
                transitions.append({"start": join_start, "end": join_end, "overlapFrames": segment["overlapFrames"]})
                cuts.extend([join_start, join_end] if join_start != join_end else [join_start])
            cuts = sorted(set(cuts))
        identity = {"exportId": export_id}
    elif node_id:
        media = clip_media(document, {"nodeId": node_id, "mediaId": media_id})
        identity = {"nodeId": node_id, "mediaId": media_id}
    else:
        runs = document.get("runs", {})
        require(
            run_id in runs,
            f"Unknown run {run_id!r}; available IDs (first 8): {list(runs)[:8]!r}. "
            "Use project.py query entity=runs to obtain exact IDs; do not derive IDs from filenames.",
        )
        run = runs[run_id]
        require(
            run.get("status") == "success",
            f"Run {run_id!r} has status {run.get('status')!r}; " "source review requires a successful recorded run",
        )
        media = next((o for o in run.get("outputs", []) if o["id"] == output_id), None)
        require(
            media is not None and media["kind"] == "video",
            f"Unknown video output {output_id!r} "
            f"for run {run_id!r}; video output IDs: "
            f"{[o['id'] for o in run.get('outputs', []) if o['kind'] == 'video'][:8]!r}",
        )
        identity = {"nodeId": run["nodeId"], "runId": run_id, "outputId": output_id}
    # Namespace hashes distinguish IDs safely without putting URLs in metadata.
    import hashlib

    namespace = ("export-" if export_id else "source-") + hashlib.sha256(
        json.dumps(identity, sort_keys=True).encode()
    ).hexdigest()[:16]
    parent = project_path.parent / "reviews" / namespace
    parent.mkdir(parents=True, exist_ok=True)
    destination = parent / evidence_id
    require(not destination.exists(), "Evidence already exists; reuse it or choose a new evidence ID")
    # All scratch frames remain in one owned directory; cleanup cannot touch
    # reports, locks, originals, other evidence or active tasks.
    with tempfile.TemporaryDirectory(prefix=".contact-", dir=parent) as scratch:
        scratch = Path(scratch)
        source = source_path(media, project_path, scratch, 0)
        digest = file_hash(source)
        if export_id:
            require(digest == media.get("sha256"), "Export checksum changed; do not relabel evidence")
        metadata = probe(source)
        video = next(s for s in metadata["streams"] if s["codec_type"] == "video")
        pts = frame_times(source)
        indices = sample_indices(
            pts, cuts, times, start=start, end=end, count=count, interval=interval, adjacent=adjacent
        )
        expression = "+".join(f"eq(n\\,{index})" for index in indices)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-i",
                str(source),
                "-map",
                "0:v:0",
                "-vf",
                f"select={expression}",
                "-fps_mode",
                "passthrough",
                "-frames:v",
                str(len(indices)),
                str(scratch / "frame-%06d.png"),
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )
        pictures = sorted(scratch.glob("frame-*.png"))
        require(len(pictures) == len(indices), "Frame extraction count mismatch")
        columns, rows = 4, 4
        cell_w, cell_h, label_h, header_h = 320, 180, 28, 44
        font = ImageFont.load_default()
        title = " | ".join(f"{k}: {v}" for k, v in identity.items()).encode("ascii", "replace").decode()
        staging = scratch / "result"
        staging.mkdir()
        samples, sheets = [], []
        page_count = math.ceil(len(indices) / 16)
        for page in range(page_count):
            sheet = Image.new("RGB", (columns * cell_w, header_h + rows * (cell_h + label_h)), "#15171a")
            draw = ImageDraw.Draw(sheet)
            draw.text((8, 8), f"{title[:110]} | page {page + 1}/{page_count}", fill="white", font=font)
            draw.text(
                (8, 24), f"sha256: {digest[:24]} | static samples, not motion verification", fill="white", font=font
            )
            filename = "contact-sheet.jpg" if page == 0 else f"contact-sheet-{page + 1:03d}.jpg"
            page_indices = indices[page * 16 : (page + 1) * 16]
            for slot, index in enumerate(page_indices):
                picture = pictures[page * 16 + slot]
                x, y = (slot % columns) * cell_w, header_h + (slot // columns) * (cell_h + label_h)
                with Image.open(picture) as frame:
                    fitted = ImageOps.contain(frame.convert("RGB"), (cell_w, cell_h))
                    sheet.paste(fitted, (x + (cell_w - fitted.width) // 2, y + (cell_h - fitted.height) // 2))
                    source_size = list(frame.size)
                seconds = pts[index] - pts[0]
                draw.text((x + 8, y + cell_h + 6), f"{seconds:.6f}s | frame {index}", fill="white", font=font)
                sample = {
                    "frameIndex": index,
                    "sourceTime": seconds,
                    "ptsTime": pts[index],
                    "sourceSize": source_size,
                    "sheet": filename,
                    "slot": slot,
                }
                if details:
                    detail_dir = staging / "details"
                    detail_dir.mkdir(exist_ok=True)
                    detail = f"details/frame-{index}.png"
                    shutil.copyfile(picture, staging / detail)
                    sample["detail"] = detail
                samples.append(sample)
            sheet.save(staging / filename, quality=92)
            sheets.append({"file": filename, "sampleCount": len(page_indices), "emptySlots": 16 - len(page_indices)})
        relative_pts = [t - pts[0] for t in pts]
        selected_indices = set(indices)
        uncovered_joins = []
        for cut in cuts:
            after = bisect.bisect_left(relative_pts, cut)
            if not {after - 1, after} <= selected_indices:
                uncovered_joins.append(cut)
        record = {
            "identity": identity,
            "sourceSha256": digest,
            "sourceFileName": source.name,
            "fps": video.get("avg_frame_rate"),
            "timeBase": video.get("time_base"),
            "firstPtsTime": pts[0],
            "decodedFrames": len(pts),
            "grid": {"columns": columns, "rows": rows},
            "sheets": sheets,
            "sampling": {
                "start": start,
                "end": end,
                "count": count,
                "interval": interval,
                "mode": "times"
                if times is not None
                else "adjacent"
                if adjacent
                else "interval"
                if interval is not None
                else "uniform",
            },
            "samples": samples,
            "requestedTimes": times,
            "plannedJoinTimes": cuts,
            "plannedTransitions": transitions,
            "joinCoverageKnown": join_coverage_known,
            "joinTimeBasis": (
                "scheduled cut points and overlap start/end; actual join may shift within render tolerance"
                if join_coverage_known
                else "join positions unavailable; uniformly sampled, not a join inspection"
            ),
            "uncoveredJoinTimes": uncovered_joins,
            "motionVerified": False,
        }
        (staging / "frames.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        # Reserve a fresh output directory; concurrent evidence cannot be overwritten.
        destination.mkdir(exist_ok=False)
        for item in staging.iterdir():
            item.rename(destination / item.name)
    return {
        "status": "success",
        "sheet": str(destination / "contact-sheet.jpg"),
        "metadata": str(destination / "frames.json"),
        "sheets": [str(destination / page["file"]) for page in sheets],
        "sampleCount": len(indices),
        "detailFrames": [str(destination / sample["detail"]) for sample in samples if "detail" in sample],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--evidence-id", required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--run-id")
    group.add_argument("--export-id")
    group.add_argument("--node-id")
    parser.add_argument("--output-id")
    parser.add_argument("--media-id")
    parser.add_argument("--times", type=float, nargs="+")
    parser.add_argument("--start", type=float, default=0.0, help="Window start relative to the first decoded frame")
    parser.add_argument("--end", type=float, help="Inclusive window end; clipped to the last decoded frame")
    sampling = parser.add_mutually_exclusive_group()
    sampling.add_argument("--count", type=int, default=16, help="Uniform sample budget; paginate every 16 frames")
    sampling.add_argument("--interval", type=float, help="Seconds between requested samples within the window")
    sampling.add_argument("--adjacent", action="store_true", help="Every decoded frame in the bounded window")
    parser.add_argument(
        "--details", action="store_true", help="Retain full-size sampled frames for one targeted recheck"
    )
    args = parser.parse_args()
    try:
        print(
            json.dumps(
                create_sheet(
                    args.project,
                    args.evidence_id,
                    run_id=args.run_id,
                    output_id=args.output_id,
                    export_id=args.export_id,
                    node_id=args.node_id,
                    media_id=args.media_id,
                    times=args.times,
                    details=args.details,
                    start=args.start,
                    end=args.end,
                    count=args.count,
                    interval=args.interval,
                    adjacent=args.adjacent,
                )
            )
        )
        return 0
    except (ValueError, OSError, KeyError, StopIteration, subprocess.SubprocessError) as exc:
        # Network/FFmpeg exceptions can contain authenticated URLs; don't echo them.
        print(
            json.dumps(
                {
                    "status": "failed",
                    "error": str(exc) if isinstance(exc, ValueError) else type(exc).__name__,
                    "nextStep": "Preserve existing evidence; deliver usable video even if a sheet cannot be made",
                }
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
