"""Page renderer for the Fichero A4 printer (FICHERO_6181).

The A4 printer prints 204 mm wide rows across the page on a roll,
so a document is laid out top to bottom at a fixed font size instead of being
fitted to a label. Text supports a small Markdown subset:

* ``# Title``, ``## Section``, ``### Subsection``
* ``- item`` / ``* item`` bullets and ``1. item`` numbered items
* ``- [ ] task`` / ``- [x] done`` checkboxes
* ``---`` a horizontal rule, ``**whole line**`` in bold
* the label tokens: ``[mdi:…]``/``[m3o:…]`` icons and emoji inline, and
  ``[qr:…]``, ``[barcode:…]`` and ``[img]`` as blocks of their own.
"""

from __future__ import annotations

from collections.abc import Callable
import io
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageOps

try:  # Package-relative when loaded by Home Assistant, plain for unit tests.
    from . import render as _render
except ImportError:  # pragma: no cover - exercised by the standalone tests
    import importlib.util as _util

    _spec = _util.spec_from_file_location("fichero_render", Path(__file__).with_name("render.py"))
    _render = _util.module_from_spec(_spec)
    _spec.loader.exec_module(_render)

# Raster width of the A4 printer: 204 bytes (1632 dots, 204 mm at 203 dpi),
# the standard width of the web tool for this printer (the head takes 1680).
A4_WIDTH_PX = 1632
A4_BYTES_PER_ROW = A4_WIDTH_PX // 8
# Raster widths seen for this printer: web tool (standard, full) and vendor SDK.
A4_WIDTHS = (1632, 1648, 1680)
DPI = 203
DOTS_PER_MM = 8
DEFAULT_FONT_PT = 12
MIN_FONT_PT = 6
MAX_FONT_PT = 72
DEFAULT_MARGIN_MM = 6
MAX_MARGIN_MM = 30
MAX_DOCUMENT_CHARS = 20000
# One raster frame may declare at most 65535 rows; stay well below.
MAX_FRAME_ROWS = 40000
QR_MAX_PX = 320
BARCODE_HEIGHT_PX = 112
DOCUMENT_ALIGNMENTS = ("left", "center", "right")

_HEADING_RE = re.compile(r"^(#{1,3})\s+(.*)$")
_CHECK_RE = re.compile(r"^(\s*)[-*+]\s+\[([ xX])\]\s*(.*)$")
_BULLET_RE = re.compile(r"^(\s*)[-*+•]\s+(.*)$")
_NUMBER_RE = re.compile(r"^(\s*)(\d{1,3}[.)])\s+(.*)$")
_RULE_RE = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")
_BOLD_RE = re.compile(r"^\*\*(.+)\*\*$")
_HEADING_SCALE = {1: 2.0, 2: 1.5, 3: 1.25}


def font_px(points: float) -> int:
    """Convert a font size in points to printer dots."""
    return max(8, round(points * DPI / 72))


class _Block:
    """A laid-out piece of the page: its height and how to draw it."""

    def __init__(self, height: int, draw: Callable[[Image.Image, int], None], space_before: int = 0) -> None:
        self.height = height
        self.draw = draw
        self.space_before = space_before


class _Layout:
    def __init__(self, width: int, margin: int, size: int, align: str, dither: bool) -> None:
        self.width = width
        self.margin = margin
        self.content = width - 2 * margin
        self.size = size
        self.align = align
        self.dither = dither
        self.icons = _render._Icons()
        self.blocks: list[_Block] = []

    # -- helpers -----------------------------------------------------------------

    def _x(self, width: int, indent: int = 0, align: str | None = None) -> int:
        align = align or self.align
        room = self.content - indent
        if align == "right":
            return self.margin + indent + max(0, room - width)
        if align == "center":
            return self.margin + indent + max(0, (room - width) // 2)
        return self.margin + indent

    def _wrap(self, text: str, size: int, width: int, bold: bool) -> list:
        lines = []
        current = ""
        for word in text.split():
            candidate = f"{current} {word}".strip()
            if not current or _render._Line(candidate, self.icons, size, bold).width <= width:
                current = candidate
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        return [_render._Line(line, self.icons, size, bold) for line in lines]

    def _text(
        self,
        text: str,
        size: int,
        *,
        bold: bool = False,
        indent: int = 0,
        align: str | None = None,
        marker: Callable[[ImageDraw.ImageDraw, int, int], None] | None = None,
        space_before: int = 0,
    ) -> None:
        font = _render._font(size)
        ascent, descent = font.getmetrics()
        pitch = round((ascent + descent) * 1.15)
        lines = self._wrap(text, size, self.content - indent, bold) if text.strip() else []
        if not lines and marker is None:
            return
        rows = max(1, len(lines))

        def draw(image: Image.Image, top: int) -> None:
            canvas = ImageDraw.Draw(image)
            if marker is not None:
                marker(canvas, self.margin, top + ascent)
            for index, line in enumerate(lines):
                baseline = top + ascent + index * pitch
                x = self._x(round(line.width), indent, align)
                line.draw(canvas, x, baseline + line.box[1])

        self.blocks.append(_Block(rows * pitch, draw, space_before))

    def _image_block(self, image: Image.Image, align: str | None = None, space_before: int = 0) -> None:
        def draw(canvas: Image.Image, top: int) -> None:
            canvas.paste(image, (self._x(image.width, align=align), top))

        self.blocks.append(_Block(image.height, draw, space_before))

    # -- content -----------------------------------------------------------------

    def picture(self, picture: Image.Image, dither: bool | None = None) -> None:
        self._image_block(fit_picture(picture, self.content, self.dither if dither is None else dither),
                          space_before=self.size // 2)

    def page(self, page: Image.Image, dither: bool) -> None:
        self._image_block(fit_picture(page, self.content, dither, autocontrast=False))

    def code(self, kind: str, value: str | None, picture: Image.Image | None) -> None:
        gap = self.size // 2
        if kind == "qr":
            self._image_block(qr_image(value), space_before=gap)
        elif kind == "barcode":
            self._image_block(barcode_image(value, self.content, self.size), space_before=gap)
        elif kind == "img":
            if picture is None:
                raise ValueError("[img] needs an image")
            self.picture(picture)

    def rule(self) -> None:
        thickness = max(2, self.size // 12)
        gap = self.size // 2

        def draw(image: Image.Image, top: int) -> None:
            ImageDraw.Draw(image).rectangle(
                (self.margin, top + gap, self.margin + self.content - 1, top + gap + thickness - 1), fill=0
            )

        self.blocks.append(_Block(thickness + 2 * gap, draw))

    def blank(self) -> None:
        self.blocks.append(_Block(round(self.size * 0.6), lambda image, top: None))

    def line(self, raw: str, picture: Image.Image | None, picture_used: list[bool]) -> None:
        if not raw.strip():
            self.blank()
            return
        if _RULE_RE.match(raw):
            self.rule()
            return
        size, bold, indent, marker, align, space = self.size, False, 0, None, None, 0
        text = raw.strip()
        if match := _HEADING_RE.match(raw.strip()):
            level = len(match.group(1))
            size = round(self.size * _HEADING_SCALE[level])
            bold, text = True, match.group(2)
            space = round(self.size * 0.5) if self.blocks else 0
        elif match := _CHECK_RE.match(raw):
            level = len(match.group(1).expandtabs(2)) // 2
            checked, text = match.group(2) in "xX", match.group(3)
            indent, marker = self._list_marker(level, "check", checked)
            align = "left"
        elif match := _NUMBER_RE.match(raw):
            level = len(match.group(1).expandtabs(2)) // 2
            indent, marker = self._list_marker(level, "number", match.group(2))
            text, align = match.group(3), "left"
        elif match := _BULLET_RE.match(raw):
            level = len(match.group(1).expandtabs(2)) // 2
            indent, marker = self._list_marker(level, "bullet", None)
            text, align = match.group(2), "left"
        if match := _BOLD_RE.match(text.strip()):
            bold, text = True, match.group(1)

        # Split the line into text and the blocks its tokens stand for.
        position = 0
        pieces: list[tuple[str, object]] = []
        for match in _render.TOKEN_RE.finditer(text):
            pieces.append(("text", text[position : match.start()]))
            position = match.end()
            kind = (match.group(1) or match.group(2)).lower()
            value = match.group(3)
            if value is not None:
                value = _render._unescape_token_value(value)
            if kind in ("mdi", "m3o"):
                pieces.append(("text", self.icons.placeholder(kind, value)))
            else:
                if kind != "img" and not value:
                    raise ValueError(f"{kind} content cannot be empty")
                pieces.append(("block", (kind, value)))
        pieces.append(("text", text[position:]))

        merged: list[tuple[str, object]] = []
        for piece in pieces:
            if piece[0] == "text" and merged and merged[-1][0] == "text":
                merged[-1] = ("text", merged[-1][1] + piece[1])
            else:
                merged.append(piece)

        first = True
        for kind, value in merged:
            if kind == "text":
                if not value.strip() and not (first and marker):
                    continue
                self._text(value, size, bold=bold, indent=indent, align=align,
                           marker=marker if first else None, space_before=space if first else 0)
                first = False
            else:
                code_kind, code_value = value
                if code_kind == "img":
                    picture_used[0] = True
                self.code(code_kind, code_value, picture)

    def _list_marker(self, level: int, kind: str, value):
        size = self.size
        step = round(size * 1.4)
        indent = step * (min(level, 3) + 1)
        stroke = max(2, size // 14)

        def marker(canvas: ImageDraw.ImageDraw, left: int, baseline: int) -> None:
            x = left + step * min(level, 3)
            cap = round(size * 0.72)
            if kind == "bullet":
                radius = max(3, round(size * 0.14))
                cx, cy = x + step // 3, baseline - cap // 2
                canvas.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=0)
            elif kind == "check":
                side = cap
                box = (x, baseline - side, x + side, baseline)
                canvas.rectangle(box, outline=0, width=stroke)
                if value:
                    canvas.line(
                        [(x + side * 0.2, baseline - side * 0.5), (x + side * 0.42, baseline - side * 0.22),
                         (x + side * 0.82, baseline - side * 0.8)],
                        fill=0, width=stroke + 1,
                    )
            else:
                canvas.text((x, baseline), str(value), font=_render._font(size), fill=0, anchor="ls")

        if kind == "number":
            indent = step * min(level, 3) + round(_render._font(size).getlength("000. "))
        return indent, marker

    # -- output ------------------------------------------------------------------

    def image(self) -> Image.Image | None:
        if not self.blocks:
            return None
        height = self.margin + sum(b.space_before + b.height for b in self.blocks) + self.margin
        if height > MAX_FRAME_ROWS:
            raise ValueError("The document is too long for one print")
        image = Image.new("1", (self.width, height), 1)
        top = self.margin
        for block in self.blocks:
            top += block.space_before
            block.draw(image, top)
            top += block.height
        return image


def fit_picture(picture: Image.Image, width: int, dither: bool, autocontrast: bool = True) -> Image.Image:
    """Scale a picture to the content width and reduce it to black and white."""
    if picture.mode in ("RGBA", "LA", "PA") or (picture.mode == "P" and "transparency" in picture.info):
        rgba = picture.convert("RGBA")
        background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        background.alpha_composite(rgba)
        picture = background
    gray = picture.convert("L")
    if autocontrast:
        gray = ImageOps.autocontrast(gray, cutoff=1)
    scale = width / gray.width
    size = (width, max(1, round(gray.height * scale)))
    if size[1] > MAX_FRAME_ROWS // 2:
        raise ValueError("The image is too tall to print")
    gray = gray.resize(size, Image.Resampling.LANCZOS)
    if dither:
        return gray.convert("1", dither=Image.Dither.FLOYDSTEINBERG)
    return gray.point(lambda value: 255 if value >= 160 else 0).convert("1", dither=Image.Dither.NONE)


def qr_image(data: str) -> Image.Image:
    try:
        import segno
    except ImportError as err:  # pragma: no cover - declared in the manifest
        raise ValueError("QR codes need the 'segno' package") from err
    try:
        code = segno.make(data, error="m", micro=False)
    except Exception as err:
        raise ValueError(f"QR content cannot be encoded: {err}") from err
    matrix = code.matrix
    modules = len(matrix)
    scale = max(2, min(10, QR_MAX_PX // modules))
    image = Image.new("1", (modules * scale, modules * scale), 1)
    draw = ImageDraw.Draw(image)
    for y, row in enumerate(matrix):
        for x, dark in enumerate(row):
            if dark:
                draw.rectangle((x * scale, y * scale, (x + 1) * scale - 1, (y + 1) * scale - 1), fill=0)
    return image


def barcode_image(data: str, max_width: int, size: int) -> Image.Image:
    modules = _render.code128_modules(data)
    quiet = 10
    module_px = min(4, max_width // (len(modules) + 2 * quiet))
    if module_px < 1:
        raise ValueError("Barcode content is too long for the page")
    width = (len(modules) + 2 * quiet) * module_px
    font = _render._font(size)
    ascent, descent = font.getmetrics()
    image = Image.new("1", (width, BARCODE_HEIGHT_PX + ascent + descent + 4), 1)
    draw = ImageDraw.Draw(image)
    for index, bar in enumerate(modules):
        if bar:
            x = (quiet + index) * module_px
            draw.rectangle((x, 0, x + module_px - 1, BARCODE_HEIGHT_PX - 1), fill=0)
    draw.text((width / 2, BARCODE_HEIGHT_PX + 4 + ascent), data, font=font, fill=0, anchor="ms")
    return image


def render_document(
    text: str,
    *,
    font_pt: float = DEFAULT_FONT_PT,
    margin_mm: float = DEFAULT_MARGIN_MM,
    align: str = "left",
    picture: Image.Image | None = None,
    dither: bool | None = None,
    pages: list[Image.Image] | None = None,
    width_px: int = A4_WIDTH_PX,
) -> list[Image.Image]:
    """Lay out text, an optional picture and PDF pages; return one image per frame."""
    if width_px not in A4_WIDTHS:
        raise ValueError(f"Unsupported page width: {width_px}")
    if align not in DOCUMENT_ALIGNMENTS:
        raise ValueError(f"Unknown alignment: {align}")
    if not MIN_FONT_PT <= font_pt <= MAX_FONT_PT:
        raise ValueError(f"Font size must be between {MIN_FONT_PT} and {MAX_FONT_PT} pt")
    if not 0 <= margin_mm <= MAX_MARGIN_MM:
        raise ValueError(f"Margin must be between 0 and {MAX_MARGIN_MM} mm")
    if len(text) > MAX_DOCUMENT_CHARS:
        raise ValueError(f"Text is too long (at most {MAX_DOCUMENT_CHARS} characters)")
    margin = round(margin_mm * DOTS_PER_MM)
    layout = _Layout(width_px, margin, font_px(font_pt), align, True if dither is None else dither)
    picture_used = [False]
    lines = text.replace("\r\n", "\n").split("\n") if text.strip() else []
    # Trim blank lines at the ends; they only waste paper.
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    for raw in lines:
        layout.line(raw, picture, picture_used)
    if picture is not None and not picture_used[0]:
        layout.picture(picture)
        # A picture without text leads the page.
        if len(layout.blocks) == 1:
            layout.blocks[0].space_before = 0
    frames = []
    if (first := layout.image()) is not None:
        frames.append(first)
    for page in pages or []:
        single = _Layout(width_px, margin, layout.size, align, False)
        single.page(page, bool(dither))
        frames.append(single.image())
    if not frames:
        raise ValueError("Nothing to print")
    return frames


def frame_to_raster(image: Image.Image) -> bytes:
    """Printer rows for one frame: 1-bit, most significant bit first, 1 = black."""
    if image.width % 8 or image.width not in A4_WIDTHS:
        raise ValueError("Frame has the wrong width")
    return bytes(byte ^ 0xFF for byte in image.convert("1").tobytes())


def render_document_preview_png(frames: list[Image.Image], width: int = 600) -> bytes:
    """One PNG of all frames scaled to ``width``, separated by a dashed cut line."""
    parts = [frame.convert("L").resize((width, max(1, round(frame.height * width / frame.width))), Image.Resampling.BOX)
             for frame in frames]
    gap = 14
    height = sum(part.height for part in parts) + gap * (len(parts) - 1)
    sheet = Image.new("L", (width, height), 255)
    top = 0
    draw = ImageDraw.Draw(sheet)
    for index, part in enumerate(parts):
        sheet.paste(part, (0, top))
        top += part.height
        if index < len(parts) - 1:
            for x in range(0, width, 12):
                draw.line((x, top + gap // 2, x + 6, top + gap // 2), fill=150, width=2)
            top += gap
    buffer = io.BytesIO()
    sheet.save(buffer, format="PNG")
    return buffer.getvalue()
