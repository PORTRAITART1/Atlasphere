# Deliver a downloadable PPTX

For projects whose `template_config.json` has `name: ppt_presentation_template`, export once after the final rendered review and before replying to the user. This applies whether the user started from Slides or requested a presentation in an ordinary chat.

Use the report and screenshots from the latest successful `review_slides.py` run with `--project-path` set to this presentation. Export requires a verified working-tree preview and checks the recorded project path and source/asset fingerprint. If the deck changed, or an older report has no verified preview binding, capture and review the final deck again first. Do not handwrite the report or reuse a previous turn's captures.

From the workspace root, run the deployed script with the actual project and report paths:

```bash
python .atoms/skills/ppt-design-core/scripts/export_pptx.py <<'JSON'
{"project_path":"/workspace/app/frontend","report_path":"/workspace/.atoms/slides-review/report.json","filename":"presentation.pptx"}
JSON
```

Use a descriptive `.pptx` filename if the deck has a title. Export the rendered pages as images, in registered order and at the deck's aspect ratio. Never reconstruct native PPTX elements or send images to another AI service for this export.

The script uses existing `python-pptx` and Pillow dependencies. It saves the PPTX and cover under a new `workspace/exports/<id>/` directory and reports the local artifact through the existing reporter. No CDN upload is needed. Keep these files in the workspace for download, reference and version delivery. Do not manually insert another file card or attach every slide screenshot to the reply. On failure, fix the reported issue and retry, or explicitly report that PPTX export did not complete.
