#!/usr/bin/env python3
"""Convert local Markdown documents into print-first PDF files."""

from __future__ import annotations

import asyncio
from pathlib import Path

from pydantic import BaseModel, Field

from metagpt.utils.report import ArtifactsReporter
from metagpt.utils.skill_script import SkillScriptExecution, run_skill_script
from metagpt.utils.workspace_media import resolve_workspace_root


class MarkdownPdfExporter(BaseModel):
    """Convert Markdown with browser-side MathJax and Mermaid rendering."""

    artifacts_reporter: ArtifactsReporter = Field(default_factory=ArtifactsReporter)

    @staticmethod
    def _get_output_filename(markdown_path: str, output_path: str) -> str:
        from metagpt.utils.markdown_pdf import converter as converter_module

        source_name = Path(markdown_path or "document.md").expanduser().name or "document.md"
        fallback_filename = Path(source_name).with_suffix(".pdf").name
        try:
            markdown_file = Path(markdown_path or source_name).expanduser().resolve(strict=False)
            return converter_module._resolve_output_path(markdown_file, output_path).name or fallback_filename
        except Exception:
            return fallback_filename

    async def convert_file(
        self,
        markdown_path: str,
        output_path: str = "",
        title: str = "",
        enable_math: bool = True,
        enable_mermaid: bool = True,
        keep_html: bool = False,
    ) -> dict:
        from metagpt.utils.markdown_pdf import converter as converter_module
        from metagpt.utils.markdown_pdf.output import reserve_document_output

        input_path = str(Path(markdown_path).expanduser().resolve(strict=False))
        output_filename = self._get_output_filename(markdown_path, output_path)
        reservation = None
        try:
            # Default exports create new assets; only explicit destinations may replace an existing PDF.
            if not output_path:
                source = Path(input_path)
                directory = resolve_workspace_root(source.parent) / "assets" / "documents"
                suffixes = (".pdf", ".html") if keep_html else (".pdf",)
                reservation = reserve_document_output(directory, source.stem, suffixes)
                output_filename = reservation.path(".pdf").name
            await self.artifacts_reporter.async_report(
                {
                    "filename": output_filename,
                    "status": "running",
                    "artifact_type": "markdown_pdf",
                },
                "object",
            )
            options = dict(title=title, enable_math=enable_math, enable_mermaid=enable_mermaid, keep_html=keep_html)
            if reservation is not None:
                output, reservation = reservation, None  # Renderer owns cleanup, including caller cancellation.
                artifacts = await converter_module._convert_reserved_markdown_asset_to_pdf_with_details(
                    markdown_path, output, **options
                )
            else:
                artifacts = await asyncio.to_thread(
                    converter_module._convert_markdown_file_to_pdf_with_details,
                    markdown_path=markdown_path,
                    output_path=output_path,
                    **options,
                )
            await self.artifacts_reporter.async_report(
                {
                    "filename": output_filename,
                    "status": "success",
                    "artifact_type": "markdown_pdf",
                    "data_name": "path",
                    "path": artifacts.output_path,
                },
                "object",
            )
            return {
                "status": "success",
                "input_path": artifacts.input_path,
                "output_path": artifacts.output_path,
                "html_path": artifacts.html_path,
                "message": f"Markdown PDF created successfully: {artifacts.output_path}",
            }
        except Exception as exc:
            await self.artifacts_reporter.async_report(
                {
                    "filename": output_filename,
                    "status": "failed",
                    "artifact_type": "markdown_pdf",
                },
                "object",
            )
            return {
                "status": "failed",
                "input_path": input_path,
                "output_path": "",
                "html_path": "",
                "message": str(exc),
            }
        finally:
            if reservation is not None:
                reservation.close()


SKILL = "markdown-pdf-export"


def execute(request: dict):
    exporter = MarkdownPdfExporter()
    return SkillScriptExecution.from_runtime(
        exporter,
        exporter.convert_file(
            markdown_path=request.get("markdown_path", ""),
            output_path=request.get("output_path", ""),
            title=request.get("title", ""),
            enable_math=request.get("enable_math", True),
            enable_mermaid=request.get("enable_mermaid", True),
            keep_html=request.get("keep_html", False),
        ),
    )


def main() -> int:
    return run_skill_script(SKILL, execute)


if __name__ == "__main__":
    raise SystemExit(main())
