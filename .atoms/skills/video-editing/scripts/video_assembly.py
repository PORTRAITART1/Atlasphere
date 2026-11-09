"""Frame-based local assembly shared by editing and project exports (stdlib only)."""
import math
from fractions import Fraction


def timeline_layout(clips, fps):
    """transitionFrames belongs to the incoming clip; absent means a hard cut."""
    if not isinstance(fps, int) or isinstance(fps, bool) or fps not in (24, 25, 30, 60) or not clips:
        raise ValueError("Use nonempty clips and fps 24/25/30/60")
    segments = []
    cursor = 0
    for index, clip in enumerate(clips):
        start, end = clip["inPoint"], clip["outPoint"]
        if not all(type(x) in (int, float) and math.isfinite(x) for x in (start, end)) or not 0 <= start < end:
            raise ValueError("Invalid trim range")
        count = math.floor((end - start) * fps + 1e-6)
        requested = clip.get("transitionFrames", 0)
        if not isinstance(requested, int) or isinstance(requested, bool) or requested not in (0, 2, 4, 6):
            raise ValueError("transitionFrames must be 0, 2, 4 or 6")
        if not count or (index == 0 and requested):
            raise ValueError("Clips require at least one frame; first clip transitionFrames must be 0")
        overlap = min(requested, segments[-1]["frames"] // 2, count // 2) if index else 0
        cursor -= overlap
        segments.append(
            {
                "frames": count,
                "overlapFrames": overlap,
                "startFrame": cursor,
                "endFrame": cursor + count,
                "requestedTransitionFrames": requested,
            }
        )
        cursor += count
    return {"fps": fps, "segments": segments, "totalFrames": cursor, "duration": cursor / fps}


def assembly_filters(clips, probes, fps, width, height, *, default_muted=True):
    """Normalize sources then crossfade or cut each pair; encode audio only once."""
    layout = timeline_layout(clips, fps)
    filters = []
    for i, (clip, segment) in enumerate(zip(clips, layout["segments"])):
        count = segment["frames"]
        samples = count * (48000 // fps)
        filters.append(
            f"[{i}:v]trim=start={clip['inPoint']}:end={clip['outPoint']},setpts=PTS-STARTPTS,"
            f"fps={fps},trim=end_frame={count},settb=1/{fps},setpts=N,"
            f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p[v{i}]"
        )
        has_audio = any(s["codec_type"] == "audio" for s in probes[i]["streams"])
        if has_audio and not clip.get("muted", default_muted):
            audio = (
                f"[{i}:a]atrim=start={clip['inPoint']}:end={clip['outPoint']},"
                "asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,apad"
            )
        else:
            audio = "anullsrc=r=48000:cl=stereo"
        filters.append(f"{audio},atrim=end_sample={samples},asetpts=N/SR/TB[a{i}]")
    v, a = "v0", "a0"
    for i, segment in enumerate(layout["segments"][1:], 1):
        overlap = segment["overlapFrames"]
        if overlap:
            filters.append(
                f"[{v}][v{i}]xfade=transition=fade:duration={overlap / fps:.12f}:"
                f"offset={segment['startFrame'] / fps:.12f}[jv{i}]"
            )
            filters.append(f"[{a}][a{i}]acrossfade=ns={overlap * (48000 // fps)}:c1=qsin:c2=qsin[ja{i}]")
        else:
            filters.append(f"[{v}][v{i}]concat=n=2:v=1:a=0,settb=1/{fps},setpts=N[jv{i}]")
            filters.append(f"[{a}][a{i}]concat=n=2:v=0:a=1[ja{i}]")
        v, a = f"jv{i}", f"ja{i}"
    # xfade may negotiate 4:4:4 internally; exports must remain browser-playable.
    filters.extend([f"[{v}]format=yuv420p[v]", f"[{a}]anull[a]"])
    return filters, layout


def output_validation(video: dict, lengths: list[int], fps: int, expected_frames: int | None = None) -> dict:
    """Bound trim/fps/concat quantization separately from timestamp precision."""
    frames = sum(lengths) if expected_frames is None else expected_frames
    # Each clip can lose/gain boundary frames during trim + fps conversion.
    # Never tolerate half a short clip, >5% of the film, or >0.5 s of frames.
    frame_tolerance = min(2 * len(lengths), int(fps * 0.5), int(frames * 0.05), (min(lengths) - 1) // 2)
    frame_tolerance = max(0, frame_tolerance)

    def number(value):
        try:
            result = float(Fraction(str(value)))
            return result if math.isfinite(result) and result > 0 else None
        except (ValueError, ZeroDivisionError):
            return None

    actual_frames = number(video.get("nb_frames"))
    actual_duration = number(video.get("duration"))
    actual_fps = number(video.get("avg_frame_rate"))
    time_base = number(video.get("time_base"))
    # One output frame covers last-PTS vs sample-end duration conventions.
    # ffprobe prints decimal seconds; allow two ticks, capped at 1 ms, plus 1 us.
    epsilon = min(2 * (time_base or 0), 0.001) + 1e-6
    timestamp_tolerance = 1 / fps + epsilon
    duration_tolerance = frame_tolerance / fps + timestamp_tolerance
    frame_delta = actual_frames - frames if actual_frames is not None else None
    duration_delta = actual_duration - frames / fps if actual_duration is not None else None
    consistency_delta = (
        actual_duration - actual_frames / fps if actual_duration is not None and actual_frames is not None else None
    )
    errors = []
    if actual_frames is None or not actual_frames.is_integer() or abs(frame_delta) > frame_tolerance:
        errors.append("Rendered frame count mismatch")
    if actual_duration is None or abs(duration_delta) > duration_tolerance:
        errors.append("Rendered duration mismatch")
    if consistency_delta is not None and abs(consistency_delta) > timestamp_tolerance:
        errors.append("Rendered frame count and duration disagree")
    # Some muxers compute avg_frame_rate from last PTS; use frame/duration
    # consistency above rather than demanding exact equality of that metadata.
    return {
        "expectedFrames": frames,
        "actualFrames": int(actual_frames) if actual_frames is not None else None,
        "expectedDuration": frames / fps,
        "actualDuration": actual_duration,
        "expectedFps": fps,
        "actualFps": actual_fps,
        "timeBase": video.get("time_base"),
        "clipCount": len(lengths),
        "expectedClipFrames": lengths,
        "frameTolerance": frame_tolerance,
        "durationTolerance": duration_tolerance,
        "timestampTolerance": timestamp_tolerance,
        "precisionEpsilon": epsilon,
        "frameDelta": frame_delta,
        "durationDelta": duration_delta,
        "frameDurationDelta": consistency_delta,
        "errors": errors,
    }
