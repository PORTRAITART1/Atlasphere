"""Report a completed local media file after editing or concatenation.

Run from the project workspace: python -m metagpt.utils.report_media --path assets/videos/final.mp4
"""

import argparse
import asyncio
import json
from pathlib import Path

from metagpt.utils.report import ArtifactsReporter


async def report_media(path: str, *, workspace: Path, reporter: ArtifactsReporter | None = None) -> dict:
    """Validate a local final output and acknowledge its delivery through platform callbacks."""
    root = workspace.resolve(strict=True)
    output = (root / path).resolve(strict=True)
    if not output.is_relative_to(root) or not output.is_file() or output.stat().st_size == 0:
        raise ValueError("The deliverable must be a non-empty file inside the current workspace")
    extensions = {
        ".mp4": "video", ".webm": "video", ".mov": "video",
        ".mp3": "audio", ".wav": "audio", ".m4a": "audio", ".ogg": "audio", ".flac": "audio",
    }
    kind = extensions.get(output.suffix.lower())
    if kind is None:
        raise ValueError("Unsupported media extension")
    process = await asyncio.create_subprocess_exec(
        "ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "json", str(output),
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, _ = await asyncio.wait_for(process.communicate(), timeout=30)
    except BaseException:
        if process.returncode is None:
            process.kill()
        await process.wait()
        raise
    if process.returncode or not any(stream.get("codec_type") == kind for stream in json.loads(stdout).get("streams", [])):
        raise ValueError("The deliverable does not contain the expected media stream")

    if reporter is None:
        reporter = ArtifactsReporter()
        if not reporter.callback_url:
            raise ValueError("Platform reporting context is missing; run this command through Terminal.run")
    payload = {
        "filename": output.name,
        "display_name": output.name,
        "artifact_type": kind,
        "is_primary": True,
    }
    # Match the existing generation callback protocol and bound callback failures.
    # Do not claim delivery success until the callback has acknowledged it.
    try:
        await asyncio.wait_for(reporter.async_report({**payload, "status": "running"}, "object"), timeout=30)
        await asyncio.wait_for(reporter.async_report({
            **payload, "status": "success", "data_name": f"inline_{kind}",
            "path": str(output), "local_path": str(output),
        }, "object"), timeout=30)
    except Exception:
        try:
            await asyncio.wait_for(reporter.async_report({**payload, "status": "failed"}, "object"), timeout=10)
        except Exception:
            pass  # Preserve the original failure; the CLI must exit nonzero.
        raise
    return {"status": "success", "path": str(output), "is_primary": True}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", required=True)
    args = parser.parse_args()
    print(json.dumps(asyncio.run(report_media(args.path, workspace=Path.cwd()))))


if __name__ == "__main__":
    main()
