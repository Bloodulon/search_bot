from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.models import Availability, CheckResult


WIDTH = 1200
HEIGHT = 630
BACKGROUND = "#090B12"
PANEL = "#111522"
PANEL_LIGHT = "#171C2B"
TEXT = "#F7F8FC"
MUTED = "#8B93A7"
ACCENT = "#7C5CFC"
ACCENT_LIGHT = "#A78BFA"
GREEN = "#35D49A"
RED = "#FF6376"
GOLD = "#F2BD4B"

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
    return ImageFont.load_default()


def _rounded_gradient(image: Image.Image) -> None:
    pixels = image.load()
    for y in range(HEIGHT):
        for x in range(WIDTH):
            glow = max(0.0, 1.0 - (((x - 1040) / 600) ** 2 + ((y - 80) / 500) ** 2))
            violet = int(18 * glow)
            pixels[x, y] = (9 + violet, 11 + violet // 2, 18 + violet * 2)


def _pill(draw: ImageDraw.ImageDraw, xy: tuple[int, int, int, int], text: str, color: str) -> None:
    draw.rounded_rectangle(xy, radius=22, fill=color)
    font = _font(22, bold=True)
    bounds = draw.textbbox((0, 0), text, font=font)
    width = bounds[2] - bounds[0]
    height = bounds[3] - bounds[1]
    x1, y1, x2, y2 = xy
    draw.text(((x1 + x2 - width) / 2, (y1 + y2 - height) / 2 - 2), text, font=font, fill="#090B12")


def _metric(draw: ImageDraw.ImageDraw, x: int, y: int, label: str, value: int) -> None:
    width = 300
    label_font = _font(21)
    value_font = _font(21, bold=True)
    draw.text((x, y), label.upper(), font=label_font, fill=MUTED)
    value_text = str(value)
    value_width = draw.textbbox((0, 0), value_text, font=value_font)[2]
    draw.text((x + width - value_width, y), value_text, font=value_font, fill=TEXT)
    bar_y = y + 36
    draw.rounded_rectangle((x, bar_y, x + width, bar_y + 9), radius=5, fill="#252B3D")
    fill_width = max(9, round(width * value / 100))
    draw.rounded_rectangle((x, bar_y, x + fill_width, bar_y + 9), radius=5, fill=ACCENT_LIGHT)


def render_result_card(result: CheckResult) -> bytes:
    image = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    _rounded_gradient(image)
    draw = ImageDraw.Draw(image)

    draw.rounded_rectangle((54, 42, WIDTH - 54, HEIGHT - 42), radius=38, fill=PANEL, outline="#252B3D", width=2)
    draw.rounded_rectangle((76, 64, 84, 566), radius=4, fill=ACCENT)

    logo_font = _font(22, bold=True)
    draw.text((116, 86), "USERNAME HUNTER", font=logo_font, fill=ACCENT_LIGHT)
    _pill(draw, (880, 76, 1100, 126), STATUS_TEXT[result.availability], STATUS_COLORS[result.availability])

    username_font = _font(58, bold=True)
    username = f"@{result.username}"
    if len(username) > 20:
        username_font = _font(44, bold=True)
    draw.text((112, 162), username, font=username_font, fill=TEXT)

    category_font = _font(23)
    draw.text((116, 242), f"{result.score.category.upper()}  •  TELEGRAM USERNAME", font=category_font, fill=MUTED)

    draw.rounded_rectangle((112, 306, 390, 532), radius=28, fill=PANEL_LIGHT)
    score_font = _font(92, bold=True)
    score_text = str(result.score.total)
    score_width = draw.textbbox((0, 0), score_text, font=score_font)[2]
    draw.text((251 - score_width / 2, 328), score_text, font=score_font, fill=TEXT)
    draw.text((205, 432), "/ 100", font=_font(26, bold=True), fill=MUTED)
    draw.text((178, 480), "ATTRACTIVENESS", font=_font(17, bold=True), fill=ACCENT_LIGHT)

    metrics = (
        ("Rarity", result.score.rarity),
        ("Memorability", result.score.memorability),
        ("Commercial", result.score.commercial),
        ("Visual", result.score.visual),
    )
    positions = ((440, 316), (800, 316), (440, 430), (800, 430))
    for (label, value), (x, y) in zip(metrics, positions):
        _metric(draw, x, y, label, value)

    output = BytesIO()
    image.save(output, format="PNG", optimize=True)
    return output.getvalue()
