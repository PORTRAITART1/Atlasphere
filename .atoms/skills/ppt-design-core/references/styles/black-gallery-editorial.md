# Black Gallery Editorial Style

Visual reference for HTML slides and generated assets. Adapt the examples to the content; use the same palette, typography and image treatment across the deck.


Aliases: Black Gallery Editorial, Curatorial Art Book, Museum Catalog, Dark Art Portfolio.

## Style Positioning

Use this style for art exhibitions, museum narratives, classical painting collections, cultural portfolios, curatorial proposals, and artist presentations. It combines a black gallery field, oversized editorial serif typography, museum captions, fine rules, and carefully placed artwork.

## Visual DNA

- Black or near-black background.
- Warm-white high-contrast serif titles with clean sans-serif captions.
- Classical paintings, botanical illustrations, portraits, landscapes, textile details, and canvas texture.
- Thin warm-white rules, deep-red dots, muted gold labels, and tiny catalog metadata.
- Asymmetric gallery placement with generous black negative space.
- No cards, glass panels, drop shadows, neon technology graphics, or modern office photography.

## Style Lock

- Typography: high-contrast editorial serif titles close to Canela, Cormorant Garamond, Ivar Display, Noe Display, or EB Garamond; neutral sans-serif captions close to Helvetica Neue, Avenir, or Inter.
- Hierarchy: cover/chapter serif H1 is 5-8 times body size; secondary copy and catalog labels remain subordinate but readable at the requested canvas.
- Grid: reference 16:9 with 52-86 px margins; title at upper-left and artwork floating toward right and lower edges. Recompose for the requested canvas.
- Rhythm: divider pages, agenda pages, one-artwork pages, timeline/structure pages, and closing pages.
- Color ratio: roughly 68% black, 16% warm white, 6% muted gray, 4% deep red, 4% antique gold, and 2% artwork-derived natural colors.
- Components: one-pixel rules, red dots, gold labels, artwork crops, captions, page numbers.
- Borders: no outer border and no framed card wall. Internal lines are thin and inset, using `rgba(246,243,238,0.45)`.
- Header/footer: no separate navigation bar; a red dot and small section label may sit top-left, with unobtrusive page/caption/contact labels at the bottom.
- Logo behavior: do not generate museum marks, school crests, watermarks, or fake signatures.
- Information density: adaptive by page role. Keep covers, quotes, and gallery dividers spacious; use medium density for interpretation and comparison; allow high density for catalog evidence, case studies, or report pages. Preserve the black negative-space system and readable hierarchy at every density.

## Color Recommendations

- Background: `#000000`, `#050505`, `#0B0B0B`
- Primary text: `#F6F3EE`, `#FFFFFF`, `#F1ECE5`
- Muted text: `#D8D1C8`, `#BFB8AF`
- Deep red: `#D9482E`, `#C9422C`
- Antique gold: `#D1A545`, `#C89A3A`
- Natural accents: `#7A8C72`, `#B66E3C`, `#8CB6C6`

## PPT Page Adaptation

- Section divider: oversized serif title, 2-3 scattered artwork crops, one red dot, tiny metadata.
- Agenda: small red dot and section label at upper-left, large serif list at right separated by fine rules, leaving the left field mostly open.
- Artwork display: title and short explanation on the left, one large artwork on the right.
- Structure page: large title, one horizontal rule, red-dot nodes, and 4-5 short explanations.
- Closing: warm-gold `THANK YOU`, 2-3 artwork details, and minimal contact information.

## Image Composition Rules

1. Keep black negative space dominant.
2. Use artwork as the emotional anchor; avoid generic stock imagery.
3. Keep red and gold accents restrained and repeated consistently.
4. Use thin rules and catalog captions rather than cards.
5. Never add a full-page rectangular outline.

## Visual Reference Notes

- Dates: omit unless exhibition timing is explicitly required.

## Image-Style Prompt Example

```text
Visual direction: black gallery editorial slide about "{topic}".
Use a near-black field, oversized warm-white serif typography, clean sans-serif captions, classical artwork or botanical illustration, thin catalog rules, one restrained deep-red marker, and occasional antique-gold metadata.
Page type: {page type}. Title: "{title}". Short explanation: "{copy}". Artwork direction: {art direction}.
Avoid cards, glassmorphism, office photography, neon graphics, thick frames, unreadable text walls, fake museum logos, and outer borders.
```

## Page Prototype Prompts

- Divider: oversized title and asymmetric artwork cluster.
- Agenda: vertical numbered list with thin separators.
- Display: one large artwork and a concise curatorial statement.
- Structure: horizontal line with red-dot nodes and short labels.
- Closing: gold final message with sparse artwork details.

## Quality Checklist

- Does the slide feel like a museum catalog or curatorial art book?
- Is black negative space dominant?
- Are serif titles and sans-serif captions consistent?
- Are red and gold accents restrained?
- Is the artwork treated as the primary visual source?
