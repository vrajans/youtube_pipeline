"""
short_rag_vs_finetuning.py — YouTube Short: "RAG vs Fine-Tuning: When to Use Which?"

Title  : "Your team is debating RAG vs fine-tuning. You're asking the wrong question."
Format : 1080x1920 vertical (native Shorts), ~58 seconds
Colour : Teal/Cyan identity (differentiates from Context Engineering purple)
Words  : 122 — under 130w / 60s budget

Run:
    python short_rag_vs_finetuning.py

Output: output/rag_vs_finetuning/rag_vs_finetuning.mp4
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from rich.console import Console
from rich.panel import Panel

from pipeline.utils import ffmpeg, ffmpeg_available
from pipeline.tts_utils import generate_tts
from pipeline.caption_utils import make_ass_captions, ass_filter_path, word_budget_check
from pipeline.seo_utils import generate_seo_metadata

console = Console()

# ── Output ─────────────────────────────────────────────────────────────────────
OUTPUT_DIR  = Path("output/rag_vs_finetuning")
OUTPUT_PATH = OUTPUT_DIR / "rag_vs_finetuning.mp4"

# ── Dimensions ──────────────────────────────────────────────────────────────────
W, H = 1080, 1920
DPI  = 100
CX   = W // 2

# ── Palette — Teal identity ─────────────────────────────────────────────────────
BG     = "#05080E"
BG2    = "#091218"
BG3    = "#0E1E26"
BG4    = "#142430"
ACCENT = "#00BCD4"
ACCD   = "#006064"
ACCL   = "#80DEEA"
WHITE  = "#FFFFFF"
GRAY1  = "#E0F7FA"
GRAY2  = "#80DEEA"
GRAY3  = "#4A5A62"
RAG_C  = "#00BCD4"   # teal  — RAG brand
FT_C   = "#66BB6A"   # green — fine-tuning brand
RAGBG  = "#001820"
FTBG   = "#051A05"
YELLOW = "#FFC107"
RED    = "#EF5350"
REDBG  = "#1C0505"
BLUE   = "#1E88E5"

# ── Voice ───────────────────────────────────────────────────────────────────────
VOICE  = "en-IN-PrabhatNeural"
RATE   = "+12%"
VOLUME = "+15%"
PITCH  = "-2Hz"

# ── Narrations — 122 words, ~58s at +12% rate ───────────────────────────────────
NARRATIONS = [
    # Slide 1 — Hook
    "Your team is debating RAG versus fine-tuning. "
    "Everyone is asking the wrong question.",

    # Slide 2 — Two different problems
    "They solve different problems. "
    "RAG: what should the model READ? "
    "Fine-tuning: how should the model BEHAVE?",

    # Slide 3 — RAG
    "RAG injects knowledge at query time. "
    "Your documents, live data, private information. "
    "Use RAG when the information changes, or when it is private.",

    # Slide 4 — Fine-tuning
    "Fine-tuning changes how the model behaves. "
    "Format, tone, domain vocabulary, reasoning style. "
    "Use fine-tuning when the BEHAVIOR needs to change, not the facts.",

    # Slide 5 — Decision
    "Wrong data: use RAG. "
    "Wrong behavior: fine-tune. "
    "Both wrong: do both. "
    "They are not competitors.",

    # Slide 6 — Real examples
    "Docs chatbot: RAG. "
    "Always return JSON: fine-tune. "
    "Latest research answers: RAG. "
    "Domain code style: fine-tune.",

    # Slide 7 — CTA
    "RAG versus fine-tuning. "
    "Different tools. Different problems. "
    "Full breakdown on the channel. Link above.",
]


# ══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def _make_fig(bg=BG):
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


def _save_slide(fig, path: Path) -> Path:
    import matplotlib.pyplot as plt
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, bbox_inches="tight", pad_inches=0)
    plt.close(fig)
    return path


def _rect(ax, x, y, w, h, color, ec=None, lw=1.5, alpha=1.0, zorder=3):
    from matplotlib.patches import FancyBboxPatch
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="square,pad=0",
        facecolor=color,
        edgecolor=ec if ec else color,
        linewidth=lw if ec else 0,
        alpha=alpha,
        zorder=zorder,
    )
    ax.add_patch(patch)


def _accent_bar(ax, y=0, h=14):
    _rect(ax, 0, y, W, h, ACCENT, zorder=10)


def _shorts_tag(ax):
    ax.text(W - 16, 22, "#Shorts",
            fontsize=20, color=ACCL, ha="right", va="top",
            fontweight="bold", alpha=0.7, zorder=10)


def _channel_badge(ax):
    ax.text(W - 20, H - 28, "Data & AI with Varath",
            fontsize=20, color=ACCL, ha="right", va="bottom",
            fontweight="bold", alpha=0.8, zorder=10)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDES
# ══════════════════════════════════════════════════════════════════════════════

def _slide_1_hook(out: Path) -> Path:
    """Hook — clean version: big title + wrong-question line + 2 cards."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=14)
    _accent_bar(ax, y=H - 14, h=14)
    _shorts_tag(ax)

    # ── Debate label ─────────────────────────────────────────────────────────
    ax.text(CX, 190, "Your team is debating:",
            fontsize=30, color=GRAY3, ha="center", va="top",
            fontweight="bold", zorder=5)

    # ── Hero: RAG vs FINE-TUNING ─────────────────────────────────────────────
    ax.text(CX, 248, "RAG",
            fontsize=130, color=RAG_C, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 450, "vs",
            fontsize=56, color=YELLOW, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 524, "FINE-TUNING",
            fontsize=74, color=FT_C, ha="center", va="top",
            fontweight="bold", zorder=5)

    # ── Reframe ───────────────────────────────────────────────────────────────
    _rect(ax, 80, 668, W - 160, 5, ACCENT, alpha=0.5, zorder=6)
    ax.text(CX, 696, "You're asking the wrong question.",
            fontsize=36, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=5)

    # ── Two cards: READ vs BEHAVE ─────────────────────────────────────────────
    col_w, col_h = 490, 520
    lx, rx, card_y = 20, 570, 800

    # RAG card
    _rect(ax, lx, card_y, col_w, col_h, RAGBG, ec=RAG_C, lw=3, zorder=5)
    _rect(ax, lx, card_y, col_w, 10, RAG_C, zorder=6)
    ax.text(lx + col_w // 2, card_y + 50,  "RAG",
            fontsize=80, color=RAG_C, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(lx + col_w // 2, card_y + 154, "What should it",
            fontsize=28, color=GRAY2, ha="center", va="top", zorder=6)
    ax.text(lx + col_w // 2, card_y + 196, "READ?",
            fontsize=52, color=RAG_C, ha="center", va="top",
            fontweight="bold", zorder=6)
    _rect(ax, lx + 40, card_y + 310, col_w - 80, 3, RAG_C, alpha=0.3, zorder=6)
    ax.text(lx + col_w // 2, card_y + 330, "Information access",
            fontsize=26, color=GRAY3, ha="center", va="top", zorder=6)
    ax.text(lx + col_w // 2, card_y + 370, "Live data · private docs",
            fontsize=24, color=GRAY3, ha="center", va="top", zorder=6)

    # Fine-tune card
    _rect(ax, rx, card_y, col_w, col_h, FTBG, ec=FT_C, lw=3, zorder=5)
    _rect(ax, rx, card_y, col_w, 10, FT_C, zorder=6)
    ax.text(rx + col_w // 2, card_y + 50,  "FT",
            fontsize=80, color=FT_C, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(rx + col_w // 2, card_y + 154, "How should it",
            fontsize=28, color=GRAY2, ha="center", va="top", zorder=6)
    ax.text(rx + col_w // 2, card_y + 196, "BEHAVE?",
            fontsize=52, color=FT_C, ha="center", va="top",
            fontweight="bold", zorder=6)
    _rect(ax, rx + 40, card_y + 310, col_w - 80, 3, FT_C, alpha=0.3, zorder=6)
    ax.text(rx + col_w // 2, card_y + 330, "Model behavior",
            fontsize=26, color=GRAY3, ha="center", va="top", zorder=6)
    ax.text(rx + col_w // 2, card_y + 370, "Format · tone · style",
            fontsize=24, color=GRAY3, ha="center", va="top", zorder=6)

    # ── Bottom summary ────────────────────────────────────────────────────────
    _rect(ax, 40, 1380, W - 80, 88, "#001820", ec=ACCENT, lw=2, zorder=5)
    ax.text(CX, 1400, "Different tools. Different problems.",
            fontsize=30, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 1444, "Both in 60 seconds.",
            fontsize=26, color=GRAY3, ha="center", va="top", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_2_two_problems(out: Path) -> Path:
    """Two different problems — clean split card layout, no bullet lists."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    _shorts_tag(ax)

    # ── Header ────────────────────────────────────────────────────────────────
    _rect(ax, 0, 12, W, 136, BG3, zorder=3)
    ax.text(CX, 30, "Two Different Problems",
            fontsize=46, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 92, "Most teams confuse them.",
            fontsize=28, color=GRAY3, ha="center", va="top", zorder=5)

    # ── Two columns ───────────────────────────────────────────────────────────
    col_w, col_h = 510, 1360
    lx, rx, col_y = 10, 560, 164

    # LEFT — RAG
    _rect(ax, lx, col_y, col_w, col_h, RAGBG, ec=RAG_C, lw=2, zorder=5)
    _rect(ax, lx, col_y, col_w, 12, RAG_C, zorder=6)

    ax.text(lx + col_w // 2, col_y + 36, "RAG",
            fontsize=84, color=RAG_C, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(lx + col_w // 2, col_y + 136, "Retrieval-Augmented",
            fontsize=22, color=GRAY2, ha="center", va="top", zorder=6)
    ax.text(lx + col_w // 2, col_y + 162, "Generation",
            fontsize=22, color=GRAY2, ha="center", va="top", zorder=6)

    _rect(ax, lx + 30, col_y + 208, col_w - 60, 3, RAG_C, alpha=0.4, zorder=6)

    ax.text(lx + col_w // 2, col_y + 230, "What should the",
            fontsize=32, color=GRAY1, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(lx + col_w // 2, col_y + 272, "model READ?",
            fontsize=42, color=RAG_C, ha="center", va="top",
            fontweight="bold", zorder=6)

    _rect(ax, lx + 30, col_y + 348, col_w - 60, 3, RAG_C, alpha=0.2, zorder=6)

    rag_bullets = [
        "Live and changing data",
        "Private documents",
        "No retraining needed",
    ]
    by = col_y + 374
    for bp in rag_bullets:
        ax.text(lx + 30, by, "—",
                fontsize=26, color=RAG_C, ha="left", va="top",
                fontweight="bold", zorder=7)
        ax.text(lx + 66, by, bp,
                fontsize=26, color=GRAY1, ha="left", va="top", zorder=7)
        by += 60

    # "Use when" summary
    _rect(ax, lx + 16, col_y + 574, col_w - 32, 80, BG3, ec=RAG_C, lw=1, zorder=6)
    ax.text(lx + col_w // 2, col_y + 592, "Use when:",
            fontsize=22, color=GRAY3, ha="center", va="top", zorder=7)
    ax.text(lx + col_w // 2, col_y + 618, "info changes or is private",
            fontsize=26, color=RAG_C, ha="center", va="top",
            fontweight="bold", zorder=7)

    # RIGHT — Fine-tune
    _rect(ax, rx, col_y, col_w, col_h, FTBG, ec=FT_C, lw=2, zorder=5)
    _rect(ax, rx, col_y, col_w, 12, FT_C, zorder=6)

    ax.text(rx + col_w // 2, col_y + 36, "FT",
            fontsize=84, color=FT_C, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(rx + col_w // 2, col_y + 136, "Supervised training",
            fontsize=22, color=GRAY2, ha="center", va="top", zorder=6)
    ax.text(rx + col_w // 2, col_y + 162, "on your examples",
            fontsize=22, color=GRAY2, ha="center", va="top", zorder=6)

    _rect(ax, rx + 30, col_y + 208, col_w - 60, 3, FT_C, alpha=0.4, zorder=6)

    ax.text(rx + col_w // 2, col_y + 230, "How should the",
            fontsize=32, color=GRAY1, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(rx + col_w // 2, col_y + 272, "model BEHAVE?",
            fontsize=42, color=FT_C, ha="center", va="top",
            fontweight="bold", zorder=6)

    _rect(ax, rx + 30, col_y + 348, col_w - 60, 3, FT_C, alpha=0.2, zorder=6)

    ft_bullets = [
        "Output format and tone",
        "Domain vocabulary",
        "Weights change permanently",
    ]
    by = col_y + 374
    for bp in ft_bullets:
        ax.text(rx + 30, by, "—",
                fontsize=26, color=FT_C, ha="left", va="top",
                fontweight="bold", zorder=7)
        ax.text(rx + 66, by, bp,
                fontsize=26, color=GRAY1, ha="left", va="top", zorder=7)
        by += 60

    # "Use when" summary
    _rect(ax, rx + 16, col_y + 574, col_w - 32, 80, BG3, ec=FT_C, lw=1, zorder=6)
    ax.text(rx + col_w // 2, col_y + 592, "Use when:",
            fontsize=22, color=GRAY3, ha="center", va="top", zorder=7)
    ax.text(rx + col_w // 2, col_y + 618, "behavior needs to change",
            fontsize=26, color=FT_C, ha="center", va="top",
            fontweight="bold", zorder=7)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_3_rag(out: Path) -> Path:
    """RAG — clean: header + concept + 3 use-when + example."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    _shorts_tag(ax)

    # ── Header ────────────────────────────────────────────────────────────────
    _rect(ax, 0, 12, W, 180, RAGBG, zorder=3)
    _rect(ax, 0, 12, W, 12, RAG_C, zorder=5)
    ax.text(CX, 32, "RAG",
            fontsize=100, color=RAG_C, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 150, "Retrieval-Augmented Generation",
            fontsize=26, color=GRAY2, ha="center", va="top", zorder=5)

    # ── Core concept ──────────────────────────────────────────────────────────
    _rect(ax, 40, 212, W - 80, 150, "#001820", ec=RAG_C, lw=3, zorder=5)
    ax.text(CX, 238, "Knowledge injected at QUERY TIME.",
            fontsize=30, color=RAG_C, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 288, "Model reads fresh data every request.",
            fontsize=26, color=GRAY2, ha="center", va="top", zorder=6)
    ax.text(CX, 326, "No retraining. No weight changes.",
            fontsize=24, color=GRAY3, ha="center", va="top", zorder=6)

    # ── Use when ──────────────────────────────────────────────────────────────
    ax.text(CX, 404, "Use RAG when:",
            fontsize=34, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)

    use_when = [
        "Information changes frequently",
        "Data is private or proprietary",
        "You need sources + citations",
    ]
    wy = 460
    for text in use_when:
        _rect(ax, 60, wy, W - 120, 90, BG3, ec=RAG_C, lw=2, zorder=5)
        ax.text(96, wy + 20, "✓",
                fontsize=36, color=RAG_C, ha="left", va="top",
                fontweight="bold", zorder=6)
        ax.text(148, wy + 22, text,
                fontsize=28, color=GRAY1, ha="left", va="top", zorder=6)
        wy += 110
    # wy = 460 + 3*110 = 790

    # ── Real example ──────────────────────────────────────────────────────────
    _rect(ax, 40, 838, W - 80, 240, "#001020", ec=ACCENT, lw=2, zorder=5)
    ax.text(CX, 862, "Real example",
            fontsize=26, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=6)
    _rect(ax, 100, 906, W - 200, 3, ACCENT, alpha=0.3, zorder=6)
    ax.text(CX, 924, "Support bot on your product docs.",
            fontsize=30, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 972, "Docs update weekly — no retraining.",
            fontsize=26, color=GRAY2, ha="center", va="top", zorder=6)
    ax.text(CX, 1010, "RAG fetches the latest every query.",
            fontsize=26, color=RAG_C, ha="center", va="top",
            fontweight="bold", zorder=6)

    # ── Not RAG ───────────────────────────────────────────────────────────────
    _rect(ax, 40, 1118, W - 80, 90, REDBG, ec=RED, lw=2, zorder=5)
    ax.text(CX, 1138, "RAG does NOT change how the model thinks.",
            fontsize=28, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 1176, "Need that? Use fine-tuning.",
            fontsize=24, color="#FF8A80", ha="center", va="top", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_4_finetuning(out: Path) -> Path:
    """Fine-tuning — clean: header + concept + 3 use-when + example."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    _shorts_tag(ax)

    # ── Header ────────────────────────────────────────────────────────────────
    _rect(ax, 0, 12, W, 180, FTBG, zorder=3)
    _rect(ax, 0, 12, W, 12, FT_C, zorder=5)
    ax.text(CX, 28, "FINE-TUNING",
            fontsize=80, color=FT_C, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 124, "Supervised training on your examples",
            fontsize=26, color=GRAY2, ha="center", va="top", zorder=5)

    # ── Core concept ──────────────────────────────────────────────────────────
    _rect(ax, 40, 212, W - 80, 150, "#051A05", ec=FT_C, lw=3, zorder=5)
    ax.text(CX, 238, "Changes model WEIGHTS permanently.",
            fontsize=30, color=FT_C, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 288, "It learns new behavior — not new facts.",
            fontsize=26, color=GRAY2, ha="center", va="top", zorder=6)
    ax.text(CX, 326, "Train once. Behavior locked in.",
            fontsize=24, color=GRAY3, ha="center", va="top", zorder=6)

    # ── Use when ──────────────────────────────────────────────────────────────
    ax.text(CX, 404, "Use fine-tuning when:",
            fontsize=34, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)

    use_when = [
        "Output format must always be exact",
        "Domain vocabulary or tone must change",
        "Behavior is static, not changing daily",
    ]
    wy = 460
    for text in use_when:
        _rect(ax, 60, wy, W - 120, 90, BG3, ec=FT_C, lw=2, zorder=5)
        ax.text(96, wy + 20, "✓",
                fontsize=36, color=FT_C, ha="left", va="top",
                fontweight="bold", zorder=6)
        ax.text(148, wy + 22, text,
                fontsize=28, color=GRAY1, ha="left", va="top", zorder=6)
        wy += 110
    # wy = 460 + 3*110 = 790

    # ── Real example ──────────────────────────────────────────────────────────
    _rect(ax, 40, 838, W - 80, 240, "#051A05", ec=FT_C, lw=2, zorder=5)
    ax.text(CX, 862, "Real example",
            fontsize=26, color=FT_C, ha="center", va="top",
            fontweight="bold", zorder=6)
    _rect(ax, 100, 906, W - 200, 3, FT_C, alpha=0.3, zorder=6)
    ax.text(CX, 924, "API that must return valid JSON.",
            fontsize=30, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 972, "Not a data problem — a behavior problem.",
            fontsize=26, color=GRAY2, ha="center", va="top", zorder=6)
    ax.text(CX, 1010, "Fine-tune once. Behavior locked in.",
            fontsize=26, color=FT_C, ha="center", va="top",
            fontweight="bold", zorder=6)

    # ── Not fine-tuning ───────────────────────────────────────────────────────
    _rect(ax, 40, 1118, W - 80, 90, REDBG, ec=RED, lw=2, zorder=5)
    ax.text(CX, 1138, "Fine-tuning does NOT add new knowledge.",
            fontsize=28, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 1176, "Need live data or private docs? Use RAG.",
            fontsize=24, color="#FF8A80", ha="center", va="top", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_5_decision(out: Path) -> Path:
    """Decision framework — clean 3-path model, no nested sub-elements."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    _shorts_tag(ax)

    # ── Header ────────────────────────────────────────────────────────────────
    _rect(ax, 0, 12, W, 136, BG3, zorder=3)
    ax.text(CX, 28, "The Decision",
            fontsize=52, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 96, "Ask what kind of problem it is.",
            fontsize=28, color=GRAY3, ha="center", va="top", zorder=5)

    # ── Three decision rows ───────────────────────────────────────────────────
    rows = [
        (RAG_C, RAGBG,      "Wrong DATA?",     "Use RAG",       "Inject the right info at query time"),
        (FT_C,  FTBG,       "Wrong BEHAVIOR?", "Fine-tune",     "Train the model on your examples"),
        (YELLOW,"#141000",  "Both wrong?",     "Do both",       "They are not competitors"),
    ]
    ry = 172
    for edge, bg, q, ans, detail in rows:
        _rect(ax, 30, ry, W - 60, 460, bg, ec=edge, lw=3, zorder=5)
        _rect(ax, 30, ry, W - 60, 10, edge, zorder=6)

        # Question label
        ax.text(CX, ry + 32, q,
                fontsize=40, color=edge, ha="center", va="top",
                fontweight="bold", zorder=6)

        # Arrow
        ax.text(CX, ry + 106, "↓",
                fontsize=46, color=edge, ha="center", va="top", zorder=6)

        # Answer
        ax.text(CX, ry + 172, ans,
                fontsize=62, color=edge, ha="center", va="top",
                fontweight="bold", zorder=6)

        # Detail
        ax.text(CX, ry + 280, detail,
                fontsize=26, color=GRAY2, ha="center", va="top", zorder=6)

        ry += 494
    # ry = 172 + 3*494 = 1654

    # ── Key rule ──────────────────────────────────────────────────────────────
    _rect(ax, 40, 1676, W - 80, 90, "#00131A", ec=ACCENT, lw=2, zorder=5)
    ax.text(CX, 1698, "Different tools. Different problems.",
            fontsize=30, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 1740, "Most teams waste months on the wrong one.",
            fontsize=24, color=GRAY3, ha="center", va="top", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_6_examples(out: Path) -> Path:
    """Real examples — 4 cards, simplified: scenario + answer only."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    _shorts_tag(ax)

    # ── Header ────────────────────────────────────────────────────────────────
    _rect(ax, 0, 12, W, 136, BG3, zorder=3)
    ax.text(CX, 28, "Real Examples",
            fontsize=46, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 90, "Recognize the pattern.",
            fontsize=28, color=GRAY3, ha="center", va="top", zorder=5)

    # ── Four example cards ────────────────────────────────────────────────────
    examples = [
        (RAG_C, RAGBG, "RAG",
         "Support bot on product docs",
         "RAG — docs change weekly"),
        (FT_C,  FTBG,  "Fine-tune",
         "API must always return valid JSON",
         "Fine-tune — lock in the format"),
        (RAG_C, RAGBG, "RAG",
         "Q&A on latest research papers",
         "RAG — can't retrain daily"),
        (FT_C,  FTBG,  "Fine-tune",
         "Code assistant in your internal style",
         "Fine-tune — behavior change needed"),
    ]

    cy = 166
    card_h = 358
    gap    = 20
    for color, bg, label, scenario, answer in examples:
        _rect(ax, 30, cy, W - 60, card_h, bg, ec=color, lw=2, zorder=5)
        _rect(ax, 30, cy, W - 60, 10, color, zorder=6)

        # Label chip
        _rect(ax, W - 200, cy + 20, 166, 44, BG4, ec=color, lw=1, zorder=7)
        ax.text(W - 117, cy + 36, label,
                fontsize=24, color=color, ha="center", va="top",
                fontweight="bold", zorder=8)

        # Scenario
        ax.text(54, cy + 32, scenario,
                fontsize=28, color=WHITE, ha="left", va="top",
                fontweight="bold", zorder=6)

        # Divider
        _rect(ax, 54, cy + 160, W - 148, 3, color, alpha=0.4, zorder=6)

        # Answer
        ax.text(54, cy + 182, answer,
                fontsize=30, color=color, ha="left", va="top",
                fontweight="bold", zorder=6)

        cy += card_h + gap

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_7_cta(out: Path) -> Path:
    """CTA — clean: title + one-liner + link + subscribe. No recap cards."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=14)
    _accent_bar(ax, y=H - 14, h=14)
    _shorts_tag(ax)

    _rect(ax, 0, 14, W, H - 28, "#040B10", zorder=1)

    # ── Title ─────────────────────────────────────────────────────────────────
    ax.text(CX, 200, "RAG",
            fontsize=130, color=RAG_C, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 400, "vs",
            fontsize=56, color=YELLOW, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 476, "FINE-TUNING",
            fontsize=74, color=FT_C, ha="center", va="top",
            fontweight="bold", zorder=5)

    # ── Divider ───────────────────────────────────────────────────────────────
    _rect(ax, 80, 620, W - 160, 5, ACCENT, zorder=6)

    # ── One-liner ─────────────────────────────────────────────────────────────
    ax.text(CX, 652, "Different tools.",
            fontsize=48, color=GRAY2, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 714, "Different problems.",
            fontsize=48, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)

    # ── Key takeaway ──────────────────────────────────────────────────────────
    _rect(ax, 50, 820, W - 100, 200, "#00131A", ec=ACCENT, lw=2, zorder=5)
    ax.text(CX, 848, "Wrong data → RAG",
            fontsize=34, color=RAG_C, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 900, "Wrong behavior → Fine-tune",
            fontsize=34, color=FT_C, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 956, "Both wrong → do both",
            fontsize=30, color=YELLOW, ha="center", va="top",
            fontweight="bold", zorder=6)

    # ── Channel link ──────────────────────────────────────────────────────────
    ax.text(CX, 1100, "Full breakdown on the channel.",
            fontsize=32, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 1150, "Link above  ↑",
            fontsize=52, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=5)

    # ── Subscribe bar ─────────────────────────────────────────────────────────
    _rect(ax, 40, 1280, W - 80, 110, ACCD, zorder=5)
    ax.text(CX, 1320, "Like + Subscribe",
            fontsize=36, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 1366, "Data & AI with Varath",
            fontsize=26, color=ACCL, ha="center", va="top", zorder=6)

    # ── Comment prompt ────────────────────────────────────────────────────────
    _rect(ax, 50, 1430, W - 100, 72, BG3, ec=GRAY3, lw=1, zorder=5)
    ax.text(CX, 1450, "RAG or fine-tune — which have you shipped?",
            fontsize=26, color=GRAY2, ha="center", va="top", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


# ══════════════════════════════════════════════════════════════════════════════
# PIPELINE
# ══════════════════════════════════════════════════════════════════════════════

SLIDE_RENDERERS = [
    _slide_1_hook,
    _slide_2_two_problems,
    _slide_3_rag,
    _slide_4_finetuning,
    _slide_5_decision,
    _slide_6_examples,
    _slide_7_cta,
]

FADE = 0.20


def build_short() -> Path:
    if not ffmpeg_available():
        raise RuntimeError("ffmpeg not found. Install with: winget install ffmpeg")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    slides_dir = OUTPUT_DIR / "slides"
    audio_dir  = OUTPUT_DIR / "audio"
    tmp_dir    = OUTPUT_DIR / "tmp"
    slides_dir.mkdir(exist_ok=True)
    audio_dir.mkdir(exist_ok=True)
    tmp_dir.mkdir(exist_ok=True)

    console.print(Panel(
        "[bold cyan]Short — RAG vs Fine-Tuning[/bold cyan]\n"
        "[dim]7 slides | ~58s | teal identity | decision framework[/dim]",
        title="[bold]Building Short[/bold]",
        border_style="cyan",
    ))

    # ── P0: Word budget check ────────────────────────────────────────────────
    total_words_pre, est_secs = word_budget_check(NARRATIONS, rate=RATE, target_sec=60.0)
    budget_ok    = total_words_pre <= 130
    budget_color = "green" if budget_ok else "bold yellow"
    budget_warn  = "" if budget_ok else "  ⚠ OVER BUDGET — consider trimming"
    console.print(
        f"  [{budget_color}]Word budget: {total_words_pre} words "
        f"→ ~{est_secs:.0f}s estimated{budget_warn}[/{budget_color}]"
    )

    # Step 1: Render slides
    console.print("\n[bold]Step 1/3  Rendering 7 slides (1080×1920)[/bold]")
    slide_paths = []
    for i, render_fn in enumerate(SLIDE_RENDERERS):
        out = slides_dir / f"slide_{i+1:02d}.png"
        console.print(f"  [dim]Slide {i+1}: {render_fn.__name__}[/dim]", end="")
        render_fn(out)
        slide_paths.append(out)
        console.print("  [green]OK[/green]")

    # Step 2: TTS
    console.print("\n[bold]Step 2/3  TTS — single audio + word boundaries[/bold]")
    combined_audio = audio_dir / "combined.mp3"
    full_narration = ". ".join(NARRATIONS)

    total_dur, boundaries = generate_tts(
        full_narration, combined_audio,
        voice=VOICE, rate=RATE, volume=VOLUME, pitch=PITCH,
    )
    console.print(
        f"  [green]OK Audio: {total_dur:.2f}s  |  {len(boundaries)} word boundaries[/green]  "
        f"({'✓ under 60s' if total_dur <= 60 else f'⚠ {total_dur:.0f}s over 60s'})"
    )

    # Slide timing from word boundaries
    word_counts     = [len(n.split()) for n in NARRATIONS]
    separator_words = 1
    cum_idx, running = [], 0
    for i, wc in enumerate(word_counts):
        cum_idx.append(running)
        running += wc + (separator_words if i < len(word_counts) - 1 else 0)

    slide_starts = []
    for wi in cum_idx:
        if boundaries and wi < len(boundaries):
            slide_starts.append(boundaries[wi]["start"])
        elif boundaries:
            slide_starts.append(boundaries[-1]["start"])
        else:
            slide_starts.append(
                sum(word_counts[:len(slide_starts)]) / sum(word_counts) * total_dur
            )

    durations = []
    for i in range(len(NARRATIONS)):
        d = (slide_starts[i + 1] - slide_starts[i]) if i < len(NARRATIONS) - 1 else (total_dur - slide_starts[i])
        durations.append(max(d, 0.8))

    console.print("  [dim]Slide timing:[/dim]")
    for i, (s, d, n) in enumerate(zip(slide_starts, durations, NARRATIONS)):
        console.print(f"    Slide {i+1}: {s:.2f}s – {s+d:.2f}s  ({d:.2f}s)  {n[:50]}...")

    # Step 3: Build clips + xfade + captions + mux
    console.print("\n[bold]Step 3/3  Assembling with ffmpeg[/bold]")

    clip_paths = []
    for i, (slide, dur) in enumerate(zip(slide_paths, durations)):
        clip = tmp_dir / f"clip_{i+1:02d}.mp4"
        vf = (
            f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
            f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=black,fps=30"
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
            "-an", str(clip),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg clip {i+1} failed:\n{proc.stderr[-600:]}")
        clip_paths.append(clip)
        console.print(f"  [green]OK[/green] Clip {i+1}: {dur:.2f}s")

    # xfade merge
    silent_video = tmp_dir / "silent_video.mp4"
    n = len(clip_paths)
    if n == 1:
        import shutil as _sh
        _sh.copy(clip_paths[0], silent_video)
    else:
        fc_parts, offset, prev_lbl = [], durations[0] - FADE, "[0:v]"
        for j in range(1, n):
            out_lbl = f"[v{j}]" if j < n - 1 else "[outv]"
            fc_parts.append(
                f"{prev_lbl}[{j}:v]xfade=transition=fade"
                f":duration={FADE}:offset={offset:.4f}{out_lbl}"
            )
            offset  += durations[j] - FADE
            prev_lbl = out_lbl
        xfade_cmd = [ffmpeg(), "-y"]
        for cp in clip_paths:
            xfade_cmd += ["-i", str(cp)]
        xfade_cmd += [
            "-filter_complex", ";".join(fc_parts),
            "-map", "[outv]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-pix_fmt", "yuv420p",
            str(silent_video),
        ]
        proc = subprocess.run(xfade_cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"xfade failed:\n{proc.stderr[-800:]}")
        console.print("  [green]OK[/green] Slides merged with crossfade")

    # Burn captions
    console.print("  Burning word-level captions...")
    captions_file   = tmp_dir / "captions.ass"
    captioned_video = tmp_dir / "captioned_video.mp4"
    make_ass_captions(boundaries, total_dur, captions_file, words_per_group=3)
    burn_cmd = [
        ffmpeg(), "-y",
        "-i", str(silent_video),
        "-vf", f"ass={ass_filter_path(captions_file)}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p",
        str(captioned_video),
    ]
    proc = subprocess.run(burn_cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Caption burn failed:\n{proc.stderr[-800:]}")
    console.print("  [green]OK[/green] Captions burned in")

    # Mux audio
    console.print("  Muxing audio...")
    mux_cmd = [
        ffmpeg(), "-y",
        "-i", str(captioned_video),
        "-i", str(combined_audio),
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-map", "0:v", "-map", "1:a",
        "-shortest",
        "-movflags", "+faststart",
        str(OUTPUT_PATH),
    ]
    proc = subprocess.run(mux_cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Mux failed:\n{proc.stderr[-800:]}")

    size_mb = OUTPUT_PATH.stat().st_size / 1e6
    console.print(
        f"\n[bold cyan]Short ready![/bold cyan]  {OUTPUT_PATH.name}  "
        f"({size_mb:.1f} MB)  {total_dur:.1f}s  |  {W}×{H}"
    )

    # ── Auto-generate YouTube SEO metadata ───────────────────────────────────
    console.print("\n[bold]Generating YouTube upload metadata...[/bold]")
    seo_path = generate_seo_metadata(
        video_title  = "RAG vs Fine-Tuning: When to Use Which?",
        narrations   = NARRATIONS,
        output_dir   = OUTPUT_DIR,
        accent_color = ACCENT,
        series_id    = "S1",
        episode      = 1,
        channel      = "Data & AI with Varath",
    )
    console.print(f"  [green]OK[/green] SEO metadata → {seo_path.name}")

    return OUTPUT_PATH


if __name__ == "__main__":
    build_short()
