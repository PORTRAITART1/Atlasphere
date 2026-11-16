---
name: markdown-pdf-export
description: Read when you need to convert a local Markdown file into a print-first PDF for delivery, export, or sharing.
alwaysApply: false
roles:
  - Alex
---

## When to use

Use this skill when the project already has a Markdown file and needs a PDF export.
Typical cases: report export, printable proposal, presentation handout, final deliverable PDF.

## Command

Select the registered `Terminal.run` command through structured tool calling to run `scripts/export.py` from this Skill directory. Use the absolute script path derived from this `SKILL.md`, keep the current working directory, and pass the request as stdin JSON. It normally runs in the foreground; for a large document set `run_in_background` to `true` and later read the returned tab with `Terminal.read_tab`.
Do not use shell pipes, output redirection, text parsing with `grep`, `cut`, `jq`, or similar tools, or `|| true` to mask failures.

## Inputs

- `markdown_path`: source Markdown file path.
- `output_path`: optional target PDF path or output directory. If omitted, the tool writes `<workspace>/assets/documents/<source-stem>.pdf`, adding `_2`, `_3`, etc. if the filename is already taken. Explicit destinations retain overwrite behavior.
- `title`: optional PDF title override.
- `enable_math`: optional boolean for MathJax rendering. Defaults to `true`.
- `enable_mermaid`: optional boolean for Mermaid rendering. Defaults to `true`.
- `keep_html`: optional boolean to keep the intermediate HTML file.

## Returns

The result may include:

- `status`
- `input_path`
- `output_path`
- `html_path`
- `message`

## Rules / Constraints

- Use this only when the source content already exists as a local Markdown file.
- Prefer leaving `enable_math` and `enable_mermaid` enabled unless the document clearly does not need them.
- Use `keep_html: true` only when you need to debug rendering or keep the intermediate HTML artifact.
- Read the final PDF location from `output_path`.
- New user-facing PDFs belong in `<workspace>/assets/documents/`, so users can find them in Assets. Do not choose `reports/`, the workspace root, or `app/frontend/assets/` for new deliverables. Keep source Markdown and temporary files in their existing locations; do not copy them just to populate Assets.
- For a new PDF, omit `output_path`: the exporter reserves a free filename before reporting progress and publishes only the completed file. Do not pass an explicit path merely to select the default Assets directory.
- When updating an existing PDF or following a user-specified destination, pass that exact `output_path`; do not silently move it or create an extra copy. Verify the returned PDF exists and is non-empty before reporting success.
- This is an internal export tool, not an end-user runtime feature.

## Native Terminal tool-call example

Select `Terminal.run` through structured tool calling and pass the following shell text as its `cmd` argument. Do not emit this example as assistant text.

```bash
python "/absolute/path/to/.atoms/skills/markdown-pdf-export/scripts/export.py" <<'JSON'
{
  "markdown_path": "/absolute/path/to/workspace/reports/quarterly-summary.md",
  "title": "Quarterly Summary",
  "enable_math": true,
  "enable_mermaid": true,
  "keep_html": false
}
JSON
```
