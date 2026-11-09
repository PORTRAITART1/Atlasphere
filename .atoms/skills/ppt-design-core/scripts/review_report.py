"""The mechanical pass condition shared by slide capture and PPTX export."""

import hashlib
import re
from pathlib import Path

REVIEW_ARTIFACT = re.compile(r"(?:report\.json|contact-sheet\.jpg|slide-\d{3,}\.png|comparison-\d{3,}\.jpg)")


def project_snapshot(project: Path, review_output: Path | None = None) -> dict[str, str]:
    """Bind a review to presentation sources, local assets and build inputs, not generated exports."""
    project = project.resolve()
    review_output = review_output.resolve() if review_output is not None else None
    files = {path for name in ("src", "public") for path in (project / name).rglob("*") if path.is_file()}
    for pattern in (
        "index.html",
        "template_config.json",
        "package.json",
        "package-lock.json",
        "pnpm-lock.yaml",
        "yarn.lock",
        "vite.config.*",
        "tailwind.config.*",
        "postcss.config.*",
        "tsconfig*.json",
    ):
        files.update(path for path in project.glob(pattern) if path.is_file())
    digest = hashlib.sha256()
    for path in sorted(files):
        if path.parent == review_output and REVIEW_ARTIFACT.fullmatch(path.name):
            continue
        digest.update(path.relative_to(project).as_posix().encode() + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return {"path": str(project), "sha256": digest.hexdigest()}


def review_passed(report: dict) -> bool:
    pages = report.get("pages", [])
    return (
        report.get("complete") is True
        and not report.get("errors")
        and bool(pages)
        and all(not page.get("issues") for page in pages)
    )
