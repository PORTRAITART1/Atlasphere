---
name: ppt-design-core
description: Create and revise slide decks, presentations, PPT, keynotes and pitch decks as polished web projects using the existing presentation template. Read for slide design and visual review.
alwaysApply: false
roles:
  - Alex
---

# Slides

Use this skill for presentation requests and existing presentation projects. Keep the ordinary planning, tools and project delivery workflow.

Use `editable_first`: keep text, charts and layout in editable HTML/SVG/CSS, with images as supporting assets. Do not replace whole slides with generated images. Smart mode chooses only ratio and length.

1. For a new deck, initialize `FrontendEngineer.use_template("presentation")` immediately after the normal planning step so its preview is available during development, then read its README. For an existing deck, inspect its slide source and preserve the runtime; never reinitialize it.
2. Read [workflow.md](references/workflow.md) and [rendering and assets](references/rendering-and-assets.md) for editable implementation. A selected visual template defines the layout families and visual identity, not only colors/fonts. Map each page to a reference layout. Use [style references](references/styles.md) when no template is selected or the user explicitly requests a different/mixed design.
3. Review the actual rendered deck using [qa-loop.md](references/qa-loop.md), including the reusable screenshot/check script. A successful build alone does not establish visual quality.
4. For revisions, inspect the existing source and rendered page, then make the smallest change that fulfills the request. Keep unrelated slides and content intact.
5. Before the final reply, export the reviewed deck using [export-pptx.md](references/export-pptx.md). PPTX export uses one full-page image per slide. This does not change the editable web source. Re-export after revisions.

Deliver the web project through normal preview, build and version delivery, together with its workspace PPTX artifact. If export fails, preserve web delivery and report the export failure accurately; never claim a downloadable PPTX exists without a successful export.
