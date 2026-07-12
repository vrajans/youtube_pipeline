"""
short_rag_failures.py — "3 RAG Failures Every Data Engineer Makes in Production"

Series : S1, Episode 2
Format : 1080x1920 vertical, ~57 seconds
Colour : Deep Orange (#FF7043) — production danger signal
Words  : ~123 under 130w budget

Run:
    python short_rag_failures.py

Output: output/rag_failures/rag_failures.mp4
"""
from __future__ import annotations

from pathlib import Path

from pipeline.build_engine import ShortConfig, build_short as build_short_engine
from pipeline.render_utils import (
    make_fig as _make_fig,
    save_slide as _save_slide,
    draw_rect as _rect,
    accent_bar as _accent_bar,
    shorts_tag as _shorts_tag,
    channel_badge as _channel_badge,
    failure_header as _failure_header,
    W, H, DPI, CX,
)
from pipeline.progress_utils import series_badge

# ── Output ─────────────────────────────────────────────────────────────────────
OUTPUT_DIR = Path("output/rag_failures")

# ── Palette — Deep Orange (production / danger) ────────────────────────────────
BG      = "#05080E"
BG2     = "#100A06"
BG3     = "#1A0F08"
BG4     = "#251208"
ACCENT  = "#FF7043"   # Deep Orange
ACCD    = "#BF360C"   # dark
ACCL    = "#FFCCBC"   # light
WHITE   = "#FFFFFF"
GRAY1   = "#FFF3E0"   # warm white
GRAY2   = "#BCAAA4"   # warm gray
GRAY3   = "#5D4037"   # brown-gray
RED     = "#EF5350"
REDBG   = "#1C0505"
GREEN   = "#66BB6A"
GREENBG = "#051A05"
YELLOW  = "#FFC107"

# ── Voice ───────────────────────────────────────────────────────────────────────
VOICE  = "en-IN-PrabhatNeural"
RATE   = "+12%"
VOLUME = "+15%"
PITCH  = "-2Hz"

# ── Narrations — 123 words, ~57s at +12% rate ───────────────────────────────────
NARRATIONS = [
    # Slide 1 — Hook
    "Your RAG chatbot passes every test in dev. "
    "Then it hits production. And it fails.",

    # Slide 2 — Failure 1: Bad Chunking
    "Failure one: bad chunking. "
    "Fixed five hundred tokens. Mid-sentence. Tables cut in half. "
    "The model reads garbage. Use semantic chunking instead.",

    # Slide 3 — Failure 2: No Metadata
    "Failure two: no metadata on chunks. "
    "You cannot filter by date, source, or product version. "
    "Add metadata at ingestion time.",

    # Slide 4 — Failure 3: No Eval
    "Failure three: no retrieval eval. "
    "You eyeball results and ship. "
    "Build a test set. Score precision and recall.",

    # Slide 5 — Root Cause
    "All three share the same root cause. "
    "You treated RAG as a demo, not a data pipeline.",

    # Slide 6 — Fix Summary
    "Chunks are records. "
    "Metadata is schema. "
    "Retrieval is a query. Engineer all three.",

    # Slide 7 — CTA
    "RAG in production is a data engineering problem. "
    "More RAG engineering on the channel. Link above.",
]


# ══════════════════════════════════════════════════════════════════════════════
# HELPERS  (thin wrappers that bind palette colours to the shared primitives)
# ══════════════════════════════════════════════════════════════════════════════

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

def _failure_header(ax, number, title, y_top=12):
    panel_h = 200
    _rect(ax, 0, y_top, W, panel_h, BG3, zorder=3)
    _rect(ax, 0, y_top, W, 8, RED, zorder=6)
    ax.text(40, y_top + 22, f"FAILURE #{number}",
            fontsize=44, color=RED, ha="left", va="top",
            fontweight="bold", zorder=5)
    ax.text(40, y_top + 84, title,
            fontsize=60, color=WHITE, ha="left", va="top",
            fontweight="bold", zorder=5)
    ax.text(W - 20, y_top + 22, "S1 · E2",
            fontsize=22, color=GRAY3, ha="right", va="top",
            fontweight="bold", zorder=5)
    return y_top + panel_h



# ══════════════════════════════════════════════════════════════════════════════
# SLIDES  (redesigned — each fills 88-98% of the 1920px canvas)
# ══════════════════════════════════════════════════════════════════════════════

def _slide_1_hook(out) -> Path:
    """Hook — RAG fails in production. Preview 3 failures. Fills ~92% of frame."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=14)
    _accent_bar(ax, y=H - 14, h=14)
    series_badge(ax, series="S1", episode=2, total=10, accent=ACCENT, y_top=14, bar_h=44)
    _shorts_tag(ax, y=80)

    # Hook text
    ax.text(CX, 200, "Your RAG chatbot",
            fontsize=44, color=GRAY2, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 258, "passes every dev test.",
            fontsize=44, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)

    _rect(ax, 60, 332, W - 120, 6, ACCENT, alpha=0.4, zorder=6)
    ax.text(CX, 354, "In production?",
            fontsize=52, color=GRAY1, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 424, "IT FAILS.",
            fontsize=120, color=RED, ha="center", va="top",
            fontweight="bold", zorder=5)

    ax.text(CX, 628, "Here are the 3 reasons why:",
            fontsize=36, color=GRAY2, ha="center", va="top", zorder=5)

    # 3 preview cards — tall enough to fill the frame
    card_w = 330
    card_h = 760
    card_y = 696
    cards = [
        ("#1", "BAD",  "CHUNKING",
         ["Fixed 500 tokens,", "mid-sentence.", "Tables cut in half.", "Model reads garbage."],
         "Hallucinations.", "Users lose trust.", "#Chunking"),
        ("#2", "NO",   "METADATA",
         ["No source, no date,", "no version field.", "Old docs mix with new.", "V1 + V2 collide."],
         "Can't filter docs.", "Stale answers ship.", "#Metadata"),
        ("#3", "NO",   "EVAL",
         ["Ship without metrics.", "Precision? Unknown.", "Recall? Unknown.", '"Looks good" ships.'],
         "Regressions ship.", "ROI is invisible.", "#RetrievalEval"),
    ]
    for i, (num, line1, line2, desc_lines, impact1, impact2, tag) in enumerate(cards):
        cx = 20 + i * (card_w + 15)
        _rect(ax, cx, card_y, card_w, card_h, REDBG, ec=RED, lw=2, zorder=5)
        _rect(ax, cx, card_y, card_w, 8, RED, zorder=6)
        ax.text(cx + card_w // 2, card_y + 24, num,
                fontsize=38, color=RED, ha="center", va="top",
                fontweight="bold", zorder=6)
        ax.text(cx + card_w // 2, card_y + 80, line1,
                fontsize=40, color=WHITE, ha="center", va="top",
                fontweight="bold", zorder=6)
        ax.text(cx + card_w // 2, card_y + 132, line2,
                fontsize=34, color=WHITE, ha="center", va="top",
                fontweight="bold", zorder=6)
        _rect(ax, cx + 20, card_y + 190, card_w - 40, 3, RED, alpha=0.3, zorder=6)
        for j, line in enumerate(desc_lines):
            ax.text(cx + card_w // 2, card_y + 212 + j * 50, line,
                    fontsize=23, color=GRAY2, ha="center", va="top", zorder=6)
        _rect(ax, cx + 20, card_y + 424, card_w - 40, 2, RED, alpha=0.2, zorder=6)
        ax.text(cx + card_w // 2, card_y + 440, impact1,
                fontsize=26, color=RED, ha="center", va="top",
                fontweight="bold", zorder=6)
        ax.text(cx + card_w // 2, card_y + 492, impact2,
                fontsize=24, color=GRAY2, ha="center", va="top", zorder=6)
        # Code/metric highlight box
        _rect(ax, cx + 20, card_y + 540, card_w - 40, 50, BG3, ec=RED, lw=1, alpha=0.8, zorder=6)
        code_labels = ["chunk_size=semantic", "meta: src+ver+date", "precision@k > 0.85"]
        ax.text(cx + card_w // 2, card_y + 548, code_labels[i],
                fontsize=18, color=RED, ha="center", va="top",
                fontweight="bold", family="monospace", zorder=7)
        _rect(ax, cx + 40, card_y + 670, card_w - 80, 34, BG3, ec=GRAY3, lw=1, zorder=6)
        ax.text(cx + card_w // 2, card_y + 677, tag,
                fontsize=18, color=GRAY3, ha="center", va="top", zorder=7)

    # Bottom teaser
    teaser_y = card_y + card_h + 30
    _rect(ax, 40, teaser_y, W - 80, 120, BG3, ec=ACCENT, lw=2, zorder=5)
    ax.text(CX, teaser_y + 20, "All 3 fixed in 60 seconds.",
            fontsize=38, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, teaser_y + 70, "Keep watching →",
            fontsize=30, color=GRAY3, ha="center", va="top", zorder=6)

    # Series progress indicator
    bar_y = teaser_y + 150
    _rect(ax, 40, bar_y, W - 80, 8, GRAY3, alpha=0.35, zorder=5)
    _rect(ax, 40, bar_y, int((W - 80) * 0.2), 8, ACCENT, zorder=6)
    ax.text(CX, bar_y + 20, "Episode 2 of 10  •  S1: Data Engineering Patterns",
            fontsize=21, color=GRAY3, ha="center", va="top", zorder=5)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_2_chunking(out) -> Path:
    """Failure 1 — Bad Chunking. Fills ~90% of frame."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    y = _failure_header(ax, 1, "BAD CHUNKING", y_top=12)

    # Problem box
    box_y = y + 30
    box_h = 740
    _rect(ax, 30, box_y, W - 60, box_h, REDBG, ec=RED, lw=2, zorder=5)
    _rect(ax, 30, box_y, W - 60, 10, RED, zorder=6)
    ax.text(CX, box_y + 28, "×  THE PROBLEM",
            fontsize=30, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, box_y + 88, "Fixed 500-token splits.",
            fontsize=50, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, box_y + 152, "Mid-sentence. Tables cut in half.",
            fontsize=34, color=GRAY1, ha="center", va="top", zorder=6)

    _rect(ax, 60, box_y + 214, W - 120, 4, RED, alpha=0.3, zorder=6)

    # Code bad example
    _rect(ax, 50, box_y + 238, W - 100, 110, "#150303", ec=RED, lw=1, alpha=0.8, zorder=6)
    ax.text(70, box_y + 250, "# What most teams do:",
            fontsize=21, color=GRAY3, ha="left", va="top", zorder=7, family="monospace")
    ax.text(70, box_y + 276, "splitter = TokenTextSplitter(chunk_size=500)",
            fontsize=20, color=RED, ha="left", va="top", zorder=7, family="monospace")
    ax.text(70, box_y + 306, "chunks = splitter.split_documents(docs)",
            fontsize=20, color=GRAY2, ha="left", va="top", zorder=7, family="monospace")

    ax.text(CX, box_y + 380, "The model reads garbage context.",
            fontsize=34, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    consequences = [
        "Context split mid-thought — answers hallucinate",
        "Tables fragmented — structured data lost",
        "Users stop trusting the chatbot",
    ]
    for k, txt in enumerate(consequences):
        ax.text(CX, box_y + 440 + k * 52, txt,
                fontsize=28, color=GRAY2, ha="center", va="top", zorder=6)

    ax.text(CX, box_y + 622, "Retrieval fails silently in production.",
            fontsize=30, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, box_y + 672, "No alerts. Just wrong answers.",
            fontsize=26, color=GRAY2, ha="center", va="top", zorder=6)

    # Fix box
    fix_y = box_y + box_h + 30
    fix_h = 740
    _rect(ax, 30, fix_y, W - 60, fix_h, GREENBG, ec=GREEN, lw=2, zorder=5)
    _rect(ax, 30, fix_y, W - 60, 10, GREEN, zorder=6)
    ax.text(CX, fix_y + 28, "✓  THE FIX",
            fontsize=30, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, fix_y + 88, "Semantic Chunking",
            fontsize=56, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, fix_y + 158, "Split at meaning boundaries, not token count.",
            fontsize=30, color=GRAY1, ha="center", va="top", zorder=6)

    # Code good example
    _rect(ax, 50, fix_y + 212, W - 100, 130, "#001508", ec=GREEN, lw=1, alpha=0.8, zorder=6)
    ax.text(70, fix_y + 224, "# What you should do instead:",
            fontsize=21, color=GRAY3, ha="left", va="top", zorder=7, family="monospace")
    ax.text(70, fix_y + 250, "splitter = SemanticChunker(embeddings,",
            fontsize=20, color=GREEN, ha="left", va="top", zorder=7, family="monospace")
    ax.text(70, fix_y + 276, "    breakpoint_threshold_type='percentile')",
            fontsize=20, color=GREEN, ha="left", va="top", zorder=7, family="monospace")
    ax.text(70, fix_y + 306, "chunks = splitter.split_documents(docs)",
            fontsize=20, color=GRAY1, ha="left", va="top", zorder=7, family="monospace")

    rules = [
        "Each chunk = one complete idea",
        "Tables and code blocks stay intact",
        "Sentence boundaries respected always",
    ]
    sy = fix_y + 374
    for rule in rules:
        _rect(ax, 50, sy, W - 100, 60, BG3, ec=GREEN, lw=1, zorder=6)
        ax.text(76, sy + 14, "→  " + rule,
                fontsize=26, color=GRAY1, ha="left", va="top", zorder=7)
        sy += 72

    _rect(ax, 60, sy + 12, W - 120, 4, GREEN, alpha=0.3, zorder=6)
    ax.text(CX, sy + 34, "Chunk boundaries = semantic boundaries.",
            fontsize=30, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, sy + 76, "Your chunks are your records.",
            fontsize=26, color=GRAY2, ha="center", va="top", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_3_metadata(out) -> Path:
    """Failure 2 — No Metadata. Fills ~90% of frame."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    y = _failure_header(ax, 2, "NO METADATA", y_top=12)

    # Problem box
    box_y = y + 30
    box_h = 740
    _rect(ax, 30, box_y, W - 60, box_h, REDBG, ec=RED, lw=2, zorder=5)
    _rect(ax, 30, box_y, W - 60, 10, RED, zorder=6)
    ax.text(CX, box_y + 28, "×  THE PROBLEM",
            fontsize=30, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, box_y + 88, "Chunks with no labels.",
            fontsize=50, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, box_y + 152, "No source. No date. No product version.",
            fontsize=34, color=GRAY1, ha="center", va="top", zorder=6)

    _rect(ax, 60, box_y + 214, W - 120, 4, RED, alpha=0.3, zorder=6)

    problems = [
        "Cannot filter by date — old docs contaminate",
        "V1 and V2 docs retrieved together",
        "No source traceability in answers",
        "Product A docs pollute Product B RAG",
    ]
    for k, txt in enumerate(problems):
        ax.text(CX, box_y + 240 + k * 52, txt,
                fontsize=28, color=GRAY2, ha="center", va="top", zorder=6)

    ax.text(CX, box_y + 470, "Everything retrieves everything.",
            fontsize=36, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)

    # Broken query illustration
    _rect(ax, 50, box_y + 534, W - 100, 70, "#150303", ec=RED, lw=1, alpha=0.7, zorder=6)
    ax.text(70, box_y + 548, 'query: "What changed in v2.1?"',
            fontsize=22, color=GRAY2, ha="left", va="top", zorder=7, family="monospace")
    ax.text(70, box_y + 578, "result: v1.0 + v2.0 + v2.1 + v3-beta  ×",
            fontsize=22, color=RED, ha="left", va="top", zorder=7, family="monospace")

    ax.text(CX, box_y + 630, "Metadata is the key to precision filtering.",
            fontsize=27, color=GRAY2, ha="center", va="top", zorder=6)
    ax.text(CX, box_y + 676, "Without it, RAG guesses.",
            fontsize=27, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)

    # Fix box
    fix_y = box_y + box_h + 30
    fix_h = 740
    _rect(ax, 30, fix_y, W - 60, fix_h, GREENBG, ec=GREEN, lw=2, zorder=5)
    _rect(ax, 30, fix_y, W - 60, 10, GREEN, zorder=6)
    ax.text(CX, fix_y + 28, "✓  THE FIX",
            fontsize=30, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, fix_y + 88, "Metadata at Ingestion",
            fontsize=56, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, fix_y + 158, "Design your schema before you write a chunk.",
            fontsize=28, color=GRAY1, ha="center", va="top", zorder=6)

    fields = [
        ("source",           "origin document URL or path"),
        ("date",             "document creation / update date"),
        ("product_version",  "v1.0, v2.1, v3-beta …"),
        ("doc_type",         "guide | api-ref | changelog | faq"),
    ]
    fy = fix_y + 210
    for field, hint in fields:
        _rect(ax, 50, fy, W - 100, 56, BG3, ec=ACCENT, lw=1, zorder=6)
        ax.text(74, fy + 10, field,
                fontsize=26, color=ACCL, ha="left", va="top",
                fontweight="bold", zorder=7, family="monospace")
        ax.text(W - 74, fy + 10, hint,
                fontsize=22, color=GRAY2, ha="right", va="top", zorder=7)
        fy += 68

    # Fixed query
    _rect(ax, 50, fy + 10, W - 100, 70, "#001508", ec=GREEN, lw=1, alpha=0.7, zorder=6)
    ax.text(70, fy + 24, 'query + filter: version == "v2.1"',
            fontsize=22, color=GRAY2, ha="left", va="top", zorder=7, family="monospace")
    ax.text(70, fy + 54, "result: only v2.1 docs  ✓",
            fontsize=22, color=GREEN, ha="left", va="top", zorder=7, family="monospace")

    _rect(ax, 60, fy + 106, W - 120, 4, GREEN, alpha=0.3, zorder=6)
    ax.text(CX, fy + 128, "Metadata is your schema.",
            fontsize=32, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, fy + 172, "Design it at ingestion. Not after.",
            fontsize=27, color=GRAY2, ha="center", va="top", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_4_eval(out) -> Path:
    """Failure 3 — No Retrieval Eval. Fills ~90% of frame."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    y = _failure_header(ax, 3, "NO EVAL", y_top=12)

    # Problem box
    box_y = y + 30
    box_h = 740
    _rect(ax, 30, box_y, W - 60, box_h, REDBG, ec=RED, lw=2, zorder=5)
    _rect(ax, 30, box_y, W - 60, 10, RED, zorder=6)
    ax.text(CX, box_y + 28, "×  THE PROBLEM",
            fontsize=30, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, box_y + 88, "You eyeball results.",
            fontsize=50, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, box_y + 152, '"Looks good" is not a metric.',
            fontsize=34, color=GRAY1, ha="center", va="top", zorder=6)

    _rect(ax, 60, box_y + 214, W - 120, 4, RED, alpha=0.3, zorder=6)

    blind_spots = [
        "You don’t know your precision@k",
        "You don’t know your recall@k",
        "Regressions ship undetected",
        "You can’t improve what you can’t measure",
    ]
    for k, txt in enumerate(blind_spots):
        ax.text(CX, box_y + 240 + k * 52, txt,
                fontsize=28, color=GRAY2, ha="center", va="top", zorder=6)

    ax.text(CX, box_y + 460, "Every deploy is a leap of faith.",
            fontsize=34, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)

    # Eyeball test illustration
    _rect(ax, 50, box_y + 520, W - 100, 80, "#150303", ec=RED, lw=1, alpha=0.7, zorder=6)
    ax.text(CX, box_y + 534, "Team consensus: “looks good, ship it”",
            fontsize=24, color=GRAY2, ha="center", va="top", zorder=7, family="monospace")
    ax.text(CX, box_y + 568, "User reports: “it gave wrong answer again”  ×",
            fontsize=24, color=RED, ha="center", va="top", zorder=7, family="monospace")

    ax.text(CX, box_y + 630, "Retrieval is software. Test it like software.",
            fontsize=27, color=GRAY2, ha="center", va="top", zorder=6)
    ax.text(CX, box_y + 676, "Without metrics, you are flying blind.",
            fontsize=27, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)

    # Fix box
    fix_y = box_y + box_h + 30
    fix_h = 740
    _rect(ax, 30, fix_y, W - 60, fix_h, GREENBG, ec=GREEN, lw=2, zorder=5)
    _rect(ax, 30, fix_y, W - 60, 10, GREEN, zorder=6)
    ax.text(CX, fix_y + 28, "✓  THE FIX",
            fontsize=30, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, fix_y + 88, "Retrieval Eval Suite",
            fontsize=56, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, fix_y + 158, "Build an automated test harness for retrieval.",
            fontsize=28, color=GRAY1, ha="center", va="top", zorder=6)

    steps = [
        ("1", "Build golden test set", "50+ real user queries with expected docs"),
        ("2", "Score precision@k",     "Were the right docs in the top-k results?"),
        ("3", "Score recall@k",        "Did you miss any relevant docs?"),
        ("4", "Gate deploys on score", "Fail CI if precision drops below baseline"),
    ]
    sy = fix_y + 214
    for num, title, detail in steps:
        _rect(ax, 50, sy, W - 100, 76, BG3, ec=GREEN, lw=1, zorder=6)
        ax.text(76, sy + 10, num + ".",
                fontsize=30, color=GREEN, ha="left", va="top",
                fontweight="bold", zorder=7)
        ax.text(116, sy + 10, title,
                fontsize=26, color=WHITE, ha="left", va="top",
                fontweight="bold", zorder=7)
        ax.text(116, sy + 44, detail,
                fontsize=22, color=GRAY2, ha="left", va="top", zorder=7)
        sy += 88

    _rect(ax, 60, sy + 14, W - 120, 4, GREEN, alpha=0.3, zorder=6)
    ax.text(CX, sy + 36, "Retrieval is a query. Test it.",
            fontsize=32, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, sy + 80, "Score it. Gate every deploy on it.",
            fontsize=27, color=GRAY2, ha="center", va="top", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_5_root_cause(out) -> Path:
    """Root cause — demo vs data pipeline. Fills ~92% of frame."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=14)
    _shorts_tag(ax, y=22)

    # Header
    _rect(ax, 0, 14, W, 150, BG3, zorder=3)
    ax.text(CX, 30, "SAME ROOT CAUSE",
            fontsize=52, color=RED, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 100, "All 3 failures trace back to one mistake.",
            fontsize=26, color=GRAY2, ha="center", va="top", zorder=5)

    # DEMO side  — taller columns to fill frame
    demo_y = 192
    demo_h = 1280
    demo_w = W // 2 - 20
    _rect(ax, 10, demo_y, demo_w, demo_h, REDBG, ec=RED, lw=3, zorder=5)
    _rect(ax, 10, demo_y, demo_w, 12, RED, zorder=6)

    ax.text(10 + demo_w // 2, demo_y + 38, "DEMO",
            fontsize=80, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(10 + demo_w // 2, demo_y + 136, "mindset",
            fontsize=36, color=GRAY2, ha="center", va="top", zorder=6)

    _rect(ax, 30, demo_y + 200, demo_w - 40, 4, RED, alpha=0.3, zorder=6)

    demo_items = [
        ("×", "Fixed chunks are fine"),
        ("×", "No need for metadata"),
        ("×", "I'll test it manually"),
        ("×", "Ship it, looks good"),
        ("×", "Swap the LLM to fix it"),
        ("×", "Tune the prompt more"),
        ("×", "Add more docs"),
        ("×", "Hope for the best"),
    ]
    dy = demo_y + 228
    for icon, item in demo_items:
        ax.text(30 + demo_w // 2, dy, icon + "  " + item,
                fontsize=22, color=GRAY2, ha="center", va="top", zorder=6)
        dy += 50

    _rect(ax, 30, dy + 20, demo_w - 40, 4, RED, alpha=0.2, zorder=6)
    ax.text(10 + demo_w // 2, dy + 40, "RAG as prototype.",
            fontsize=24, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(10 + demo_w // 2, dy + 76, "Not production.",
            fontsize=24, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)

    # PIPELINE side
    pipe_x = W // 2 + 10
    _rect(ax, pipe_x, demo_y, demo_w, demo_h, GREENBG, ec=GREEN, lw=3, zorder=5)
    _rect(ax, pipe_x, demo_y, demo_w, 12, GREEN, zorder=6)

    ax.text(pipe_x + demo_w // 2, demo_y + 38, "DATA",
            fontsize=80, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(pipe_x + demo_w // 2, demo_y + 136, "pipeline",
            fontsize=36, color=GRAY2, ha="center", va="top", zorder=6)

    _rect(ax, pipe_x + 20, demo_y + 200, demo_w - 40, 4, GREEN, alpha=0.3, zorder=6)

    pipe_items = [
        ("✓", "Semantic chunking"),
        ("✓", "Rich metadata schema"),
        ("✓", "Precision + recall tests"),
        ("✓", "Eval gates on deploy"),
        ("✓", "Version every index"),
        ("✓", "Monitor drift in prod"),
        ("✓", "Treat chunks as records"),
        ("✓", "Engineer every layer"),
    ]
    py = demo_y + 228
    for icon, item in pipe_items:
        ax.text(pipe_x + demo_w // 2, py, icon + "  " + item,
                fontsize=22, color=GRAY1, ha="center", va="top", zorder=6)
        py += 50

    _rect(ax, pipe_x + 20, py + 20, demo_w - 40, 4, GREEN, alpha=0.2, zorder=6)
    ax.text(pipe_x + demo_w // 2, py + 40, "RAG as pipeline.",
            fontsize=24, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(pipe_x + demo_w // 2, py + 76, "Production-ready.",
            fontsize=24, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)

    # Central insight
    ins_y = demo_y + demo_h + 24
    _rect(ax, 30, ins_y, W - 60, 200, BG3, ec=ACCENT, lw=3, zorder=5)
    ax.text(CX, ins_y + 18, "RAG is a data pipeline.",
            fontsize=42, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, ins_y + 76, "Engineer it like one.",
            fontsize=38, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, ins_y + 138, "Every layer: ingest → chunk → index → retrieve → eval.",
            fontsize=22, color=GRAY2, ha="center", va="top", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_6_fix_summary(out) -> Path:
    """Fix summary — 3 engineering rules. Fills ~97% of frame."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=14)
    _shorts_tag(ax, y=22)

    # Header
    _rect(ax, 0, 14, W, 150, BG3, zorder=3)
    ax.text(CX, 30, "3 Engineering Rules",
            fontsize=52, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 100, "Apply to every RAG pipeline you build.",
            fontsize=28, color=GRAY2, ha="center", va="top", zorder=5)

    # Three rules — taller cards that fill the frame
    rules = [
        ("CHUNKS",    "are RECORDS",
         "Structure, completeness, integrity.",
         ["Chunk at semantic boundaries",
          "Each chunk = one complete idea",
          "Tables and code stay together"],
         "chunk_size = semantic_boundary(doc)",
         ACCENT, BG3),
        ("METADATA",  "is SCHEMA",
         "Filter, sort, version. Design it upfront.",
         ["source / date / product_version",
          "doc_type: guide | api | changelog",
          "Enables precision filtering at query time"],
         '{"source": str, "version": str}',
         GREEN, GREENBG),
        ("RETRIEVAL", "is a QUERY",
         "Write a test suite. Score it. Gate on it.",
         ["50+ golden test queries minimum",
          "Score precision@k and recall@k",
          "Block deploys if score regresses"],
         "assert retrieval.precision_at_5() > 0.85",
         YELLOW, "#1A1200"),
    ]

    row_y = 192
    row_h = 550
    for label, eq, detail, bullets, code, color, bg in rules:
        _rect(ax, 20, row_y, W - 40, row_h, bg, ec=color, lw=2, zorder=5)
        _rect(ax, 20, row_y, W - 40, 10, color, zorder=6)
        ax.text(CX, row_y + 36, label,
                fontsize=72, color=color, ha="center", va="top",
                fontweight="bold", zorder=6)
        ax.text(CX, row_y + 122, eq,
                fontsize=40, color=WHITE, ha="center", va="top",
                fontweight="bold", zorder=6)
        _rect(ax, 80, row_y + 186, W - 160, 4, color, alpha=0.3, zorder=6)
        ax.text(CX, row_y + 208, detail,
                fontsize=26, color=GRAY2, ha="center", va="top", zorder=6)
        by = row_y + 266
        for bullet in bullets:
            ax.text(CX, by, "•  " + bullet,
                    fontsize=24, color=GRAY1, ha="center", va="top", zorder=6)
            by += 50
        # Code example box — fills the empty space below the bullets
        _rect(ax, 50, by + 12, W - 100, 58, BG, ec=color, lw=1, alpha=0.9, zorder=6)
        ax.text(CX, by + 20, code,
                fontsize=20, color=color, ha="center", va="top",
                family="monospace", fontweight="bold", zorder=7)
        row_y += row_h + 20

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_7_cta(out) -> Path:
    """Call to action — full-frame design. Fills ~92% of frame."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=14)
    _accent_bar(ax, y=H - 14, h=14)

    # Big statement header
    _rect(ax, 0, 14, W, 360, BG3, zorder=3)
    ax.text(CX, 40, "RAG in production",
            fontsize=54, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 110, "is a data engineering",
            fontsize=54, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 180, "PROBLEM.",
            fontsize=88, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 298, "Engineer it like one.",
            fontsize=38, color=GRAY2, ha="center", va="top", zorder=5)
    _rect(ax, 80, 356, W - 160, 4, ACCENT, alpha=0.4, zorder=5)

    # Recap checklist
    recap_y = 386
    recap_items = [
        (RED,    "#1", "Semantic chunking"),
        (GREEN,  "#2", "Metadata schema at ingestion"),
        (YELLOW, "#3", "Retrieval eval suite"),
    ]
    recap_subtexts = [
        "Chunk at semantic boundaries, not fixed tokens",
        "Source + date + version — design it upfront",
        "Score precision@k. Gate every deploy on it.",
    ]
    for (color, num, text), sub in zip(recap_items, recap_subtexts):
        _rect(ax, 30, recap_y, W - 60, 100, BG3, ec=color, lw=2, zorder=5)
        _rect(ax, 30, recap_y, 10, 100, color, zorder=6)
        ax.text(58, recap_y + 12, num,
                fontsize=34, color=color, ha="left", va="top",
                fontweight="bold", zorder=6)
        ax.text(112, recap_y + 12, text,
                fontsize=34, color=GRAY1, ha="left", va="top",
                fontweight="bold", zorder=6)
        ax.text(112, recap_y + 58, sub,
                fontsize=20, color=GRAY2, ha="left", va="top", zorder=6)
        recap_y += 112

    # Subscribe CTA panel
    sub_y = recap_y + 30
    sub_h = 320
    _rect(ax, 30, sub_y, W - 60, sub_h, BG3, ec=ACCENT, lw=3, zorder=5)
    _rect(ax, 30, sub_y, W - 60, 10, ACCENT, zorder=6)
    ax.text(CX, sub_y + 34, "↑  FOLLOW for more",
            fontsize=46, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, sub_y + 102, "RAG engineering",
            fontsize=46, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, sub_y + 162, "every week.",
            fontsize=46, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)
    _rect(ax, 80, sub_y + 226, W - 160, 4, ACCENT, alpha=0.4, zorder=6)
    ax.text(CX, sub_y + 248, "Subscribe • Tap the bell • Link above",
            fontsize=28, color=GRAY3, ha="center", va="top", zorder=6)

    # What’s coming next
    next_y = sub_y + sub_h + 30
    _rect(ax, 30, next_y, W - 60, 56, BG3, ec=GRAY3, lw=1, zorder=5)
    ax.text(CX, next_y + 12, "Coming up in S1:",
            fontsize=28, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)

    upcoming = [
        "Ep 3 — Vector DB tuning for precision at scale",
        "Ep 4 — Hybrid search: keyword + semantic",
        "Ep 5 — RAG eval: RAGAS vs custom frameworks",
    ]
    upnext_y = next_y + 74
    for ep_text in upcoming:
        _rect(ax, 50, upnext_y, W - 100, 58, BG3, ec=GRAY3, lw=1, alpha=0.6, zorder=5)
        ax.text(76, upnext_y + 12, ep_text,
                fontsize=24, color=GRAY2, ha="left", va="top", zorder=6)
        upnext_y += 68

    # Series strip
    strip_y = upnext_y + 20
    _rect(ax, 30, strip_y, W - 60, 100, BG4, ec=GRAY3, lw=1, zorder=5)
    ax.text(CX, strip_y + 14, "S1: Data Engineering Patterns for RAG",
            fontsize=24, color=GRAY3, ha="center", va="top", zorder=6)
    prog_bar_y = strip_y + 54
    _rect(ax, 60, prog_bar_y, W - 120, 10, GRAY3, alpha=0.3, zorder=5)
    _rect(ax, 60, prog_bar_y, int((W - 120) * 0.2), 10, ACCENT, zorder=6)
    ax.text(CX, prog_bar_y + 18, "Episode 2 / 10  ■■□□□□□□□□  20%",
            fontsize=20, color=GRAY3, ha="center", va="top", zorder=6)

    # Share / save prompt — fills gap between strip and channel badge
    share_y = strip_y + 116
    _rect(ax, 30, share_y, W - 60, 220, BG3, ec=ACCENT, lw=2, alpha=0.6, zorder=5)
    ax.text(CX, share_y + 22, "Did this save you time?",
            fontsize=32, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, share_y + 74, "Share it with your team.",
            fontsize=32, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)
    _rect(ax, 80, share_y + 126, W - 160, 3, ACCENT, alpha=0.3, zorder=6)
    ax.text(CX, share_y + 144, "Every RAG team is making these mistakes right now.",
            fontsize=22, color=GRAY2, ha="center", va="top", zorder=6)
    ax.text(CX, share_y + 182, "Bookmark this for your next pipeline review.",
            fontsize=22, color=GRAY3, ha="center", va="top", zorder=6)

    # Hashtag row
    ht_y = share_y + 234
    hashtags = ["#RAGEngineering", "#DataPipeline", "#LLMOps"]
    ht_w = (W - 80) // 3
    for hi, ht in enumerate(hashtags):
        hx = 40 + hi * (ht_w + 0)
        _rect(ax, hx, ht_y, ht_w - 8, 54, BG4, ec=GRAY3, lw=1, alpha=0.7, zorder=5)
        ax.text(hx + (ht_w - 8) // 2, ht_y + 12, ht,
                fontsize=19, color=ACCENT, ha="center", va="top",
                fontweight="bold", zorder=6)

    # Channel badge (centre-bottom for CTA slide)
    ax.text(CX, H - 56, "Data & AI with Varath",
            fontsize=28, color=ACCL, ha="center", va="top",
            fontweight="bold", alpha=0.9, zorder=10)

    return _save_slide(fig, out)

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE REGISTRY
# ══════════════════════════════════════════════════════════════════════════════

SLIDE_RENDERERS = [
    _slide_1_hook,
    _slide_2_chunking,
    _slide_3_metadata,
    _slide_4_eval,
    _slide_5_root_cause,
    _slide_6_fix_summary,
    _slide_7_cta,
]


# ══════════════════════════════════════════════════════════════════════════════
# BUILD  — delegates entirely to the shared engine in pipeline/build_engine.py
# Any pipeline fix (fade-out, captions, SFX, Ken Burns) is made there once
# and applies to every Short automatically.
# ══════════════════════════════════════════════════════════════════════════════

def build_short() -> Path:
    cfg = ShortConfig(
        title       = "3 RAG Failures Every Data Engineer Makes in Production",
        output_dir  = OUTPUT_DIR,
        narrations  = NARRATIONS,
        slides      = SLIDE_RENDERERS,
        accent      = ACCENT,
        series_id   = "S1",
        episode     = 2,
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
