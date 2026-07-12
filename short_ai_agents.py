#!/usr/bin/env python3
"""
short_ai_agents.py  S2 E1: AI Agents  (Indigo palette #5C6BC0)
7 slides for YouTube Shorts / Instagram Reels  1080x1920
PERMANENT LAYOUT RULE: all Y positions chained.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent / "pipeline"))
import render_utils as ru

BG      = "#060814"
BG2     = "#0D1228"
BG3     = "#152040"
ACCENT  = "#5C6BC0"
ACCD    = "#3949AB"
ACCL    = "#9FA8DA"
WHITE   = "#FFFFFF"
GRAY1   = "#E8EAF6"
GRAY2   = "#9FA8DA"
GRAY3   = "#3D4470"
YELLOW  = "#FFD54F"
GREEN   = "#69F0AE"
RED     = "#EF5350"
PURPLE  = "#CE93D8"
PURPBG  = "#1A0A2E"
ORANGE  = "#F0883E"
GREENBG = "#0A1A0A"
REDBG   = "#1A0505"

EP = "S2 . E1"
CH = "Data & AI with Varath"
W  = ru.W
CX = ru.CX

NARRATIONS = [
    "Everyone is building AI agents. Most are just if-else loops with an API key. Here is what a real agent does.",
    "An agent is a loop. Model reads a goal, picks a tool, runs it, reads the result, picks the next step. Repeat.",
    "The tools make it powerful. Search. Write a file. Query a database. The model decides which tool and when.",
    "The hard part is not the model. It is reliability. Agents loop forever. They hallucinate tool outputs.",
    "Production agents need guardrails. Max steps. Retry logic. Human checkpoints. Without these they break silently.",
    "The hype says agents replace workers. Truth: they replace repetitive steps. The guardrail builder still wins.",
    "Stop asking if AI replaces you. Start asking which task you hand to an agent this week. Follow for more.",
]


def _fig():      return ru.make_fig(BG)
def _chrome(ax): ru.chrome(ax, EP, CH, accent=ACCENT, accl=ACCL, gray3=GRAY3)
def _save(fig, name):
    out = pathlib.Path(__file__).parent / "slides_ai_agents" / name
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

    y = 210
    y = _st(ax, CX, y,     "EVERYONE IS BUILDING", 50, GRAY2, bold=True)
    y = _st(ax, CX, y + 8, "AI AGENTS.",            96, WHITE, bold=True, max_w=W)

    y += 16; _div(ax, y, ACCENT, alpha=0.5); y += 16

    y = _st(ax, CX, y,      "Most are just if-else loops",  52, YELLOW, bold=True, max_w=W - 40)
    y = _st(ax, CX, y + 6,  "with an API key.",             52, YELLOW, bold=True, max_w=W - 40)
    y = _st(ax, CX, y + 10, "That is 90% of AI agents.",    38, GRAY2,              max_w=W - 60)

    y += 16; _div(ax, y, GRAY3); y += 16

    # HYPE pill  (23 chars x 40pt bold = 857px < W-100=980)
    _rect(ax, 40, y, W - 80, 100, PURPBG,  ec=PURPLE, lw=2, zorder=4)
    _rect(ax, 40, y, 10,     100, PURPLE,             zorder=6)
    _st(ax, CX, y + 22, "HYPE: Replace all jobs.", 40, PURPLE, bold=True, max_w=W - 100)
    y += 116

    # TRUTH pill  (25 chars x 40pt bold = 928px < W-100=980)
    _rect(ax, 40, y, W - 80, 100, GREENBG, ec=GREEN,  lw=2, zorder=4)
    _rect(ax, 40, y, 10,     100, GREEN,              zorder=6)
    _st(ax, CX, y + 22, "TRUTH: A loop plus tools.", 40, GREEN, bold=True, max_w=W - 100)
    y += 116

    _div(ax, y, ACCENT, alpha=0.5); y += 24
    y = _st(ax, CX, y, "Here is what a REAL agent does.", 44, ACCL, bold=True, max_w=W)
    ax.text(CX, y + 16, chr(8595), fontsize=52, color=ACCENT,
            ha="center", va="top", zorder=5)
    return _save(fig, "s1_hook.png")


# ---------------------------------------------------------------------------
# S2  The Loop (4-step flow with arrows)
# ---------------------------------------------------------------------------
def s2_the_loop():
    fig, ax = _fig(); _chrome(ax)

    y = 190
    y = _st(ax, CX, y, "AN AGENT IS A LOOP", 68, ACCENT, bold=True)
    y += 16; _div(ax, y, ACCENT, alpha=0.5); y += 20

    steps = [
        (ACCENT, "1. READ GOAL",   "What needs to be done?"),
        (PURPLE, "2. PICK TOOL",   "Which tool fits this step?"),
        (GREEN,  "3. RUN TOOL",    "Execute. Get the result."),
        (ORANGE, "4. READ RESULT", "Did it work? Next step."),
    ]
    for i, (col, title, body) in enumerate(steps):
        last = (i == len(steps) - 1)
        gap  = 14 if last else 32
        ny   = ru.auto_card(ax, y, col, title, body,
                            title_size=46, body_size=36,
                            card_bg=BG3, card_gap=gap,
                            gap_top=18, gap_mid=12, gap_bot=18)
        if not last:
            _arrow(ax, ny, col)
        y = ny

    y += 14
    _rect(ax, 200, y, W - 400, 76, ACCD, ec=ACCENT, lw=2, alpha=0.9, zorder=5)
    _st(ax, CX, y + 14, "REPEAT until done", 42, WHITE, bold=True)
    return _save(fig, "s2_the_loop.png")


# ---------------------------------------------------------------------------
# S3  Tools (4 tools)
# ---------------------------------------------------------------------------
def s3_tools():
    fig, ax = _fig(); _chrome(ax)

    # "THE TOOLS MAKE IT" = 18 chars x 58pt bold = 918px < 1040  -> 1 line
    # "POWERFUL." = 9 chars x 80pt bold = 670px < 1080  -> 1 line
    y = 190
    y = _st(ax, CX, y,     "THE TOOLS MAKE IT", 58, ACCENT, bold=True)
    y = _st(ax, CX, y + 4, "POWERFUL.",         80, WHITE,  bold=True)
    y += 14; _div(ax, y, ACCENT, alpha=0.5); y += 18

    tools = [
        ("#29B6F6", "SEARCH",   "Web, docs, internal knowledge base."),
        (GREEN,     "FILE OPS", "Read, write, create any file."),
        (YELLOW,    "DATABASE", "SQL, NoSQL, vector stores."),
        (PURPLE,    "API CALL", "Any external service, on demand."),
    ]
    for col, title, body in tools:
        y = ru.auto_card(ax, y, col, title, body,
                         title_size=46, body_size=34,
                         card_bg=BG3, card_gap=16,
                         gap_top=16, gap_mid=10, gap_bot=16)

    y += 10; _div(ax, y, ACCENT, alpha=0.4); y += 18
    _st(ax, CX, y, "Model decides which tool and when.", 40, ACCL, bold=True, max_w=W - 40)
    return _save(fig, "s3_tools.png")


# ---------------------------------------------------------------------------
# S4  The Hard Part
# ---------------------------------------------------------------------------
def s4_hard_part():
    fig, ax = _fig(); _chrome(ax)

    # "It is RELIABILITY." at 72pt wraps naturally to 2 lines -> chained Y
    # "HALLUCINATED OUTPUT" = 19 chars x 46pt bold = 813px < 950 -> 1 line
    # Body texts verified <=34 chars at 34pt = <900px < 950 -> 1 line each
    y = 190
    y = _st(ax, CX, y,     "THE HARD PART",       64, RED,   bold=True)
    y = _st(ax, CX, y + 6, "is not the model.",   44, GRAY2, max_w=W - 40)
    y += 16
    y = _st(ax, CX, y,     "It is RELIABILITY.",  72, RED,   bold=True, max_w=W - 40)
    y += 20

    failures = [
        (RED,    "INFINITE LOOPS",      "Loops same tool until token limit."),
        (YELLOW, "HALLUCINATED OUTPUT", "Tool error? Agent invents result."),
        (PURPLE, "SILENT FAILURES",     "Fails at step 3. Agent continues."),
    ]
    for col, title, body in failures:
        y = ru.auto_card(ax, y, col, title, body,
                         title_size=46, body_size=34,
                         card_bg=BG3, card_gap=16,
                         gap_top=18, gap_mid=12, gap_bot=18)
    return _save(fig, "s4_hard_part.png")


# ---------------------------------------------------------------------------
# S5  Guardrails
# ---------------------------------------------------------------------------
def s5_guardrails():
    fig, ax = _fig(); _chrome(ax)

    # "PRODUCTION AGENTS" = 17 chars x 52pt bold = 823px < 1040  -> 1 line
    y = 200
    y = _st(ax, CX, y,     "PRODUCTION AGENTS", 52, GREEN, bold=True)
    y = _st(ax, CX, y + 8, "need guardrails.",  52, GRAY2, max_w=W - 40)
    y += 14; _div(ax, y, GREEN, alpha=0.5); y += 18

    guards = [
        (GREEN,  "MAX STEPS",         "Cap at N. Stop and report back."),
        (YELLOW, "RETRY LOGIC",       "Fail? Retry 3x. Log errors always."),
        (PURPLE, "HUMAN CHECKPOINTS", "Pause for human approval first."),
    ]
    for col, title, body in guards:
        y = _card(ax, y, col, title, body)

    y += 14
    y = ru.auto_card(ax, y, RED, "WITHOUT THESE",
                     "Silent breakage at 3am.", card_bg=REDBG)
    return _save(fig, "s5_guardrails.png")


# ---------------------------------------------------------------------------
# S6  Hype vs Truth
# ---------------------------------------------------------------------------
def s6_punchline():
    fig, ax = _fig(); _chrome(ax)

    y = 200
    y = _st(ax, CX, y, "THE REAL PICTURE", 68, ACCENT, bold=True)
    y += 14; _div(ax, y, ACCENT, alpha=0.5); y += 18

    y = ru.auto_card(ax, y, PURPLE, "THE HYPE SAYS",
                     "Agents replace workers. Full automation. No humans needed.",
                     card_bg=PURPBG, card_gap=20)

    y = _st(ax, CX, y + 10, "VS", 52, GRAY3, bold=True)
    y += 10

    y = ru.auto_card(ax, y, GREEN, "THE TRUTH IS",
                     "Agents replace repetitive steps. Humans build and guard them.",
                     card_bg=GREENBG, card_gap=20)

    y += 14; _div(ax, y, YELLOW, alpha=0.5); y += 20
    _st(ax, CX, y, "The guardrail builder still wins.", 52, YELLOW, bold=True, max_w=W - 40)
    return _save(fig, "s6_punchline.png")


# ---------------------------------------------------------------------------
# S7  CTA
# ---------------------------------------------------------------------------
def s7_cta():
    fig, ax = _fig(); _chrome(ax)

    y = 220
    y = _card(ax, y, RED,   "STOP ASKING",  "Will AI replace me?")
    y += 10
    ax.text(CX, y, chr(8595), fontsize=56, color=GRAY3,
            ha="center", va="top", zorder=5)
    y += 72
    y = _card(ax, y, GREEN, "START ASKING", "Which task can I give to an agent?")

    y += 14; _div(ax, y, ACCENT, alpha=0.4); y += 18

    y = _card(ax, y, ACCENT, "YOUR ACTION NOW",
              "Comment one task you would automate.")

    y += 14
    _st(ax, CX, y, "Follow: Data & AI with Varath", 40, ACCL, bold=True, max_w=W - 40)
    return _save(fig, "s7_cta.png")





def export_remotion_json(audio_path: str = "") -> "pathlib.Path":
    """
    Export slide_data.json for the Remotion renderer.
    Returns path to the written JSON file.
    """
    import pathlib as _pl
    import sys as _sys
    _sys.path.insert(0, str(_pl.Path(__file__).parent / "pipeline"))
    from pipeline.remotion_exporter import (
        RemotionExporter, ShortData, SlideData,
        PillData, CardData, StepData,
    )

    data = ShortData(
        title      = "AI Agents: What They Actually Do vs the Hype",
        series     = "S2", episode = 1,
        accent     = "#5C6BC0", bg = "#060814",
        channel    = "Data & AI with Varath",
        fps        = 30,
        audio_path = audio_path or "public/audio/combined.mp3",
        slides     = [
            SlideData(
                id=1, type="hook",
                start_frame=0, duration_frames=90,
                narration=NARRATIONS[0],
                heading="EVERYONE IS BUILDING", subheading="AI AGENTS.",
                pills=[
                    PillData("HYPE: Replace all jobs.",   "purple"),
                    PillData("TRUTH: A loop plus tools.", "green"),
                ],
                tagline="Here is what a REAL agent does.",
            ),
            SlideData(
                id=2, type="flow_steps",
                start_frame=90, duration_frames=90,
                narration=NARRATIONS[1],
                heading="AN AGENT IS A LOOP",
                steps=[
                    StepData("1. READ GOAL",   "What needs to be done?",     "#5C6BC0"),
                    StepData("2. PICK TOOL",   "Which tool fits this step?", "#CE93D8"),
                    StepData("3. RUN TOOL",    "Execute. Get the result.",   "#69F0AE"),
                    StepData("4. READ RESULT", "Did it work? Next step.",    "#F0883E"),
                ],
                repeat_label="REPEAT until done",
            ),
            SlideData(
                id=3, type="cards",
                start_frame=180, duration_frames=90,
                narration=NARRATIONS[2],
                heading="THE TOOLS MAKE IT|POWERFUL.",
                cards=[
                    CardData("SEARCH",   "Web, docs, internal knowledge base.", "#29B6F6"),
                    CardData("FILE OPS", "Read, write, create any file.",       "#69F0AE"),
                    CardData("DATABASE", "SQL, NoSQL, vector stores.",          "#FFD54F"),
                    CardData("API CALL", "Any external service, on demand.",    "#CE93D8"),
                ],
                tagline="Model decides which tool and when.",
            ),
            SlideData(
                id=4, type="impact",
                start_frame=270, duration_frames=90,
                narration=NARRATIONS[3],
                heading="THE HARD PART", subheading="is not the model.",
                impact_lines=["It is", "RELIABILITY."],
                cards=[
                    CardData("INFINITE LOOPS",      "Loops same tool until token limit.", "#EF5350"),
                    CardData("HALLUCINATED OUTPUT", "Tool error? Agent invents result.",  "#FFD54F"),
                    CardData("SILENT FAILURES",     "Fails at step 3. Agent continues.", "#CE93D8"),
                ],
            ),
            SlideData(
                id=5, type="cards",
                start_frame=360, duration_frames=90,
                narration=NARRATIONS[4],
                heading="PRODUCTION AGENTS",
                subheading="need guardrails.",
                cards=[
                    CardData("MAX STEPS",         "Cap at N. Stop and report back.",    "#69F0AE"),
                    CardData("RETRY LOGIC",       "Fail? Retry 3x. Log errors always.", "#FFD54F"),
                    CardData("HUMAN CHECKPOINTS", "Pause for human approval first.",    "#CE93D8"),
                ],
                warning_card=CardData("WITHOUT THESE", "Silent breakage at 3am.", "#EF5350", "#1A0505"),
            ),
            SlideData(
                id=6, type="comparison",
                start_frame=450, duration_frames=90,
                narration=NARRATIONS[5],
                heading="THE REAL PICTURE",
                left_card  = CardData("THE HYPE SAYS", "Agents replace workers. Full automation.",         "#CE93D8", "#1A0A2E"),
                right_card = CardData("THE TRUTH IS",  "Agents replace repetitive steps. Humans guard.", "#69F0AE", "#0A1A0A"),
                vs_label   = "VS",
                tagline    = "The guardrail builder still wins.",
            ),
            SlideData(
                id=7, type="cta",
                start_frame=540, duration_frames=90,
                narration  = NARRATIONS[6],
                stop_card  = CardData("STOP ASKING",  "Will AI replace me?",                   "#EF5350"),
                start_card = CardData("START ASKING", "Which task can I give to an agent?",    "#69F0AE"),
                action_card= CardData("YOUR ACTION NOW","Comment one task you would automate.","#5C6BC0"),
                channel_tag= "Follow: Data & AI with Varath",
            ),
        ],
    )

    exporter = RemotionExporter(data)
    return exporter.export()


def build_video(output_dir=None) -> "pathlib.Path":
    """
    Full MP4 pipeline: slides → TTS → Ken Burns → captions → MP4.
    Mirrors the S1 build pattern using build_short_engine.
    Returns Path to the finished .mp4 file.
    """
    import pathlib as _pl, shutil as _sh
    from pipeline.build_engine import ShortConfig, build_short as build_short_engine

    _root = _pl.Path(__file__).parent
    out_dir = _pl.Path(output_dir) if output_dir else _root / "output" / 'ai_agents'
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
        title      = 'AI Agents: What They Actually Do vs the Hype',
        output_dir = out_dir,
        narrations = NARRATIONS,
        slides     = [_wrap(s1_hook), _wrap(s2_the_loop), _wrap(s3_tools), _wrap(s4_hard_part), _wrap(s5_guardrails), _wrap(s6_punchline), _wrap(s7_cta)],
        accent     = '#5C6BC0',
        series_id  = 'S2',
        episode    = 1,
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
    out_dir = _pl.Path(__file__).parent / "slides_ai_agents"
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    paths.append(s1_hook())
    paths.append(s2_the_loop())
    paths.append(s3_tools())
    paths.append(s4_hard_part())
    paths.append(s5_guardrails())
    paths.append(s6_punchline())
    paths.append(s7_cta())
    return [p for p in paths if p is not None]


if __name__ == "__main__":
    from pipeline.orchestrator import run_pipeline
    result = run_pipeline(
        topic="AI Agents: What They Actually Do vs the Hype",
        slide_script="short_ai_agents.py",
    )
    if not result.qa_passed:
        import sys; sys.exit(1)
