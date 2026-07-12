#!/usr/bin/env python3
"""
short_finetune.py  S2 E3: Fine-Tuning  (Orange palette)
7 slides for YouTube Shorts / Instagram Reels  1080x1920

PERMANENT LAYOUT RULE: every Y is chained.
  y = _st(...)          # always capture return value
  y = _card(ax, y, ...) # auto_card returns next Y below card
  Never use a fixed Y below any text that could wrap.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent / "pipeline"))
import render_utils as ru

# Palette
BG      = "#05080E"
ACCENT  = "#FF9800"
ACCL    = "#FFB74D"
WHITE   = "#FFFFFF"
GRAY1   = "#E8EAF6"
GRAY2   = "#9E9E9E"
GRAY3   = "#3D3D3D"
RED     = "#EF5350"
GREEN   = "#66BB6A"
CYAN    = "#29B6F6"
YELLOW  = "#FFA726"
REDBG   = "#1A0505"
GREENBG = "#0D1A0D"
CARDBG  = "#1A1003"

EP = "S2 . E3"

NARRATIONS = [
    'Everyone says fine-tune your model. Most teams do it at the wrong time. Here is how to know when.',
    'Fine-tuning bakes knowledge into model weights. It changes how the model thinks, not what it can look up.',
    'RAG gives the model facts at runtime. Fine-tuning changes its behaviour and style. These solve different problems.',
    'Fine-tune when you need a specific format, tone, or reasoning pattern. Not to add new knowledge. Never for that.',
    'Do not fine-tune first. Try prompting. Then RAG. Fine-tuning is the last resort, not the first move.',
    'The real cost: labelled data, compute, evaluation, and retraining every time your data changes. That adds up fast.',
    'Stop fine-tuning first. Start with prompts and RAG. Then fine-tune only if both fall short. Follow for more.',
]

CH = "Data & AI with Varath"

W  = ru.W   # 1080
CX = ru.CX  # 540


def _fig():
    return ru.make_fig(BG)


def _chrome(ax):
    ru.chrome(ax, EP, CH, accent=ACCENT, accl=ACCL, gray3=GRAY3)


def _save(fig, name):
    out = pathlib.Path(__file__).parent / "slides_finetune" / name
    return ru.save_slide(fig, out)


# Shorthand (card uses orange-tinted dark bg by default)
_st   = ru.safe_text
_rect = ru.draw_rect
_div  = ru.hdiv


def _card(ax, y, col, title, body):
    """auto_card with orange-tinted card background."""
    return ru.auto_card(ax, y, col, title, body, card_bg=CARDBG)


# ---------------------------------------------------------------------------
# S1  Hook
# ---------------------------------------------------------------------------
def s1_hook():
    fig, ax = _fig()
    _chrome(ax)

    y = 210
    y = _st(ax, CX, y,     "EVERYONE SAYS", 50, GRAY2, bold=True)
    y = _st(ax, CX, y + 8, "FINE-TUNE.",    96, WHITE, bold=True, max_w=W)

    y += 16; _div(ax, y, ACCENT, alpha=0.5); y += 16

    y = _st(ax, CX, y,      "Most do not need to.",              52, ACCENT, bold=True, max_w=W - 40)
    y = _st(ax, CX, y + 10, "Prompts and RAG solve 80% first.",  40, GRAY1,  max_w=W - 40)

    y += 16; _div(ax, y, GRAY3); y += 16

    # MYTH pill  (22 chars x 40pt bold = 817 px < CW=1000 -- single line)
    _rect(ax, 40, y, W - 80, 100, REDBG,   ec=RED,   lw=2, zorder=4)
    _rect(ax, 40, y, 10,     100, RED,               zorder=6)
    _st(ax, CX, y + 22, "MYTH: Fine-tune first.", 40, RED,   bold=True, max_w=W - 100)
    y += 116

    # TRUTH pill  (25 chars x 40pt bold = 928 px < CW=1000 -- single line)
    _rect(ax, 40, y, W - 80, 100, GREENBG, ec=GREEN, lw=2, zorder=4)
    _rect(ax, 40, y, 10,     100, GREEN,             zorder=6)
    _st(ax, CX, y + 22, "TRUTH: Prompts, then RAG.", 40, GREEN, bold=True, max_w=W - 100)
    y += 116

    _div(ax, y, ACCENT, alpha=0.5); y += 24

    # This string wraps to 2 lines at 44pt -- chained y handles it correctly
    y = _st(ax, CX, y, "Fine-tuning wins in 3 cases.", 44, ACCL, bold=True, max_w=W)
    ax.text(CX, y + 16, chr(8595), fontsize=52, color=ACCENT,
            ha="center", va="top", zorder=5)

    return _save(fig, "s1_hook.png")


# ---------------------------------------------------------------------------
# S2  What Is Fine-Tuning
# ---------------------------------------------------------------------------
def s2_what():
    fig, ax = _fig()
    _chrome(ax)

    y = 200
    y = _st(ax, CX, y, "WHAT IS",      68, GRAY2,  bold=True)
    y = _st(ax, CX, y, "FINE-TUNING?", 80, ACCENT, bold=True, max_w=W)

    y += 16; _div(ax, y, ACCENT, alpha=0.5); y += 20

    # All body texts verified <= 950 px at 40pt normal
    y = _card(ax, y, GREEN,  "WHAT IT DOES",   "Changes model weights forever.")
    y = _card(ax, y, YELLOW, "HOW IT DIFFERS",  "Permanent, not just a prompt.")
    y = _card(ax, y, RED,    "THE REAL COST",   "Data, GPU time, and upkeep.")

    y += 10
    _st(ax, CX, y, "Know before you build.", 40, ACCL, bold=True, max_w=W - 40)

    return _save(fig, "s2_what.png")


# ---------------------------------------------------------------------------
# S3  RAG vs Fine-Tuning
# ---------------------------------------------------------------------------
def s3_rag_vs():
    fig, ax = _fig()
    _chrome(ax)

    y = 190
    y = _st(ax, CX, y, "RAG vs",     68, GRAY2,  bold=True)
    y = _st(ax, CX, y, "FINE-TUNING", 80, ACCENT, bold=True, max_w=W)
    y = _st(ax, CX, y + 10, "They solve different problems.", 40, GRAY2, max_w=W - 40)

    y += 16; _div(ax, y, ACCENT, alpha=0.5); y += 20

    y = _card(ax, y, CYAN,   "USE RAG WHEN",    "Use when data changes often.")
    y = _card(ax, y, ACCENT, "FINE-TUNE WHEN",  "Output style must be fixed.")
    y = _card(ax, y, GRAY2,  "DO NEITHER WHEN", "Better prompting solves it.")

    return _save(fig, "s3_rag_vs.png")


# ---------------------------------------------------------------------------
# S4  When to Fine-Tune
# ---------------------------------------------------------------------------
def s4_when_ft():
    fig, ax = _fig()
    _chrome(ax)

    y = 200
    y = _st(ax, CX, y,     "FINE-TUNE", 80, ACCENT, bold=True, max_w=W)
    y = _st(ax, CX, y + 8, "ONLY WHEN:", 52, WHITE,  bold=True, max_w=W - 40)

    y += 16; _div(ax, y, ACCENT, alpha=0.5); y += 20

    # "PROMPT ENGINEERING FAILS" wraps to 2 lines at 52pt
    # auto_card measures the wrap and sizes the card correctly
    y = _card(ax, y, GREEN,  "CONSISTENT FORMAT",       "Exact output format required.")
    y = _card(ax, y, YELLOW, "PROMPT ENGINEERING FAILS", "Model ignores instructions.")
    y = _card(ax, y, CYAN,   "LATENCY MATTERS",          "Shorter prompts reduce costs.")

    return _save(fig, "s4_when_ft.png")


# ---------------------------------------------------------------------------
# S5  When NOT to Fine-Tune
# ---------------------------------------------------------------------------
def s5_dont():
    fig, ax = _fig()
    _chrome(ax)

    y = 200
    y = _st(ax, CX, y,     "DO NOT",         80, RED,   bold=True, max_w=W)
    y = _st(ax, CX, y + 8, "FINE-TUNE WHEN:", 52, WHITE, bold=True, max_w=W - 40)

    y += 16; _div(ax, y, RED, alpha=0.5); y += 20

    y = _card(ax, y, RED,    "NO TRAINING DATA",  "500+ clean examples minimum.")
    y = _card(ax, y, ACCENT, "RAG SOLVES IT",     "Use retrieval for live data.")
    y = _card(ax, y, GRAY2,  "POOR BASE QUALITY", "FT wont fix a bad base model.")

    y += 10
    _st(ax, CX, y, "Most teams hit one of these.", 34, GRAY2, max_w=W - 40)

    return _save(fig, "s5_dont.png")


# ---------------------------------------------------------------------------
# S6  The Real Cost
# ---------------------------------------------------------------------------
def s6_cost():
    fig, ax = _fig()
    _chrome(ax)

    y = 200
    y = _st(ax, CX, y, "THE REAL",   68, GRAY2, bold=True)
    y = _st(ax, CX, y, "COST OF FT", 80, RED,   bold=True, max_w=W)

    y += 16; _div(ax, y, RED, alpha=0.5); y += 20

    y = _card(ax, y, RED,    "DATA COLLECTION",   "500 to 5000 examples needed.")
    y = _card(ax, y, ACCENT, "GPU TRAINING TIME",  "Hours to days plus retries.")
    y = _card(ax, y, GRAY2,  "CONTINUOUS UPKEEP", "Retrain when the API changes.")

    y += 10
    _st(ax, CX, y, "RAG sidesteps all of this.", 40, ACCENT, bold=True, max_w=W - 40)

    return _save(fig, "s6_cost.png")


# ---------------------------------------------------------------------------
# S7  CTA
# ---------------------------------------------------------------------------
def s7_cta():
    fig, ax = _fig()
    _chrome(ax)

    y = 220
    y = _st(ax, CX, y,     "STOP.",       80, RED,   bold=True, max_w=W)
    y = _st(ax, CX, y + 8, "START HERE.", 64, GREEN, bold=True, max_w=W)

    y += 16; _div(ax, y, ACCENT, alpha=0.5); y += 20

    # Both titles wrap to 2 lines -- auto_card sizes each card correctly
    y = _card(ax, y, RED,   "STOP FINE-TUNING FIRST",  "Try prompts and RAG first.")
    y = _card(ax, y, GREEN, "START WITH THIS ORDER",    "Prompts. RAG. Then fine-tune.")

    y += 16
    _st(ax, CX, y, "Follow: Data & AI with Varath", 36, ACCL, bold=True, max_w=W - 40)

    return _save(fig, "s7_cta.png")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def build_video(output_dir=None) -> "pathlib.Path":
    """
    Full MP4 pipeline: slides → TTS → Ken Burns → captions → MP4.
    Mirrors the S1 build pattern using build_short_engine.
    Returns Path to the finished .mp4 file.
    """
    import pathlib as _pl, shutil as _sh
    from pipeline.build_engine import ShortConfig, build_short as build_short_engine

    _root = _pl.Path(__file__).parent
    out_dir = _pl.Path(output_dir) if output_dir else _root / "output" / 'finetune'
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
        title      = 'Fine-Tuning vs RAG: Which One Should You Use?',
        output_dir = out_dir,
        narrations = NARRATIONS,
        slides     = [_wrap(s1_hook), _wrap(s2_what), _wrap(s3_rag_vs), _wrap(s4_when_ft), _wrap(s5_dont), _wrap(s6_cost), _wrap(s7_cta)],
        accent     = '#FF9800',
        series_id  = 'S2',
        episode    = 3,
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
    out_dir = _pl.Path(__file__).parent / "slides_finetune"
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    paths.append(s1_hook())
    paths.append(s2_what())
    paths.append(s3_rag_vs())
    paths.append(s4_when_ft())
    paths.append(s5_dont())
    paths.append(s6_cost())
    paths.append(s7_cta())
    return [p for p in paths if p is not None]


if __name__ == "__main__":
    from pipeline.orchestrator import run_pipeline
    result = run_pipeline(
        topic="Fine-Tuning vs RAG: Which Should You Use?",
        slide_script="short_finetune.py",
    )
    if not result.qa_passed:
        import sys; sys.exit(1)
