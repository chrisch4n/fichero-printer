"""Turn PDF pages into images for the A4 printer (needs pypdfium2)."""

from __future__ import annotations

from PIL import Image

PDF_REQUIREMENT = "pypdfium2==5.16.0"
MAX_PDF_PAGES = 20
MAX_PDF_BYTES = 20 * 1024 * 1024


def parse_page_range(spec: str | None, count: int) -> list[int]:
    """``"1-3, 5"`` -> ``[0, 1, 2, 4]``; empty means every page."""
    if not spec or not spec.strip():
        return list(range(count))
    pages: set[int] = set()
    for part in spec.replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        bounds = part.split("-", 1)
        try:
            start = int(bounds[0])
            end = int(bounds[1]) if len(bounds) > 1 and bounds[1].strip() else (start if len(bounds) == 1 else count)
        except ValueError as err:
            raise ValueError(f"Invalid page range: {spec}") from err
        for page in range(min(start, end), max(start, end) + 1):
            if 1 <= page <= count:
                pages.add(page - 1)
    if not pages:
        raise ValueError(f"The PDF has no page {spec} (it has {count})")
    return sorted(pages)


def render_pdf(data: bytes, width_px: int, pages: str | None = None) -> list[Image.Image]:
    """Render the selected pages at ``width_px`` wide, as grayscale images."""
    if len(data) > MAX_PDF_BYTES:
        raise ValueError("The PDF is larger than 20 MB")
    try:
        import pypdfium2 as pdfium
    except ImportError as err:  # pragma: no cover - installed on demand
        raise ValueError("PDF printing needs the 'pypdfium2' package") from err
    try:
        document = pdfium.PdfDocument(data)
    except Exception as err:
        raise ValueError(f"The file is not a readable PDF: {err}") from err
    try:
        selected = parse_page_range(pages, len(document))
        if len(selected) > MAX_PDF_PAGES:
            raise ValueError(f"At most {MAX_PDF_PAGES} pages per print; choose pages, e.g. 1-5")
        images = []
        for index in selected:
            page = document[index]
            page_width, _ = page.get_size()
            bitmap = page.render(scale=width_px / page_width, grayscale=True)
            images.append(bitmap.to_pil().convert("L"))
            page.close()
        return images
    finally:
        document.close()
