# Upstream and Adaptation Notes

This shared design core is adapted from the MIT-licensed `skills/pptx-generator` material in [MiniMax-AI/skills](https://github.com/MiniMax-AI/skills) at commit `60aaae52bb2af8162732751a4332f62a5fef518b`.

The adaptation retains general presentation-design ideas from the upstream design system, slide types, layout guidance, common pitfalls, and iterative QA process. The wording and workflow here are rewritten for Atoms presentation web projects.

The following implementation-specific assumptions were intentionally excluded from the shared core:

- PptxGenJS code generation and compilation commands.
- A fixed 16:9 canvas or fixed coordinate recipes.
- Mandatory page-number badges or a rigid five-page-type taxonomy.
- PptxGenJS-specific color, object-mutation, and asynchronous-function constraints.
- Direct PPTX assembly, zip packaging, and local download-folder delivery.

The existing `presentation` template and normal web delivery remain responsible for rendering and delivery.

The ten profiles under `references/styles/` preserve the internal `ppt-style-system/styles/` material from `feat-slides-v1-main`. They retain its visual examples while removing dependencies on the former homepage presets, runtime mode selection and unavailable language-context API. The screenshot/check helper operates directly on the existing web player without the former master/manifest delivery pipeline.
