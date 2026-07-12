"""
slide_builder.py -- Generic slide renderer factory for pipeline/build_engine.py.

Converts a ShortScript (from script_utils) into a list of slide render callables
that build_short() can use directly.

Each slide_type maps to a different visual layout:
  hook       -- Bold hook text + teaser
  problem    -- Red "X THE PROBLEM" box
  solution   -- Green "CHECK THE FIX" box
  numbered   -- Numbered bullet with headline
  comparison -- Side-by-side A vs B
  stat       -- Big number + label
  root_cause -- "Root Cause" header + insight text
  framework  -- 3-step framework boxes
  cta        -- Subscribe / follow CTA

All slides share the same matplotlib backbone used across the pipeline:
  - 1080x1920 (9:16) at 100 DPI
  - Dark background with accent color from ShortScript.accent_color
  - Series badge top-left, channel badge bottom-right
  - #Shorts tag
"""
from __future__ import annotations

import textwrap
from pathlib import Path
from typing import Callable

# Slide dimensions
W, H   = 1080, 1920
DPI    = 100
CX     = W // 2

# Stable dark tones (not accent-dependent)
WHITE  = "#FFFFFF"
GRAY1  = "#E8E8E8"
GRAY2  = "#AAAAAA"
GRAY3  = "#555555"
RED    = "#EF5350"
REDBG  = "#1C0505"
GREEN  = "#66BB6A"
GREENBG = "#051A05"
YELLOW  = "#FFC107"


# ---------------------------------------------------------------------------
# Matplotlib helpers (self-contained, no global fig state)
# ---------------------------------------------------------------------------

def _bg_from_accent(accent: str) -> tuple[str, str, str]:
    """Return (bg, bg2, bg3) dark tones that complement any accent hex."""
    return "#05080E", "#0A0E17", "#131825"


def _make_fig(bg: str = "#05080E"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
    fig.patch.set_facecolor(bg)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)   # y=0 is TOP
    ax.axis("off")
    return fig, ax


def _save(fig, path) -> Path:
    import matplotlib.pyplot as plt
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, bbox_inches="tight", pad_inches=0)
    plt.close(fig)
    return path


def _rect(ax, x, y, w, h, color, ec=None, lw=1.5, alpha=1.0, zorder=3):
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h,
        boxstyle="square,pad=0",
        facecolor=color,
        edgecolor=ec if ec else color,
        linewidth=lw if ec else 0,
        alpha=alpha,
        zorder=zorder,
    ))


def _wrap_text(ax, text, x, y, width_chars, fontsize, color, ha="center",
               line_spacing=1.0, zorder=5, fontweight="normal"):
    """Wrap + render text. Returns y after last line."""
    lines = textwrap.wrap(text, width=width_chars)
    for i, line in enumerate(lines):
        ax.text(x, y + i * fontsize * line_spacing, line,
                fontsize=fontsize, color=color, ha=ha, va="top",
                fontweight=fontweight, zorder=zorder)
    return y + len(lines) * fontsize * line_spacing


def _accent_bar(ax, accent, y=0, h=14):
    _rect(ax, 0, y, W, h, accent, zorder=10)


def _series_badge(ax, series_id, episode, accent):
    label = f"{series_id} · E{episode}"
    _rect(ax, 16, 16, 180, 44, "#111827", ec=accent, lw=2, zorder=9)
    ax.text(16 + 90, 16 + 22, label,
            fontsize=22, color=accent, ha="center", va="center",
            fontweight="bold", zorder=10)


def _shorts_tag(ax, accent_light):
    ax.text(W - 16, 76, "#Shorts",
            fontsize=20, color=accent_light, ha="right", va="top",
            fontweight="bold", alpha=0.7, zorder=10)


def _channel_badge(ax, accent_light):
    ax.text(W - 20, H - 28, "Data & AI with Varath",
            fontsize=20, color=accent_light, ha="right", va="bottom",
            fontweight="bold", alpha=0.8, zorder=10)


def _lighten(hex_color: str) -> str:
    """Very light tint of an accent for text on dark background."""
    # Map common accents to their light variants
    _map = {
        "#FF7043": "#FFCCBC",   # deep orange
        "#00BCD4": "#B2EBF2",   # teal
        "#9C27B0": "#E1BEE7",   # purple
        "#3F51B5": "#C5CAE9",   # indigo
        "#4CAF50": "#C8E6C9",   # green
        "#009688": "#B2DFDB",   # teal-green
        "#FF5722": "#FFCCBC",   # deep orange 2
        "#29B5E8": "#B3E5FC",   # light blue
        "#1E88E5": "#BBDEFB",   # blue
        "#AB47BC": "#E1BEE7",   # purple-2
        "#26C6DA": "#B2EBF2",   # cyan
        "#FFC107": "#FFF8E1",   # amber
    }
    return _map.get(hex_color, "#DDDDDD")


def _dark_shade(hex_color: str) -> str:
    """Dark background tint matching accent hue."""
    _map = {
        "#FF7043": "#1A0F08",
        "#00BCD4": "#051519",
        "#9C27B0": "#120518",
        "#3F51B5": "#05091A",
        "#4CAF50": "#051A05",
        "#009688": "#051A16",
        "#FF5722": "#1A0A05",
        "#29B5E8": "#051218",
        "#1E88E5": "#05101A",
        "#AB47BC": "#120518",
        "#26C6DA": "#051518",
        "#FFC107": "#1A1505",
    }
    return _map.get(hex_color, "#0A0E17")


def _frame(ax, bg, accent, series_id, episode, draw_top_bar=True):
    """Draw the common frame: accent bars top+bottom, badge, tag, channel."""
    accl = _lighten(accent)
    if draw_top_bar:
        _accent_bar(ax, accent, y=0, h=14)
    _accent_bar(ax, accent, y=H - 14, h=14)
    _series_badge(ax, series_id, episode, accent)
    _shorts_tag(ax, accl)
    _channel_badge(ax, accl)


# ---------------------------------------------------------------------------
# Slide type renderers
# ---------------------------------------------------------------------------

def _render_hook(out, narration, accent, series_id, episode, slide_idx, total):
    """Hook slide: big provocative statement + setup."""
    bg, bg2, bg3 = _bg_from_accent(accent)
    accl = _lighten(accent)
    fig, ax = _make_fig(bg)
    _frame(ax, bg, accent, series_id, episode)

    # Topic words from narration — split at first sentence for the "big line"
    sentences = [s.strip() for s in narration.replace(".", ". ").split(". ") if s.strip()]
    big_line = sentences[0] if sentences else narration[:40]
    rest     = " ".join(sentences[1:]) if len(sentences) > 1 else ""

    y = 100
    # Big hook line
    words = big_line.split()
    mid   = max(1, len(words) // 2)
    line1 = " ".join(words[:mid])
    line2 = " ".join(words[mid:])

    ax.text(CX, y, line1,
            fontsize=52, color=GRAY1, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, y + 68, line2,
            fontsize=52, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Accent divider
    _rect(ax, 80, y + 152, W - 160, 6, accent, alpha=0.5, zorder=6)

    # Contrast word (last word of big_line, loud)
    if len(sentences) >= 2:
        contrast = sentences[1].upper() if len(sentences[1]) < 20 else sentences[1]
        ax.text(CX, y + 180, contrast,
                fontsize=80, color=accent, ha="center", va="top",
                fontweight="bold", zorder=5)

    # Rest of narration as body
    if rest:
        y2 = y + 320
        _rect(ax, 30, y2, W - 60, 200, bg3, ec=accent, lw=1.5, alpha=0.8, zorder=4)
        _wrap_text(ax, rest, CX, y2 + 24, width_chars=36, fontsize=34,
                   color=GRAY2, line_spacing=52, zorder=5)

    return _save(fig, out)


def _render_numbered(out, narration, accent, series_id, episode, slide_idx, total, number=1):
    """Numbered slide: large # + headline + body explanation."""
    bg, bg2, bg3 = _bg_from_accent(accent)
    accl = _lighten(accent)
    accd = _dark_shade(accent)
    fig, ax = _make_fig(bg)
    _frame(ax, bg, accent, series_id, episode)

    y = 80

    # Number badge
    badge_r = 90
    _rect(ax, CX - badge_r, y, badge_r * 2, badge_r * 2, accd, ec=accent, lw=3, zorder=5)
    ax.text(CX, y + badge_r, f"#{number}",
            fontsize=72, color=accent, ha="center", va="center",
            fontweight="bold", zorder=6)

    # Parse narration: first sentence = headline, rest = body
    sentences = [s.strip() for s in narration.split(". ") if s.strip()]
    headline  = sentences[0] if sentences else narration[:50]
    body      = ". ".join(sentences[1:]) if len(sentences) > 1 else ""

    y_hl = y + badge_r * 2 + 30
    _wrap_text(ax, headline, CX, y_hl, width_chars=26, fontsize=52,
               color=WHITE, line_spacing=66, fontweight="bold", zorder=5)

    # Problem box
    prob_y = y_hl + 220
    _rect(ax, 30, prob_y, W - 60, 320, REDBG, ec=RED, lw=2, zorder=5)
    _rect(ax, 30, prob_y, W - 60, 8, RED, zorder=6)
    ax.text(CX, prob_y + 24, "X  THE PROBLEM",
            fontsize=28, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)

    # Extract first part of body as problem
    if body:
        parts = body.split(". ")
        problem = parts[0]
        fix     = ". ".join(parts[1:]) if len(parts) > 1 else ""
    else:
        problem, fix = "", ""

    _wrap_text(ax, problem, CX, prob_y + 80, width_chars=32, fontsize=36,
               color=GRAY1, line_spacing=48, zorder=6)

    # Fix box
    if fix:
        fix_y = prob_y + 360
        _rect(ax, 30, fix_y, W - 60, 280, GREENBG, ec=GREEN, lw=2, zorder=5)
        _rect(ax, 30, fix_y, W - 60, 8, GREEN, zorder=6)
        ax.text(CX, fix_y + 24, "CHECK  THE FIX",
                fontsize=28, color=GREEN, ha="center", va="top",
                fontweight="bold", zorder=6)
        _wrap_text(ax, fix, CX, fix_y + 80, width_chars=32, fontsize=36,
                   color=GRAY1, line_spacing=48, zorder=6)

    return _save(fig, out)


def _render_problem(out, narration, accent, series_id, episode, slide_idx, total):
    """Problem slide: red-themed, 'what goes wrong'."""
    bg, bg2, bg3 = _bg_from_accent(accent)
    fig, ax = _make_fig(bg)
    _frame(ax, bg, accent, series_id, episode)
    accl = _lighten(accent)

    y = 80
    ax.text(CX, y, "THE PROBLEM",
            fontsize=38, color=RED, ha="center", va="top",
            fontweight="bold", zorder=5)

    _rect(ax, 30, y + 60, W - 60, 640, REDBG, ec=RED, lw=2, zorder=4)
    _rect(ax, 30, y + 60, W - 60, 10, RED, zorder=6)

    sentences = [s.strip() for s in narration.split(". ") if s.strip()]
    headline = sentences[0] if sentences else narration

    _wrap_text(ax, headline, CX, y + 96, width_chars=26, fontsize=52,
               color=WHITE, line_spacing=66, fontweight="bold", zorder=5)

    if len(sentences) > 1:
        body = ". ".join(sentences[1:])
        _wrap_text(ax, body, CX, y + 340, width_chars=34, fontsize=36,
                   color=GRAY2, line_spacing=50, zorder=5)

    return _save(fig, out)


def _render_solution(out, narration, accent, series_id, episode, slide_idx, total):
    """Solution slide: green-themed, 'the fix'."""
    bg, bg2, bg3 = _bg_from_accent(accent)
    accl = _lighten(accent)
    fig, ax = _make_fig(bg)
    _frame(ax, bg, accent, series_id, episode)

    y = 80
    ax.text(CX, y, "THE FIX",
            fontsize=38, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=5)

    _rect(ax, 30, y + 60, W - 60, 640, GREENBG, ec=GREEN, lw=2, zorder=4)
    _rect(ax, 30, y + 60, W - 60, 10, GREEN, zorder=6)

    sentences = [s.strip() for s in narration.split(". ") if s.strip()]
    headline = sentences[0] if sentences else narration

    _wrap_text(ax, headline, CX, y + 96, width_chars=26, fontsize=52,
               color=WHITE, line_spacing=66, fontweight="bold", zorder=5)

    if len(sentences) > 1:
        body = ". ".join(sentences[1:])
        _wrap_text(ax, body, CX, y + 340, width_chars=34, fontsize=36,
                   color=GRAY2, line_spacing=50, zorder=5)

    return _save(fig, out)


def _render_root_cause(out, narration, accent, series_id, episode, slide_idx, total):
    """Root cause slide: connects failures to deeper insight."""
    bg, bg2, bg3 = _bg_from_accent(accent)
    accd = _dark_shade(accent)
    accl = _lighten(accent)
    fig, ax = _make_fig(bg)
    _frame(ax, bg, accent, series_id, episode)

    # Header panel
    _rect(ax, 0, 14, W, 180, accd, zorder=3)
    ax.text(CX, 30, "ROOT CAUSE",
            fontsize=34, color=accent, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 84, "Why this keeps happening",
            fontsize=28, color=GRAY2, ha="center", va="top", zorder=5)

    sentences = [s.strip() for s in narration.split(". ") if s.strip()]
    y = 240
    for i, sentence in enumerate(sentences[:4]):
        col = accent if i == 0 else GRAY1
        size = 50 if i == 0 else 38
        _wrap_text(ax, sentence, CX, y, width_chars=28 if i == 0 else 34,
                   fontsize=size, color=col, line_spacing=size * 1.3,
                   fontweight="bold" if i == 0 else "normal", zorder=5)
        y += size * 1.3 * (len(sentence.split()) // (28 if i == 0 else 34) + 1) + 30

    return _save(fig, out)


def _render_framework(out, narration, accent, series_id, episode, slide_idx, total):
    """Framework slide: 3-part mental model or rule."""
    bg, bg2, bg3 = _bg_from_accent(accent)
    accl = _lighten(accent)
    accd = _dark_shade(accent)
    fig, ax = _make_fig(bg)
    _frame(ax, bg, accent, series_id, episode)

    ax.text(CX, 80, "THE FRAMEWORK",
            fontsize=36, color=accent, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Split narration into up to 3 principles by sentence
    sentences = [s.strip() for s in narration.split(". ") if s.strip()]
    principles = sentences[:3]

    icons = ["1", "2", "3"]
    y_start = 180
    box_h   = 390

    for i, principle in enumerate(principles):
        bx, by = 30, y_start + i * (box_h + 20)
        _rect(ax, bx, by, W - 60, box_h, accd, ec=accent, lw=2, zorder=4)
        _rect(ax, bx, by, W - 60, 8, accent, zorder=6)

        # Icon
        _rect(ax, bx + 20, by + 20, 80, 80, accd, ec=accent, lw=2, zorder=5)
        ax.text(bx + 60, by + 60, icons[i],
                fontsize=48, color=accent, ha="center", va="center",
                fontweight="bold", zorder=6)

        _wrap_text(ax, principle, bx + 130, by + 30, width_chars=24,
                   fontsize=38, color=WHITE, line_spacing=52,
                   fontweight="bold", zorder=5)

    return _save(fig, out)


def _render_comparison(out, narration, accent, series_id, episode, slide_idx, total):
    """Comparison slide: A vs B side-by-side."""
    bg, bg2, bg3 = _bg_from_accent(accent)
    accl = _lighten(accent)
    fig, ax = _make_fig(bg)
    _frame(ax, bg, accent, series_id, episode)

    # Split narration on vs / versus / or
    import re
    parts = re.split(r'\bvs\.?\b|\bversus\b|\. ', narration, maxsplit=1, flags=re.I)
    left_text  = parts[0].strip() if parts else narration
    right_text = parts[1].strip() if len(parts) > 1 else "The alternative"

    ax.text(CX, 80, "THE CHOICE",
            fontsize=36, color=accent, ha="center", va="top",
            fontweight="bold", zorder=5)

    col_w = (W - 90) // 2
    col_h = 900

    # Left (wrong / old)
    lx, ly = 30, 160
    _rect(ax, lx, ly, col_w, col_h, REDBG, ec=RED, lw=2, zorder=4)
    _rect(ax, lx, ly, col_w, 8, RED, zorder=6)
    ax.text(lx + col_w // 2, ly + 24, "X  BEFORE",
            fontsize=28, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    _wrap_text(ax, left_text, lx + col_w // 2, ly + 80, width_chars=18,
               fontsize=36, color=GRAY1, line_spacing=50, zorder=5)

    # Right (fix / new)
    rx, ry = 30 + col_w + 30, 160
    _rect(ax, rx, ry, col_w, col_h, GREENBG, ec=GREEN, lw=2, zorder=4)
    _rect(ax, rx, ry, col_w, 8, GREEN, zorder=6)
    ax.text(rx + col_w // 2, ry + 24, "CHECK  AFTER",
            fontsize=28, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)
    _wrap_text(ax, right_text, rx + col_w // 2, ry + 80, width_chars=18,
               fontsize=36, color=GRAY1, line_spacing=50, zorder=5)

    return _save(fig, out)


def _render_stat(out, narration, accent, series_id, episode, slide_idx, total):
    """Stat slide: one giant number + context label."""
    import re
    bg, bg2, bg3 = _bg_from_accent(accent)
    accl = _lighten(accent)
    accd = _dark_shade(accent)
    fig, ax = _make_fig(bg)
    _frame(ax, bg, accent, series_id, episode)

    # Try to extract a number/percent from narration
    m = re.search(r"(\d[\d,.]*\s*[%xX]?)", narration)
    big_stat = m.group(1).strip() if m else "10x"

    ax.text(CX, 220, big_stat,
            fontsize=220, color=accent, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Context below
    _rect(ax, 40, 660, W - 80, 8, accent, alpha=0.4, zorder=6)
    _wrap_text(ax, narration, CX, 700, width_chars=34, fontsize=40,
               color=GRAY1, line_spacing=56, zorder=5)

    return _save(fig, out)


def _render_cta(out, narration, accent, series_id, episode, slide_idx, total):
    """CTA slide: subscribe + follow for more."""
    bg, bg2, bg3 = _bg_from_accent(accent)
    accl = _lighten(accent)
    accd = _dark_shade(accent)
    fig, ax = _make_fig(bg)
    _frame(ax, bg, accent, series_id, episode)

    y = 80

    # Main CTA box
    _rect(ax, 30, y, W - 60, 440, accd, ec=accent, lw=3, zorder=4)
    _rect(ax, 30, y, W - 60, 10, accent, zorder=6)

    ax.text(CX, y + 30, "WANT MORE?",
            fontsize=50, color=accent, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, y + 108, "Data & AI with Varath",
            fontsize=46, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, y + 172, "Subscribe for 1 Shorts/week",
            fontsize=34, color=GRAY2, ha="center", va="top", zorder=5)
    ax.text(CX, y + 224, "on data engineering & AI.",
            fontsize=34, color=GRAY2, ha="center", va="top", zorder=5)

    # Narration teaser
    _rect(ax, 40, y + 480, W - 80, 8, accent, alpha=0.3, zorder=5)
    _wrap_text(ax, narration, CX, y + 520, width_chars=36, fontsize=36,
               color=GRAY2, line_spacing=50, zorder=5)

    # Arrow
    ax.text(CX, y + 800, "^",
            fontsize=100, color=accent, ha="center", va="top",
            fontweight="bold", alpha=0.6, zorder=5)
    ax.text(CX, y + 900, "Link above",
            fontsize=36, color=accl, ha="center", va="top",
            fontweight="bold", zorder=5)

    return _save(fig, out)


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------

_NUMBERED_SLIDES_SEEN = {}   # track per-build count (keyed by accent+series+ep)

def _make_renderer(
    slide_type: str,
    narration: str,
    accent: str,
    series_id: str,
    episode: int,
    slide_idx: int,
    total: int,
    numbered_count: list,
) -> Callable[[Path], Path]:
    """Return a closure that renders one slide when called with out: Path."""

    def _render(out: Path) -> Path:
        if slide_type in ("numbered", "problem_numbered"):
            numbered_count[0] += 1
            return _render_numbered(out, narration, accent, series_id, episode,
                                    slide_idx, total, number=numbered_count[0])
        elif slide_type == "hook":
            return _render_hook(out, narration, accent, series_id, episode, slide_idx, total)
        elif slide_type == "problem":
            return _render_problem(out, narration, accent, series_id, episode, slide_idx, total)
        elif slide_type == "solution":
            return _render_solution(out, narration, accent, series_id, episode, slide_idx, total)
        elif slide_type == "root_cause":
            return _render_root_cause(out, narration, accent, series_id, episode, slide_idx, total)
        elif slide_type == "framework":
            return _render_framework(out, narration, accent, series_id, episode, slide_idx, total)
        elif slide_type == "comparison":
            return _render_comparison(out, narration, accent, series_id, episode, slide_idx, total)
        elif slide_type == "stat":
            return _render_stat(out, narration, accent, series_id, episode, slide_idx, total)
        elif slide_type in ("cta", "subscribe"):
            return _render_cta(out, narration, accent, series_id, episode, slide_idx, total)
        else:
            # Fallback: generic card with narration text
            return _render_solution(out, narration, accent, series_id, episode, slide_idx, total)

    # give the closure a meaningful __name__ for build_engine progress display
    _render.__name__ = f"slide_{slide_idx+1:02d}_{slide_type}"
    return _render


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def build_slide_renderers(script, accent: str | None = None) -> list[Callable[[Path], Path]]:
    """
    Convert a ShortScript into a list of slide render callables.

    Parameters
    ----------
    script : ShortScript   -- from pipeline.script_utils.generate_short_script()
    accent : str | None    -- hex override; falls back to script.accent_color

    Returns
    -------
    list of callables, each: fn(out: Path) -> Path
    Use directly as the ``slides`` field in ShortConfig.
    """
    _accent    = accent or script.accent_color
    _series    = script.series_id
    _episode   = script.episode
    _nars      = script.narrations
    _types     = script.slide_types
    n          = len(_nars)

    # Pad slide_types if shorter than narrations
    _types = list(_types) + ["solution"] * (n - len(_types))

    numbered_count = [0]   # mutable counter shared across numbered slides

    renderers = []
    for i, (nar, st) in enumerate(zip(_nars, _types)):
        renderers.append(_make_renderer(
            slide_type    = st,
            narration     = nar,
            accent        = _accent,
            series_id     = _series,
            episode       = _episode,
            slide_idx     = i,
            total         = n,
            numbered_count = numbered_count,
        ))

    return renderers
