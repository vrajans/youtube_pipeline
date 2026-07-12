"""
short_context_engineering.py — YouTube Short: "Context Engineering: What Replaced Prompt Engineering"

Title: "You've been writing better prompts. That's not the real problem."
Format: 1080x1920 vertical (native Shorts), ~58 seconds
Format C: Mental Model — consultant analogy to make it click

Run:
    python short_context_engineering.py

Output: output/context_engineering/context_engineering.mp4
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

# ── Output ─────────────────────────────────────────────────────────────────────
OUTPUT_DIR  = Path("output/context_engineering")
OUTPUT_PATH = OUTPUT_DIR / "context_engineering.mp4"

# ── Dimensions ─────────────────────────────────────────────────────────────────

# ── Palette ────────────────────────────────────────────────────────────────────
BG      = "#0A0816"
BG2     = "#110D22"
BG3     = "#1A1535"
BG4     = "#221844"
ACCENT  = "#9C27B0"   # purple — identity colour
ACCD    = "#6A1B9A"
ACCL    = "#CE93D8"
WHITE   = "#FFFFFF"
GRAY1   = "#F3E5F5"
GRAY2   = "#CE93D8"
GRAY3   = "#5A4668"
BLUE    = "#2196F3"
CYAN    = "#00BCD4"
GREEN   = "#4CAF50"
GRENBG  = "#061A06"
ORANGE  = "#FF9800"
YELLOW  = "#FFC107"
RED     = "#EF5350"
REDBG   = "#1C0505"
CODEBG  = "#0A0816"

# ── Voice ──────────────────────────────────────────────────────────────────────
VOICE   = "en-IN-PrabhatNeural"
RATE    = "+15%"      # slightly slower than before for clearer audio
VOLUME  = "+15%"
PITCH   = "-2Hz"

# ──────────────────────────────────────────────────────────────────────────────
# NARRATIONS — rewritten for maximum clarity
# Key design decisions:
#  1. Hook → Real problem → Analogy → Technical term → DE link → Skill → CTA
#  2. "Consultant analogy" on slide 4 makes the abstract concept concrete
#  3. Short sentences with natural pauses for clean TTS output
#  4. ~182 words total → ~60 seconds at voice rate
# ──────────────────────────────────────────────────────────────────────────────
NARRATIONS = [
    # Slide 1 — Hook: the reframe
    "You have been writing better prompts for the AI. "
    "That is not the real problem.",

    # Slide 2 — How an LLM actually works (simple mental model)
    "Here is how every language model works. "
    "It reads what you put in front of it. "
    "It answers. Then it forgets everything. "
    "The quality of the answer depends on what it can SEE, "
    "not how you phrased the question.",

    # Slide 3 — The context window explained plainly
    "What the model sees is called the context window. "
    "It holds your instructions, retrieved documents, examples, "
    "and the conversation history. "
    "Context engineering means designing all of that deliberately "
    "to get better answers.",

    # Slide 4 — The consultant analogy (makes it click)
    "Think of briefing a new consultant. "
    "Prompt engineering: write a sharp question. "
    "Context engineering: give the right documents "
    "and background before you even ask. "
    "The quality of the briefing determines the quality of the answer.",

    # Slide 5 — DE connection: RAG = context engineering
    "Built a RAG system? You are already doing this. "
    "You retrieve documents and inject them for the model to read. "
    "Choosing what goes in, and what stays out, "
    "IS context engineering.",

    # Slide 6 — Context budget management (the advanced skill)
    "The professional skill: context budget management. "
    "More context is not always better. "
    "Irrelevant documents confuse the model and make answers worse. "
    "Include only what the model needs to answer correctly.",

    # Slide 7 — CTA
    "Context engineering: from how do I ask, "
    "to what does the model need to see. "
    "Full breakdown on my channel. Link above.",
]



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
# HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def _txt(ax, text, x, y, size=40, color=WHITE, bold=False, ha="left",
         wrap_px=None, line_h=None, va="top", zorder=5):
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


def _save_slide(fig, path: Path) -> Path:
    import matplotlib.pyplot as plt
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(str(path), dpi=DPI, facecolor=fig.get_facecolor(),
                bbox_inches=None, pad_inches=0)
    plt.close(fig)
    return path


# ══════════════════════════════════════════════════════════════════════════════
# SLIDES  (safe zone y=160 to y=1760, content fills full frame)
# ══════════════════════════════════════════════════════════════════════════════

def _slide_1_hook(out: Path) -> Path:
    """Hook — the problem reframe. Fills the full frame top to bottom."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=14)
    _accent_bar(ax, y=H - 14, h=14)
    _shorts_tag(ax)

    # Top section: the OLD way (red tint zone)
    _rect(ax, 0, 14, W, 740, "#0F050A", zorder=1)

    # Small label at top
    ax.text(CX, 38, "You have been doing this:",
            fontsize=26, color=GRAY3, ha="center", va="top",
            fontweight="bold", zorder=5)

    # "WRITING BETTER PROMPTS"
    ax.text(CX, 100, "WRITING",
            fontsize=108, color=RED, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 226, "BETTER",
            fontsize=108, color=RED, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 352, "PROMPTS.",
            fontsize=96, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Red strikethrough
    _rect(ax, 60, 480, W - 120, 10, RED, zorder=7)

    ax.text(CX, 512, "That is not the real problem.",
            fontsize=40, color=GRAY2, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Divider zone
    _rect(ax, 0, 620, W, 60, "#1A0530", zorder=3)
    ax.text(CX, 635, "Here is what actually determines the answer:",
            fontsize=28, color=ACCL, ha="center", va="top",
            zorder=5)

    # Bottom section: the NEW concept
    _rect(ax, 0, 680, W, 1040, "#100820", zorder=1)

    # Big purple box
    _rect(ax, 50, 710, W - 100, 380, "#1A0530", ec=ACCENT, lw=3, zorder=5)

    ax.text(CX, 748, "CONTEXT",
            fontsize=114, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 878, "ENGINEERING",
            fontsize=76, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 994, "The discipline of curating what the AI can see.",
            fontsize=28, color=GRAY2, ha="center", va="top",
            zorder=6)

    # Three pillars — horizontal rows (3-column layout breaks at this width)
    # Row format: left colour strip + title + description, guaranteed no overflow
    pillars = [
        (BLUE,  "[1] Instructions", "Rules and role for the model."),
        (CYAN,  "[2] Documents",    "Retrieved knowledge it can read."),
        (GREEN, "[3] Examples",     "Patterns guiding its responses."),
    ]
    py = 1124
    for color, title, sub in pillars:
        _rect(ax, 60, py, W - 120, 106, BG3, ec=color, lw=2, zorder=5)
        _rect(ax, 60, py, 10,      106, color, zorder=6)
        ax.text(86, py + 12, title,
                fontsize=28, color=color, ha="left", va="top",
                fontweight="bold", zorder=7)
        ax.text(86, py + 62, sub,
                fontsize=27, color=GRAY2, ha="left", va="top",
                zorder=7)
        py += 120
    # py = 1124 + 3*120 = 1484

    # 2026 badge
    _rect(ax, CX - 90, 1500, 180, 56, "#1A0530", ec=ACCENT, lw=1, zorder=5)
    ax.text(CX, 1512, "2026",
            fontsize=30, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=6)

    # Bottom teaser
    _rect(ax, 60, 1572, W - 120, 130, BG3, ec=ACCENT, lw=1, zorder=5)
    ax.text(CX, 1590, "Coming up: why your pipeline",
            fontsize=27, color=GRAY2, ha="center", va="top",
            zorder=6)
    ax.text(CX, 1636, "IS the context engineer.",
            fontsize=28, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_2_how_llm_works(out: Path) -> Path:
    """How an LLM actually works — simple read-answer-forget model."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    _shorts_tag(ax)

    # Header
    _rect(ax, 0, 12, W, 148, BG3, zorder=3)
    ax.text(CX, 26, "How Every Language Model Works",
            fontsize=36, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 92, "This changes how you think about prompting.",
            fontsize=28, color=GRAY3, ha="center", va="top",
            zorder=5)

    # Three big steps — READ, ANSWER, FORGET
    steps = [
        (BLUE,   "1. READ",    "It reads everything you put\n"
                               "in front of it — all at once."),
        (GREEN,  "2. ANSWER",  "It generates a response based\n"
                               "only on what it just read."),
        (RED,    "3. FORGET",  "It immediately forgets everything.\n"
                               "Next question? Fresh start."),
    ]
    # Each step: 390px tall. 3 * 390 + 2 * 20 = 1210px. Start y=172, end y=1382.
    cy = 172
    for color, title, body in steps:
        _rect(ax, 40, cy, W - 80, 380, BG3, ec=color, lw=2, zorder=5)
        _rect(ax, 40, cy, W - 80, 10, color, zorder=6)   # colour bar at top
        ax.text(CX, cy + 28, title,
                fontsize=58, color=color, ha="center", va="top",
                fontweight="bold", zorder=6)
        for k, line in enumerate(body.split("\n")):
            ax.text(CX, cy + 120 + k * 54, line,
                    fontsize=30, color=GRAY1, ha="center", va="top",
                    zorder=6)
        cy += 400

    # cy is now 172 + 3*400 = 1372
    # Key insight box
    _rect(ax, 40, 1390, W - 80, 200, "#1A0530", ec=ACCENT, lw=3, zorder=5)
    ax.text(CX, 1410, "Answer quality depends on",
            fontsize=30, color=GRAY2, ha="center", va="top",
            zorder=6)
    ax.text(CX, 1460, "what it can SEE.",
            fontsize=50, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 1542, "Not how you phrased the question.",
            fontsize=26, color=GRAY3, ha="center", va="top",
            zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_3_context_window(out: Path) -> Path:
    """The context window — 5 slots filling the full frame."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    _shorts_tag(ax)

    # Header
    ax.text(CX, 20, "The Context Window",
            fontsize=44, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 88, "Everything the model reads RIGHT NOW:",
            fontsize=26, color=GRAY2, ha="center", va="top",
            zorder=5)

    # Outer "window" frame
    _rect(ax, 30, 138, W - 60, 1622, "#0E0822", ec=ACCENT, lw=2, zorder=3)
    ax.text(CX, 148, "[ CONTEXT WINDOW ]",
            fontsize=24, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=5)

    # 5 slots: from y=184 to y=1744, total 1560px
    # 5 * slot_h + 4 * gap = 1560 => slot_h = (1560 - 4*18) / 5 = 297.6 ~ 295px
    slot_h = 293
    gap    = 18
    slots  = [
        (BLUE,   "[1] System Prompt",
                 "Your instructions and rules.",
                 "Tells the model who it is and what to do."),
        (CYAN,   "[2] Retrieved Documents",
                 "Chunks from your RAG pipeline.",
                 "The knowledge it can use to answer."),
        (GREEN,  "[3] Tool Outputs",
                 "Search results, API data, DB queries.",
                 "Real-time information injected here."),
        (ORANGE, "[4] Conversation History",
                 "Previous turns in this session.",
                 "What was said before this message."),
        (GRAY2,  "[5] User Message",
                 "The actual question — just one part.",
                 "Prompt engineering only controls this."),
    ]
    cy = 184
    for color, title, desc1, desc2 in slots:
        _rect(ax, 50, cy, W - 100, slot_h, BG3, ec=color, lw=2, zorder=5)
        _rect(ax, 50, cy, 10, slot_h, color, zorder=6)      # left colour strip
        ax.text(78, cy + 16, title,
                fontsize=32, color=color, ha="left", va="top",
                fontweight="bold", zorder=7)
        ax.text(78, cy + 72, desc1,
                fontsize=26, color=WHITE, ha="left", va="top",
                fontweight="bold", zorder=7)
        ax.text(78, cy + 118, desc2,
                fontsize=26, color=GRAY2, ha="left", va="top",
                zorder=7)
        cy += slot_h + gap

    # cy = 184 + 5*(293+18) = 184 + 1555 = 1739. Channel badge at 1780.
    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_4_analogy(out: Path) -> Path:
    """Consultant analogy — the most important explanatory slide."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    _shorts_tag(ax)

    # Header
    _rect(ax, 0, 12, W, 148, BG3, zorder=3)
    ax.text(CX, 26, "The Analogy That Makes It Click",
            fontsize=36, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 82, "Think of briefing a new consultant.",
            fontsize=26, color=GRAY2, ha="center", va="top",
            zorder=5)

    # Two-column layout: gap widened to 100px so VS badge fits cleanly between columns
    # left: x=20-480  |  VS strip: x=480-580  |  right: x=580-1060
    col_w   = 460
    left_x  = 20
    right_x = 580
    vs_cx   = (left_x + col_w + right_x) // 2   # = 530

    col_h = 880   # columns span y=178 to y=1058

    # LEFT — Prompt Engineering
    _rect(ax, left_x, 178, col_w, col_h, REDBG, ec=RED, lw=2, zorder=5)
    ax.text(left_x + col_w // 2, 196, "PROMPT",
            fontsize=36, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(left_x + col_w // 2, 248, "ENGINEERING",
            fontsize=28, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    _rect(ax, left_x, 300, col_w, 4, RED, alpha=0.5, zorder=6)
    ax.text(left_x + col_w // 2, 318, "The question",
            fontsize=28, color=GRAY2, ha="center", va="top", zorder=6)

    # Consultant question box
    _rect(ax, left_x + 14, 364, col_w - 28, 160, "#2A0505", ec=RED, lw=1, zorder=6)
    for k, line in enumerate(['"What is the best', 'strategy for this', 'client segment?"']):
        ax.text(left_x + col_w // 2, 380 + k * 42, line,
                fontsize=26, color=GRAY1, ha="center", va="top",
                fontstyle="italic", zorder=7)

    for k, item in enumerate(["[X] No background", "[X] No data given",
                               "[X] No examples",  "[X] No context"]):
        ax.text(left_x + col_w // 2, 548 + k * 50, item,
                fontsize=26, color=RED, ha="center", va="top",
                fontweight="bold", zorder=7)

    ax.text(left_x + col_w // 2, 770, "Generic answer.",
            fontsize=28, color="#FF8A80", ha="center", va="top",
            fontweight="bold", zorder=7)
    ax.text(left_x + col_w // 2, 816, "Every time.",
            fontsize=26, color=GRAY3, ha="center", va="top", zorder=7)

    # RIGHT — Context Engineering
    _rect(ax, right_x, 178, col_w, col_h, "#061A06", ec=GREEN, lw=2, zorder=5)
    ax.text(right_x + col_w // 2, 196, "CONTEXT",
            fontsize=36, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(right_x + col_w // 2, 248, "ENGINEERING",
            fontsize=28, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)
    _rect(ax, right_x, 300, col_w, 4, GREEN, alpha=0.5, zorder=6)
    ax.text(right_x + col_w // 2, 318, "The briefing",
            fontsize=28, color=GRAY2, ha="center", va="top", zorder=6)

    # Briefing doc boxes — short labels that stay within col_w
    docs = [
        (CYAN,   "Background doc"),
        (BLUE,   "Last quarter data"),
        (YELLOW, "3 worked examples"),
        (ACCL,   "Output format spec"),
    ]
    dy = 364
    for color, doc in docs:
        _rect(ax, right_x + 12, dy, col_w - 24, 56, BG3, ec=color, lw=1, zorder=6)
        ax.text(right_x + 28, dy + 14, doc,
                fontsize=26, color=color, ha="left", va="top",
                fontweight="bold", zorder=7)
        dy += 66

    ax.text(right_x + col_w // 2, 634, "[+] Then ask.",
            fontsize=26, color=GRAY1, ha="center", va="top",
            fontweight="bold", zorder=7)
    ax.text(right_x + col_w // 2, 770, "Expert answer.",
            fontsize=28, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=7)
    ax.text(right_x + col_w // 2, 816, "Every time.",
            fontsize=26, color="#A5D6A7", ha="center", va="top", zorder=7)

    # VS badge — sits in the 100px strip between columns, no overlap
    _rect(ax, 484, 450, 92, 88, BG4, ec=YELLOW, lw=2, zorder=8)
    ax.text(vs_cx, 494, "VS",
            fontsize=42, color=YELLOW, ha="center", va="center",
            fontweight="bold", zorder=9)

    # Bottom rule
    _rect(ax, 20, 1076, W - 40, 160, "#1A0530", ec=ACCENT, lw=3, zorder=5)
    ax.text(CX, 1094, "The briefing determines the answer.",
            fontsize=30, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 1148, "Design the briefing. Control the output.",
            fontsize=26, color=GRAY2, ha="center", va="top", zorder=6)

    # Practical mapping — 3 rows, left-aligned, safe widths
    mapping_items = [
        (CYAN,   "System prompt",   "= role instructions for the consultant"),
        (CYAN,   "Retrieved docs",  "= the briefing files you hand over"),
        (CYAN,   "Examples",        "= comparable cases to follow"),
    ]
    my = 1258
    for color, label, equiv in mapping_items:
        _rect(ax, 20, my, W - 40, 78, BG3, zorder=5)
        ax.text(46, my + 20, label,
                fontsize=28, color=color, ha="left", va="top",
                fontweight="bold", zorder=6)
        ax.text(320, my + 20, equiv,
                fontsize=27, color=GRAY2, ha="left", va="top", zorder=6)
        my += 92
    # my = 1258 + 3*92 = 1534

    # Takeaway — fills gap before channel badge
    _rect(ax, 20, 1552, W - 40, 120, "#1A0530", ec=ACCENT, lw=2, zorder=5)
    ax.text(CX, 1572, "Prompt engineering changes one line.",
            fontsize=26, color=GRAY2, ha="center", va="top", zorder=6)
    ax.text(CX, 1618, "Context engineering changes everything.",
            fontsize=27, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_5_de_connection(out: Path) -> Path:
    """DEs are already context engineers — RAG = context engineering."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    _shorts_tag(ax)

    # Header
    _rect(ax, 0, 12, W, 148, "#1A0530", zorder=3)
    _rect(ax, 0, 12, W, 148, ACCENT, alpha=0.12, zorder=4)
    ax.text(CX, 26, "Built a RAG System?",
            fontsize=44, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 92, "You are ALREADY a context engineer.",
            fontsize=26, color=GRAY2, ha="center", va="top",
            zorder=5)

    # Four DE decisions that = context engineering decisions
    # 4 items, each 335px, 20px gap → 4*335 + 3*20 = 1400px, start y=178, end y=1578
    items = [
        (CYAN,   "Chunking Strategy",
                 "How you split documents determines",
                 "what fits in each slot of the window."),
        (BLUE,   "Retrieval and Ranking",
                 "Which chunks you inject — and in what",
                 "order — shapes what the model reads first."),
        (GREEN,  "Data Quality",
                 "If your data is wrong, the model",
                 "sees wrong facts and answers wrong."),
        (ORANGE, "Context Filtering",
                 "Deciding what NOT to include is as",
                 "important as what you do include."),
    ]
    cy = 178
    for color, title, line1, line2 in items:
        _rect(ax, 40, cy, W - 80, 325, BG3, ec=color, lw=2, zorder=5)
        _rect(ax, 40, cy, 12, 325, color, zorder=6)
        ax.text(70, cy + 20, title,
                fontsize=36, color=color, ha="left", va="top",
                fontweight="bold", zorder=7)
        ax.text(70, cy + 86, line1,
                fontsize=26, color=GRAY1, ha="left", va="top",
                zorder=7)
        ax.text(70, cy + 130, line2,
                fontsize=26, color=GRAY1, ha="left", va="top",
                zorder=7)
        # "= context engineering" tag
        _rect(ax, 70, cy + 200, W - 150, 60, BG2, ec=color, lw=1, alpha=0.5, zorder=6)
        ax.text(86, cy + 214, "= context engineering",
                fontsize=28, color=color, ha="left", va="top",
                fontweight="bold", zorder=7)
        cy += 345

    # Punchline — cy = 178 + 4*345 = 178 + 1380 = 1558
    # fontsize kept at 28 (not 31) — prevents right-edge clipping on any display
    _rect(ax, 30, 1578, W - 60, 160, "#1A0530", ec=ACCENT, lw=3, zorder=5)
    ax.text(CX, 1596, "Every DE decision shapes what the model sees.",
            fontsize=28, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 1646, "Your pipeline IS the context layer.",
            fontsize=28, color=GRAY2, ha="center", va="top",
            zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_6_budget(out: Path) -> Path:
    """Context budget management — the professional-level skill."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    _shorts_tag(ax)

    # Header
    ax.text(CX, 22, "Context Budget Management",
            fontsize=38, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 84, "The skill most engineers miss.",
            fontsize=26, color=GRAY2, ha="center", va="top",
            zorder=5)

    # Big stat
    _rect(ax, 50, 148, W - 100, 210, "#1A0530", ec=ACCENT, lw=2, zorder=5)
    ax.text(CX, 166, "128,000",
            fontsize=108, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 288, "tokens in the context window",
            fontsize=27, color=GRAY2, ha="center", va="top",
            zorder=6)

    # Myth vs reality boxes
    _rect(ax, 40, 390, W - 80, 120, REDBG, ec=RED, lw=2, zorder=5)
    ax.text(CX, 408, "[!]  Common belief: more context = better answers.",
            fontsize=26, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 454, "Research says: this is WRONG.",
            fontsize=28, color="#FF8A80", ha="center", va="top",
            fontweight="bold", zorder=6)

    # Signal vs noise bars — larger and clearer
    ax.text(CX, 548, "What happens to answer quality:",
            fontsize=28, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)

    bar_x  = 50
    bar_w  = W - 100
    label_w = 180
    inner_x = bar_x + label_w + 10
    inner_w = bar_w - label_w - 10

    # Good — curated context
    _rect(ax, bar_x, 614, bar_w, 100, BG3, zorder=5)
    ax.text(bar_x + 16, 648, "Curated:",
            fontsize=26, color=GREEN, ha="left", va="center",
            fontweight="bold", zorder=6)
    _rect(ax, inner_x, 622, int(inner_w * 0.78), 84, GREEN, zorder=6)
    _rect(ax, inner_x + int(inner_w * 0.78), 622, int(inner_w * 0.22), 84,
          "#2A3A2A", zorder=6)
    ax.text(inner_x + int(inner_w * 0.39), 664, "SIGNAL",
            fontsize=28, color=BG, ha="center", va="center",
            fontweight="bold", zorder=7)
    ax.text(inner_x + int(inner_w * 0.78) + int(inner_w * 0.11), 664, "noise",
            fontsize=22, color=GRAY3, ha="center", va="center",
            zorder=7)
    ax.text(W - 10, 664, "GOOD",
            fontsize=26, color=GREEN, ha="right", va="center",
            fontweight="bold", zorder=7)

    # Bad — stuffed context
    _rect(ax, bar_x, 730, bar_w, 100, BG3, zorder=5)
    ax.text(bar_x + 16, 764, "Stuffed:",
            fontsize=26, color=RED, ha="left", va="center",
            fontweight="bold", zorder=6)
    _rect(ax, inner_x, 738, int(inner_w * 0.22), 84, GREEN, zorder=6)
    _rect(ax, inner_x + int(inner_w * 0.22), 738, int(inner_w * 0.78), 84,
          REDBG, ec=RED, lw=1, zorder=6)
    ax.text(inner_x + int(inner_w * 0.11), 780, "SIG",
            fontsize=22, color=BG, ha="center", va="center",
            fontweight="bold", zorder=7)
    ax.text(inner_x + int(inner_w * 0.22) + int(inner_w * 0.39), 780, "NOISE",
            fontsize=28, color=RED, ha="center", va="center",
            fontweight="bold", zorder=7)
    ax.text(W - 10, 780, "BAD",
            fontsize=26, color=RED, ha="right", va="center",
            fontweight="bold", zorder=7)

    # Why noise is bad
    _rect(ax, 40, 862, W - 80, 130, "#1A0530", ec=ACCENT, lw=2, zorder=5)
    ax.text(CX, 882, "Irrelevant content confuses the model.",
            fontsize=28, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 930, "More is not better. Relevant is better.",
            fontsize=26, color=GRAY2, ha="center", va="top",
            zorder=6)

    # Three rules
    ax.text(CX, 1022, "The three rules:",
            fontsize=30, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Rule text max chars at fontsize=27, starting x=130: (W-130-60)/15 ≈ 59 chars safe
    rules = [
        (CYAN,   "[1]", "Include only what THIS question needs."),
        (YELLOW, "[2]", "Remove noisy chunks — even correct ones."),
        (GREEN,  "[3]", "Order matters: most critical context FIRST."),
    ]
    ry = 1080
    for color, num, text in rules:
        _rect(ax, 40, ry, W - 80, 90, BG3, ec=color, lw=1, zorder=5)
        ax.text(66, ry + 24, num,
                fontsize=28, color=color, ha="left", va="top",
                fontweight="bold", zorder=6)
        ax.text(130, ry + 24, text,
                fontsize=27, color=GRAY1, ha="left", va="top",
                zorder=6)
        ry += 104

    # ry = 1080 + 3*104 = 1392. Remaining to channel badge: 1780-1392 = 388px
    # Interview callout — taller box, wider internal margins for clean layout
    _rect(ax, 40, 1408, W - 80, 240, BG4, ec=YELLOW, lw=2, zorder=5)
    ax.text(CX, 1426, "Interview question:",
            fontsize=26, color=YELLOW, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 1472,
            '"How do you improve LLM output quality?"',
            fontsize=27, color=GRAY1, ha="center", va="top",
            fontstyle="italic", zorder=6)
    ax.text(CX, 1526,
            "Context engineering is the senior answer.",
            fontsize=28, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 1574,
            "Not: switch to a better model.",
            fontsize=26, color=GRAY3, ha="center", va="top",
            zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_7_cta(out: Path) -> Path:
    """CTA — full-frame layout, content spread y=180 to y=1750."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=14)
    _accent_bar(ax, y=H - 14, h=14)
    _shorts_tag(ax)

    _rect(ax, 0, 14, W, H - 28, "#0E0522", zorder=1)

    # ── Top: concept name ──────────────────────────────────────────────
    ax.text(CX, 180, "CONTEXT",
            fontsize=124, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 355, "ENGINEERING",
            fontsize=78, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=5)

    _rect(ax, 80, 482, W - 160, 7, ACCENT, zorder=6)

    # ── The one-liner definition ───────────────────────────────────────
    ax.text(CX, 516, "From how do I ask",
            fontsize=36, color=GRAY2, ha="center", va="top",
            zorder=5)
    ax.text(CX, 570, "to what does it need to SEE.",
            fontsize=36, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)

    # ── Three-concept recap — fills the middle section ─────────────────
    _rect(ax, 40, 658, W - 80, 30, ACCENT, alpha=0.3, zorder=4)
    ax.text(CX, 660, "What you learned in this Short:",
            fontsize=26, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=5)

    recap = [
        (BLUE,   "[1] Context Window",
                 "Everything the model reads right now."),
        (CYAN,   "[2] Context Budget",
                 "Include only what it needs. Curation beats accumulation."),
        (GREEN,  "[3] Context Engineering",
                 "Design the full window. Your pipeline is the answer."),
    ]
    ry = 708
    for color, title, desc in recap:
        _rect(ax, 40, ry, W - 80, 170, BG3, ec=color, lw=2, zorder=5)
        _rect(ax, 40, ry, 10, 170, color, zorder=6)
        ax.text(66, ry + 18, title,
                fontsize=30, color=color, ha="left", va="top",
                fontweight="bold", zorder=7)
        ax.text(66, ry + 72, desc,
                fontsize=28, color=GRAY1, ha="left", va="top",
                zorder=7)
        ry += 186

    # ry = 708 + 3*186 = 1266
    # ── Channel pointer ────────────────────────────────────────────────
    _rect(ax, 40, 1294, W - 80, 240, "#1A0530", ec=ACCENT, lw=2, zorder=5)
    ax.text(CX, 1314, "Full breakdown on my channel:",
            fontsize=28, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    topics = [
        "RAG pipeline   |   Chunking strategies",
        "Context budget   |   LLM eval techniques",
    ]
    for k, t in enumerate(topics):
        ax.text(CX, 1370 + k * 46, t,
                fontsize=28, color=GRAY1, ha="center", va="top",
                zorder=6)

    ax.text(CX, 1484, "Link above  ^",
            fontsize=44, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=6)

    # ── Subscribe bar ──────────────────────────────────────────────────
    _rect(ax, 40, 1580, W - 80, 110, ACCD, zorder=5)
    ax.text(CX, 1622, "Like + Subscribe  --  Data & AI with Varath",
            fontsize=26, color=WHITE, ha="center", va="center",
            fontweight="bold", zorder=6)

    # ── Bottom comment prompt ──────────────────────────────────────────
    _rect(ax, 40, 1712, W - 80, 60, BG3, zorder=5)
    ax.text(CX, 1728, "Comment: Did your team use prompt or context engineering?",
            fontsize=22, color=GRAY2, ha="center", va="top",
            zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


# ══════════════════════════════════════════════════════════════════════════════
# PIPELINE

# ══════════════════════════════════════════════════════════════════════════════
# PIPELINE
# ══════════════════════════════════════════════════════════════════════════════

SLIDE_RENDERERS = [
    _slide_1_hook,
    _slide_2_how_llm_works,
    _slide_3_context_window,
    _slide_4_analogy,
    _slide_5_de_connection,
    _slide_6_budget,
    _slide_7_cta,
]

# ══════════════════════════════════════════════════════════════════════════════
# BUILD  — delegates to shared engine (pipeline/build_engine.py)
# ══════════════════════════════════════════════════════════════════════════════

def build_short() -> Path:
    cfg = ShortConfig(
        title       = 'Context Engineering: The Skill That Separates Good and Great AI Apps',
        output_dir  = OUTPUT_DIR,
        narrations  = NARRATIONS,
        slides      = SLIDE_RENDERERS,
        accent      = ACCENT,
        series_id   = 'S1',
        episode     = 3,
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
