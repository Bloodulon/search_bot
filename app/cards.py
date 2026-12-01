from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.market import estimate_market_value, score_out_of_ten
from app.models import Availability, CheckResult


WIDTH = 1080
HEIGHT = 1080
BACKGROUND = "#F5F7FA"
PANEL = "#FFFFFF"
PANEL_LIGHT = "#F7F8FA"
TEXT = "#121620"
MUTED = "#727986"
ACCENT = "#635BFF"
ACCENT_LIGHT = "#8B83FF"
GREEN = "#168A63"
RED = "#C83B4D"
GOLD = "#A06A12"

STATUS_COLORS = {
    Availability.AVAILABLE: GREEN,
    Availability.OCCUPIED: RED,
    Availability.COLLECTIBLE: GOLD,
    Availability.INVALID: RED,
    Availability.ERROR: GOLD,
}
STATUS_TEXT = {
    Availability.AVAILABLE: "AVAILABLE",
    Availability.OCCUPIED: "OCCUPIED",
    Availability.COLLECTIBLE: "FRAGMENT",
    Availability.INVALID: "INVALID",
    Availability.ERROR: "CHECK ERROR",
}


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    names = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
    )
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _draw_accent_bar(draw: ImageDraw.ImageDraw, xy: tuple[int, int, int, int]) -> None:
    x1, y1, x2, y2 = xy
    width = x2 - x1
    start = (99, 91, 255)
    end = (91, 179, 255)
    for offset in range(width):
        ratio = offset / max(1, width - 1)
        color = tuple(round(a + (b - a) * ratio) for a, b in zip(start, end))
        draw.line((x1 + offset, y1, x1 + offset, y2), fill=color)


def _pill(draw: ImageDraw.ImageDraw, xy: tuple[int, int, int, int], text: str, color: str) -> None:
    draw.rounded_rectangle(xy, radius=22, fill="#FFFFFF", outline=color, width=2)
    font = _font(22, bold=True)
    bounds = draw.textbbox((0, 0), text, font=font)
    width = bounds[2] - bounds[0]
    height = bounds[3] - bounds[1]
    x1, y1, x2, y2 = xy
    draw.text(((x1 + x2 - width) / 2, (y1 + y2 - height) / 2 - 2), text, font=font, fill=color)


def _metric(draw: ImageDraw.ImageDraw, x: int, y: int, label: str, value: int) -> None:
    width = 390
    label_font = _font(24)
    value_font = _font(24, bold=True)
    draw.text((x, y), label.upper(), font=label_font, fill=MUTED)
    value_text = f"{score_out_of_ten(value):.1f}"
    value_width = draw.textbbox((0, 0), value_text, font=value_font)[2]
    draw.text((x + width - value_width, y), value_text, font=value_font, fill=TEXT)
    bar_y = y + 43
    draw.rounded_rectangle((x, bar_y, x + width, bar_y + 10), radius=5, fill="#E7EAF0")
    fill_width = max(12, round(width * value / 100))
    draw.rounded_rectangle((x, bar_y, x + fill_width, bar_y + 10), radius=5, fill=ACCENT)


def render_result_card(result: CheckResult) -> bytes:
    image = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)

    draw.rounded_rectangle((48, 48, WIDTH - 48, HEIGHT - 48), radius=38, fill=PANEL, outline="#DFE3EA", width=2)
    _draw_accent_bar(draw, (76, 76, WIDTH - 76, 88))

    logo_font = _font(22, bold=True)
    draw.text((112, 116), "USERNAME HUNTER", font=logo_font, fill=ACCENT)
    _pill(draw, (790, 104, 1000, 158), STATUS_TEXT[result.availability], STATUS_COLORS[result.availability])

    username_font = _font(72, bold=True)
    username = f"@{result.username}"
    if len(username) > 20:
        username_font = _font(52, bold=True)
    draw.text((112, 202), username, font=username_font, fill=TEXT)

    category_font = _font(25)
    draw.text((116, 296), f"{result.score.category.upper()} / TELEGRAM USERNAME", font=category_font, fill=MUTED)

    draw.rounded_rectangle((112, 370, 370, 650), radius=28, fill=PANEL_LIGHT, outline="#E7EAF0", width=2)
    score_font = _font(112, bold=True)
    score_text = f"{score_out_of_ten(result.score.total):.1f}"
    score_width = draw.textbbox((0, 0), score_text, font=score_font)[2]
    draw.text((241 - score_width / 2, 392), score_text, font=score_font, fill=TEXT)
    draw.text((202, 525), "/ 10", font=_font(28, bold=True), fill=MUTED)
    draw.text((153, 585), "TOTAL SCORE", font=_font(22, bold=True), fill=ACCENT)

    metrics = (
        ("Rarity", result.score.rarity),
        ("Brevity", result.score.brevity),
        ("Memorability", result.score.memorability),
        ("Commercial", result.score.commercial),
        ("Dictionary", result.score.dictionary_value),
        ("Visual", result.score.visual),
    )
    positions = ((430, 405), (430, 535), (112, 710), (550, 710), (112, 825), (550, 825))
    for (label, value), (x, y) in zip(metrics, positions):
        _metric(draw, x, y, label, value)

    estimate = estimate_market_value(result.username, result.score)
    draw.rounded_rectangle((112, 925, 1000, 995), radius=20, fill="#FFFFFF", outline="#DFE3EA", width=2)
    draw.text((142, 938), f"@{result.username}", font=_font(25, bold=True), fill=TEXT)
    draw.text((142, 968), "ESTIMATED MARKET RANGE", font=_font(14, bold=True), fill=MUTED)
    price = estimate.display
    price_width = draw.textbbox((0, 0), price, font=_font(26, bold=True))[2]
    draw.text((970 - price_width, 945), price, font=_font(26, bold=True), fill=ACCENT)

    output = BytesIO()
    image.save(output, format="PNG", optimize=True)
    return output.getvalue()
