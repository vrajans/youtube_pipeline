"""
short_de_fuel_llm.py
Title : "No Data Engineers. No ChatGPT."
Angle : Counter-narrative — DEs built the pipelines that feed every LLM.
        Teaches real facts most viewers don't know.
Format: 1080x1920 vertical (native Shorts), ~58 seconds

Run:
    python short_de_fuel_llm.py

Output: output/de_fuel_llm/de_fuel_llm.mp4
"""

from __future__ import annotations

import subprocess
import textwrap as tw
from pathlib import Path

from rich.console import Console
from rich.panel import Panel

from pipeline.build_engine import ShortConfig, build_short as build_short_engine
from pipeline.render_utils import (
    make_fig as _make_fig,
    save_slide as _save_slide,
    draw_rect as _rect,
    accent_bar as _accent_bar,
    shorts_tag as _shorts_tag,
    channel_badge as _channel_badge,
    W, H, DPI, CX,
)

console = Console()

# ── Output ──────────────────────────────────────────────────────────────────
OUTPUT_DIR  = Path("output/de_fuel_llm")
OUTPUT_PATH = OUTPUT_DIR / "de_fuel_llm.mp4"

# ── Dimensions ───────────────────────────────────────────────────────────────

# ── Palette ──────────────────────────────────────────────────────────────────
BG     = "#050A14"
BG2    = "#0D1B2A"
BG3    = "#152236"
ACCENT = "#2196F3"
ACCD   = "#1565C0"
ACCL   = "#64B5F6"
WHITE  = "#FFFFFF"
GRAY1  = "#E3F2FD"
GRAY2  = "#90CAF9"
GRAY3  = "#4A6680"
YELLOW = "#FFC107"
ORANGE = "#FF8F00"
GREEN  = "#4CAF50"
GRENBG = "#061206"
RED    = "#EF5350"
CODEBG = "#07101C"
PURPLE = "#CE93D8"
PURPBG = "#1A0A2E"

# ── Voice ────────────────────────────────────────────────────────────────────
VOICE  = "en-IN-PrabhatNeural"
RATE   = "+20%"
VOLUME = "+15%"
PITCH  = "-2Hz"


# ── Palette-bound rendering wrappers ─────────────────────────────────────────
# Slide functions call these with no colour args; the wrappers bind
# this script's ACCENT / ACCL automatically.

def _accent_bar(ax, y=0, h=14):
    _rect(ax, 0, y, W, h, ACCENT, zorder=10)

def _shorts_tag(ax, y=80):
    ax.text(W - 16, y, "#Shorts",
            fontsize=20, color=ACCL, ha="right", va="top",
            fontweight="bold", alpha=0.7, zorder=10)

def _channel_badge(ax):
    ax.text(W - 20, H - 28, "Data & AI with Varath",
            fontsize=20, color=ACCL, ha="right", va="bottom",
            fontweight="bold", alpha=0.8, zorder=10)


# ══════════════════════════════════════════════════════════════════════════════
# SCRIPT
# Each line is the narration for one slide. Be specific. Teach something real.
# ══════════════════════════════════════════════════════════════════════════════
NARRATIONS = [
    # Slide 1 — Hook  [20w]
    "ChatGPT didn't train itself. "
    "Someone built pipelines feeding ten trillion tokens to the GPU. "
    "That person is a data engineer.",

    # Slide 2 — Scale  [15w]
    "GPT-4 consumed ten trillion tokens. "
    "Data engineers crawled, deduplicated, scored, and packed every training batch.",

    # Slide 3 — Dedup problem  [20w]
    "Same article five hundred times — the model memorises it. "
    "Data engineers fix this with MinHash across fifty billion documents.",

    # Slide 4 — Quality filtering  [18w]
    "Every document gets scored. "
    "Spam, noise, boilerplate — dropped. "
    "The quality classifier's training data? Curated by data engineers.",

    # Slide 5 — RAG is live DE  [17w]
    "Every RAG pipeline is a live data engineering system. "
    "Chunk, embed, index, sync. That is your work.",

    # Slide 6 — Punchline  [19w]
    "GPUs get the headlines. "
    "Data engineers provide the fuel. "
    "Without clean data, every model is garbage in, garbage out.",

    # Slide 7 — CTA  [18w]
    "You are not just building pipelines. "
    "You are building the foundation every AI runs on. "
    "Follow for more.",
]


# ══════════════════════════════════════════════════════════════════════════════
# SHARED DRAWING HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def _txt(ax, text, x, y, size=38, color=WHITE, bold=False,
         ha="left", va="top", wrap_px=None, line_h=None, zorder=5):
    if not text:
        return y
    lh     = line_h or size * 1.5
    weight = "bold" if bold else "normal"
    if wrap_px:
        ppc   = size * (0.70 if bold else 0.60)
        chars = max(8, int(wrap_px * 0.88 / ppc))
        lines = tw.wrap(str(text), width=chars) or [str(text)]
    else:
        lines = [str(text)]
    for i, line in enumerate(lines):
        ax.text(x, y + i * lh, line, fontsize=size, color=color,
                fontweight=weight, ha=ha, va=va, zorder=zorder, clip_on=False)
    return y + len(lines) * lh


def _top_bar(ax, color=ACCENT, h=14):
    _rect(ax, 0, 0, W, h, color, zorder=10)
    # #Shorts tucked inside bar — never overlaps content
    ax.text(W - 14, 2, "#Shorts", fontsize=19, color=BG,
            ha="right", va="top", fontweight="bold", zorder=11)


def _bot_bar(ax, color=ACCENT, h=14):
    _rect(ax, 0, H - h, W, h, color, zorder=10)


def _section_header(ax, y, label, bg_color, text_color=WHITE):
    """Full-width section label strip."""
    _rect(ax, 0, y, W, 66, bg_color, zorder=5)
    ax.text(CX, y + 4, label, fontsize=36, color=text_color,
            ha="center", va="top", fontweight="bold", zorder=6)
    return y + 66


def _flow_node(ax, x, y, w, h, label, sublabel="",
               bg=BG3, border=ACCENT, lsize=32, ssize=24):
    """Rounded-ish box for flow diagrams."""
    _rect(ax, x, y, w, h, bg, ec=border, lw=2, zorder=5)
    mid = y + h // 2
    if sublabel:
        ax.text(x + w // 2, mid - 18, label,
                fontsize=lsize, color=WHITE, ha="center", va="center",
                fontweight="bold", zorder=6)
        ax.text(x + w // 2, mid + 20, sublabel,
                fontsize=ssize, color=GRAY2, ha="center", va="center",
                zorder=6)
    else:
        ax.text(x + w // 2, mid, label,
                fontsize=lsize, color=WHITE, ha="center", va="center",
                fontweight="bold", zorder=6)


def _arrow(ax, x1, y, x2, color=ACCENT):
    ax.annotate("", xy=(x2, y), xytext=(x1, y),
                arrowprops=dict(arrowstyle="->", color=color, lw=2.5),
                zorder=6)


def _code_block(ax, lines, x, y, w, font_size=26, line_h=None):
    lh    = line_h or int(font_size * 1.55)
    pad_x = 18
    pad_y = 16
    box_h = len(lines) * lh + pad_y * 2
    _rect(ax, x, y, w, box_h, CODEBG, ec=GRAY3, lw=1, zorder=5)
    _rect(ax, x, y, 5, box_h, ACCENT, zorder=6)
    cy = y + pad_y
    for raw in lines:
        if raw.startswith("#c:"):
            col, txt = GRAY3,  raw[3:]
        elif raw.startswith("#k:"):
            col, txt = ACCL,   raw[3:]
        elif raw.startswith("#s:"):
            col, txt = GREEN,  raw[3:]
        elif raw.startswith("#h:"):
            col, txt = YELLOW, raw[3:]
            _rect(ax, x + 5, cy - 3, w - 5, lh, "#1A2500", zorder=5)
        elif raw.startswith("#p:"):
            col, txt = PURPLE, raw[3:]
        else:
            col, txt = WHITE,  raw
        ax.text(x + pad_x + 5, cy, txt, fontsize=font_size, color=col,
                ha="left", va="top", fontfamily="monospace", zorder=7)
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
# Content zone: y = 160 → 1760  (safe from YouTube UI overlays)
# ══════════════════════════════════════════════════════════════════════════════

def _slide_1_hook(out: Path) -> Path:
    """Counter-narrative statement — big, quotable, slightly provocative."""
    fig, ax = _make_fig(BG)
    _top_bar(ax)
    _bot_bar(ax)

    # Subtle grid texture (horizontal lines)
    for gy in range(200, 1750, 120):
        _rect(ax, 0, gy, W, 1, "#0D1B2A", zorder=2)

    # Top label
    _rect(ax, 200, 170, W - 400, 56, PURPBG, ec=PURPLE, lw=1, zorder=5)
    ax.text(CX, 172, "THE TRUTH NOBODY SAYS",
            fontsize=28, color=PURPLE, ha="center", va="top",
            fontweight="bold", zorder=6)

    # Main statement — three stacked lines
    cy = 310
    ax.text(CX, cy,       "NO DATA",
            fontsize=108, color=GRAY2, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, cy + 155, "ENGINEERS.",
            fontsize=108, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=5)

    _rect(ax, 80, cy + 316, W - 160, 7, YELLOW, zorder=6)

    ax.text(CX, cy + 360, "NO CHATGPT.",
            fontsize=90, color=YELLOW, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Supporting context box — fills lower half
    _rect(ax, 60, 980, W - 120, 680, BG2, ec=BG3, lw=1, zorder=4)

    ax.text(CX, 1010,
            "ChatGPT didn't train itself.",
            fontsize=42, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)

    ax.text(CX, 1075,
            "Someone built the pipelines that cleaned",
            fontsize=34, color=GRAY2, ha="center", va="top", zorder=5)
    ax.text(CX, 1118,
            "and delivered 10 trillion tokens",
            fontsize=34, color=GRAY2, ha="center", va="top", zorder=5)
    ax.text(CX, 1161,
            "to the GPU cluster.",
            fontsize=34, color=GRAY2, ha="center", va="top", zorder=5)

    _rect(ax, 160, 1260, W - 320, 3, ACCENT, zorder=6)

    ax.text(CX, 1283, "That person is a",
            fontsize=38, color=GRAY1, ha="center", va="top", zorder=5)
    ax.text(CX, 1345, "DATA ENGINEER.",
            fontsize=58, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Stats strip at bottom of box
    _rect(ax, 60, 1500, W - 120, 140, BG3, zorder=5)
    for xi, (stat, label) in enumerate([
        ("10T", "tokens"),
        ("50B", "docs deduped"),
        ("100%", "DE work"),
    ]):
        cx_i = 180 + xi * 360
        ax.text(cx_i, 1520, stat,  fontsize=48, color=YELLOW,
                ha="center", va="top", fontweight="bold", zorder=6)
        ax.text(cx_i, 1576, label, fontsize=26, color=GRAY2,
                ha="center", va="top", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_2_scale(out: Path) -> Path:
    """What 10 trillion tokens actually means — makes it concrete."""
    fig, ax = _make_fig(BG)
    _top_bar(ax)
    _bot_bar(ax)

    _section_header(ax, 160, "THE SCALE OF LLM TRAINING DATA", BG2, ACCL)

    # Central wow number
    cy = 266
    _rect(ax, 60, cy, W - 120, 220, PURPBG, ec=PURPLE, lw=2, zorder=5)
    ax.text(CX, cy + 14, "10,000,000,000,000",
            fontsize=50, color=PURPLE, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy + 76, "tokens",
            fontsize=44, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy + 134, "fed into GPT-4 training",
            fontsize=30, color=GRAY2, ha="center", va="top", zorder=6)

    # What that pipeline involves — 4 stages
    stages = [
        (ACCENT,  "[1] Crawl",       "Web crawl: Common Crawl,\nBooks3, GitHub, arXiv"),
        (ORANGE,  "[2] Filter",      "Remove adult content,\nprivate data, low-quality HTML"),
        (YELLOW,  "[3] Deduplicate", "MinHash across 50B docs\nRemove near-duplicates"),
        (GREEN,   "[4] Tokenise",    "BPE tokeniser, pack into\nfixed-length training batches"),
    ]
    cy2 = 530
    for color, title, body in stages:
        _rect(ax, 60, cy2, W - 120, 220, BG2, ec=color, lw=2, zorder=5)
        _rect(ax, 60, cy2, 8, 220, color, zorder=6)
        ax.text(88, cy2 + 16, title,
                fontsize=40, color=color, ha="left", va="top",
                fontweight="bold", zorder=6)
        for j, line in enumerate(body.split("\n")):
            ax.text(88, cy2 + 76 + j * 44, line,
                    fontsize=30, color=GRAY1, ha="left", va="top", zorder=6)
        cy2 += 238

    # Footer insight
    _rect(ax, 60, cy2 + 10, W - 120, 110, BG3, zorder=5)
    ax.text(CX, cy2 + 24,
            "Every step above is a data engineering problem.",
            fontsize=32, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy2 + 72,
            "Not an ML problem. A pipeline problem.",
            fontsize=30, color=YELLOW, ha="center", va="top",
            fontweight="bold", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_3_dedup(out: Path) -> Path:
    """The dedup problem — teaches MinHash, explains why it matters."""
    fig, ax = _make_fig(BG)
    _top_bar(ax)
    _bot_bar(ax)

    _section_header(ax, 160, "THE DEDUPLICATION PROBLEM", BG2, YELLOW)

    # Problem statement
    cy = 250
    _rect(ax, 60, cy, W - 120, 200, "#1A0A00", ec=ORANGE, lw=2, zorder=5)
    ax.text(CX, cy + 12,
            "Same article. 500 times in training data.",
            fontsize=34, color=ORANGE, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy + 68, "What happens?",
            fontsize=32, color=WHITE, ha="center", va="top", zorder=6)
    ax.text(CX, cy + 112,
            "The model memorises it verbatim.",
            fontsize=34, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy + 160,
            "Ask the right question — it recites it word for word.",
            fontsize=26, color=GRAY2, ha="center", va="top", zorder=6)

    # The fix: MinHash
    cy2 = cy + 220
    _rect(ax, 60, cy2, W - 120, 80, BG3, zorder=5)
    ax.text(CX, cy2 + 10, "The fix: MinHash Locality-Sensitive Hashing",
            fontsize=34, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy2 + 54, "A distributed systems technique — not AI.",
            fontsize=28, color=GRAY2, ha="center", va="top", zorder=6)

    # How MinHash works — simple code illustration
    cy3 = cy2 + 100
    code = [
        "#c:# MinHash: estimate doc similarity without reading both docs",
        "#k:def minhash_signature(tokens: list[str], n_hashes=128):",
        "    #c:# Apply 128 different hash functions",
        "    return [",
        "#h:        min(hash_fn(t) for t in tokens)   # keep minimum",
        "        for hash_fn in HASH_FUNCTIONS",
        "    ]",
        "",
        "#c:# Two docs are near-duplicates if their signatures match",
        "#k:def is_near_duplicate(sig_a, sig_b, threshold=0.8):",
        "#h:    similarity = sum(a==b for a,b in zip(sig_a,sig_b)) / len(sig_a)",
        "    return similarity > threshold",
    ]
    cy4 = _code_block(ax, code, 60, cy3, W - 120, font_size=24, line_h=40)

    # Scale callout
    _rect(ax, 60, cy4 + 16, W - 120, 100, BG3, ec=YELLOW, lw=1, zorder=5)
    ax.text(CX, cy4 + 28,
            "Applied across 50 billion documents.",
            fontsize=34, color=YELLOW, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy4 + 76,
            "This runs on a Spark cluster. Built by a DE.",
            fontsize=28, color=GRAY2, ha="center", va="top", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_4_quality(out: Path) -> Path:
    """Quality filtering — teaches that the filter was trained on DE-curated data."""
    fig, ax = _make_fig(BG)
    _top_bar(ax)
    _bot_bar(ax)

    _section_header(ax, 160, "QUALITY FILTERING — THE HIDDEN LAYER", BG2, GREEN)

    # Concept
    cy = 250
    ax.text(CX, cy,
            "Not all text is equal.",
            fontsize=50, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, cy + 74,
            "You need a filter that can tell the difference between",
            fontsize=30, color=GRAY2, ha="center", va="top", zorder=5)
    ax.text(CX, cy + 114,
            "a Wikipedia article and a spam page.",
            fontsize=30, color=GRAY2, ha="center", va="top", zorder=5)

    # The pipeline
    cy2 = cy + 180
    steps = [
        (ACCENT, "Step 1", "Train a small fast classifier\non human-labelled examples"),
        (YELLOW, "Step 2", "Run it over every document\nin the training corpus"),
        (GREEN,  "Step 3", "Drop anything below the\nquality threshold"),
        (ORANGE, "Step 4", "Adjust ratios — mix web, books,\ncode, academic text carefully"),
    ]
    for color, step, body in steps:
        _rect(ax, 60, cy2, W - 120, 160, BG2, ec=color, lw=2, zorder=5)
        ax.text(90, cy2 + 14, step,
                fontsize=32, color=color, ha="left", va="top",
                fontweight="bold", zorder=6)
        for j, line in enumerate(body.split("\n")):
            ax.text(90, cy2 + 62 + j * 38, line,
                    fontsize=28, color=GRAY1, ha="left", va="top", zorder=6)
        cy2 += 176

    # The twist — the DE connection
    _rect(ax, 60, cy2 + 10, W - 120, 140, GRENBG, ec=GREEN, lw=2, zorder=5)
    ax.text(CX, cy2 + 24,
            "The human-labelled training data",
            fontsize=32, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy2 + 68,
            "for that quality classifier?",
            fontsize=32, color=WHITE, ha="center", va="top", zorder=6)
    ax.text(CX, cy2 + 108,
            "Curated by data engineers.",
            fontsize=36, color=YELLOW, ha="center", va="top",
            fontweight="bold", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_5_rag(out: Path) -> Path:
    """RAG = live data engineering — connects training to everyday work."""
    fig, ax = _make_fig(BG)
    _top_bar(ax)
    _bot_bar(ax)

    _section_header(ax, 160, "RAG IN PRODUCTION = LIVE DE WORK", BG2, ACCL)

    # Intro
    cy = 250
    ax.text(CX, cy,
            "Every RAG pipeline is a data pipeline.",
            fontsize=40, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, cy + 60,
            "The same skills. Different destination.",
            fontsize=32, color=GRAY2, ha="center", va="top", zorder=5)

    # Pipeline flow — vertical boxes with arrows
    cy2 = cy + 140
    nodes = [
        (ACCENT,  "CHUNK",   "Split documents into\n500-token passages"),
        (PURPLE,  "EMBED",   "Run embedding model\n(text -> 1536-dim vector)"),
        (ORANGE,  "INDEX",   "Upsert to vector store\n(pgvector / Pinecone)"),
        (GREEN,   "SYNC",    "Keep index fresh as\nsource data changes"),
        (YELLOW,  "RETRIEVE","At query time: ANN search\nTop-k most relevant chunks"),
    ]
    for color, title, body in nodes:
        _rect(ax, 80, cy2, W - 160, 168, BG2, ec=color, lw=2, zorder=5)
        _rect(ax, 80, cy2, 8, 168, color, zorder=6)
        ax.text(108, cy2 + 14, title,
                fontsize=38, color=color, ha="left", va="top",
                fontweight="bold", zorder=6)
        for j, line in enumerate(body.split("\n")):
            ax.text(108, cy2 + 68 + j * 40, line,
                    fontsize=28, color=GRAY1, ha="left", va="top", zorder=6)
        # Arrow to next
        if title != "RETRIEVE":
            ax.text(CX, cy2 + 168 + 4, "v",
                    fontsize=22, color=color, ha="center", va="top",
                    fontweight="bold", zorder=6)
        cy2 += 190

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_6_punchline(out: Path) -> Path:
    """The punchline — quotable, shareable, leaves a new identity."""
    fig, ax = _make_fig(BG)
    _top_bar(ax)
    _bot_bar(ax)

    # Background fill — dark with subtle depth
    _rect(ax, 0, 0, W, H, "#03080F", zorder=1)
    _rect(ax, 0, 0, W, H // 2, "#060D18", zorder=2)

    cy = 320

    # Contrast pair — what gets credit vs what does the work
    _rect(ax, 60, cy, W - 120, 240, BG2, ec=GRAY3, lw=1, zorder=5)
    ax.text(CX, cy + 16,
            "GPUs get the headlines.",
            fontsize=48, color=GRAY2, ha="center", va="top",
            fontweight="bold", zorder=6)
    _rect(ax, 160, cy + 100, W - 320, 3, GRAY3, zorder=6)
    ax.text(CX, cy + 120,
            "Data engineers",
            fontsize=42, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy + 178,
            "provide the fuel.",
            fontsize=48, color=YELLOW, ha="center", va="top",
            fontweight="bold", zorder=6)

    # GIGO line
    cy2 = cy + 280
    _rect(ax, 60, cy2, W - 120, 190, "#1A0A00", ec=RED, lw=2, zorder=5)
    ax.text(CX, cy2 + 14,
            "Without clean, deduplicated,",
            fontsize=34, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy2 + 58,
            "correctly-proportioned training data —",
            fontsize=34, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy2 + 120,
            "every model is",
            fontsize=38, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy2 + 168,
            '"garbage in, garbage out."',
            fontsize=38, color=RED, ha="center", va="top",
            fontweight="bold", fontstyle="italic", zorder=6)

    # Identity reframe
    cy3 = cy2 + 220
    _rect(ax, 60, cy3, W - 120, 190, PURPBG, ec=PURPLE, lw=2, zorder=5)
    ax.text(CX, cy3 + 14,
            "You are not just building pipelines.",
            fontsize=34, color=PURPLE, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy3 + 62,
            "You are building the foundation",
            fontsize=32, color=WHITE, ha="center", va="top", zorder=6)
    ax.text(CX, cy3 + 106,
            "that every AI model runs on.",
            fontsize=32, color=WHITE, ha="center", va="top", zorder=6)
    ax.text(CX, cy3 + 154,
            "That is not a support role. That is the job.",
            fontsize=28, color=GRAY2, ha="center", va="top", zorder=6)

    # Divider
    _rect(ax, 160, cy3 + 360, W - 320, 4, ACCENT, zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_7_cta(out: Path) -> Path:
    """CTA — identity + subscribe."""
    fig, ax = _make_fig(BG)
    _top_bar(ax)
    _bot_bar(ax)

    cy = 370

    # Identity statement — leaves viewer with something to share
    ax.text(CX, cy,
            "You are not a",
            fontsize=52, color=GRAY2, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, cy + 75,
            '"pipeline builder."',
            fontsize=52, color=GRAY2, ha="center", va="top",
            fontweight="bold", fontstyle="italic", zorder=5)

    _rect(ax, 80, cy + 170, W - 160, 6, ACCENT, zorder=6)

    ax.text(CX, cy + 200,
            "You are the person who",
            fontsize=48, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, cy + 268,
            "feeds the AI.",
            fontsize=72, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Channel pointer
    _rect(ax, 60, cy + 400, W - 120, 140, BG3, ec=ACCENT, lw=2, zorder=5)
    ax.text(CX, cy + 418,
            "Full breakdown on my channel",
            fontsize=36, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy + 468,
            "How DEs contribute to LLM training",
            fontsize=28, color=GRAY2, ha="center", va="top", zorder=6)
    ax.text(CX, cy + 512,
            "Link above  ^",
            fontsize=32, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=6)

    # Subscribe bar
    _rect(ax, 60, cy + 580, W - 120, 100, ACCD, zorder=5)
    ax.text(CX, cy + 630,
            "Like + Subscribe  —  Weekly Data & AI",
            fontsize=30, color=WHITE, ha="center", va="center",
            fontweight="bold", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


# ══════════════════════════════════════════════════════════════════════════════
# MAIN PIPELINE
# ══════════════════════════════════════════════════════════════════════════════

SLIDE_RENDERERS = [
    _slide_1_hook,
    _slide_2_scale,
    _slide_3_dedup,
    _slide_4_quality,
    _slide_5_rag,
    _slide_6_punchline,
    _slide_7_cta,
]

# ══════════════════════════════════════════════════════════════════════════════
# BUILD  — delegates to shared engine (pipeline/build_engine.py)
# ══════════════════════════════════════════════════════════════════════════════

def build_short() -> Path:
    cfg = ShortConfig(
        title       = 'Data Engineers Are the Fuel for Every LLM in Production',
        output_dir  = OUTPUT_DIR,
        narrations  = NARRATIONS,
        slides      = SLIDE_RENDERERS,
        accent      = ACCENT,
        series_id   = 'S1',
        episode     = 4,
        channel     = "Data & AI with Varath",
        voice       = VOICE,
        rate        = RATE,
        volume      = VOLUME,
        pitch       = PITCH,
        ken_burns   = True,
        sfx         = True,
        captions    = True,
        seo         = True,
        zoom_amount = 0.06,
    )
    return build_short_engine(cfg)


if __name__ == "__main__":
    build_short()
