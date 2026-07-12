"""
render_utils.py - Shared matplotlib slide rendering helpers.

KEY FUNCTIONS
-------------
safe_text(ax, x, y, text, size, color, ...)
    Renders text, auto-wrapping if string exceeds max_w pixels.
    Returns the Y coordinate immediately below the last line.
    Always use the return value to position the NEXT element.

auto_card(ax, y, col, title, body, ...)
    Full-width info card that auto-sizes its height based on actual
    line counts for both title and body. Returns next Y (below card).

PERMANENT LAYOUT RULE
---------------------
Never use fixed Y positions for sequential elements.
Always chain: y = _st(...); y = auto_card(ax, y, ...); etc.
"""
from __future__ import annotations
import textwrap as _tw
from pathlib import Path

# Canvas constants
W   = 1080
H   = 1920
DPI = 100
CX  = W // 2

# Mobile safe zone
SAFE_TOP = 180   # below YouTube top chrome
SAFE_BOT = 1500  # above YouTube bottom action bar

# Card layout
CL = 40          # card left edge
CW = W - 80      # card width = 1000

# Text-width estimation (DejaVu Sans, 100 DPI)
# 1 pt = DPI/72 = 1.389 px  |  avg char-width fraction of em:
_PT_PX  = DPI / 72    # 1.389 px per pt
_R_NORM = 0.56        # normal text
_R_BOLD = 0.67        # bold / ALLCAPS


def _est_w(text, size, bold=False):
    """Estimated pixel width of a single-line string."""
    return len(text) * size * _PT_PX * (_R_BOLD if bold else _R_NORM)


def _count_lines(text, size, bold, max_w):
    """How many lines will safe_text produce for this string?"""
    if _est_w(text, size, bold) <= max_w:
        return 1
    ratio = _R_BOLD if bold else _R_NORM
    chars = max(8, int(max_w / (size * _PT_PX * ratio)))
    return len(_tw.wrap(text, width=chars) or [text])


def safe_text(ax, x, y, text, size, color,
              ha="center", va="top", bold=False,
              max_w=None, line_h=None, zorder=5):
    """
    Render text, auto-wrapping if it would exceed max_w pixels wide.
    Returns Y position immediately below the last rendered line.

    ALWAYS use the return value to position the next element:
        y = safe_text(ax, CX, y, "heading", 64, WHITE, bold=True)
        y = safe_text(ax, CX, y + 12, "subtitle", 44, GRAY)
    """
    if max_w is None:
        max_w = W - 100        # 50 px side margin each side
    if line_h is None:
        line_h = size * 1.45 * _PT_PX

    weight = "bold" if bold else "normal"
    ratio  = _R_BOLD if bold else _R_NORM

    if _est_w(text, size, bold) <= max_w:
        ax.text(x, y, text, fontsize=size, color=color,
                ha=ha, va=va, fontweight=weight, zorder=zorder)
        return y + line_h

    chars = max(8, int(max_w / (size * _PT_PX * ratio)))
    lines = _tw.wrap(text, width=chars) or [text]
    cy = y
    for line in lines:
        ax.text(x, cy, line, fontsize=size, color=color,
                ha=ha, va=va, fontweight=weight, zorder=zorder)
        cy += line_h
    return cy


def auto_card(ax, y, col, title, body,
              title_size=52, body_size=40,
              card_bg="#152040", card_gap=18,
              gap_top=22, gap_mid=16, gap_bot=26):
    """
    Full-width info card that auto-sizes its height to fit content.

    Height is calculated from actual wrapped line counts — so a long
    title that wraps to 2 lines will produce a taller card automatically,
    with no overlap on elements below.

    Returns Y position immediately below the card (including inter-card gap).

    Usage:
        y = 400
        y = auto_card(ax, y, GREEN,  "TITLE ONE", "Body text here.")
        y = auto_card(ax, y, YELLOW, "TITLE TWO", "More body text.")
        y = auto_card(ax, y, RED,    "TITLE THREE","Even more text.")
        # y is now below all three cards — use it for the footer
    """
    max_w = CW - 50   # inner card budget (950 px)

    t_lh = title_size * 1.45 * _PT_PX
    b_lh = body_size  * 1.45 * _PT_PX
    t_n  = _count_lines(title, title_size, True,  max_w)
    b_n  = _count_lines(body,  body_size,  False, max_w)

    h = int(gap_top + t_n * t_lh + gap_mid + b_n * b_lh + gap_bot)

    draw_rect(ax, CL, y, CW, h, card_bg, ec=col, lw=2, zorder=4)
    draw_rect(ax, CL, y, 10, h, col,             zorder=6)

    safe_text(ax, CL + 28, y + gap_top,
              title, title_size, col,
              ha="left", bold=True, max_w=max_w, zorder=5)
    safe_text(ax, CL + 28, y + gap_top + t_n * t_lh + gap_mid,
              body, body_size, "#E8EAF6",
              ha="left", max_w=max_w, zorder=5)

    return y + h + card_gap


def make_fig(bg="#05080E"):
    """Create a 1080x1920 matplotlib figure. y=0 is TOP."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
    fig.patch.set_facecolor(bg)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    return fig, ax


def save_slide(fig, path):
    """Save as exact 1080x1920 PNG."""
    import matplotlib.pyplot as plt
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.set_size_inches(W / DPI, H / DPI)
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
    return path


def draw_rect(ax, x, y, w, h, color, ec=None, lw=1.5, alpha=1.0, zorder=3):
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="square,pad=0",
        facecolor=color,
        edgecolor=ec if ec else color,
        linewidth=lw if ec else 0,
        alpha=alpha, zorder=zorder,
    ))


def hdiv(ax, y, color="#3D3D3D", alpha=0.3, lw=2):
    """Horizontal divider line."""
    ax.axhline(y, color=color, alpha=alpha, lw=lw, zorder=4)


def chrome(ax, episode, channel="Data & AI with Varath", accent="#5C6BC0", accl="#9FA8DA", gray3="#3D4470"):
    """Top/bottom accent bars + episode label (left) + channel (right). No centre overlap."""
    draw_rect(ax, 0, 0, W, 14, accent, zorder=10)
    draw_rect(ax, 0, H - 14, W, 14, accent, zorder=10)
    ax.text(30, 50, episode, fontsize=30, color=gray3,
            ha="left", va="top", fontweight="bold", zorder=10)
    ax.text(W - 30, 50, channel, fontsize=28, color=accl,
            ha="right", va="top", fontweight="bold", alpha=0.85, zorder=10)


def accent_bar(ax, accent, y=0, h=14):
    draw_rect(ax, 0, y, W, h, accent, zorder=10)

def shorts_tag(ax, accent_light, y=80):
    ax.text(W - 16, y, "#Shorts", fontsize=20, color=accent_light,
            ha="right", va="top", fontweight="bold", alpha=0.7, zorder=10)

def channel_badge(ax, channel, accent_light):
    ax.text(W - 20, H - 28, channel, fontsize=20, color=accent_light,
            ha="right", va="bottom", fontweight="bold", alpha=0.8, zorder=10)

def failure_header(ax, number, title,
                   accent="#EF5350", white="#FFFFFF",
                   gray3="#5D4037", bg3="#1A0F08", y_top=12):
    panel_h = 200
    draw_rect(ax, 0, y_top, W, panel_h, bg3, zorder=3)
    draw_rect(ax, 0, y_top, W, 8, accent, zorder=6)
    ax.text(40, y_top + 22, f"FAILURE #{number}", fontsize=44, color=accent,
            ha="left", va="top", fontweight="bold", zorder=5)
    ax.text(40, y_top + 84, title, fontsize=60, color=white,
            ha="left", va="top", fontweight="bold", zorder=5)
    ax.text(W - 20, y_top + 22, "S1 . E2", fontsize=22, color=gray3,
            ha="right", va="top", fontweight="bold", zorder=5)
    return y_top + panel_h


# Aliases
_make_fig       = make_fig
_save_slide     = save_slide
_rect           = draw_rect
_safe_text      = safe_text
_auto_card      = auto_card
_hdiv           = hdiv
_chrome         = chrome
_accent_bar     = accent_bar
_shorts_tag     = shorts_tag
_channel_badge  = channel_badge
_failure_header = failure_header
