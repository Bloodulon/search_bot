from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.models import Availability, CheckResult


WIDTH = 1080
HEIGHT = 1080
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
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _rounded_gradient(image: Image.Image) -> None:
    pixels = image.load()
    for y in range(HEIGHT):
        for x in range(WIDTH):
            glow = max(0.0, 1.0 - (((x - 900) / 600) ** 2 + ((y - 120) / 650) ** 2))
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
    width = 390
    label_font = _font(24)
    value_font = _font(24, bold=True)
    draw.text((x, y), label.upper(), font=label_font, fill=MUTED)
    value_text = str(value)
    value_width = draw.textbbox((0, 0), value_text, font=value_font)[2]
    draw.text((x + width - value_width, y), value_text, font=value_font, fill=TEXT)
    bar_y = y + 43
    draw.rounded_rectangle((x, bar_y, x + width, bar_y + 12), radius=6, fill="#252B3D")
    fill_width = max(12, round(width * value / 100))
    draw.rounded_rectangle((x, bar_y, x + fill_width, bar_y + 12), radius=6, fill=ACCENT_LIGHT)


def render_result_card(result: CheckResult) -> bytes:
    image = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    _rounded_gradient(image)
    draw = ImageDraw.Draw(image)

    draw.rounded_rectangle((48, 48, WIDTH - 48, HEIGHT - 48), radius=42, fill=PANEL, outline="#252B3D", width=2)
    draw.rounded_rectangle((72, 72, 82, HEIGHT - 72), radius=5, fill=ACCENT)

    logo_font = _font(22, bold=True)
    draw.text((116, 92), "USERNAME HUNTER", font=logo_font, fill=ACCENT_LIGHT)
    _pill(draw, (790, 78, 1000, 132), STATUS_TEXT[result.availability], STATUS_COLORS[result.availability])

    username_font = _font(72, bold=True)
    username = f"@{result.username}"
    if len(username) > 20:
        username_font = _font(52, bold=True)
    draw.text((112, 180), username, font=username_font, fill=TEXT)

    category_font = _font(25)
    draw.text((116, 274), f"{result.score.category.upper()} / TELEGRAM USERNAME", font=category_font, fill=MUTED)

    draw.rounded_rectangle((112, 350, 370, 640), radius=30, fill=PANEL_LIGHT)
    score_font = _font(112, bold=True)
    score_text = str(result.score.total)
    score_width = draw.textbbox((0, 0), score_text, font=score_font)[2]
    draw.text((241 - score_width / 2, 372), score_text, font=score_font, fill=TEXT)
    draw.text((198, 505), "/ 100", font=_font(28, bold=True), fill=MUTED)
    draw.text((153, 565), "TOTAL SCORE", font=_font(22, bold=True), fill=ACCENT_LIGHT)

    metrics = (
        ("Rarity", result.score.rarity),
        ("Brevity", result.score.brevity),
        ("Memorability", result.score.memorability),
        ("Commercial", result.score.commercial),
        ("Dictionary", result.score.dictionary_value),
        ("Visual", result.score.visual),
    )
    positions = ((430, 385), (430, 515), (112, 700), (550, 700), (112, 820), (550, 820))
    for (label, value), (x, y) in zip(metrics, positions):
        _metric(draw, x, y, label, value)

    draw.rounded_rectangle((112, 900, 1000, 986), radius=22, fill=PANEL_LIGHT)
    draw.text((142, 919), f"@{result.username}", font=_font(27, bold=True), fill=TEXT)
    link = f"t.me/{result.username}"
    link_width = draw.textbbox((0, 0), link, font=_font(24))[2]
    draw.text((970 - link_width, 922), link, font=_font(24), fill=ACCENT_LIGHT)

    output = BytesIO()
    image.save(output, format="PNG", optimize=True)
    return output.getvalue()
