"""
short1_dbt.py — YouTube Short #1: dbt Incremental Models

Title: "Your dbt job runs 3 hours. This one config block fixes it."
Format: 1080x1920 vertical (native Shorts), ~52 seconds

Run:
    python short1_dbt.py

Output: output/dbt_short1/dbt_short1.mp4
"""

from __future__ import annotations

import subprocess
import textwrap as tw
from pathlib import Path

from rich.console import Console
from rich.panel import Panel

from pipeline.utils import ffmpeg, ffmpeg_available
from pipeline.tts_utils import generate_tts

console = Console()

# ── Output path ────────────────────────────────────────────────────────────────
OUTPUT_DIR  = Path("output/dbt_short1")
OUTPUT_PATH = OUTPUT_DIR / "dbt_short1.mp4"

# ── Dimensions ─────────────────────────────────────────────────────────────────
W, H = 1080, 1920          # 9:16 vertical for Shorts
DPI  = 100                 # figsize = (10.8, 19.2) → 1080x1920px

# ── Palette ────────────────────────────────────────────────────────────────────
BG      = "#0F1B2E"
BG2     = "#162035"
BG3     = "#1A2B42"
ACCENT  = "#2196F3"
ACCD    = "#1565C0"
ACCL    = "#64B5F6"
WHITE   = "#FFFFFF"
GRAY1   = "#E3F2FD"
GRAY2   = "#90CAF9"
GRAY3   = "#4A6680"
GREEN   = "#4CAF50"
GRENBG  = "#0A1C0A"
YELLOW  = "#FFC107"
ORANGE  = "#FF6D00"
RED     = "#E53935"
REDBG   = "#1C0A0A"
CODEBG  = "#0A0F1A"

# ── TTS voice ──────────────────────────────────────────────────────────────────
VOICE   = "en-IN-PrabhatNeural"
RATE    = "+22%"
VOLUME  = "+15%"
PITCH   = "-2Hz"

# ── Slides definition ──────────────────────────────────────────────────────────
# Each entry: (narration_text, slide_render_fn_name)
# Timings are driven by TTS duration

NARRATIONS = [
    # Slide 1 — Hook (3s)
    "Your dbt job runs three hours?",

    # Slide 2 — Pain (8s)
    "If your dbt model takes longer than five minutes to run, "
    "you are paying for rows you have already processed.",

    # Slide 3 — Quantify (6s)
    "This team was rebuilding fifty million rows from scratch. "
    "Four and a half hours. Every. Single. Night.",

    # Slide 4 — The fix — code (18s)
    "The fix is one config block. Set materialized to incremental. "
    "Add a unique key for deduplication. "
    "Then wrap your WHERE clause in is-incremental — "
    "so dbt only processes rows newer than the last run's watermark timestamp.",

    # Slide 5 — Result (7s)
    "Now dbt skips every row it has already processed. "
    "The full table rebuild? Gone.",

    # Slide 6 — WOW stat (5s)
    "Four and a half hours down to fourteen minutes. "
    "Sixty-eight percent fewer Snowflake compute credits.",

    # Slide 7 — CTA (5s)
    "Full breakdown on my channel — link above.",
]

# ── Helpers ────────────────────────────────────────────────────────────────────

# TTS is handled by pipeline.tts_utils — imported above.
# generate_tts(text, out_path, voice=VOICE, rate=RATE, volume=VOLUME, pitch=PITCH)
# returns (duration_seconds, word_boundaries)


# ── Matplotlib figure setup ───────────────────────────────────────────────────

def _make_fig(bg=BG):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
    fig.patch.set_facecolor(bg)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)   # y=0 at top
    ax.axis("off")
    ax.set_facecolor(bg)
    return fig, ax


def _rect(ax, x, y, rw, rh, fc, ec=None, lw=0, alpha=1.0, zorder=4):
    from matplotlib.patches import Rectangle
    ax.add_patch(Rectangle(
        (x, y), rw, rh,
        facecolor=fc, edgecolor=ec or fc,
        linewidth=lw, alpha=alpha, zorder=zorder,
    ))


def _txt(ax, text, x, y, size=40, color=WHITE, bold=False, ha="left",
         wrap_px=None, line_h=None, va="top", zorder=5):
    """Draw text; return bottom y after last line."""
    if not text:
        return y
    lh     = line_h or (size * 1.45)
    weight = "bold" if bold else "normal"
    if wrap_px:
        ppc   = size * (0.72 if bold else 0.62)
        chars = max(8, int((wrap_px * 0.85) / ppc))
        lines = tw.wrap(str(text), width=chars) or [text]
    else:
        lines = [str(text)]
    for i, line in enumerate(lines):
        ax.text(x, y + i * lh, line, fontsize=size, color=color,
                fontweight=weight, ha=ha, va=va, zorder=zorder, clip_on=False)
    return y + len(lines) * lh


def _channel_badge(ax):
    """Bottom channel badge — always present."""
    badge_h = 80
    badge_y = H - 140
    _rect(ax, 0, badge_y, W, badge_h, ACCD, zorder=8)
    ax.text(W // 2, badge_y + badge_h // 2,
            "Data & AI with Varath  |  @DataAndAIwithVarath",
            fontsize=26, color=WHITE, ha="center", va="center",
            fontweight="bold", zorder=9)


def _shorts_tag(ax):
    """#Shorts label — tucked into top accent bar, never overlaps content."""
    ax.text(W - 16, 2, "#Shorts",
            fontsize=20, color=BG, ha="right", va="top",
            fontweight="bold", zorder=11)


def _accent_bar(ax, y=0, h=12):
    """Top accent stripe."""
    _rect(ax, 0, y, W, h, ACCENT, zorder=10)


def _code_block(ax, lines: list[str], x: int, y: int, w: int,
                bg=CODEBG, font_size=30, line_h=None) -> int:
    """
    Render a syntax-highlighted code block.
    Supported token prefixes in each line string:
      "#c:" → comment color
      "#k:" → keyword color (dbt/Jinja)
      "#s:" → string/value color
      "#h:" → highlight (orange, for the key line)
    Plain text uses WHITE.
    Returns bottom y.
    """
    lh      = line_h or int(font_size * 1.55)
    pad_x   = 24
    pad_y   = 20
    n       = len(lines)
    box_h   = n * lh + pad_y * 2
    _rect(ax, x, y, w, box_h, CODEBG, ec=GRAY3, lw=1, zorder=5)
    # left accent strip
    _rect(ax, x, y, 6, box_h, ACCENT, zorder=6)

    cy = y + pad_y
    for raw in lines:
        if raw.startswith("#c:"):
            color = GRAY3
            text  = raw[3:]
        elif raw.startswith("#k:"):
            color = ACCL
            text  = raw[3:]
        elif raw.startswith("#s:"):
            color = GREEN
            text  = raw[3:]
        elif raw.startswith("#h:"):
            color = YELLOW
            text  = raw[3:]
            # highlight row background
            _rect(ax, x + 6, cy - 4, w - 6, lh, "#1A2A00", zorder=5)
        else:
            color = WHITE
            text  = raw

        ax.text(x + pad_x + 6, cy, text,
                fontsize=font_size, color=color, ha="left", va="top",
                fontfamily="monospace", zorder=7)
        cy += lh

    return y + box_h


def _save_slide(fig, path: Path) -> Path:
    import matplotlib.pyplot as plt
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(str(path), dpi=DPI, facecolor=fig.get_facecolor(),
                bbox_inches=None, pad_inches=0)
    plt.close(fig)
    return path


# ══════════════════════════════════════════════════════════════════════════════
# SLIDES
# ══════════════════════════════════════════════════════════════════════════════

def _slide_1_hook(out: Path) -> Path:
    """Hook — big bold attention-stopper."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=14)
    _accent_bar(ax, y=H - 14, h=14)
    _shorts_tag(ax)

    # Background gradient feel — two layers
    _rect(ax, 0, 0, W, H // 2, "#0A1220", zorder=1)

    # Big hook text — centered vertically in safe zone
    CX = W // 2
    cy = 600

    ax.text(CX, cy, "YOUR DBT JOB",
            fontsize=72, color=GRAY2, ha="center", va="center",
            fontweight="bold", zorder=5)

    ax.text(CX, cy + 115,
            "RUNS 3 HOURS?",
            fontsize=86, color=ACCENT, ha="center", va="center",
            fontweight="bold", zorder=5)

    # Accent underline
    _rect(ax, 100, cy + 240, W - 200, 8, ACCENT, zorder=6)

    ax.text(CX, cy + 310,
            "There's a fix.",
            fontsize=56, color=YELLOW, ha="center", va="center",
            fontweight="bold", zorder=5)

    # Pain stat box
    _rect(ax, 80, 980, W - 160, 150, REDBG, ec=RED, lw=2, zorder=5)
    ax.text(CX, 980 + 38,
            "Full refresh: 50M rows",
            fontsize=34, color="#FF8A80", ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 980 + 82,
            "4.5 hours. Every night.",
            fontsize=34, color="#FF8A80", ha="center", va="top",
            fontweight="bold", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_2_pain(out: Path) -> Path:
    """Pain statement — you're paying for rows you've already processed."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax)
    _shorts_tag(ax)

    CX = W // 2

    # Icon area
    _rect(ax, CX - 80, 200, 160, 160, REDBG, ec=RED, lw=2, zorder=5)
    _rect(ax, CX - 60, 220, 120, 100, RED, zorder=5)
    ax.text(CX, 270, "!", fontsize=90, color=WHITE, ha="center", va="center",
            fontweight="bold", zorder=6)

    # Main message
    cy = 440
    msg = (
        "If your dbt model takes\n"
        "longer than 5 minutes…"
    )
    ax.text(CX, cy, msg,
            fontsize=54, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5,
            linespacing=1.4)

    # Sub message in accent box
    _rect(ax, 60, 740, W - 120, 180, ACCD, zorder=5)
    _rect(ax, 60, 740, 8, 180, ACCENT, zorder=6)
    ax.text(CX, 830,
            "You're paying for rows\nyou've already processed.",
            fontsize=44, color=GRAY1, ha="center", va="center",
            fontweight="bold", zorder=7, linespacing=1.35)

    # Visual row counter
    _rect(ax, 80, 980, W - 160, 200, BG3, zorder=4)
    ax.text(CX, 1040, "ROWS REBUILT EVERY NIGHT",
            fontsize=28, color=GRAY3, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 1100, "50,000,000",
            fontsize=86, color=RED, ha="center", va="top",
            fontweight="bold", zorder=5)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_3_quantify(out: Path) -> Path:
    """Quantify the pain — 4.5 hours every night."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax)
    _shorts_tag(ax)

    CX = W // 2

    ax.text(CX, 220, "FULL REFRESH",
            fontsize=60, color=GRAY2, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 310, "= rebuild everything",
            fontsize=40, color=GRAY3, ha="center", va="top",
            zorder=5)

    # The dramatic stat
    _rect(ax, 40, 430, W - 80, 320, REDBG, ec=RED, lw=3, zorder=4)
    _rect(ax, 40, 430, 10, 320, RED, zorder=5)
    ax.text(CX, 500, "4.5 HOURS",
            fontsize=110, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 640, "nightly. Every night.",
            fontsize=44, color="#FF8A80", ha="center", va="top",
            fontweight="bold", zorder=6)

    # Clock row animation feel
    _rect(ax, 80, 820, W - 160, 12, GRAY3, zorder=4)  # timeline bar
    _rect(ax, 80, 820, int((W - 160) * 0.75), 12, RED, zorder=5)  # 4.5/6h filled
    ax.text(80, 852, "12:00 AM", fontsize=26, color=GRAY3, zorder=5)
    ax.text(CX, 852, "02:00 AM", fontsize=26, color=GRAY3, ha="center", zorder=5)
    ax.text(W - 80, 852, "06:00 AM", fontsize=26, color=GRAY3, ha="right", zorder=5)
    ax.text(80 + int((W - 160) * 0.75) - 10, 858,
            "  ← dbt finishes 4:30 AM",
            fontsize=28, color=RED, ha="right", zorder=6)

    # dbt running box
    _rect(ax, 80, 940, W - 160, 130, BG3, zorder=4)
    ax.text(CX, 1005, "[ dbt running ]  rebuilding 50M rows",
            fontsize=34, color=YELLOW, ha="center", va="center",
            fontweight="bold", zorder=5)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_4_fix(out: Path) -> Path:
    """The code fix — the is_incremental() config block."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax)
    _shorts_tag(ax)

    CX = W // 2

    # Header
    ax.text(CX, 90, "THE FIX",
            fontsize=70, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 185, "One config block.",
            fontsize=42, color=GRAY2, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Code block
    code_lines = [
        "#c:-- models/orders_daily.sql",
        "",
        "#k:{{ config(",
        "#k:    materialized='incremental',",
        "#h:    unique_key='order_id',",
        "#h:    incremental_strategy='merge'",
        "#k:) }}",
        "",
        "#k:{% if is_incremental() %}",
        "",
        "#c:  -- only process new/changed rows",
        "  WHERE updated_at > (",
        "    SELECT MAX(updated_at)",
        "#s:    FROM {{ this }}",
        "  )",
        "",
        "#k:{% endif %}",
    ]
    _code_block(ax, code_lines, x=40, y=280, w=W - 80, font_size=28, line_h=46)

    # Callout arrows / annotations
    _rect(ax, 40, 1120, W - 80, 100, GRENBG, ec=GREEN, lw=2, zorder=5)
    ax.text(CX, 1170,
            "✓  dbt only processes rows changed since last run",
            fontsize=32, color=GREEN, ha="center", va="center",
            fontweight="bold", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_5_result(out: Path) -> Path:
    """Before vs After — visual comparison."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax)
    _shorts_tag(ax)

    CX = W // 2

    ax.text(CX, 80, "BEFORE  vs  AFTER",
            fontsize=52, color=GRAY2, ha="center", va="top",
            fontweight="bold", zorder=5)
    _rect(ax, CX - 2, 155, 4, H - 310, GRAY3, zorder=4)  # vertical divider

    # BEFORE column
    bx = W // 4
    _rect(ax, 20, 175, CX - 30, 160, REDBG, ec=RED, lw=2, zorder=5)
    ax.text(bx, 205, "BEFORE",
            fontsize=38, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(bx, 260, "Full refresh",
            fontsize=30, color="#FF8A80", ha="center", va="top", zorder=6)

    _rect(ax, 20, 360, CX - 30, 200, REDBG, zorder=4)
    ax.text(bx, 380, "50M rows",
            fontsize=44, color=RED, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(bx, 440, "rebuilt every night",
            fontsize=28, color="#FF8A80", ha="center", va="top", zorder=5)

    _rect(ax, 20, 590, CX - 30, 200, REDBG, zorder=4)
    ax.text(bx, 610, "4.5 hours",
            fontsize=52, color=RED, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(bx, 680, "runtime",
            fontsize=30, color="#FF8A80", ha="center", va="top", zorder=5)

    # AFTER column
    ax2 = CX + W // 4
    _rect(ax, CX + 10, 175, CX - 30, 160, GRENBG, ec=GREEN, lw=2, zorder=5)
    ax.text(ax2, 205, "AFTER",
            fontsize=38, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(ax2, 260, "Incremental",
            fontsize=30, color="#80E884", ha="center", va="top", zorder=6)

    _rect(ax, CX + 10, 360, CX - 30, 200, GRENBG, zorder=4)
    ax.text(ax2, 380, "Only new rows",
            fontsize=38, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(ax2, 440, "since last run",
            fontsize=28, color="#80E884", ha="center", va="top", zorder=5)

    _rect(ax, CX + 10, 590, CX - 30, 200, GRENBG, zorder=4)
    ax.text(ax2, 610, "14 min",
            fontsize=52, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(ax2, 680, "runtime",
            fontsize=30, color="#80E884", ha="center", va="top", zorder=5)

    # Arrow in middle
    ax.text(CX, 470, "→",
            fontsize=80, color=ACCENT, ha="center", va="center",
            fontweight="bold", zorder=6)

    # Summary box
    _rect(ax, 40, 840, W - 80, 130, ACCD, zorder=5)
    ax.text(CX, 905,
            "Full table rebuild? Gone.",
            fontsize=42, color=WHITE, ha="center", va="center",
            fontweight="bold", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_6_wow(out: Path) -> Path:
    """WOW stat — the moment people screenshot."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax)
    _shorts_tag(ax)

    CX = W // 2

    ax.text(CX, 150, "THE RESULT",
            fontsize=50, color=GRAY2, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Big time comparison
    _rect(ax, 40, 240, W - 80, 440, BG3, ec=ACCENT, lw=2, zorder=4)

    # Before time
    ax.text(CX, 280, "4.5 hrs",
            fontsize=110, color=RED, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 420, "↓", fontsize=100, color=ACCENT,
            ha="center", va="top", fontweight="bold", zorder=5)
    ax.text(CX, 530, "14 min",
            fontsize=110, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Percentage stat
    _rect(ax, 100, 740, W - 200, 170, ACCD, zorder=5)
    ax.text(CX, 790, "68% fewer",
            fontsize=64, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 865, "Snowflake compute credits",
            fontsize=34, color=ACCL, ha="center", va="top", zorder=6)

    # Secondary stat
    _rect(ax, 100, 940, W - 200, 120, BG3, zorder=4)
    ax.text(CX, 1000,
            "Same data.  Same pipeline.  One config.",
            fontsize=32, color=GRAY2, ha="center", va="center",
            fontweight="bold", zorder=5)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_7_cta(out: Path) -> Path:
    """Call to action — watch the full video."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax)

    CX = W // 2

    ax.text(CX, 120, "WANT THE",
            fontsize=62, color=GRAY2, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 210, "FULL BREAKDOWN?",
            fontsize=70, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=5)

    _rect(ax, 40, 330, W - 80, 4, ACCENT, zorder=5)

    # Three value props (all-text icons — no missing glyphs)
    items = [
        ("[1]", "4-step incremental process"),
        ("[!]", "3 pitfalls that break data"),
        ("[+]", "Merge + lookback pattern"),
    ]
    iy = 380
    for icon, label in items:
        _rect(ax, 60, iy, W - 120, 115, BG3, ec=GRAY3, lw=1, zorder=4)
        _rect(ax, 60, iy, 8, 115, ACCENT, zorder=5)
        ax.text(150, iy + 57, icon,
                fontsize=34, color=ACCENT, ha="center", va="center",
                fontweight="bold", zorder=5)
        ax.text(200, iy + 57, label,
                fontsize=34, color=WHITE, ha="left", va="center",
                fontweight="bold", zorder=5)
        iy += 132

    # Big CTA
    _rect(ax, 40, 830, W - 80, 8, ACCENT, zorder=5)
    ax.text(CX, 858, "Full video on my channel",
            fontsize=44, color=YELLOW, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 916, "Link above  ^",
            fontsize=34, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Subscribe nudge
    _rect(ax, 60, 1000, W - 120, 100, ACCD, zorder=5)
    ax.text(CX, 1050,
            "Like + Subscribe for weekly DE videos",
            fontsize=30, color=WHITE, ha="center", va="center",
            fontweight="bold", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


# ══════════════════════════════════════════════════════════════════════════════
# MAIN PIPELINE
# ══════════════════════════════════════════════════════════════════════════════

SLIDE_RENDERERS = [
    _slide_1_hook,
    _slide_2_pain,
    _slide_3_quantify,
    _slide_4_fix,
    _slide_5_result,
    _slide_6_wow,
    _slide_7_cta,
]


def build_short() -> Path:
    """Render slides → TTS → ffmpeg → Short MP4. Returns output path."""
    if not ffmpeg_available():
        raise RuntimeError("ffmpeg not found. Install with: winget install ffmpeg")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    slides_dir = OUTPUT_DIR / "slides"
    audio_dir  = OUTPUT_DIR / "audio"
    clips_dir  = OUTPUT_DIR / "clips"
    slides_dir.mkdir(exist_ok=True)
    audio_dir.mkdir(exist_ok=True)
    clips_dir.mkdir(exist_ok=True)

    console.print(Panel(
        "[bold cyan]Short 1 — dbt Incremental Models[/bold cyan]\n"
        "[dim]'Your dbt job runs 3 hours. This one config block fixes it.'[/dim]",
        title="[bold]Building Short[/bold]",
        border_style="blue",
    ))

    # ── Step 1: Render slides ────────────────────────────────────────────────
    console.print("\n[bold]Step 1/3  Rendering 7 slides (1080×1920)[/bold]")
    slide_paths = []
    for i, render_fn in enumerate(SLIDE_RENDERERS):
        out = slides_dir / f"slide_{i+1:02d}.png"
        console.print(f"  [dim]→ Slide {i+1}: {render_fn.__name__}[/dim]", end="")
        render_fn(out)
        slide_paths.append(out)
        console.print("  [green]✓[/green]")

    # ── Step 2: Generate ONE combined TTS + collect word boundaries ──────────
    # A SINGLE audio file = zero gap between slides.
    # Word boundaries give us the EXACT second each narration section starts
    # in the rendered audio — no estimation, perfectly synced to actual speech.
    console.print("\n[bold]Step 2/3  Generating TTS (single audio + word boundaries)[/bold]")
    combined_audio = audio_dir / "combined.mp3"

    # Join narrations with " — " so TTS breathes naturally between sections
    # (a short em-dash pause, not a full sentence stop)
    full_narration = " — ".join(NARRATIONS)
    total_words    = sum(len(n.split()) for n in NARRATIONS)
    console.print(f"  [dim]Narration: {total_words} words[/dim]")

    total_dur, boundaries = generate_tts(
        full_narration, combined_audio,
        voice=VOICE, rate=RATE, volume=VOLUME, pitch=PITCH,
    )
    console.print(f"  [green]✓ Audio: {total_dur:.2f}s  |  {len(boundaries)} word boundaries[/green]  "
                  f"({'✓ under 60s' if total_dur <= 60 else '⚠ over 60s'})")

    # ── Find exact slide start times from word boundaries ─────────────────────
    # Count words in each narration section; find boundary index at each section start.
    word_counts   = [len(n.split()) for n in NARRATIONS]
    # +1 extra word per section for the " — " joiner that TTS sees as a word
    joiner_words  = 1
    cum_idx = []
    running = 0
    for i, wc in enumerate(word_counts):
        cum_idx.append(running)
        running += wc + (joiner_words if i < len(word_counts) - 1 else 0)

    slide_starts = []
    for wi in cum_idx:
        if boundaries and wi < len(boundaries):
            slide_starts.append(boundaries[wi]["start"])
        elif boundaries:
            slide_starts.append(boundaries[-1]["start"])
        else:
            # No boundaries (fallback silence) → proportional
            slide_starts.append(sum(word_counts[:len(slide_starts)]) / total_words * total_dur)

    durations = []
    for i in range(len(NARRATIONS)):
        if i < len(NARRATIONS) - 1:
            d = slide_starts[i + 1] - slide_starts[i]
        else:
            d = total_dur - slide_starts[i]
        durations.append(max(d, 0.8))   # floor at 0.8s so no slide vanishes

    console.print("  [dim]Exact slide timing from word boundaries:[/dim]")
    for i, (start, d, n) in enumerate(zip(slide_starts, durations, NARRATIONS)):
              console.print(f"    Slide {i+1}: {start:.2f}s – {start+d:.2f}s  "
                      f"({d:.2f}s)  {n[:40]}{'...' if len(n)>40 else ''}")

    # ── Step 3: Build clips + xfade + mux single audio ───────────────────────
    console.print("\n[bold]Step 3/3  Assembling Short with ffmpeg[/bold]")

    FADE = 0.20   # seconds of crossfade between slides

    # 3a — Build silent video clips, one per slide
    tmp_dir   = OUTPUT_DIR / "tmp"
    tmp_dir.mkdir(exist_ok=True)
    clip_paths = []
    for i, (slide, dur) in enumerate(zip(slide_paths, durations)):
        clip = tmp_dir / f"clip_{i+1:02d}.mp4"
        vf   = (
            f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
            f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=black,"
            "fps=30"
        )
        if i == 0:
            vf += f",fade=in:st=0:d={FADE}"
        cmd = [
            ffmpeg(), "-y",
            "-loop", "1", "-i", str(slide),
            "-c:v", "libx264", "-tune", "stillimage",
            "-preset", "fast", "-crf", "18",
            "-t", f"{dur:.4f}",
            "-vf", vf,
            "-pix_fmt", "yuv420p",
            "-an",
            str(clip),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg clip {i+1} failed:\n{proc.stderr[-600:]}")
        clip_paths.append(clip)
        console.print(f"  [green]✓[/green] Clip {i+1}: {dur:.2f}s")

    # 3b — xfade-concat all silent clips
    silent_video = tmp_dir / "silent_video.mp4"
    n = len(clip_paths)

    if n == 1:
        import shutil as _shutil
        _shutil.copy(clip_paths[0], silent_video)
    else:
        fc_parts = []
        offset   = durations[0] - FADE
        prev_lbl = "[0:v]"
        for j in range(1, n):
            out_lbl = f"[v{j}]" if j < n - 1 else "[outv]"
            fc_parts.append(
                f"{prev_lbl}[{j}:v]xfade=transition=fade"
                f":duration={FADE}:offset={offset:.4f}{out_lbl}"
            )
            offset  += durations[j] - FADE
            prev_lbl = out_lbl
        filter_complex = ";".join(fc_parts)

        xfade_cmd = [ffmpeg(), "-y"]
        for cp in clip_paths:
            xfade_cmd += ["-i", str(cp)]
        xfade_cmd += [
            "-filter_complex", filter_complex,
            "-map", "[outv]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-pix_fmt", "yuv420p",
            str(silent_video),
        ]
        proc = subprocess.run(xfade_cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"xfade concat failed:\n{proc.stderr[-800:]}")
        console.print("  [green]✓[/green] Slides merged with crossfade")

    # 3c — Mux silent video + single combined audio
    console.print("  Muxing audio...")
    cmd = [
        ffmpeg(), "-y",
        "-i", str(silent_video),
        "-i", str(combined_audio),
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-map", "0:v", "-map", "1:a",
        "-shortest",
        "-movflags", "+faststart",
        str(OUTPUT_PATH),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Mux failed:\n{proc.stderr[-800:]}")

    size_mb = OUTPUT_PATH.stat().st_size / 1e6
    console.print(
        f"\n[bold green]Short ready![/bold green]  {OUTPUT_PATH.name}  ({size_mb:.1f} MB)\n"
        f"  Duration: {total_dur:.1f}s  |  {W}x{H}  |  {VOICE}"
    )
    return OUTPUT_PATH


if __name__ == "__main__":
    build_short()
