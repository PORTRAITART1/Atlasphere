# Review the rendered slides

Review the real web output, not a design plan or a self-written pass report. Reuse available browser and image-understanding tools; obey their normal call budgets.

## Capture and check

With the existing preview running, execute the deployed helper from the workspace root:

```bash
python .atoms/skills/ppt-design-core/scripts/review_slides.py --url http://localhost:5173 --project-path /workspace/app/frontend --output .atoms/slides-review
```

Use the actual preview URL and presentation project path. Add `--expected-pages N` when the user or agreed outline specifies the count. The helper uses the existing Python Playwright and Pillow dependencies. If Chromium is missing, install the Playwright browser in the runtime or use the existing Browser tool to capture the pages; report any check that could not run.

Use the project's running dev server (or its `file://` index.html for plain HTML). The helper verifies that the URL serves this working tree using a temporary root file, then removes it; a static `dist` preview cannot establish that binding. If verification fails, correct the project path or dev server URL before retrying. Generated review files are excluded from the fingerprint even when `--output` is inside `public`; other assets in that directory still participate in staleness checks.

With a selected template, pass `--reference 'SLIDE_ID=/absolute/path/to/slide-template-N.png'` for the cover and at
least one page from each used layout family, using the mappings in `.atoms/PROGRESS.md`. Repeat the flag per page.
The helper saves labeled `comparison-*.jpg` pairs and their source paths in the report. These are visual evidence,
not similarity scores. If a reference is missing, restore it or report the comparison as incomplete.

The script captures every registered page, saves `report.json` with titles/text/issues, full-size page PNGs and a labeled `contact-sheet.jpg`. It checks navigation, page count, duplicate registration warnings, uncaught browser errors, broken images and text beyond the canvas. An incomplete run exits nonzero and never claims a pass. It does not grade narrative, detect all overlaps, inspect text baked into images, or verify CSS background assets.

Open the contact sheet and relevant full-size screenshots through the available image-understanding tools. Compare the registered page list and rendered text against the outline; remove untouched starter/example pages and leftover placeholders. A zero script exit code is only a mechanical check, not visual approval. For a legacy project without the helper's canvas selector or navigation API, capture through its existing player instead of rebuilding the runtime just for the checker.

## Initial pass

- Check every page at overview scale for narrative order, layout variation, missing content and visual consistency.
- Inspect full-size screenshots of the cover, the densest data/content page, any unusual composition and the closing page. For a small deck, inspect all pages. For a revision, inspect every changed page.
- Read the actual screenshots as images. Batch related images when the analysis tool supports it.
- Verify required text and charts remain editable HTML/SVG, not text baked into full-slide images.
- For a selected template, inspect the source/output comparison images together using image understanding.
  Check region proportions, title position/alignment, reading order, grouping, image placement/cropping, overlap,
  framing and decorations before palette/type. Identify which reference layout each page uses and whether its
  defining spatial relationships survived. Matching colors with a generic replacement layout is a failure.
  Account for content/ratio changes and flagged source-render defects; preserve intended design rather than errors.
  Compare the first completed page before propagating its design, then cover every used layout family at delivery.
  Fix drift and capture the repaired pair. On revisions, also compare changed pages with the existing deck.
- Check legible text, useful hierarchy, contrast, line wrapping, chart labels, clipping, accidental overlap, missing images and placeholders. Mark purely decorative elements `aria-hidden="true"` when they intentionally bleed outside the canvas; required text must remain inside it. Capture again after correcting any reported issues before exporting.
- Check numbers, qualifications and evidence against the user's source material. Do not delete required facts to make a page look sparse.
- Check wide and narrow preview windows: the canvas should scale, not reflow.

## Repair and finish

Fix concrete defects, then recheck the repaired pages and any other pages affected by shared styles. Use one targeted visual follow-up rather than an open-ended review loop. If a problem remains after the available checks, describe it accurately.

Run the project's normal lint and build checks. Treat a DOM overflow report as diagnostic evidence, not a substitute for viewing the page or a reason to delete content automatically. Do not fabricate review results or require exact pass phrases. Then [export the reviewed deck](export-pptx.md); keep web delivery available if export fails and disclose the missing artifact.
