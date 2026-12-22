"""A4 page layout and PDF pages (Fichero 6181)."""

import importlib.util
import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps
import pytest

ROOT = Path(__file__).parents[1] / "custom_components" / "fichero_printer"


def _load(name):
    spec = importlib.util.spec_from_file_location(f"fichero_{name}", ROOT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


page = _load("page")
pdf = _load("pdf")


def _ink(image):
    return ImageOps.invert(image.convert("L")).getbbox()


def test_document_spans_the_printhead_with_margins():
    (frame,) = page.render_document("Hello A4", margin_mm=6)
    assert frame.width == page.A4_WIDTH_PX == 1632
    left, top, right, bottom = _ink(frame)
    assert left >= 48 and top >= 48 and frame.height - bottom >= 40


def test_font_size_changes_line_height():
    (small,) = page.render_document("Text", font_pt=10)
    (large,) = page.render_document("Text", font_pt=20)
    assert large.height > small.height


def test_markdown_lists_are_indented_and_marked():
    (plain,) = page.render_document("Milch")
    (listed,) = page.render_document("- [ ] Milch")
    # The checkbox is drawn where plain text would start.
    assert abs(_ink(listed)[0] - _ink(plain)[0]) <= 4
    assert _ink(listed)[2] > _ink(plain)[2]


def test_heading_is_larger_than_text():
    (text,) = page.render_document("Titel")
    (heading,) = page.render_document("# Titel")
    assert _ink(heading)[3] - _ink(heading)[1] > _ink(text)[3] - _ink(text)[1]


def test_alignment_moves_paragraphs():
    (left,) = page.render_document("Mitte", align="left")
    (centre,) = page.render_document("Mitte", align="center")
    (right,) = page.render_document("Mitte", align="right")
    assert _ink(left)[0] < _ink(centre)[0] < _ink(right)[0]


def test_long_paragraph_wraps_inside_the_margins():
    (frame,) = page.render_document("Wort " * 200, margin_mm=10)
    left, _, right, _ = _ink(frame)
    assert left >= 80 and right <= frame.width - 80


def test_qr_and_barcode_are_blocks_below_text():
    (frame,) = page.render_document("Seite [qr:https://example.com]")
    (text_only,) = page.render_document("Seite")
    assert frame.height > text_only.height + 150


def test_picture_fills_the_content_width():
    photo = Image.new("L", (100, 50), 0)
    (frame,) = page.render_document("", picture=photo, margin_mm=6)
    left, top, right, bottom = _ink(frame)
    assert right - left == page.A4_WIDTH_PX - 96
    assert 650 <= bottom - top <= 780


def test_pdf_pages_become_their_own_frames():
    sheet = Image.new("RGB", (595, 842), "white")
    ImageDraw.Draw(sheet).rectangle((50, 50, 545, 100), fill="black")
    buffer = io.BytesIO()
    sheet.save(buffer, format="PDF", save_all=True, append_images=[sheet])
    pages = pdf.render_pdf(buffer.getvalue(), 1536, "2")
    assert len(pages) == 1 and pages[0].width == 1536
    frames = page.render_document("Deckblatt", pages=pdf.render_pdf(buffer.getvalue(), 1536))
    assert len(frames) == 3


@pytest.mark.parametrize(
    ("spec", "expected"),
    [("", [0, 1, 2, 3, 4]), ("1-3, 5", [0, 1, 2, 4]), ("4-", [3, 4]), ("2;9", [1])],
)
def test_page_ranges(spec, expected):
    assert pdf.parse_page_range(spec, 5) == expected


def test_page_range_outside_the_document_is_rejected():
    with pytest.raises(ValueError):
        pdf.parse_page_range("7-8", 5)


def test_other_widths_are_supported():
    for width in (1632, 1648, 1680):
        (frame,) = page.render_document("x", width_px=width)
        assert frame.width == width and len(page.frame_to_raster(frame)) == frame.height * width // 8
    with pytest.raises(ValueError):
        page.render_document("x", width_px=1700)


def test_raster_is_204_bytes_per_row_black_is_one():
    frame = Image.new("1", (page.A4_WIDTH_PX, 2), 1)
    frame.putpixel((0, 1), 0)
    raster = page.frame_to_raster(frame)
    assert len(raster) == 2 * 204
    assert raster[0] == 0 and raster[204] == 0x80


def test_limits_are_enforced():
    with pytest.raises(ValueError):
        page.render_document("x", font_pt=100)
    with pytest.raises(ValueError):
        page.render_document("x", align="justify")
    with pytest.raises(ValueError):
        page.render_document("   ")


def test_preview_joins_frames():
    frames = page.render_document("Eins", pages=[Image.new("L", (1536, 400), 255)])
    preview = Image.open(io.BytesIO(page.render_document_preview_png(frames, 600)))
    assert preview.width == 600
