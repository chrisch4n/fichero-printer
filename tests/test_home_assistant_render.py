"""Tests for Home Assistant label auto-fitting."""

import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).parents[1] / "custom_components" / "fichero_printer" / "render.py"
SPEC = importlib.util.spec_from_file_location("fichero_render", MODULE_PATH)
render = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(render)


def test_short_text_fills_standard_label():
    raster = render.render_text_raster("Kitchen", 240)
    assert len(raster) == 240 * 12
    assert any(raster)


def test_long_text_stays_on_one_line_and_still_fits(monkeypatch):
    draw_text = render.ImageDraw.ImageDraw.text
    calls = []

    def record_text(self, position, text, *args, **kwargs):
        calls.append(text)
        return draw_text(self, position, text, *args, **kwargs)

    monkeypatch.setattr(render.ImageDraw.ImageDraw, "text", record_text)
    text = "A considerably longer label name"
    raster = render.render_text_raster(text, 240)
    assert len(raster) == 240 * 12
    assert any(raster)
    assert calls == [text]


def test_line_breaks_are_rendered_as_spaces(monkeypatch):
    draw_text = render.ImageDraw.ImageDraw.text
    calls = []

    def record_text(self, position, text, *args, **kwargs):
        calls.append(text)
        return draw_text(self, position, text, *args, **kwargs)

    monkeypatch.setattr(render.ImageDraw.ImageDraw, "text", record_text)
    render.render_text_raster("Best before\nFriday", 240)
    assert calls == ["Best before Friday"]


def test_date_label_fits():
    raster = render.render_text_raster("29-08-2026", 240)
    assert len(raster) == 240 * 12


def test_text_keeps_clear_of_label_ends():
    # Rows are dots along the label length; each row is 12 bytes wide.
    raster = render.render_text_raster("A considerably longer label name", 240)
    rows = [raster[i * 12:(i + 1) * 12] for i in range(240)]
    inked = [i for i, row in enumerate(rows) if any(row)]
    assert inked[0] >= render.EDGE_MARGIN_PX
    assert inked[-1] <= 240 - 1 - render.EDGE_MARGIN_PX


def _inked_rows(raster, label_rows=240):
    rows = [raster[i * 12:(i + 1) * 12] for i in range(label_rows)]
    return [i for i, row in enumerate(rows) if any(row)]


def _ink_columns(raster, label_rows=240):
    """Printhead positions (0-95) that carry ink, across the whole label."""
    cols = set()
    for i in range(label_rows):
        row = int.from_bytes(raster[i * 12:(i + 1) * 12], "big")
        for bit in range(96):
            if row >> (95 - bit) & 1:
                cols.add(bit)
    return cols


def test_default_ignores_line_breaks():
    assert render.render_text_raster("Basilicum\n2026-09", 240) == render.render_text_raster("Basilicum 2026-09", 240)


def test_multiline_keeps_typed_breaks_and_is_larger():
    single = render.render_text_raster("Basilicum 2026-09", 240)
    multi = render.render_text_raster("Basilicum\n2026-09", 240, multiline=True)
    assert len(multi) == 240 * 12
    assert multi != single
    # Two stacked lines use more of the printhead height than one small line.
    assert len(_ink_columns(multi)) > len(_ink_columns(single))


def test_multiline_keeps_clear_of_label_ends():
    raster = render.render_text_raster("A considerably longer\nlabel name", 240, multiline=True)
    inked = _inked_rows(raster)
    assert inked[0] >= render.EDGE_MARGIN_PX
    assert inked[-1] <= 240 - 1 - render.EDGE_MARGIN_PX


def test_multiline_wraps_only_when_line_would_be_tiny():
    long_line = "one very long typed line that cannot stay readable on a single row"
    raster = render.render_text_raster(long_line, 240, multiline=True)
    assert len(raster) == 240 * 12 and any(raster)


def test_multiline_empty_raises():
    import pytest
    with pytest.raises(ValueError):
        render.render_text_raster("\n  \n", 240, multiline=True)


def test_accented_characters_are_not_missing_glyph_boxes():
    from PIL import Image, ImageDraw

    def glyph(char):
        image = Image.new("1", (80, 80), 1)
        ImageDraw.Draw(image).text((5, 5), char, font=render._font(40), fill=0)
        return image.tobytes()

    notdef = glyph("\ue000")  # private-use code point: the font's missing glyph
    for char in "éëüñç€":
        assert glyph(char) != notdef, char
    assert render.FONT_PATH.exists()
    assert any(render.render_text_raster("Crème brûlée €5", 240))


# --- Icons, emoji, codes and offset -------------------------------------------------

import pytest
from PIL import Image


def test_inline_icons_render_and_take_room():
    plain = render.render_label("Milch", 240)
    with_icon = render.render_label("[mdi:fridge] Milch", 240)
    assert with_icon.tobytes() != plain.tobytes()
    assert any(render.render_text_raster("[m3o:kitchen] Küche", 240))
    # Home Assistant writes Material Symbols names with dashes.
    assert render.icon_codepoint("m3o", "add-alert") == render.icon_codepoint("m3o", "add_alert")


def test_unknown_icon_is_reported():
    with pytest.raises(ValueError, match="Unknown icon: mdi:no-such-icon"):
        render.render_label("[mdi:no-such-icon] x", 240)


def test_emoji_use_the_emoji_font():
    runs = render._runs("Pizza 🍕 ❤️", render._Icons())
    assert ("emoji", "🍕") in runs
    # A text-capable heart followed by VS16 asks for the emoji glyph.
    assert ("emoji", "❤️") in runs
    assert any(render.render_text_raster("Pizza 🍕", 240))


def _decode(image):
    zxingcpp = pytest.importorskip("zxingcpp")
    image = image.convert("L")
    big = Image.new("L", (image.width * 4 + 80, image.height * 4 + 80), 255)
    big.paste(image.resize((image.width * 4, image.height * 4), Image.Resampling.NEAREST), (40, 40))
    return [(result.format.name, result.text) for result in zxingcpp.read_barcodes(big)]


@pytest.mark.parametrize(
    "text, expected",
    [
        ("[qr:https://www.home-assistant.io] Home Assistant", ("QRCode", "https://www.home-assistant.io")),
        ("[qr:WIFI:S:Gast;T:WPA;P:geheim 123;;] WLAN", ("QRCode", "WIFI:S:Gast;T:WPA;P:geheim 123;;")),
        ("[barcode:4006381333931]", ("Code128", "4006381333931")),
        ("Mehl [barcode:1234]", ("Code128", "1234")),
        ("[barcode:ABC-123]", ("Code128", "ABC-123")),
    ],
)
def test_codes_are_readable(text, expected):
    assert _decode(render.render_label(text, 240)) == [expected]


def _ink_height(image, x0, x1):
    """Height of the black area in a column range of a rendered label."""
    from PIL import ImageOps

    box = ImageOps.invert(image.convert("L")).crop((x0, 0, x1, 96)).getbbox()
    return 0 if box is None else box[3] - box[1]


def test_codes_go_left_or_right_of_the_text():
    left = render.render_label("[qr:x] Hello", 240)
    right = render.render_label("Hello [qr:x]", 240)
    # The QR code is almost as tall as the printhead; the text is not.
    assert _ink_height(left, 0, 60) > 80 > _ink_height(right, 0, 60)
    assert _ink_height(right, 180, 240) > 80 > _ink_height(left, 180, 240)


def test_too_much_qr_content_is_rejected():
    with pytest.raises(ValueError, match="too long"):
        render.render_label("[qr:" + "x" * 300 + "]", 240)


def test_offset_moves_content_along_the_label():
    base = _inked_rows(render.render_text_raster("Kitchen", 240))
    shifted = _inked_rows(render.render_text_raster("Kitchen", 240, offset_px=8))
    # The canvas is rotated: moving right in reading direction prints earlier rows.
    assert shifted == [row - 8 for row in base]


def test_preview_is_a_scaled_png():
    png = render.render_preview_png("[mdi:fridge] Milch", 240)
    assert png.startswith(b"\x89PNG")
    image = Image.open(__import__("io").BytesIO(png))
    assert image.size == (480, 192)


def test_only_a_code_is_fine_but_empty_is_not():
    assert any(render.render_text_raster("[qr:hello]", 240))
    with pytest.raises(ValueError):
        render.render_label("[qr:]", 240)
    with pytest.raises(ValueError):
        render.render_label("   ", 240)


# --- Pictures -----------------------------------------------------------------------

def _photo():
    from PIL import ImageDraw

    photo = Image.new("RGB", (400, 300), "white")
    draw = ImageDraw.Draw(photo)
    for x in range(400):
        draw.line((x, 0, x, 299), fill=(x * 255 // 400,) * 3)
    return photo


def test_picture_alone_fills_the_printhead():
    label = render.render_label("", 240, picture=_photo())
    assert _ink_height(label, 0, 240) >= render.MAX_HEIGHT_PX - 2


def test_picture_goes_left_unless_placed_with_img():
    dark = Image.new("RGB", (400, 300), (40, 40, 40))
    left = render.render_label("Tomate", 240, picture=dark, dither=False)
    right = render.render_label("Tomate [img]", 240, picture=dark, dither=False)
    assert _ink_height(left, 0, 60) > 80 > _ink_height(right, 0, 60)
    assert _ink_height(right, 180, 240) > 80


def test_dither_and_threshold_differ():
    assert render.render_label("", 240, picture=_photo()).tobytes() != render.render_label(
        "", 240, picture=_photo(), dither=False
    ).tobytes()


def test_transparent_areas_stay_white():
    from PIL import ImageOps

    logo = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
    logo.paste((0, 0, 0, 255), (40, 40, 60, 60))
    label = ImageOps.invert(render.render_label("", 240, picture=logo, dither=False).convert("L"))
    box = label.getbbox()
    # Only the small black square inks, scaled to the printhead height.
    assert box is not None and box[2] - box[0] < 40


def test_image_token_needs_a_picture_and_only_one_fits():
    with pytest.raises(ValueError, match="No image"):
        render.render_label("[img] Tomate", 240)
    with pytest.raises(ValueError, match="Only one image"):
        render.render_label("[img] [img]", 240, picture=_photo())


def test_icon_search_finds_names_and_german_words():
    names, total = render.search_icons("mdi", "fridge", 5)
    assert names[0] == "fridge" and total >= 5
    assert "kitchen" in render.search_icons("m3o", "kühlschrank")[0]
    suggested, _ = render.search_icons("m3o", "")
    assert suggested and all(render.icon_codepoint("m3o", name) for name in suggested)
    assert render.search_icons("mdi", "no-such-icon-anywhere") == ([], 0)


def test_icon_preview_is_a_png():
    assert render.render_icon_png("mdi", "fridge").startswith(b"\x89PNG")


# --- Wi-Fi QR codes -----------------------------------------------------------------

@pytest.mark.parametrize(
    "args, payload",
    [
        (("Gast", "geheim123"), "WIFI:T:WPA;S:Gast;P:geheim123;;"),
        (("My;Net", 'p]a\\ss;w:o,rd"'), 'WIFI:T:WPA;S:My\\;Net;P:p]a\\\\ss\\;w\\:o\\,rd\\";;'),
        (("Offen", "ignored", "nopass"), "WIFI:T:nopass;S:Offen;;"),
        (("Versteckt", "x", "WPA", True), "WIFI:T:WPA;S:Versteckt;P:x;H:true;;"),
    ],
)
def test_wifi_qr_codes_scan_as_networks(args, payload):
    assert render.wifi_payload(*args) == payload
    assert _decode(render.render_label(render.wifi_token(*args) + " WLAN", 240)) == [("QRCode", payload)]


def test_escaped_bracket_inside_a_token():
    _, _, trailing, _ = render._parse("Code [qr:a\\]b]")
    assert trailing == [("qr", "a]b")]
    with pytest.raises(ValueError):
        render.wifi_payload("")


# --- Alignment ----------------------------------------------------------------------

def _ink_box(image):
    from PIL import ImageOps

    return ImageOps.invert(image.convert("L")).getbbox()


def test_horizontal_alignment_moves_short_text():
    # Two letters reach the printhead height long before the label length.
    left = _ink_box(render.render_label("Ei", 240, align="left"))
    center = _ink_box(render.render_label("Ei", 240))
    right = _ink_box(render.render_label("Ei", 240, align="right"))
    assert left[0] < center[0] < right[0]
    assert left[0] >= render.EDGE_MARGIN_PX - 2
    assert right[2] <= 240 - render.EDGE_MARGIN_PX + 2


def test_vertical_alignment_moves_small_text():
    text = "A considerably longer label name"
    top = _ink_box(render.render_label(text, 240, valign="top"))
    middle = _ink_box(render.render_label(text, 240))
    bottom = _ink_box(render.render_label(text, 240, valign="bottom"))
    assert top[1] < middle[1] < bottom[1]


def test_unknown_alignment_is_rejected():
    with pytest.raises(ValueError):
        render.render_label("x", 240, align="justify")


@pytest.mark.parametrize(
    ("value", "expected"), [("wpa", "WPA"), ("WPA", "WPA"), ("wep", "WEP"), ("nopass", "nopass")]
)
def test_wifi_security_is_accepted_in_any_case(value, expected):
    assert render.wifi_security(value) == expected
    with pytest.raises(ValueError):
        render.wifi_security("wps")
