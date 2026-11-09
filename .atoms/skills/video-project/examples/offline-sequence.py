#!/usr/bin/env python3
"""Plan two existing clips without generation: --project NEW.json --sources A.mp4 B.mp4."""
import argparse
import json
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--sources", nargs=2, required=True)
    args = parser.parse_args()
    helper = Path(__file__).resolve().parents[1] / "scripts/project.py"
    revision = None

    def call(operation, **fields):
        nonlocal revision
        request = {"operation": operation, **fields}
        if operation not in ("init", "validate_plan"):
            request["expectedRevision"] = revision
        completed = subprocess.run(
            [sys.executable, str(helper), "--project", str(Path(args.project).resolve())],
            input=json.dumps(request),
            text=True,
            capture_output=True,
            check=True,
        )
        receipt = json.loads(completed.stdout)
        revision = receipt["revision"]
        return receipt

    sources = [Path(p).resolve() for p in args.sources]
    durations = []
    for source in sources:
        metadata = json.loads(
            subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(source)]
            )
        )
        video = next(s for s in metadata["streams"] if s["codec_type"] == "video")
        durations.append(min(4.0, float(video.get("duration") or metadata["format"]["duration"])))
    call("init", title="Existing footage preview")  # revision=0; never overwrite an existing project
    call(
        "set_creation",
        creation={
            "story": {"synopsis": "Two supplied scenes in source order", "targetDuration": sum(durations)},
            "script": {
                "id": "script",
                "version": "v1",
                "paragraphs": [{"id": f"p{i}", "text": f"Supplied scene {i}"} for i in (1, 2)],
            },
            "storyboards": [
                {"id": f"b{i}", "paragraphIds": [f"p{i}"], "description": f"Supplied scene {i}; content not assessed"}
                for i in (1, 2)
            ],
            "shots": [
                {
                    "id": f"s{i}",
                    "duration": duration,
                    "nodeIds": [],
                    "storyboardIds": [f"b{i}"],
                    "description": f"Play supplied scene {i}",
                    "acceptance": ["Preserve supplied scene"],
                }
                for i, duration in enumerate(durations, 1)
            ],
        },
    )
    call(
        "put_nodes",
        nodes={
            f"n{i}": {"kind": "video", "media": {"id": f"media{i}", "kind": "video", "path": str(source)}}
            for i, source in enumerate(sources, 1)
        },
    )
    call("patch_creation", entity="shots", updates={f"s{i}": {"nodeIds": [f"n{i}"]} for i in (1, 2)})
    receipt = call("validate_plan")
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()
