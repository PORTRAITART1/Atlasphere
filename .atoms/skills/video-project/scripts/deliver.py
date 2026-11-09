#!/usr/bin/env python3
"""Report an existing local export through the chat video artifact protocol; never render."""
from __future__ import annotations

import argparse
import asyncio
import fcntl
import hashlib
import json
import os
import re
import shutil
import tempfile
import unicodedata
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

if TYPE_CHECKING:
    from metagpt.utils.report import ArtifactsReporter

from project import Record, execute
from render import file_hash


class DeliveryError(ValueError):
    """A delivery error with a safe, actionable message for the Agent."""


def require(condition: object, message: str) -> None:
    """Reject invalid delivery inputs without exposing runtime credentials."""
    if not condition:
        raise DeliveryError(message)


LABELS = {"full-preview", "partial-preview", "accepted-final"}


def delivery_filename(name: str) -> str:
    """Keep human-readable Unicode while excluding path and control characters."""
    name = unicodedata.normalize("NFC", name)
    name = "".join(c for c in name if not unicodedata.category(c).startswith("C"))
    name = re.sub(r'[<>:"/\\|?*]', "_", name).strip()
    if name.lower().endswith(".mp4"):
        name = name[:-4].rstrip(" .")
    name = name.strip(" .")
    name = name.encode("utf-8")[:180].decode("utf-8", errors="ignore").rstrip(" .")
    require(bool(name), "Delivery filename must contain a readable title")
    return name + ".mp4"


def save_receipt(path: Path, record: Record) -> None:
    """Atomically persist delivery progress separately from immutable export snapshots."""
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
            temporary = stream.name
            json.dump(record, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)


def result_record(receipt: Record, path: Path, status: str, error: str = "") -> Record:
    """Return bounded delivery metadata, never the project or upload credentials."""
    return {
        "status": status,
        "stage": receipt["stage"],
        "exportId": receipt["exportId"],
        "label": receipt["label"],
        "localPath": receipt["localPath"],
        "filename": receipt["filename"],
        "receipt": str(path),
        "displayVerified": False,
        "error": error,
    }


async def _deliver_locked(receipt: Record, path: Path, reporter: ArtifactsReporter, retry_report: bool) -> Record:
    """Resume only unfinished delivery steps using a durable receipt."""
    from metagpt.utils.report import END_MARKER_NAME

    if receipt["stage"] == "complete":
        return result_record(receipt, path, "success")
    if receipt["stage"] == "reporting" and not retry_report:
        return result_record(
            receipt, path, "report_unknown", "Check chat before explicitly retrying artifact reporting"
        )
    try:
        if receipt.get("artifactPath") and receipt["stage"] != "reported":
            artifact = Path(receipt["artifactPath"])
            require(
                artifact.is_file() and file_hash(artifact) == receipt["sha256"],
                "Delivery file missing or changed; restore it from the recorded export before retrying",
            )
        payload = {"filename": receipt["filename"], "artifact_type": "video", "is_primary": "true"}
        if receipt["stage"] != "reported":
            receipt["stage"] = "reporting"
            save_receipt(path, receipt)
            await reporter.async_report({**payload, "status": "running"}, "object")
            await reporter.async_report(
                {
                    **payload,
                    "status": "success",
                    "data_name": "inline_video",
                    "path": receipt.get("artifactPath", receipt["localPath"]),
                    "local_path": receipt.get("artifactPath", receipt["localPath"]),
                },
                "object",
            )
            receipt["stage"] = "reported"
            save_receipt(path, receipt)
        await reporter.async_report(None, END_MARKER_NAME)
        receipt["stage"] = "complete"
        save_receipt(path, receipt)
        return result_record(receipt, path, "success")
    except Exception as exc:
        # A timeout may follow acceptance by the server. Do not claim exactly-once reporting.
        # Avoid echoing signed URLs/tokens that network exceptions might contain.
        return result_record(
            receipt, path, "failed", str(exc) if isinstance(exc, DeliveryError) else type(exc).__name__
        )


async def deliver(
    project_path: str | Path,
    export_id: str,
    label: str,
    retry_report: bool = False,
    *,
    reporter: ArtifactsReporter | None = None,
    filename: str | None = None,
) -> Record:
    """Report one recorded local export through the existing chat artifact protocol."""
    from metagpt.utils.report import ArtifactsReporter

    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", export_id), "Invalid export ID")
    require(label in LABELS, "Choose full-preview, partial-preview or accepted-final based on the actual review")
    project_path = Path(project_path).expanduser().resolve()
    document = execute(project_path, {"operation": "read"})
    output = document.get("exports", {}).get(export_id, {}).get("output", {})
    require(output.get("kind") == "video" and output.get("path"), "Export requires a recorded local video")
    local = Path(output["path"]).expanduser()
    if not local.is_absolute():
        local = project_path.parent / local
    local = local.resolve()
    require(
        local.suffix.lower() == ".mp4" and local.is_file() and local.stat().st_size > 0, "Local MP4 is missing or empty"
    )
    digest = file_hash(local)
    require(digest == output.get("sha256"), "Export checksum is missing or changed; do not deliver a different file")
    reporter = reporter or ArtifactsReporter()
    require(bool(reporter.callback_url), "Artifact callback is unavailable; run inside the configured chat runtime")
    folder = project_path.parent / "deliveries"
    folder.mkdir(exist_ok=True)
    path = folder / f"{export_id}.json"
    with path.with_suffix(".lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise DeliveryError(
                f"Export {export_id} is being delivered; wait for the active operation, then resume the same export ID"
            ) from exc
        identity = {
            "exportId": export_id,
            "localPath": str(local),
            "sha256": digest,
            "callbackHash": hashlib.sha256(reporter.callback_url.encode()).hexdigest(),
        }
        if path.exists():
            receipt = json.loads(path.read_text())
            # The runtime callback URL carries per-command correlation, not export identity.
            require(
                all(receipt.get(k) == v for k, v in identity.items() if k != "callbackHash"),
                "Delivery identity changed; inspect the receipt",
            )
            # Review classification may change without changing the exported bytes
            # or sending a second artifact. Keep the delivery stage and UUID.
            if receipt["label"] != label:
                receipt["label"] = label
                save_receipt(path, receipt)
        else:
            version = list(document["exports"]).index(export_id) + 1
            title = document.get("title") or "视频"
            display_name = delivery_filename(filename if filename is not None else f"{title}_v{version}")
            # The page downloads using the basename of the local path, not the card title.
            # Keep the immutable export intact and retain this delivery dependency.
            delivery_folder = folder / export_id
            delivery_folder.mkdir(exist_ok=True)
            artifact = delivery_folder / display_name
            if artifact.exists():
                require(file_hash(artifact) == digest, "Delivery file already exists with different content")
            else:
                try:
                    os.link(local, artifact)
                except OSError:
                    temporary = None
                    try:
                        with local.open("rb") as source, tempfile.NamedTemporaryFile(
                            dir=delivery_folder, delete=False
                        ) as target:
                            temporary = Path(target.name)
                            shutil.copyfileobj(source, target)
                            target.flush()
                            os.fsync(target.fileno())
                        require(file_hash(temporary) == digest, "Export changed while copying; retry with the recorded file")
                        shutil.copymode(local, temporary)
                        os.replace(temporary, artifact)
                    finally:
                        if temporary is not None:
                            temporary.unlink(missing_ok=True)
            receipt = {
                **identity,
                "label": label,
                "artifactPath": str(artifact),
                "stage": "pending",
                "reporterId": str(uuid4()),
                "filename": display_name,
            }
            save_receipt(path, receipt)
        reporter.uuid = UUID(receipt["reporterId"])
        return await _deliver_locked(receipt, path, reporter, retry_report)


def main() -> int:
    """Expose existing-file delivery as a Terminal-callable Skill command."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--export-id", required=True)
    parser.add_argument("--label", required=True, choices=sorted(LABELS))
    parser.add_argument("--retry-report", action="store_true")
    parser.add_argument("--filename", help="Readable delivery name, e.g. 晨露与溪水_5秒_v3.mp4")
    args = parser.parse_args()
    try:
        result = asyncio.run(
            deliver(args.project, args.export_id, args.label, args.retry_report, filename=args.filename)
        )
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["status"] == "success" else 1
    except Exception as exc:
        print(
            json.dumps(
                {"status": "failed", "error": str(exc) if isinstance(exc, DeliveryError) else type(exc).__name__}
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
