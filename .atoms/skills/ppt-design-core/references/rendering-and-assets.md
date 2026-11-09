# Render the message

## Editable First: text, charts and diagrams

Keep titles, facts, tables, chart labels and recurring brand chrome in HTML/SVG when readability or later editing matters. Use the template's Chart component or the existing chart library with explicit data, series and category keys. Give charts a measured height inside the fixed canvas; include units, legends and meaningful tick labels. Use comparable scales for comparisons and retain relevant qualifiers and sources.

For process and architecture diagrams, use real text with SVG connectors or CSS layout. Define a clear reading order and route connectors around labels. Avoid replacing structured evidence with decorative generated diagrams whose labels or numbers may be wrong.

Use shared tokens/components for repeated typography, headers, source notes and logos. With a selected template, implement its actual region geometry, image crops, framing and layering; changing colors on a generic layout is insufficient. Preserve these relationships when fitting content. Keep required content inside the canvas and make intentional decorative bleed distinct from meaningful images or text. Do not shrink all body text to fit an overloaded page; simplify wording without losing facts, select another layout from the template, or split when the requested page count allows it.

## Generated assets

Read the existing `image-generation` skill for the actual tool arguments and supported sizes. Reuse user assets first. Batch related image requests when useful and include the same palette, lighting, material, framing and negative constraints in each request. Specify where editable text will sit so supporting images leave usable space.

Use the exact returned URL or verified local path. A failed request needs a retry or a fallback that preserves editable text and charts, never an invented URL. Choose image dimensions near the rendered size; use ordinary image tooling only if inspection reveals excessive file size or incorrect orientation. Do not make conversion or a second image manifest mandatory.

Use `object-cover` only when cropping is intentional and does not remove evidence, faces or labels. Use `object-contain` for complete diagrams, supplied screenshots and full-slide artwork. Never stretch an image to disguise a ratio mismatch.

For a localized image revision, pass the current original image as a reference to the image tool and describe the targeted change. Retain the other page elements and assets. Re-render the changed page and inspect the final composed web output, not only the generated source image.
