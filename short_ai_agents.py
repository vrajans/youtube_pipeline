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


if __name__ == "__main__":
    slides = [s1_hook, s2_the_loop, s3_tools, s4_hard_part,
              s5_guardrails, s6_punchline, s7_cta]
    for fn in slides:
        p = fn()
        print(f"  {p}")
    print("All 7 slides done.")
