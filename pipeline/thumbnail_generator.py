"""
thumbnail_generator.py — Auto-generates branded YouTube thumbnails (1280x720).

Uses Pillow to create:
  - Dark blue branded background
  - Bold white main text (max 4 words, large font)
  - Accent sub-text line
  - Channel name badge (bottom-left)
  - Visual accent bar and geometric elements

No external image generation API needed — pure Pillow.
Output: PNG file saved alongside other pipeline outputs.
"""

from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from rich.console import Console

from .config import cfg

console = Console()

# Brand colours (RGB)
DARK_BLUE   = (30,  58,  95)
ACCENT_BLUE = (33, 150, 243)
WHITE       = (255, 255, 255)
LIGHT_GRAY  = (220, 230, 245)
YELLOW      = (255, 214,   0)
DARK_BG     = (15,  30,  55)


@dataclass
class ThumbnailResult:
    topic: str
    output_path: Optional[Path] = None
    main_text: str = ""
    sub_text: str = ""


def _shorten_text(text: str, max_words: int = 5) -> str:
    """Shorten a title to max_words for the thumbnail overlay."""
    words = text.split()
    if len(words) <= max_words:
        return text
    # Take first max_words, capitalise
    return " ".join(words[:max_words]).upper()


def _safe_filename(text: str) -> str:
    return re.sub(r"[^\w\s-]", "", text).strip().replace(" ", "_")[:60]


def generate_thumbnail(
    topic: str,
    main_text: Optional[str] = None,
    sub_text: Optional[str] = None,
    output_path: Optional[Path] = None,
) -> ThumbnailResult:
    """
    Generate a branded 1280x720 YouTube thumbnail.

    Args:
        topic:       The video topic (used to derive text if not provided)
        main_text:   Bold overlay text (max 4-5 words). Auto-derived if None.
        sub_text:    Smaller subtitle line. Auto-derived if None.
        output_path: Where to save the PNG. Defaults to output/<slug>_thumbnail.png

    Returns:
        ThumbnailResult with path to saved file
    """
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        console.print("[yellow]Pillow not installed. Run: pip install Pillow[/yellow]")
        return ThumbnailResult(topic=topic)

    result = ThumbnailResult(topic=topic)

    # Derive texts
    result.main_text = main_text or _shorten_text(topic, max_words=4)
    result.sub_text  = sub_text  or cfg.CHANNEL_NAME

    output_path = output_path or (
        cfg.OUTPUT_DIR / _safe_filename(topic) / f"{_safe_filename(topic)}_thumbnail.png"
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)

    W, H = 1280, 720
    img = Image.new("RGB", (W, H), DARK_BG)
    draw = ImageDraw.Draw(img)

    # ── Background gradient effect (manual horizontal bands) ──────────────────
    for y in range(H):
        ratio = y / H
        r = int(DARK_BG[0] + (DARK_BLUE[0] - DARK_BG[0]) * ratio)
        g = int(DARK_BG[1] + (DARK_BLUE[1] - DARK_BG[1]) * ratio)
        b = int(DARK_BG[2] + (DARK_BLUE[2] - DARK_BG[2]) * ratio)
        draw.line([(0, y), (W, y)], fill=(r, g, b))

    # ── Geometric accent shapes ───────────────────────────────────────────────
    # Right-side accent rectangle
    draw.rectangle([W - 220, 0, W, H], fill=(ACCENT_BLUE[0], ACCENT_BLUE[1], ACCENT_BLUE[2], 180))
    # Diagonal stripe inside the accent rect
    for i in range(0, 300, 30):
        draw.line([(W - 220 + i, 0), (W - 220 + i - 150, H)], fill=DARK_BLUE, width=2)

    # Top accent bar
    draw.rectangle([0, 0, W, 12], fill=ACCENT_BLUE)
    # Bottom accent bar
    draw.rectangle([0, H - 12, W, H], fill=ACCENT_BLUE)

    # Left accent bar
    draw.rectangle([0, 0, 10, H], fill=ACCENT_BLUE)

    # ── Try to load fonts (fall back to default if not available) ─────────────
    def load_font(size: int, bold: bool = False):
        font_candidates = []
        if bold:
            font_candidates = [
                "C:/Windows/Fonts/ariblk.ttf",    # Arial Black
                "C:/Windows/Fonts/arialbd.ttf",   # Arial Bold
                "C:/Windows/Fonts/calibrib.ttf",  # Calibri Bold
                "C:/Windows/Fonts/verdanab.ttf",  # Verdana Bold
            ]
        else:
            font_candidates = [
                "C:/Windows/Fonts/arial.ttf",
                "C:/Windows/Fonts/calibri.ttf",
                "C:/Windows/Fonts/verdana.ttf",
            ]
        for path in font_candidates:
            try:
                from PIL import ImageFont
                return ImageFont.truetype(path, size)
            except Exception:
                continue
        from PIL import ImageFont
        return ImageFont.load_default()

    font_main = load_font(110, bold=True)
    font_sub  = load_font(42,  bold=False)
    font_chan = load_font(32,  bold=True)
    font_tag  = load_font(28,  bold=False)

    # ── Main text (wrapped, large, bold, white with yellow accent) ────────────
    max_chars_per_line = 14
    wrapped = textwrap.wrap(result.main_text.upper(), width=max_chars_per_line)
    wrapped = wrapped[:3]  # max 3 lines

    text_y = 120
    for line in wrapped:
        bbox = draw.textbbox((0, 0), line, font=font_main)
        tw = bbox[2] - bbox[0]
        x = max(30, (W - 240 - tw) // 2 + 15)

        # Shadow
        draw.text((x + 4, text_y + 4), line, font=font_main, fill=(0, 0, 0))
        # Main text
        draw.text((x, text_y), line, font=font_main, fill=WHITE)
        text_y += (bbox[3] - bbox[1]) + 20

    # ── Yellow highlight bar behind sub-text ──────────────────────────────────
    sub_bbox = draw.textbbox((0, 0), result.sub_text, font=font_sub)
    sub_tw   = sub_bbox[2] - sub_bbox[0]
    sub_x    = 30
    sub_y    = text_y + 20
    draw.rectangle([sub_x - 8, sub_y - 6, sub_x + sub_tw + 16, sub_y + sub_bbox[3] + 6],
                   fill=YELLOW)
    draw.text((sub_x, sub_y), result.sub_text, font=font_sub, fill=DARK_BLUE)

    # ── Channel badge (bottom-left) ────────────────────────────────────────────
    badge_text = cfg.CHANNEL_NAME
    badge_y    = H - 70
    badge_bbox = draw.textbbox((0, 0), badge_text, font=font_chan)
    badge_tw   = badge_bbox[2] - badge_bbox[0]
    draw.rectangle([18, badge_y - 8, 28 + badge_tw + 12, badge_y + badge_bbox[3] + 8],
                   fill=ACCENT_BLUE)
    draw.text((24, badge_y), badge_text, font=font_chan, fill=WHITE)

    # ── "Data & AI" tag top-right ──────────────────────────────────────────────
    tag = "⚡ MICRO-SKILLING"
    tag_bbox = draw.textbbox((0, 0), tag, font=font_tag)
    tag_tw   = tag_bbox[2] - tag_bbox[0]
    draw.text((W - 210 - tag_tw // 2, 20), tag, font=font_tag, fill=WHITE)

    # ── Save ───────────────────────────────────────────────────────────────────
    img.save(str(output_path), "PNG", quality=95)
    result.output_path = output_path

    console.print(
        f"  [green]✓ Thumbnail saved[/green] — 1280×720 → {output_path.name}"
    )
    return result
