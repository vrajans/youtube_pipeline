"""
progress_utils.py — Series progress bar for YouTube Shorts pipeline.

Draws a compact "S1 · E2 / 10" episode badge + thin progress bar
into the header area of any slide (y=14 to y=58, above main content).

Viewers who watch multiple Shorts from the same series see visual
continuity — it signals "this is part of a planned series", which
increases subscribe intent.

Usage
-----
    from pipeline.progress_utils import series_badge

    # In any slide render function, after _make_fig():
    series_badge(ax, series="S1", episode=2, total=10, accent=ACCENT)

    # Also available as a standalone slide for series intro:
    from pipeline.progress_utils import make_series_intro_slide
    make_series_intro_slide(
        series_name = "RAG Masterclass",
        series_id   = "S1",
        episode     = 2,
        total       = 10,
        topic       = "RAG vs Fine-Tuning",
        accent_color = "#00BCD4",
        out_path    = tmp_dir / "series_intro.png",
    )
"""
from __future__ import annotations

from pathlib import Path

W, H = 1080, 1920
DPI  = 100
CX   = W // 2

BG     = "#05080E"
BG2    = "#091218"
BG3    = "#0E1E26"
WHITE  = "#FFFFFF"
GRAY1  = "#E0E0E0"
GRAY2  = "#9E9E9E"
GRAY3  = "#455A64"


# ── Core badge ────────────────────────────────────────────────────────────────

def series_badge(
    ax,
    series: str  = "S1",
    episode: int = 1,
    total: int   = 10,
    accent: str  = "#00BCD4",
    y_top: int   = 14,
    bar_h: int   = 44,
) -> None:
    """
    Draw a compact series progress strip at the top of the slide.

    Renders inside the y band [y_top, y_top + bar_h] so it sits just
    below the accent bar (_accent_bar at h=14).

    Parameters
    ----------
    ax      : matplotlib Axes (from _make_fig)
    series  : series code, e.g. "S1"
    episode : current episode number (1-indexed)
    total   : total episodes in series
    accent  : hex colour for the filled progress bar
    y_top   : top y-coordinate (default 14, just below accent bar)
    bar_h   : height of the badge strip (default 44)
    """
    from matplotlib.patches import FancyBboxPatch

    def _rect(x, y, w, h, color, ec=None, lw=0, alpha=1.0, zorder=4):
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h,
            boxstyle="square,pad=0",
            facecolor=color,
            edgecolor=ec if ec else color,
            linewidth=lw,
            alpha=alpha,
            zorder=zorder,
        ))

    # Background strip
    _rect(0, y_top, W, bar_h, BG3, alpha=0.95, zorder=3)

    # Label: "S1  ·  E2 / 10"
    label = f"{series}  ·  E{episode} / {total}"
    ax.text(CX, y_top + bar_h / 2, label,
            fontsize=22, color=GRAY2, ha="center", va="center",
            fontweight="bold", zorder=5)

    # Thin progress bar along the bottom of the strip
    pb_y   = y_top + bar_h - 5
    pb_h   = 5
    pb_w   = W - 40
    pb_x   = 20
    filled = int(pb_w * (episode / total))

    _rect(pb_x, pb_y, pb_w, pb_h, GRAY3, alpha=0.5, zorder=5)     # track
    _rect(pb_x, pb_y, filled, pb_h, accent, zorder=6)              # filled


# ── Standalone series intro slide ─────────────────────────────────────────────

def make_series_intro_slide(
    series_name:  str,
    series_id:    str,
    episode:      int,
    total:        int,
    topic:        str,
    accent_color: str  = "#00BCD4",
    bg_color:     str  = BG,
    out_path:     Path = Path("series_intro.png"),
) -> Path:
    """
    Generate a standalone 1080×1920 series intro card.

    Shows: series name + episode badge + topic title + progress bar.
    Use as the first slide of any Short in a multi-part series.

    Parameters
    ----------
    series_name  : full series name, e.g. "RAG Masterclass"
    series_id    : short code, e.g. "S1"
    episode      : current episode number
    total        : total episodes
    topic        : this episode's topic, e.g. "RAG vs Fine-Tuning"
    accent_color : identity hex colour
    bg_color     : background hex colour
    out_path     : where to write the PNG
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
    fig.patch.set_facecolor(bg_color)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")

    def _rect(x, y, w, h, color, ec=None, lw=2, alpha=1.0, zorder=3):
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h,
            boxstyle="square,pad=0",
            facecolor=color,
            edgecolor=ec if ec else color,
            linewidth=lw if ec else 0,
            alpha=alpha,
            zorder=zorder,
        ))

    # Top accent
    _rect(0, 0, W, 14, accent_color, zorder=10)

    # Series progress badge
    series_badge(ax, series=series_id, episode=episode, total=total,
                 accent=accent_color, y_top=14, bar_h=54)

    # Series name
    _rect(0, 84, W, 80, BG3, zorder=3)
    ax.text(CX, 96, series_name,
            fontsize=36, color=accent_color, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Episode badge
    _rect(CX - 180, 196, 360, 80, BG3, ec=accent_color, lw=3, zorder=5)
    ax.text(CX, 216, f"Episode {episode} of {total}",
            fontsize=36, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)

    # Topic — big
    _rect(30, 320, W - 60, 500, BG2, ec=accent_color, lw=3, zorder=5)
    _rect(30, 320, W - 60, 10, accent_color, zorder=6)

    words = topic.split()
    lines, line = [], []
    for word in words:
        line.append(word)
        if len(" ".join(line)) > 20:
            lines.append(" ".join(line[:-1]))
            line = [word]
    lines.append(" ".join(line))

    ty = 380
    for ln in lines:
        ax.text(CX, ty, ln,
                fontsize=68, color=WHITE, ha="center", va="top",
                fontweight="bold", zorder=6)
        ty += 86
    # End of title block

    # What you'll learn
    ax.text(CX, ty + 60, "What you'll learn in 60s:",
            fontsize=30, color=GRAY2, ha="center", va="top", zorder=5)

    # Channel
    _rect(0, H - 80, W, 80, BG3, zorder=5)
    ax.text(CX, H - 58, "Data & AI with Varath",
            fontsize=28, color=accent_color, ha="center", va="top",
            fontweight="bold", zorder=6)
    _rect(0, H - 14, W, 14, accent_color, zorder=10)

    fig.savefig(out_path, dpi=DPI, bbox_inches="tight", pad_inches=0)
    plt.close(fig)
    return out_path


# ── Quick test ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    out = make_series_intro_slide(
        series_name  = "RAG Masterclass",
        series_id    = "S1",
        episode      = 2,
        total        = 10,
        topic        = "RAG vs Fine-Tuning",
        accent_color = "#00BCD4",
        out_path     = Path("output/progress_test/series_intro.png"),
    )
    print(f"Series intro: {out}")
