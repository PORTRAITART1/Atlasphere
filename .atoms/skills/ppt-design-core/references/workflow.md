# Create or revise a slide deck

## Understand the content

Identify the audience, purpose, language, key evidence and desired length. Use sensible defaults when unspecified: a 16:9 deck, a concise narrative and the user's language. Ask only when missing information materially changes the result. Respect requested page counts and source facts; do not invent data or testimonials.

The Slides entry may include ratio, slide-count range and a selected visual template in the ordinary request. Treat them as the user's defaults; explicit instructions in their own text take precedence. A selected template supplies layout families and visual identity, not source subject matter or a mandatory page sequence. Smart mode leaves ratio and length to the content while keeping content editable. For a selected page range, stay within it; an explicit page count in the user request takes precedence.

Follow the editable rendering requirement in [SKILL.md](../SKILL.md). Include it in the normal plan. For a new deck, record it alongside a short sequence of audience questions and the takeaway of each page in the existing `.atoms/PROGRESS.md`. Do not create additional mandatory design plans, master contracts or manifests. A small revision needs only its targeted task.

See [narrative-and-page-types.md](narrative-and-page-types.md) when choosing the story and page roles.

## Set the visual direction

The selected visual template is the primary design source, subject to the user's explicit changes.
Use its visual direction together with the attached slide-template reference images. Do not load a built-in style
profile to fill gaps in a selected template: infer missing details from its own pages. Without a selected template, inspect
other user references or derive a deliberate direction from the subject and audience.

For a selected template:

1. Inspect the actual reference images with image understanding. Read the template's layout descriptions and
   associate them with the attached filenames. Identify region proportions, title alignment, reading order,
   image/text placement, overlap/layering, repeated framing and distinctive decorations as well as typography/color.
   Respect authored measurements and flagged conversion defects; do not imitate accidental broken glyphs or clipping.
2. Alongside each planned page in the existing `.atoms/PROGRESS.md`, record its reference filename/layout,
   the spatial relationships to preserve and any necessary adaptation. Pick from the template's layout families
   based on the new content. Reuse a layout when appropriate; do not invent a new composition just for variety.
   When no layout fits, derive one from the template's own grid, anchors and component arrangements and note why.
3. Fit new content within those relationships: adjust copy length without losing facts, reuse suitable regions,
   or split when page count permits. Keep title alignment, relative visual weight, image placement and decorations
   recognizable. For a different ratio, adapt the regions while retaining their order, grouping and visual hierarchy.
4. Express the shared identity and chosen page layout through editable CSS/components and page-specific
   regions. Template suggestions never override the editable rendering requirement.
5. Replace the source words, brands, data and subject imagery with the user's content. Reference images are
   visual inputs, not finished backgrounds. Compare each used layout family with its reference during
   [visual review](qa-loop.md); repair structural drift before extending it across the deck.

Keep brand and chart treatments consistent. Template layouts may deliberately repeat across the deck.

Use [design-system.md](design-system.md) and [layout-rules.md](layout-rules.md) for fit/readability within the selected design. With no selected template, use [style references](styles.md) and avoid defaulting every page to the same generic composition.

## Build in the existing template

- Focus edits in `app/frontend/src/pages/slides/` and shared slide styles. Keep the template's navigation, fullscreen player and page registration.
- Register every slide with an explicit stable `id`, a descriptive `title` and its `order`. Preserve IDs when editing or moving pages. Source registration is the page list; do not duplicate it in a JSON manifest.
- Deliver incrementally: write and register each renderable page before starting the next, keeping preview running. Replace the template's sample pages with the first real page. Never defer registration until the whole deck is finished or register imports of nonexistent files.
- Register each runnable page as soon as it is written, then refine it in place. Do not expose empty placeholder pages as finished work.
- Implement editable slide content using [rendering and assets](rendering-and-assets.md). Retain the existing player, registration and export behavior.
- Keep text, numbers, chart units and labels accurate. A striking visual must still communicate the intended point.
- Set the requested ratio through `src/presentation.ts` before designing pages. Use one fixed logical canvas per deck; the viewer scales it without changing line wrapping or layout. The template README lists supported sizes, shared by preview, thumbnails and export.
- Use generated image paths or URLs from the ordinary image result. Do not add a separate media conversion or image-manifest pipeline.
- Build useful, complete pages rather than scaffolding every slide before resolving the content.

## Revise an existing deck

Inspect the requested page in the existing source and rendered deck. If the user supplies a screenshot, read it as visual context together with their words; use the existing image-understanding skill when needed. A filename alone is not visual evidence.

Make the smallest change that fulfills the intent, reusing existing shared styles and components. For older image-only decks, implement revised pages as editable content while preserving unrelated pages. Keep page IDs, unrelated facts and other pages intact. Change shared theme rules only when the request calls for a deck-wide change.

Re-render the changed pages. If shared styles changed, inspect the affected page types as well. Keep the ordinary build and version workflow.
