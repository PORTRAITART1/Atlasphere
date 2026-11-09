"""Optional FFmpeg composition; reusable media and text stay in the project timeline."""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from project import require
from assembly_support import timeline_layout


def local_file(value, project):
    path = Path(value).expanduser()
    path = path if path.is_absolute() else project.parent / path
    require(path.is_file(), f"Composition dependency missing: {path}")
    return path.resolve()


def text_image(text, target, size, font_path, *, ending=False):
    """Render literal Unicode text, never interpolate it into FFmpeg expressions."""
    width, height = size
    font = ImageFont.truetype(str(font_path), max(16, height // 18))
    image = Image.new("RGBA", size, (18, 18, 18, 255) if ending else (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for char in paragraph:
            if line and draw.textlength(line + char, font=font) > width * 0.85:
                lines.append(line)
                line = ""
            line += char
        lines.append(line)
    line_height = int(font.size * 1.5)
    require(len(lines) * line_height <= height * 0.7, "Text too long for one card; shorten or split captions")
    y = (height - len(lines) * line_height) // 2 if ending else height - len(lines) * line_height - height // 12
    for line in lines:
        x = (width - draw.textlength(line, font=font)) / 2
        draw.text((x, y), line, font=font, fill="white", stroke_width=2, stroke_fill="black")
        y += line_height
    image.save(target)


def compose(base, cache, project, timeline, size, snapshot, command, probe, file_hash):
    config = timeline.get("composition") or {}
    if not config:
        return base
    fps = timeline["fps"]
    base_duration = timeline_layout(timeline["clips"], fps)["duration"]
    ending = config.get("endCard")
    ending_duration = math.floor(ending["duration"] * fps + 1e-6) / fps if ending else 0
    duration = base_duration + ending_duration
    args = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-nostdin",
        "-filter_complex_threads",
        "1",
        "-i",
        str(base),
    ]
    filters = []
    index = 1
    video, audio = "0:v", "0:a"
    captions = config.get("captions", [])
    font = None
    if captions or ending:
        font = local_file(config["fontPath"], project)
        snapshot["sources"].append({"role": "composition-font", "localPath": str(font), "sha256": file_hash(font)})
    if ending:
        card = cache / "end-card.png"
        text_image(ending["text"], card, size, font, ending=True)
        args += ["-loop", "1", "-framerate", str(fps), "-i", str(card)]
        filters += [
            f"[{index}:v]trim=duration={ending_duration},setpts=PTS-STARTPTS,format=yuv420p,setsar=1[endv]",
            f"anullsrc=r=48000:cl=stereo,atrim=duration={ending_duration}[enda]",
            "[0:v][0:a][endv][enda]concat=n=2:v=1:a=1[withend][withenda]",
        ]
        video, audio = "withend", "withenda"
        index += 1
    for i, caption in enumerate(captions):
        image = cache / f"caption-{i}.png"
        text_image(caption["text"], image, size, font)
        args += ["-loop", "1", "-framerate", str(fps), "-i", str(image)]
        label = f"caption{i}"
        filters.append(
            f"[{video}][{index}:v]overlay=enable='gte(t,{caption['start']})*lt(t,{caption['end']})':shortest=1[{label}]"
        )
        video = label
        index += 1
    music = config.get("music")
    if music:
        source = local_file(music["path"], project)
        info = probe(source)
        require(any(s["codec_type"] == "audio" for s in info["streams"]), "Music source has no audio")
        require(music.get("inPoint", 0) < float(info["format"]["duration"]), "Music inPoint exceeds source duration")
        snapshot["sources"].append({"role": "composition-music", "localPath": str(source), "sha256": file_hash(source)})
        if music.get("loop", False):
            args += ["-stream_loop", "-1"]
        args += ["-i", str(source)]
        filters += [
            f"[{index}:a]atrim=start={music.get('inPoint', 0)}:duration={duration},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,volume={music.get('volume', .25)},apad,atrim=duration={duration}[music]",
            f"[{audio}][music]amix=inputs=2:duration=first:normalize=0[mixed]",
        ]
        audio = "mixed"
    output = cache / "composed.mp4"
    if filters:
        args += ["-filter_complex", ";".join(filters)]
    args += [
        "-map",
        f"[{video}]" if ":" not in video else video,
        "-map",
        f"[{audio}]" if ":" not in audio else audio,
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "fast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-t",
        str(duration),
        "-r",
        str(fps),
        "-movflags",
        "+faststart",
        str(output),
    ]
    command(args)
    return output
