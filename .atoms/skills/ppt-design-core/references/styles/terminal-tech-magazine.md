# Terminal Tech Magazine Style

Visual reference for HTML slides and generated assets. Adapt the examples to the content; use the same palette, typography and image treatment across the deck.

Aliases: Terminal Style, CodeBuddy Style, Tech Magazine Style, Dark Tech Aesthetic, HUD Infographic, AI Tool Illustrations.

## Style Positioning

Generate PPTs, infographics, and article illustrations that combine a tech aesthetic with a premium magazine feel. The overall look is close to "dark tech product launch page + editorial infographic + minimalist HUD dashboard + premium terminal window," suitable for AI tool tutorials, software workflow documentation, knowledge cards, article illustrations, Xiaohongshu infographics, work logs, and product methodology.

Core character: professional, restrained, clear, reliable, with a subtle futuristic feel. Do not make it look like a game UI, cyberpunk poster, or cluttered data dashboard.

## Visual DNA

- Dark background: near-black, deep ink-green, deep blue-black, with subtle grid or dark texture.
- Primary color: neon cyan-green, mint green, cyan-blue.
- Secondary color: small amounts of white, light gray, ice blue; use only very small amounts of warm color as accent points.
- Glow: soft outer glow; avoid large-area bloom.
- Material: glassmorphism panels, thin strokes, semi-transparent dark panels, refined terminal windows.
- Graphic language: HUD wireframes, status rings, scan lines, data points, thin dividers, minimalist icons.
- Typography character: premium magazine feel with disciplined whitespace, presentation-scale readable text, and a clear hierarchy at the density selected for each page.

## Style Lock

Cross-page visual system:

- Font character: modern sans-serif, close to Inter, DIN, SF Pro, Source Han Sans, Alibaba PuHuiTi; numbers and code labels may carry a slight terminal feel.
- Language rule: default to the user's current session language; titles, chapter names, module names, conclusion sentences, and output document body text must use the user's language by default; English is reserved only for product names, model names, brand names, code/API terminology, and necessary proper nouns, e.g. Claude, Image2, API, XML tag names.
- Font size hierarchy: H1 is the largest element, occupying 35%-60% of the canvas width; H2 is approximately 35%-45% of H1; module titles are approximately 20%-28% of H1; body text, annotations, and source notes use readable sizes and line lengths appropriate to the planned density.
- Layout grid: 16:9 defaults to 80-120px safe margins; the title area is fixed at the top or left side; the main area uses the semantic information zones required by the slide plan; modules align to an invisible grid, avoiding random floating.
- Page roles: the cover page may use a strong terminal/HUD hero visual; inner pages must prioritize information, with background graphics reduced in contrast and decorative elements pushed to the edges or used as subtle line accents — not every page should look like a poster.
- Decorative elements: thin-line HUD frames, status rings, scan lines, data points, terminal windows, glowing capsules, minimalist icons; choose 2-4 repeating elements per page and do not switch to a different decorative language on every page.
- Style isolation: use only terminal tech magazine / HUD infographic language; do not mix in classical engravings, financial long-pages, sustainable-finance white grids, web collages, illustration posters, or other historical reference styles.
- Color proportions: 60% deep black / deep ink-green background, 20% white body text and gray secondary information, 15% cyan-green / mint-green highlights, 5% ice blue or small amounts of warm accent.
- Color codes: background `#020708` / `#061112` / `#071417`, primary `#20F5D0` / `#18E6C2`, secondary `#5FEAFF` / `#7DD3FC`, body text `#F4F8F8`, muted text `#AAB7BC` / `#6C7A80`, borders `#144E4A` / `#20F5D0`, warning accent `#FFCC66`.
- Borders and containers: uniformly use 1-2px thin-line HUD borders, 8-16px slight rounding, semi-transparent dark glass panels throughout the entire set; switching frame or card styles on every page within the same deck is not allowed. Important information may use glowing capsules, but no more than 2 per inner page.
- Footer behavior: optional decorative tech-log metadata may stay compact, but Source notes and other required annotations stay legible at normal presentation or exported-document scale. Do not replace the footer with a prominent brand bar.
- Information density: adaptive by page role. Keep covers and status dividers spacious; use medium density for explanation, process, and comparison; allow high density for technical evidence, frameworks, specifications, or report pages. Use the HUD grid, grouping, tables, annotations, and readable type to preserve required detail without creating an undifferentiated dashboard wall.
- Prohibited items: no purple-gradient-dominated designs, no light cream style, no cyberpunk game UI, no cluttered data dashboards, no random English lorem ipsum, no complex backgrounds that overpower the information.

## Color Recommendations

- Background: `#020708`, `#061112`, `#071417`, `#0A1218`
- Primary highlight: `#20F5D0`, `#18E6C2`, `#38F29B`
- Secondary highlight: `#5FEAFF`, `#7DD3FC`
- Body white: `#F4F8F8`
- Auxiliary gray: `#AAB7BC`, `#6C7A80`
- Success green: `#67F77B`
- Warning accent: `#FFCC66` or `#FF7D7D`, use sparingly

## PPT Page Adaptation

- Cover page: large title + short subtitle + one terminal/HUD hero visual anchor.
- Table of contents page: 3 to 5 chapter cards, connected by thin lines or numbered status dots.
- Key insight page: large statement on the left, with the planned supporting evidence organized on the right.
- Comparison page: two-column or three-column layout, using glass panels and consistent icon rhythm.
- Process page: the planned process nodes arranged with status rings and thin connecting lines; wrap or stage the sequence when needed for readability.
- Framework page: central concept + surrounding modules, maintaining generous whitespace.
- Data page: dark chart panels, cyan-green highlights, minimal key figures.
- Conclusion page: one strong conclusion + the required action items or status labels.


## Image Composition Rules

1. Set a strong title area at the top; the title must be readable at a glance.
2. The main body uses the clear semantic information zones required by the planned density and content relationships.
3. Each information zone is separated by thin-stroke panels, dividers, or whitespace.
4. Use one primary visual anchor: a large icon, status badge, glowing object, terminal window, process node, or core concept diagram.
5. Align elements to an invisible grid with stable margins and even spacing between modules.
6. For Xiaohongshu vertical images, prioritize a structure of title at top, modules in the middle, conclusion at the bottom.
7. For article illustrations, balance the planned supporting text with one strong visual anchor and an explicit reading order.

## Visual Reference Notes

- Default aspect ratio: 16:9.
- Image treatment: sharp edges and clear text.
- Xiaohongshu vertical format: switch only when the user explicitly requests "Xiaohongshu cover, vertical image, 4:5, 3:4, info card."
- Multi-image output: maintain the same visual DNA while varying composition, primary visual anchor, or information organization across images; do not make multiple images look like completely different styles.

## Typography Rules

- Title: large, bold, white or white with a subtle cyan-green glow.
- Subtitle: cyan-green, short phrase, serving as contextual supplement.
- Module title: cyan-green or white, paired with a small icon.
- Body text: scannable phrases, compact paragraphs, labels, tables, or annotations with readable line length and spacing for the planned density.
- Numbers, statuses, keywords: may use glowing capsules, rings, labels, or terminal lines.
- Font feel: modern sans-serif, close to Inter, DIN, SF Pro, Source Han Sans, Alibaba PuHuiTi.
- Text should not touch the edges; leave adequate line height for CJK text; do not cram large amounts of small text into corners.

## Information Density

Use the density selected for each page in `slides_design_plan.md`:

- `low`: one dominant statement or status with a strong visual anchor.
- `medium`: several grouped explanations, comparisons, process steps, or decisions.
- `high`: technical evidence, specifications, frameworks, research, report extracts, or leave-behind material organized with panels, tables, annotations, and an explicit reading order.

At every density, keep one primary takeaway and preserve the facts, qualifiers, evidence, and actions required by the plan. Use readable type and modular hierarchy; split the page only when the planned content cannot remain legible at the requested ratio.

## Date and Time Hard Rules

Whenever the canvas includes dates, today's date, time, version timestamps, log timestamps, release dates, daily reports, weekly reports, monthly reports, timestamps, or similar information, the current date must be confirmed first. You may use the system environment date, a reliable time tool, or a date explicitly provided by the user. Do not write a date into the prompt or page before it has been confirmed.

Preferred date formats:

- Localized content: use the date format appropriate for the user's language (for example, `April 24, 2026`)
- Work logs / technical diagrams: `2026-04-24`
- Magazine corner stamps: `APR 24, 2026`, use only in English-language designs

## Image-Style Prompt Example

```text
Visual direction: dark tech magazine-style infographic/article illustration on the topic of "{topic}".
Visual character: premium, restrained, professional, futuristic, dark background, cyan-green neon highlights, glassmorphism panels, thin-line HUD elements, refined terminal/dashboard details.
Typography: minimalist with whitespace, strong title area, clear modular layout with the {planned module count} information zones required by the slide plan, presentation-scale readable text.
Content hierarchy: main title "{title}", subtitle "{subtitle}", the planned modules and evidence, conclusion/status "{conclusion}".
Visual anchor: {primary visual anchor, e.g. glowing icon, terminal window, process node, data status ring}.
Colors: black / deep ink-green background, neon cyan-green with small amounts of ice blue, white body text, soft glow, not overly cyberpunk.
Avoid: cramped layout, excessive small text, cheap gradients, complex backgrounds, random decorative lines, illegible text.
```

## Negative Constraints

- No orange-brown retro style.
- No light cream style.
- No purple-gradient-dominated designs.
- No pure code screenshot stacking.
- No cramming all information into the canvas.
- No meaningless English lorem ipsum as main content.
- No blurry, distorted, or unreadable text.
- No writing dates without confirming the date first.

## Quality Checklist

- Can the topic be understood within 1 second when viewed from a distance?
- Is the title the largest and clearest element?
- Do the modules match the slide plan's density and remain legible at presentation scale?
- Does each module express only one idea?
- Is the cyan-green glow restrained?
- Does the background serve the information rather than overpower it?
- In Xiaohongshu scenarios, is the text legible on a phone screen?
- Have the date and time been confirmed?
