"""Capture the running presentation and report observable defects; visual review is still required."""

import argparse
import asyncio
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import unquote, urljoin, urlsplit
from uuid import uuid4

from PIL import Image, ImageDraw
from playwright.async_api import async_playwright
from review_report import project_snapshot, review_passed

CANVAS = "[data-presentation-stage] [data-current-slide]"

INSPECT_CANVAS = """canvas => {
    const bounds = canvas.getBoundingClientRect();
    const issues = [];
    const hidden = el => !!el.closest('[aria-hidden="true"]') ||
        getComputedStyle(el).visibility === 'hidden' || !el.getClientRects().length;
    for (const img of canvas.querySelectorAll('img')) {
        if (!img.complete || !img.naturalWidth)
            issues.push({type: 'broken-image', source: img.getAttribute('src')});
    }
    const walker = document.createTreeWalker(canvas, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
        const node = walker.currentNode;
        if (!node.textContent.trim() || hidden(node.parentElement)) continue;
        const range = document.createRange();
        range.selectNodeContents(node);
        if ([...range.getClientRects()].some(r =>
            r.left < bounds.left - 2 || r.top < bounds.top - 2 ||
            r.right > bounds.right + 2 || r.bottom > bounds.bottom + 2)) {
            issues.push({type: 'text-outside-canvas', text: node.textContent.trim().slice(0, 160)});
        }
    }
    return {
        id: canvas.dataset.currentSlide,
        width: canvas.offsetWidth, height: canvas.offsetHeight,
        text: canvas.innerText, issues
    };
}"""


def contact_sheet(pages: list[dict], output: Path) -> None:
    """Label actual page captures, keeping their aspect ratio."""
    columns = min(3, len(pages))
    cell_width, cell_height = 400, 260
    sheet = Image.new("RGB", (columns * cell_width, ((len(pages) + columns - 1) // columns) * cell_height), "#eeeeee")
    draw = ImageDraw.Draw(sheet)
    for index, page in enumerate(pages):
        x, y = index % columns * cell_width, index // columns * cell_height
        with Image.open(output / page["screenshot"]) as capture:
            capture.thumbnail((cell_width - 16, cell_height - 36))
            sheet.paste(capture, (x + (cell_width - capture.width) // 2, y + 8))
        draw.text((x + 8, y + cell_height - 24), f"{index + 1:02d}", fill="black")
    sheet.save(output / "contact-sheet.jpg", quality=90)


def compare_reference(reference: Path, screenshot: Path, destination: Path) -> None:
    """Pair the actual source and output without cropping or stretching either image."""
    sheet = Image.new("RGB", (1600, 960), "#eeeeee")
    draw = ImageDraw.Draw(sheet)
    for index, (path, label) in enumerate(((reference, "Template reference"), (screenshot, "Generated slide"))):
        with Image.open(path) as image:
            image.thumbnail((780, 910))
            sheet.paste(image, (index * 800 + (800 - image.width) // 2, 35 + (910 - image.height) // 2))
        draw.text((index * 800 + 12, 12), label, fill="black")
    sheet.save(destination, quality=95)


async def verify_preview_project(page, project: Path) -> None:
    """Prove the preview serves this working tree, not another project or an old build."""
    project = project.resolve()
    url = urlsplit(page.url)
    if url.scheme == "file":
        if url.netloc not in ("", "localhost") or Path(unquote(url.path)).resolve() != project / "index.html":
            raise ValueError("Preview does not serve this project's index.html")
        return
    if url.scheme not in ("http", "https"):
        raise ValueError("Use an HTTP(S) working-tree preview or the project's file:// index.html")

    # Vite's dev server serves root files directly. A fresh nonce cannot come from another root or a cached build.
    # Keep it outside src/public so it neither changes the source fingerprint nor becomes a presentation asset.
    with NamedTemporaryFile(mode="w", prefix="atoms-review-", suffix=".txt", dir=project, encoding="utf-8") as probe:
        token = uuid4().hex
        probe.write(token)
        probe.flush()
        response = await page.request.get(
            urljoin(page.url, Path(probe.name).name), headers={"Cache-Control": "no-cache"}, timeout=15000
        )
        if not response.ok or await response.text() != token:
            raise ValueError("Preview does not serve this working tree; use its running dev server URL and retry")


async def review(
    url: str,
    output: Path,
    expected_pages: int | None = None,
    references: dict[str, Path] | None = None,
    *,
    project_path: Path | None = None,
) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    report = {"url": url, "complete": False, "visualReviewRequired": True, "pages": [], "errors": []}
    try:
        if project_path is not None:
            report["project"] = project_snapshot(project_path, output)
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch()
            try:
                page = await browser.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=2)
                page.set_default_timeout(15000)
                page.on("pageerror", lambda error: report["errors"].append(str(error)))
                page.on(
                    "console",
                    lambda message: report["errors"].append(message.text)
                    if "already exists. Overwriting" in message.text
                    else None,
                )
                await page.goto(url, wait_until="domcontentloaded")
                report["url"] = page.url
                if project_path is not None:
                    await verify_preview_project(page, project_path)
                    report["previewVerified"] = True
                await page.wait_for_function(
                    "() => window.__allSlides?.length > 0 && typeof window.__navigateToSlide === 'function'"
                )
                slides = await page.evaluate("() => window.__allSlides.map(s => ({id: s.id, title: s.title}))")
                if expected_pages is not None and len(slides) != expected_pages:
                    report["errors"].append(f"Expected {expected_pages} pages, found {len(slides)}")
                if len({slide["id"] for slide in slides}) != len(slides):
                    report["errors"].append("Duplicate slide IDs")
                references = references or {}
                unknown = set(references) - {slide["id"] for slide in slides}
                if unknown:
                    raise ValueError(f"Reference mapping contains unknown slide IDs: {sorted(unknown)}")

                canvas = page.locator(CANVAS)
                for index, slide in enumerate(slides):
                    if not await page.evaluate("index => window.__navigateToSlide(index)", index):
                        raise RuntimeError(f"Could not navigate to page {index + 1}")
                    await page.wait_for_function(
                        "({selector, id}) => document.querySelector(selector)?.dataset.currentSlide === id",
                        arg={"selector": CANVAS, "id": slide["id"]},
                    )
                    await page.wait_for_function(
                        "selector => document.fonts.status === 'loaded' && "
                        "[...document.querySelector(selector).querySelectorAll('img')].every(img => img.complete)",
                        arg=CANVAS,
                    )
                    details = await canvas.evaluate(INSPECT_CANVAS)
                    screenshot = f"slide-{index + 1:03d}.png"
                    await canvas.screenshot(path=str(output / screenshot), animations="disabled")
                    if slide["id"] in references:
                        reference = references[slide["id"]].resolve()
                        comparison = f"comparison-{index + 1:03d}.jpg"
                        compare_reference(reference, output / screenshot, output / comparison)
                        details.update(reference=str(reference), comparison=comparison)
                    report["pages"].append({**slide, **details, "screenshot": screenshot})
                contact_sheet(report["pages"], output)
                if project_path is not None and report["project"] != project_snapshot(project_path, output):
                    raise ValueError("Project changed during review; capture the final deck again")
                report["complete"] = True
            finally:
                await browser.close()
    except Exception as error:
        report["errors"].append(f"Review incomplete: {error}")
    finally:
        (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True, help="Running presentation preview URL")
    parser.add_argument("--output", type=Path, default=Path(".atoms/slides-review"))
    parser.add_argument(
        "--project-path", type=Path, default=Path.cwd(), help="Presentation project root; defaults to cwd"
    )
    parser.add_argument("--expected-pages", type=int, help="Use only when the requested page count is known")
    parser.add_argument(
        "--reference",
        action="append",
        default=[],
        metavar="SLIDE_ID=PATH",
        help="Pair this generated slide with its local template image; repeat for each layout family",
    )
    args = parser.parse_args()
    references = {}
    for entry in args.reference:
        slide_id, separator, path = entry.partition("=")
        if not separator or not slide_id or not path or slide_id in references:
            parser.error("Each --reference must be a unique SLIDE_ID=PATH")
        references[slide_id] = Path(path)
    report = asyncio.run(review(args.url, args.output, args.expected_pages, references, project_path=args.project_path))
    issues = sum(len(page["issues"]) for page in report["pages"])
    print(f"Captured {len(report['pages'])} pages; {issues} DOM issues; {len(report['errors'])} errors.")
    print(f"Read {args.output / 'report.json'} and inspect the contact sheet and full-size captures as images.")
    return int(not review_passed(report))


if __name__ == "__main__":
    raise SystemExit(main())
