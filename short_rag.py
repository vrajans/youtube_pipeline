#!/usr/bin/env python3
"""
short_rag.py  S2 E2: RAG  (Teal palette #00BCD4)
7 slides for YouTube Shorts / Instagram Reels  1080x1920
PERMANENT LAYOUT RULE: all Y positions chained.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent / "pipeline"))
import render_utils as ru

BG      = "#060E14"
ACCENT  = "#00BCD4"
ACCL    = "#80DEEA"
WHITE   = "#FFFFFF"
GRAY1   = "#E0F7FA"
GRAY2   = "#80DEEA"
GRAY3   = "#37474F"
CARDBG  = "#0A1A20"
RED     = "#EF5350"
GREEN   = "#69F0AE"
ORANGE  = "#FFB74D"
YELLOW  = "#FFD54F"
CYAN    = "#26C6DA"
PURPLE  = "#CE93D8"
PURPBG  = "#1A0A2E"
GREENBG = "#0A1A0A"
REDBG   = "#1A0505"

EP = "S2 . E2"
CH = "Data & AI with Varath"
W  = ru.W
CX = ru.CX

NARRATIONS = [
    "Your LLM trained last year. It does not know your documents or policies. RAG fixes that.",
    "Static training means the model knows nothing after its cutoff. RAG feeds it your data at inference time.",
    "RAG is three steps. Retrieve relevant chunks. Augment the prompt with them. Generate an answer using that context.",
    "User asks. System searches your vector store. Top chunks go into the prompt. Model answers. That is the loop.",
    "Common mistake: embed everything. Wrong. Quality beats quantity. Chunk size matters. Retrieval quality drives answer quality.",
    "Fine-tuning teaches skills. RAG gives facts. If your data changes often, RAG wins every time. Remember that.",
    "Stop using a base LLM on your data. Build a RAG pipeline this week. Follow for the full build.",
]


def _fig(): return ru.make_fig(BG)
def _chrome(ax): ru.chrome(ax, EP, CH, accent=ACCENT, accl=ACCL, gray3=GRAY3)
def _save(fig, name):
    out = pathlib.Path(__file__).parent / "slides_rag" / name
    return ru.save_slide(fig, out)

_st   = ru.safe_text
_rect = ru.draw_rect
_div  = ru.hdiv


def _card(ax, y, col, title, body):
    return ru.auto_card(ax, y, col, title, body, card_bg=CARDBG)


def _arrow(ax, ny, col, card_gap=32):
    """Arrow pointing down in the gap before ny."""
    ax.annotate("", xy=(CX, ny - 6), xytext=(CX, ny - card_gap + 6),
                arrowprops=dict(arrowstyle="-|>", color=col, lw=2.5), zorder=7)


# ---------------------------------------------------------------------------
# S1  Hook
# ---------------------------------------------------------------------------
def s1_hook():
    fig, ax = _fig(); _chrome(ax)

    y = 210
    y = _st(ax, CX, y,     "EVERYONE IS USING", 50, GRAY2, bold=True)
    y = _st(ax, CX, y + 8, "RAG.",              96, WHITE, bold=True, max_w=W)

    y += 16; _div(ax, y, ACCENT, alpha=0.5); y += 16

    y = _st(ax, CX, y,      "But most get it wrong.",           52, CYAN,  bold=True, max_w=W - 40)
    y = _st(ax, CX, y + 10, "Your LLM does not know your data.", 40, GRAY1, max_w=W - 40)

    y += 16; _div(ax, y, GRAY3); y += 16

    # PROBLEM pill  (21 chars x 40pt bold = 781px < W-100=980)
    _rect(ax, 40, y, W - 80, 100, REDBG,   ec=RED,   lw=2, zorder=4)
    _rect(ax, 40, y, 10,     100, RED,               zorder=6)
    _st(ax, CX, y + 22, "PROBLEM: Bad answers.", 40, RED,   bold=True, max_w=W - 100)
    y += 116

    # SOLUTION pill  (23 chars x 40pt bold = 855px < W-100=980)
    _rect(ax, 40, y, W - 80, 100, GREENBG, ec=GREEN, lw=2, zorder=4)
    _rect(ax, 40, y, 10,     100, GREEN,             zorder=6)
    _st(ax, CX, y + 22, "SOLUTION: RAG fixes it.", 40, GREEN, bold=True, max_w=W - 100)
    y += 116

    _div(ax, y, ACCENT, alpha=0.5); y += 24

    y = _st(ax, CX, y, "Here is how RAG works.", 44, ACCL, bold=True, max_w=W)
    ax.text(CX, y + 16, chr(8595), fontsize=52, color=ACCENT,
            ha="center", va="top", zorder=5)
    return _save(fig, "s1_hook.png")


# ---------------------------------------------------------------------------
# S2  The Problem with Base LLMs
# ---------------------------------------------------------------------------
def s2_problem():
    fig, ax = _fig(); _chrome(ax)

    y = 200
    y = _st(ax, CX, y,     "THE PROBLEM",              68, RED,   bold=True)
    y = _st(ax, CX, y + 8, "with base LLMs.", 46, GRAY2, max_w=W - 40)
    y += 16; _div(ax, y, RED, alpha=0.4); y += 20

    y = _card(ax, y, RED,    "STATIC KNOWLEDGE", "Data cutoff is months old.")
    y = _card(ax, y, ORANGE, "OUTDATED ANSWERS",  "Cannot know what changed.")
    y = _card(ax, y, PURPLE, "NO CITATIONS",      "Cannot point to source docs.")

    y += 16
    _st(ax, CX, y, "RAG solves all three.", 44, ACCL, bold=True, max_w=W - 40)
    return _save(fig, "s2_problem.png")


# ---------------------------------------------------------------------------
# S3  What Is RAG (3-step flow with arrows)
# ---------------------------------------------------------------------------
def s3_what_is_rag():
    fig, ax = _fig(); _chrome(ax)

    y = 190
    y = _st(ax, CX, y, "WHAT IS RAG?", 76, ACCENT, bold=True, max_w=W)
    y += 16; _div(ax, y, ACCENT, alpha=0.4); y += 20

    steps = [
        (CYAN,   "RETRIEVE", "Find relevant chunks in docs."),
        (GREEN,  "AUGMENT",  "Add chunks to the prompt."),
        (ORANGE, "GENERATE", "Model answers from context."),
    ]
    for i, (col, title, body) in enumerate(steps):
        last = (i == len(steps) - 1)
        gap  = 18 if last else 32
        ny   = ru.auto_card(ax, y, col, title, body, card_bg=CARDBG, card_gap=gap)
        if not last:
            _arrow(ax, ny, col)
        y = ny

    y += 16
    _st(ax, CX, y, "That is the full loop.", 44, ACCL, bold=True, max_w=W - 40)
    return _save(fig, "s3_what_is_rag.png")


# ---------------------------------------------------------------------------
# S4  In Practice (4-step flow with arrows, 48/38pt)
# ---------------------------------------------------------------------------
def s4_in_practice():
    fig, ax = _fig(); _chrome(ax)

    y = 190
    y = _st(ax, CX, y, "RAG IN PRACTICE", 64, ACCENT, bold=True, max_w=W - 40)
    y += 16; _div(ax, y, ACCENT, alpha=0.4); y += 20

    steps = [
        (CYAN,   "USER ASKS",     "Question arrives at your system."),
        (GREEN,  "VECTOR SEARCH", "Finds top-K semantic matches."),
        (ORANGE, "PROMPT BUILD",  "Chunks and question into prompt."),
        (WHITE,  "LLM ANSWERS",   "LLM reads context. Answers."),
    ]
    for i, (col, title, body) in enumerate(steps):
        last = (i == len(steps) - 1)
        gap  = 18 if last else 32
        ny   = ru.auto_card(ax, y, col, title, body,
                            title_size=48, body_size=38,
                            card_bg=CARDBG, card_gap=gap)
        if not last:
            _arrow(ax, ny, col)
        y = ny
    return _save(fig, "s4_in_practice.png")


# ---------------------------------------------------------------------------
# S5  Common Mistakes
# ---------------------------------------------------------------------------
def s5_mistakes():
    fig, ax = _fig(); _chrome(ax)

    y = 200
    y = _st(ax, CX, y, "TOP 3 RAG MISTAKES", 56, RED, bold=True, max_w=W - 40)
    y += 16; _div(ax, y, RED, alpha=0.4); y += 20

    y = _card(ax, y, RED,    "EMBED EVERYTHING", "Less but better data wins.")
    y = _card(ax, y, ORANGE, "WRONG CHUNK SIZE",  "Wrong size hurts retrieval.")
    y = _card(ax, y, PURPLE, "SKIP RERANKING",    "Cosine score is not relevance.")

    y += 16; _div(ax, y, YELLOW, alpha=0.4); y += 24
    _st(ax, CX, y, "Quality retrieval wins.", 42, YELLOW, bold=True, max_w=W - 40)
    return _save(fig, "s5_mistakes.png")


# ---------------------------------------------------------------------------
# S6  RAG vs Fine-Tuning
# ---------------------------------------------------------------------------
def s6_rag_vs_ft():
    fig, ax = _fig(); _chrome(ax)

    y = 200
    y = _st(ax, CX, y, "RAG vs",      68, GRAY2,  bold=True)
    y = _st(ax, CX, y, "FINE-TUNING", 80, ACCENT, bold=True, max_w=W)
    y += 16; _div(ax, y, ACCENT, alpha=0.4); y += 20

    y = _card(ax, y, PURPLE, "FINE-TUNING WINS", "Teach skills. Bake in tone.")
    y = _card(ax, y, GREEN,  "RAG WINS",         "Data changes often. Use RAG.")
    y = _card(ax, y, CYAN,   "USE BOTH",         "Train skills, retrieve facts.")

    y += 16
    _st(ax, CX, y, "Data changes? Choose RAG.", 40, GREEN, bold=True, max_w=W - 40)
    return _save(fig, "s6_rag_vs_ft.png")


# ---------------------------------------------------------------------------
# S7  CTA
# ---------------------------------------------------------------------------
def s7_cta():
    fig, ax = _fig(); _chrome(ax)

    y = 220
    y = _st(ax, CX, y,     "STOP.",       80, RED,   bold=True, max_w=W)
    y = _st(ax, CX, y + 8, "START HERE.", 64, GREEN, bold=True, max_w=W)
    y += 16; _div(ax, y, ACCENT, alpha=0.5); y += 20

    y = _card(ax, y, RED,   "STOP THIS NOW",     "Querying raw LLM on your data.")
    y = _card(ax, y, GREEN, "BUILD THIS INSTEAD", "A RAG pipeline on your data.")

    y += 16
    _st(ax, CX, y, "Follow: Data & AI with Varath", 36, ACCL, bold=True, max_w=W - 40)
    return _save(fig, "s7_cta.png")


if __name__ == "__main__":
    slides = [s1_hook, s2_problem, s3_what_is_rag, s4_in_practice, s5_mistakes, s6_rag_vs_ft, s7_cta]
    for fn in slides:
        p = fn()
        print(f"  {p}")
    print("All 7 slides done.")
