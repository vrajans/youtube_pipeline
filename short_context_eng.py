#!/usr/bin/env python3
"""
short_context_eng.py  S2 E4: Context Engineering  (Purple palette #9C27B0)
7 slides for YouTube Shorts / Instagram Reels  1080x1920
PERMANENT LAYOUT RULE: all Y positions chained.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent / "pipeline"))
import render_utils as ru

BG      = "#0A0816"
BG3     = "#1A1535"
ACCENT  = "#9C27B0"
ACCD    = "#6A1B9A"
ACCL    = "#CE93D8"
WHITE   = "#FFFFFF"
GRAY1   = "#F3E5F5"
GRAY2   = "#CE93D8"
GRAY3   = "#5A4668"
BLUE    = "#2196F3"
CYAN    = "#00BCD4"
GREEN   = "#69F0AE"
YELLOW  = "#FFD54F"
RED     = "#EF5350"
ORANGE  = "#FFB74D"
PURPBG  = "#1A0530"
REDBG   = "#1A0505"
GREENBG = "#0A1A0A"

EP = "S2 . E4"
CH = "Data & AI with Varath"
W  = ru.W
CX = ru.CX

NARRATIONS = [
    "You have been writing better prompts. That is not the real problem.",
    "Every LLM works the same way. It reads what you put in front of it. Answers. Then forgets everything.",
    "What it reads is called the context window. Instructions, retrieved docs, examples, and history all go here.",
    "Prompt engineering changes how you ask. Context engineering designs what the model can see. Completely different skill.",
    "Built a RAG pipeline? You are already doing context engineering. Every retrieval decision shapes what the model reads.",
    "The professional skill is context budget management. More is not better. Irrelevant content makes answers worse.",
    "Stop writing better prompts. Start designing better context. Follow Data and AI with Varath for the full build.",
]


def _fig():      return ru.make_fig(BG)
def _chrome(ax): ru.chrome(ax, EP, CH, accent=ACCENT, accl=ACCL, gray3=GRAY3)
def _save(fig, name):
    out = pathlib.Path(__file__).parent / "slides_context_eng" / name
    return ru.save_slide(fig, out)

_st   = ru.safe_text
_rect = ru.draw_rect
_div  = ru.hdiv


def _card(ax, y, col, title, body, **kw):
    return ru.auto_card(ax, y, col, title, body, card_bg=BG3, **kw)


def _arrow(ax, ny, col, card_gap=32):
    ax.annotate("", xy=(CX, ny - 6), xytext=(CX, ny - card_gap + 6),
                arrowprops=dict(arrowstyle="-|>", color=col, lw=2.5), zorder=7)


# ---------------------------------------------------------------------------
# S1  Hook
# ---------------------------------------------------------------------------
def s1_hook():
    fig, ax = _fig(); _chrome(ax)

    # "PROMPT ENGINEERING" = 18ch x 56pt bold = 939px < W-40=1040  -> 1 line
    y = 210
    y = _st(ax, CX, y,     "PROMPT ENGINEERING", 56, GRAY2, bold=True)
    y = _st(ax, CX, y + 6, "IS DEAD.",           80, WHITE, bold=True, max_w=W)

    y += 16; _div(ax, y, ACCENT, alpha=0.5); y += 16

    y = _st(ax, CX, y, "Here is what replaced it.", 44, ACCL, bold=True, max_w=W - 40)

    y += 16; _div(ax, y, GRAY3); y += 16

    # OLD pill  (24ch x 40pt bold = 893px < W-100=980)
    _rect(ax, 40, y, W - 80, 100, REDBG,   ec=RED,    lw=2, zorder=4)
    _rect(ax, 40, y, 10,     100, RED,               zorder=6)
    _st(ax, CX, y + 22, "OLD: Just prompt better.", 40, RED,   bold=True, max_w=W - 100)
    y += 116

    # NEW pill  (25ch x 40pt bold = 931px < W-100=980)
    _rect(ax, 40, y, W - 80, 100, GREENBG, ec=GREEN,  lw=2, zorder=4)
    _rect(ax, 40, y, 10,     100, GREEN,             zorder=6)
    _st(ax, CX, y + 22, "NEW: Design what it sees.", 40, GREEN, bold=True, max_w=W - 100)
    y += 116

    _div(ax, y, ACCENT, alpha=0.5); y += 24
    y = _st(ax, CX, y, "This is how it actually works.", 42, ACCL, bold=True, max_w=W)
    ax.text(CX, y + 16, chr(8595), fontsize=52, color=ACCENT,
            ha="center", va="top", zorder=5)
    return _save(fig, "s1_hook.png")


# ---------------------------------------------------------------------------
# S2  How LLM Works (READ -> ANSWER -> FORGET flow)
# ---------------------------------------------------------------------------
def s2_how_llm_works():
    fig, ax = _fig(); _chrome(ax)

    y = 190
    y = _st(ax, CX, y, "HOW EVERY LLM WORKS", 60, ACCENT, bold=True, max_w=W - 40)
    y += 16; _div(ax, y, ACCENT, alpha=0.5); y += 20

    # Bodies verified <=29ch at 40pt = <=902px < 950  -> 1 line each
    steps = [
        (BLUE,  "1. READ",   "Takes everything you give it."),
        (GREEN, "2. ANSWER", "Answers from what it read."),
        (RED,   "3. FORGET", "Next turn? Completely fresh."),
    ]
    for i, (col, title, body) in enumerate(steps):
        last = (i == len(steps) - 1)
        gap  = 18 if last else 32
        ny   = ru.auto_card(ax, y, col, title, body, card_bg=BG3, card_gap=gap)
        if not last:
            _arrow(ax, ny, col)
        y = ny

    y += 16; _div(ax, y, ACCENT, alpha=0.4); y += 20
    _st(ax, CX, y, "Answer quality depends on what it CAN SEE.", 40, ACCL, bold=True, max_w=W - 40)
    return _save(fig, "s2_how_llm_works.png")


# ---------------------------------------------------------------------------
# S3  The Context Window (4 components)
# ---------------------------------------------------------------------------
def s3_context_window():
    fig, ax = _fig(); _chrome(ax)

    # Subtitle 37ch @ 36pt normal = 37x28.0 = 1036px ≤ W-40=1040  -> 1 line
    y = 190
    y = _st(ax, CX, y,     "THE CONTEXT WINDOW",                52, ACCENT, bold=True)
    y = _st(ax, CX, y + 8, "Everything the model reads right now.", 36, GRAY2, max_w=W - 40)
    y += 16; _div(ax, y, ACCENT, alpha=0.4); y += 18

    # Titles (46pt): all <=14ch = <=599px < 950  -> 1 line
    # Bodies (34pt): all <=33ch = <=873px < 950  -> 1 line
    slots = [
        (BLUE,   "INSTRUCTIONS",  "Rules and role for the model."),
        (CYAN,   "RETRIEVED DOCS","Knowledge from your RAG pipeline."),
        (ORANGE, "CONV. HISTORY", "Previous turns in this session."),
        (GRAY2,  "USER MESSAGE",  "The actual question you typed."),
    ]
    for col, title, body in slots:
        y = ru.auto_card(ax, y, col, title, body,
                         title_size=46, body_size=34,
                         card_bg=BG3, card_gap=16,
                         gap_top=18, gap_mid=12, gap_bot=18)

    y += 16; _div(ax, y, ACCENT, alpha=0.4); y += 18
    _st(ax, CX, y, "Context engineering designs all of this.", 38, ACCL, bold=True, max_w=W - 40)
    return _save(fig, "s3_context_window.png")


# ---------------------------------------------------------------------------
# S4  Prompt vs Context Engineering
# ---------------------------------------------------------------------------
def s4_prompt_vs_context():
    fig, ax = _fig(); _chrome(ax)

    y = 200
    y = _st(ax, CX, y,     "PROMPT ENGINEERING",  52, RED,   bold=True, max_w=W - 40)
    y = _st(ax, CX, y + 6, "vs",                  44, GRAY3, bold=True)
    y = _st(ax, CX, y + 6, "CONTEXT ENGINEERING", 52, GREEN, bold=True, max_w=W - 40)
    y += 14; _div(ax, y, ACCENT, alpha=0.4); y += 18

    # MYTH pill  (25ch x 38pt bold = 884px < 980)
    _rect(ax, 40, y, W - 80, 100, REDBG,   ec=RED,   lw=2, zorder=4)
    _rect(ax, 40, y, 10,     100, RED,               zorder=6)
    _st(ax, CX, y + 22, "MYTH: Just prompt better.", 38, RED,   bold=True, max_w=W - 100)
    y += 116

    # TRUTH pill  (26ch x 38pt bold = 919px < 980)
    _rect(ax, 40, y, W - 80, 100, GREENBG, ec=GREEN, lw=2, zorder=4)
    _rect(ax, 40, y, 10,     100, GREEN,             zorder=6)
    _st(ax, CX, y + 22, "TRUTH: Design the context.", 38, GREEN, bold=True, max_w=W - 100)
    y += 116

    y += 8; _div(ax, y, ACCENT, alpha=0.4); y += 18

    what = [
        (BLUE,   "WHAT YOU PUT IN",  "Instructions, examples, retrieved docs."),
        (YELLOW, "WHAT YOU LEAVE OUT","Noise hurts more than you think."),
        (ACCENT, "HOW YOU ORDER IT", "Critical context goes first."),
    ]
    for col, title, body in what:
        y = _card(ax, y, col, title, body,
                  title_size=44, body_size=34,
                  gap_top=16, gap_mid=10, gap_bot=16, card_gap=14)
    return _save(fig, "s4_prompt_vs_context.png")


# ---------------------------------------------------------------------------
# S5  RAG = Context Engineering
# ---------------------------------------------------------------------------
def s5_rag_is_ce():
    fig, ax = _fig(); _chrome(ax)

    y = 200
    y = _st(ax, CX, y,     "BUILT A RAG SYSTEM?",         56, CYAN,  bold=True, max_w=W - 40)
    y = _st(ax, CX, y + 8, "You are already doing this.", 44, ACCL,              max_w=W - 40)
    y += 14; _div(ax, y, CYAN, alpha=0.4); y += 18

    connections = [
        (CYAN,   "YOUR CHUNKING",  "Controls what fits in each context slot."),
        (BLUE,   "YOUR RETRIEVAL", "Controls which docs the model reads."),
        (GREEN,  "YOUR FILTERING", "Controls what the model does NOT see."),
    ]
    for col, title, body in connections:
        y = _card(ax, y, col, title, body)

    y += 14; _div(ax, y, ACCENT, alpha=0.4); y += 18
    y = _st(ax, CX, y, "Every DE pipeline decision", 46, ACCL, bold=True, max_w=W - 40)
    _st(ax, CX, y + 4, "is a context engineering decision.", 40, GRAY2, max_w=W - 40)
    return _save(fig, "s5_rag_is_ce.png")


# ---------------------------------------------------------------------------
# S6  Context Budget Management
# ---------------------------------------------------------------------------
def s6_context_budget():
    fig, ax = _fig(); _chrome(ax)

    y = 200
    y = _st(ax, CX, y,     "CONTEXT BUDGET",      64, ACCENT, bold=True, max_w=W - 40)
    y = _st(ax, CX, y + 6, "MANAGEMENT",          64, WHITE,  bold=True, max_w=W)
    y = _st(ax, CX, y + 8, "The skill most engineers miss.", 40, GRAY2, max_w=W - 40)
    y += 14; _div(ax, y, ACCENT, alpha=0.4); y += 18

    rules = [
        (GREEN,  "INCLUDE",  "Only what THIS question needs."),
        (RED,    "EXCLUDE",  "Noise confuses. Less is more."),
        (YELLOW, "ORDER",    "Most critical context goes first."),
    ]
    for col, title, body in rules:
        y = _card(ax, y, col, title, body)

    y += 14; _div(ax, y, ACCENT, alpha=0.4); y += 18
    y = ru.auto_card(ax, y, ACCENT, "THE SENIOR ANSWER",
                     "Improve LLM quality? Engineer the context.",
                     card_bg=PURPBG)
    return _save(fig, "s6_context_budget.png")


# ---------------------------------------------------------------------------
# S7  CTA
# ---------------------------------------------------------------------------
def s7_cta():
    fig, ax = _fig(); _chrome(ax)

    y = 220
    y = _card(ax, y, RED,    "STOP DOING THIS", "Writing better prompts on bad context.")
    y += 10
    ax.text(CX, y, chr(8595), fontsize=56, color=GRAY3,
            ha="center", va="top", zorder=5)
    y += 72
    y = _card(ax, y, GREEN,  "START DOING THIS", "Design what the model can see.")

    y += 14; _div(ax, y, ACCENT, alpha=0.4); y += 18

    y = _card(ax, y, ACCENT, "YOUR ACTION NOW",
              "Pick one RAG decision and optimise it for context.")

    y += 14
    _st(ax, CX, y, "Follow: Data & AI with Varath", 40, ACCL, bold=True, max_w=W - 40)
    return _save(fig, "s7_cta.png")




def build_video(output_dir=None) -> "pathlib.Path":
    """
    Full MP4 pipeline: slides → TTS → Ken Burns → captions → MP4.
    Mirrors the S1 build pattern using build_short_engine.
    Returns Path to the finished .mp4 file.
    """
    import pathlib as _pl, shutil as _sh
    from pipeline.build_engine import ShortConfig, build_short as build_short_engine

    _root = _pl.Path(__file__).parent
    out_dir = _pl.Path(output_dir) if output_dir else _root / "output" / 'context_eng'
    out_dir.mkdir(parents=True, exist_ok=True)

    # Wrap each S2 slide fn (no-arg) into (out: Path) -> Path for build_engine
    def _wrap(slide_fn):
        def _render(out: _pl.Path) -> _pl.Path:
            default_path = slide_fn()   # renders to slides_dir/sN_name.png
            _sh.copy(str(default_path), str(out))
            return out
        _render.__name__ = slide_fn.__name__
        return _render

    cfg = ShortConfig(
        title      = 'Context Engineering vs Prompt Engineering',
        output_dir = out_dir,
        narrations = NARRATIONS,
        slides     = [_wrap(s1_hook), _wrap(s2_how_llm_works), _wrap(s3_context_window), _wrap(s4_prompt_vs_context), _wrap(s5_rag_is_ce), _wrap(s6_context_budget), _wrap(s7_cta)],
        accent     = '#9C27B0',
        series_id  = 'S2',
        episode    = 4,
        voice      = "en-IN-PrabhatNeural",
        rate       = "+12%",
        volume     = "+15%",
        pitch      = "-2Hz",
        ken_burns  = True,
        sfx        = True,
        captions   = True,
        kinetic    = True,
        music      = True,
        seo        = True,
    )
    return build_short_engine(cfg)


def build_slides() -> list:
    """Build all 7 slides and return list of output PNG paths."""
    import pathlib as _pl
    out_dir = _pl.Path(__file__).parent / "slides_context_eng"
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    paths.append(s1_hook())
    paths.append(s2_how_llm_works())
    paths.append(s3_context_window())
    paths.append(s4_prompt_vs_context())
    paths.append(s5_rag_is_ce())
    paths.append(s6_context_budget())
    paths.append(s7_cta())
    return [p for p in paths if p is not None]


if __name__ == "__main__":
    from pipeline.orchestrator import run_pipeline
    result = run_pipeline(
        topic="Context Engineering: What Replaced Prompt Engineering",
        slide_script="short_context_eng.py",
    )
    if not result.qa_passed:
        import sys; sys.exit(1)
