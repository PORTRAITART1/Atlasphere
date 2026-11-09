"""Package reviewed slide screenshots as a workspace PPTX, without uploading assets."""

import asyncio
import json
import shutil
from pathlib import Path
from uuid import uuid4

from PIL import Image
from pptx import Presentation
from pptx.util import Inches
from review_report import project_snapshot, review_passed

from metagpt.utils.report import ArtifactsReporter
from metagpt.utils.skill_script import SkillScriptExecution, run_skill_script


def export_pptx(project_path: str, report_path: str, filename: str = "presentation.pptx") -> dict:
    project = Path(project_path).resolve()
    template = json.loads((project / "template_config.json").read_text(encoding="utf-8"))
    if template.get("name") != "ppt_presentation_template":
        raise ValueError("PPTX export requires a presentation template project")
    if Path(filename).name != filename or Path(filename).suffix.lower() != ".pptx":
        raise ValueError("filename must be a PPTX filename, without directories")

    source = Path(report_path).resolve()
    report = json.loads(source.read_text(encoding="utf-8"))
    pages = report.get("pages", [])
    if not review_passed(report):
        raise ValueError("Run review_slides.py successfully on the final deck before exporting")
    if report.get("previewVerified") is not True or report.get("project") != project_snapshot(project, source.parent):
        raise ValueError("Review is unbound, stale or from another project; rerun review_slides.py with --project-path")
    if len({page["id"] for page in pages}) != len(pages):
        raise ValueError("Duplicate slide IDs in review report")

    deck = Presentation()
    width, height = pages[0]["width"], pages[0]["height"]
    if width <= 0 or height <= 0:
        raise ValueError("Invalid slide canvas dimensions")
    deck.slide_width = Inches(10)
    deck.slide_height = Inches(10 * height / width)
    captures = []
    for page in pages:
        if page["width"] != width or page["height"] != height:
            raise ValueError("All slides must use the same canvas dimensions")
        capture = (source.parent / page["screenshot"]).resolve()
        if not capture.is_relative_to(source.parent):
            raise ValueError("Screenshots must be inside the review directory")
        with Image.open(capture) as image:
            image.verify()
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        slide.shapes.add_picture(str(capture), 0, 0, width=deck.slide_width, height=deck.slide_height)
        captures.append(capture)

    # The normal template lives at workspace/app/frontend. Legacy projects keep exports in their own root.
    workspace = project.parent.parent if project.parent.name == "app" else project
    output_dir = workspace / "exports" / uuid4().hex[:12]
    output_dir.mkdir(parents=True)
    output = output_dir / filename
    temporary = output.with_suffix(".tmp")
    try:
        deck.save(str(temporary))
        temporary.replace(output)
        cover = output_dir / "cover.png"
        shutil.copyfile(captures[0], cover)
    except Exception:
        shutil.rmtree(output_dir)
        raise
    return {"path": str(output), "cover_path": str(cover), "page_count": len(pages)}


async def export_and_report(request: dict, reporter: ArtifactsReporter) -> dict:
    filename = request.get("filename", "presentation.pptx")
    artifact = {"filename": filename, "artifact_type": "slides_pptx"}
    await reporter.async_report({**artifact, "status": "running"}, "object")
    try:
        result = await asyncio.to_thread(export_pptx, request["project_path"], request["report_path"], filename)
    except Exception as error:
        await reporter.async_report({**artifact, "status": "failed"}, "object")
        return {"status": "failed", "message": str(error)}
    await reporter.async_report({**artifact, **result, "status": "success", "data_name": "path"}, "object")
    return {"status": "success", **result}


def execute(request: dict) -> SkillScriptExecution:
    reporter = ArtifactsReporter()
    return SkillScriptExecution(awaitable=export_and_report(request, reporter), reporter=reporter)


if __name__ == "__main__":
    raise SystemExit(run_skill_script("ppt-design-core", execute))
