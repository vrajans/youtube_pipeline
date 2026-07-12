"""
short_ai_replace_de.py — YouTube Short: "Will AI Replace Data Engineers?"

Title: "Will AI ACTUALLY Replace Data Engineers? (Honest Answer)"
Format: 1080x1920 vertical (native Shorts), ~55 seconds
Fear + Relief arc — broadest possible audience

Run:
    python short_ai_replace_de.py

Output: output/ai_replace_de/ai_replace_de.mp4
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
OUTPUT_DIR  = Path("output/ai_replace_de")
OUTPUT_PATH = OUTPUT_DIR / "ai_replace_de.mp4"

# ── Dimensions ─────────────────────────────────────────────────────────────────

# ── Palette ────────────────────────────────────────────────────────────────────
BG      = "#0A0F1A"   # very dark navy
BG2     = "#111827"
BG3     = "#1A2535"
ACCENT  = "#2196F3"   # blue — brand
ACCD    = "#1565C0"
ACCL    = "#64B5F6"
WHITE   = "#FFFFFF"
GRAY1   = "#E3F2FD"
GRAY2   = "#90CAF9"
GRAY3   = "#4A6680"
GREEN   = "#4CAF50"
GRENBG  = "#061A06"
GRNBDR  = "#2E7D32"
YELLOW  = "#FFC107"
ORANGE  = "#FF6D00"
RED     = "#EF5350"
REDBG   = "#1C0505"
REDBDR  = "#B71C1C"
CODEBG  = "#0A0F1A"
CX      = W // 2      # horizontal centre

# ── Voice ──────────────────────────────────────────────────────────────────────
VOICE   = "en-IN-PrabhatNeural"
RATE    = "+20%"
VOLUME  = "+15%"
PITCH   = "-2Hz"

# ── Narrations (7 slides) ──────────────────────────────────────────────────────
NARRATIONS = [
    # Slide 1 — Hook
    "Will AI replace data engineers? Here is the honest answer.",

    # Slide 2 — AI CAN
    "AI can already do this: generate boilerplate Python, write basic SQL, "
    "scaffold a dbt model. If that is your whole job — yes, you should be worried.",

    # Slide 3 — Code demo
    "Here is Claude generating a full ETL pipeline. Schema validation, "
    "error handling, retry logic — all in ten seconds.",

    # Slide 4 — BUT AI CANNOT
    "But AI cannot do this: understand that revenue means something "
    "completely different in three different source systems.",

    # Slide 5 — The real complexity
    "Stripe says revenue is gross. Salesforce says revenue is booked. "
    "The data warehouse says revenue is recognised. "
    "Which one does the CFO mean? AI has no idea.",

    # Slide 6 — The split
    "Engineers who only write code will be replaced. "
    "Engineers who use AI to code ten times faster "
    "and spend the rest on judgment, trust, and domain work — they will thrive.",

    # Slide 7 — CTA
    "Which one are you? Full breakdown on my channel, link above.",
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
# HELPERS (identical to short1_dbt.py)
# ══════════════════════════════════════════════════════════════════════════════

# TTS handled by pipeline.tts_utils
def _UNUSED_(): pass


# ── Matplotlib helpers ─────────────────────────────────────────────────────────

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


def _code_block(ax, lines: list[str], x: int, y: int, w: int,
                bg=CODEBG, font_size=28, line_h=None) -> int:
    lh    = line_h or int(font_size * 1.55)
    pad_x = 20
    pad_y = 18
    n     = len(lines)
    box_h = n * lh + pad_y * 2
    _rect(ax, x, y, w, box_h, CODEBG, ec=GRAY3, lw=1, zorder=5)
    _rect(ax, x, y, 6, box_h, ACCENT, zorder=6)
    cy = y + pad_y
    for raw in lines:
        if raw.startswith("#c:"):
            color, text = GRAY3, raw[3:]
        elif raw.startswith("#k:"):
            color, text = ACCL, raw[3:]
        elif raw.startswith("#s:"):
            color, text = GREEN, raw[3:]
        elif raw.startswith("#h:"):
            color, text = YELLOW, raw[3:]
            _rect(ax, x + 6, cy - 4, w - 6, lh, "#1A2A00", zorder=5)
        else:
            color, text = WHITE, raw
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
    """BIG fear hook — scroll-stopper."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=14)
    _accent_bar(ax, y=H - 14, h=14)
    _shorts_tag(ax)

    # Dark red tint on upper half for tension
    _rect(ax, 0, 0, W, 960, "#0F0505", zorder=1)

    cy = 380

    ax.text(CX, cy, "WILL AI",
            fontsize=96, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)

    ax.text(CX, cy + 140, "REPLACE",
            fontsize=96, color=RED, ha="center", va="top",
            fontweight="bold", zorder=5)

    ax.text(CX, cy + 280, "DATA ENGINEERS?",
            fontsize=68, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Divider
    _rect(ax, 80, cy + 400, W - 160, 6, RED, zorder=6)

    ax.text(CX, cy + 440, "The honest answer.",
            fontsize=52, color=YELLOW, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Year badge
    _rect(ax, CX - 120, cy + 560, 240, 70, REDBG, ec=RED, lw=2, zorder=5)
    ax.text(CX, cy + 595, "2026",
            fontsize=44, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)

    # Bottom question prompt
    _rect(ax, 60, 1420, W - 120, 110, BG3, zorder=5)
    ax.text(CX, 1435, "I've seen this question 50 times this week.",
            fontsize=30, color=GRAY1, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 1480, "Here it is.",
            fontsize=30, color=GRAY2, ha="center", va="top",
            zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_2_ai_can(out: Path) -> Path:
    """AI CAN — warning list with red theme."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    _shorts_tag(ax)

    # Red header bar
    _rect(ax, 0, 12, W, 130, REDBG, zorder=3)
    _rect(ax, 0, 12, W, 130, RED, ec=None, lw=0, alpha=0.15, zorder=4)
    ax.text(CX, 30, "[!]  AI CAN Already Do This:",
            fontsize=44, color=RED, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 90, "These skills are at risk.",
            fontsize=30, color="#FF8A80", ha="center", va="top",
            zorder=5)

    # Three danger items
    items = [
        ("Generate Python ETL boilerplate",
         "Give it a schema — it writes the pipeline."),
        ("Write SQL queries",
         "SELECT, JOINs, aggregations, window functions."),
        ("Scaffold dbt models",
         "Sources, staging, marts — full structure."),
    ]

    cy = 220
    for icon, title, sub in [
        ("[1]", items[0][0], items[0][1]),
        ("[2]", items[1][0], items[1][1]),
        ("[3]", items[2][0], items[2][1]),
    ]:
        _rect(ax, 60, cy, W - 120, 170, REDBG, ec=RED, lw=1, zorder=5)
        ax.text(100, cy + 20, icon,
                fontsize=38, color=RED, ha="left", va="top",
                fontweight="bold", zorder=6)
        ax.text(170, cy + 20, title,
                fontsize=38, color=WHITE, ha="left", va="top",
                fontweight="bold", zorder=6)
        ax.text(100, cy + 78, sub,
                fontsize=29, color=GRAY2, ha="left", va="top",
                zorder=6)
        cy += 198

    # Warning callout
    _rect(ax, 60, cy + 20, W - 120, 130, "#2A0A0A", ec=RED, lw=2, zorder=5)
    ax.text(CX, cy + 36, "If this is your WHOLE job —",
            fontsize=36, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy + 88, "yes, you should be worried.",
            fontsize=36, color="#FF8A80", ha="center", va="top",
            fontweight="bold", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_3_code_demo(out: Path) -> Path:
    """Code demo — AI writing ETL in 10 seconds."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    _shorts_tag(ax)

    ax.text(CX, 30, "AI writes this in 10 seconds:",
            fontsize=38, color=GRAY2, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Prompt box
    _rect(ax, 60, 110, W - 120, 130, "#0A1A0A", ec=GREEN, lw=1, zorder=5)
    ax.text(80, 120, "Prompt to Claude:",
            fontsize=26, color=GREEN, ha="left", va="top",
            fontweight="bold", zorder=6)
    ax.text(80, 158,
            '"Build a Python ETL: Stripe API -> Snowflake.\n'
            'Validate schema. Handle rate limits. Add tests."',
            fontsize=26, color=GRAY1, ha="left", va="top",
            fontstyle="italic", zorder=6)

    # Code block
    code_lines = [
        "#c:# Generated by Claude in 10 seconds",
        "#k:import requests, snowflake.connector",
        "#k:from tenacity import retry, stop_after_attempt",
        "",
        "#k:@retry(stop=stop_after_attempt(3))",
        "#k:def fetch_stripe_events(since: str):",
        "    #c:# Paginated Stripe API fetch",
        "    resp = requests.get(",
        '#s:        "https://api.stripe.com/v1/events",',
        '        params={"created[gt]": since},',
        '        headers={"Authorization": f"Bearer {KEY}"},',
        "    )",
        "#h:    resp.raise_for_status()",
        "#h:    return resp.json()[\"data\"]",
        "",
        "#k:def load_to_snowflake(rows: list):",
        "    conn = snowflake.connector.connect(**CREDS)",
        "    cur  = conn.cursor()",
        "#h:    cur.executemany(UPSERT_SQL, rows)  # idempotent",
    ]
    _code_block(ax, code_lines, x=40, y=258, w=W - 80, font_size=24, line_h=42)

    # Caption
    _rect(ax, 60, 1440, W - 120, 90, GRENBG, ec=GREEN, lw=1, zorder=5)
    ax.text(CX, 1450, "Validation + retries + tests — all included.",
            fontsize=30, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 1493, "This is NOT your competitive advantage.",
            fontsize=27, color=GRAY2, ha="center", va="top",
            zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_4_cannot(out: Path) -> Path:
    """BUT AI CANNOT — the turning point. Green theme = safety."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    _shorts_tag(ax)

    # Green header — signal: here is the safe zone
    _rect(ax, 0, 12, W, 130, GRENBG, zorder=3)
    _rect(ax, 0, 12, W, 130, GREEN, ec=None, lw=0, alpha=0.12, zorder=4)
    ax.text(CX, 28, "But AI CANNOT Do This:",
            fontsize=46, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, 90, "This is your moat.",
            fontsize=30, color="#A5D6A7", ha="center", va="top",
            zorder=5)

    # The core insight — big and clear
    cy = 210

    # Big statement
    _rect(ax, 60, cy, W - 120, 220, BG3, zorder=5)
    ax.text(CX, cy + 20,
            '"revenue"',
            fontsize=72, color=YELLOW, ha="center", va="top",
            fontweight="bold", fontstyle="italic", zorder=6)
    ax.text(CX, cy + 110,
            "means something DIFFERENT",
            fontsize=36, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy + 160,
            "in every source system.",
            fontsize=36, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)

    # Three systems
    cy2 = cy + 260
    systems = [
        ("Stripe",      "Gross revenue\n(includes refunds, fees)"),
        ("Salesforce",  "Booked revenue\n(not yet recognised)"),
        ("Data Warehouse", "Recognised revenue\n(accounting standard)"),
    ]
    colors = [ACCENT, ORANGE, GREEN]
    for i, (name, desc) in enumerate(systems):
        _rect(ax, 60, cy2, W - 120, 150, BG3, ec=colors[i], lw=2, zorder=5)
        ax.text(90, cy2 + 18, name,
                fontsize=36, color=colors[i], ha="left", va="top",
                fontweight="bold", zorder=6)
        for j, line in enumerate(desc.split("\n")):
            ax.text(90, cy2 + 68 + j * 38, line,
                    fontsize=30, color=GRAY1, ha="left", va="top",
                    zorder=6)
        cy2 += 172

    # Question
    _rect(ax, 60, cy2 + 10, W - 120, 100, "#1A1500", ec=YELLOW, lw=2, zorder=5)
    ax.text(CX, cy2 + 24,
            "Which one does the CFO mean?",
            fontsize=32, color=YELLOW, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy2 + 68,
            "AI has absolutely no idea.",
            fontsize=30, color=GRAY2, ha="center", va="top",
            zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_5_domain(out: Path) -> Path:
    """Domain knowledge = the real job."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    _shorts_tag(ax)

    ax.text(CX, 30, "The real data engineering job:",
            fontsize=38, color=GRAY2, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Three things AI can't do
    items = [
        ("[?]", "Business context",
         "Know that 'revenue' in the Q2 report\n"
         "means recognised, not booked."),
        ("[*]", "Stakeholder trust",
         "Be the person the CFO calls\n"
         "when the numbers don't match."),
        ("[~]", "Judgment calls",
         "Decide WHICH source to trust\n"
         "when three systems disagree."),
    ]

    cy = 140
    for icon, title, body in items:
        _rect(ax, 60, cy, W - 120, 210, BG3, ec=GREEN, lw=1, zorder=5)
        # Icon circle
        _rect(ax, 70, cy + 15, 100, 100, GRENBG, ec=GREEN, lw=2, zorder=6)
        ax.text(120, cy + 65, icon,
                fontsize=38, color=GREEN, ha="center", va="center",
                fontweight="bold", zorder=7)
        # Text
        ax.text(190, cy + 18, title,
                fontsize=40, color=WHITE, ha="left", va="top",
                fontweight="bold", zorder=6)
        for k, line in enumerate(body.split("\n")):
            ax.text(190, cy + 74 + k * 38, line,
                    fontsize=29, color=GRAY2, ha="left", va="top",
                    zorder=6)
        cy += 236

    # Bottom: the key takeaway
    _rect(ax, 60, cy + 20, W - 120, 130, "#0A1A0A", ec=GREEN, lw=2, zorder=5)
    ax.text(CX, cy + 36,
            "This is institutional knowledge.",
            fontsize=34, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy + 84,
            "It lives in your head. Not Claude's.",
            fontsize=31, color=GRAY1, ha="center", va="top",
            zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_6_split(out: Path) -> Path:
    """The two futures — who thrives vs who gets replaced."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=12)
    _shorts_tag(ax)

    ax.text(CX, 30, "Two types of data engineer:",
            fontsize=38, color=GRAY2, ha="center", va="top",
            fontweight="bold", zorder=5)

    # Left: replaced
    _rect(ax, 40, 120, 460, 700, REDBG, ec=RED, lw=2, zorder=5)
    ax.text(280, 140, "[X] At Risk",
            fontsize=38, color=RED, ha="center", va="top",
            fontweight="bold", zorder=6)
    _rect(ax, 40, 200, 460, 4, RED, zorder=6)
    risk_items = [
        "Writes boilerplate",
        "code manually",
        "",
        "Waits for tickets",
        "",
        "Only knows SQL",
        "and Python",
        "",
        "Doesn't talk to",
        "the business",
    ]
    ry = 220
    for item in risk_items:
        if item:
            ax.text(70, ry, item,
                    fontsize=30, color="#FF8A80", ha="left", va="top",
                    zorder=6)
        ry += 44

    # Right: thriving
    _rect(ax, 580, 120, 460, 700, GRENBG, ec=GREEN, lw=2, zorder=5)
    ax.text(810, 140, "[+] Thriving",
            fontsize=38, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)
    _rect(ax, 580, 200, 460, 4, GREEN, zorder=6)
    thrive_items = [
        "Uses AI to code",
        "10x faster",
        "",
        "Understands the",
        "business problem",
        "",
        "Builds trust with",
        "stakeholders",
        "",
        "Makes judgment",
        "calls AI can't",
    ]
    ty = 220
    for item in thrive_items:
        if item:
            ax.text(600, ty, item,
                    fontsize=30, color="#A5D6A7", ha="left", va="top",
                    zorder=6)
        ty += 44

    # VS divider
    ax.text(CX, 440, "VS",
            fontsize=60, color=YELLOW, ha="center", va="center",
            fontweight="bold", zorder=7)

    # Bottom message
    _rect(ax, 40, 850, W - 80, 130, BG3, zorder=5)
    ax.text(CX, 866,
            "The job is not writing code.",
            fontsize=34, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, 912,
            "The job is solving problems with data.",
            fontsize=32, color=GRAY2, ha="center", va="top",
            zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


def _slide_7_cta(out: Path) -> Path:
    """CTA — direct question + subscribe."""
    fig, ax = _make_fig(BG)
    _accent_bar(ax, y=0, h=14)
    _accent_bar(ax, y=H - 14, h=14)
    _shorts_tag(ax)

    # Big centred question
    cy = 420

    ax.text(CX, cy, "Which one",
            fontsize=78, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=5)
    ax.text(CX, cy + 112, "are YOU?",
            fontsize=86, color=YELLOW, ha="center", va="top",
            fontweight="bold", zorder=5)

    _rect(ax, 120, cy + 240, W - 240, 6, YELLOW, zorder=6)

    ax.text(CX, cy + 286, "Drop it in the comments.",
            fontsize=40, color=GRAY2, ha="center", va="top",
            zorder=5)

    # Channel pointer
    _rect(ax, 60, cy + 390, W - 120, 130, BG3, ec=ACCENT, lw=2, zorder=5)
    ax.text(CX, cy + 408,
            "Full breakdown on my channel",
            fontsize=38, color=ACCL, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, cy + 460,
            "Link above  ^",
            fontsize=34, color=ACCENT, ha="center", va="top",
            fontweight="bold", zorder=6)

    # Subscribe bar
    _rect(ax, 60, cy + 570, W - 120, 100, ACCD, zorder=5)
    ax.text(CX, cy + 620,
            "Like + Subscribe for weekly Data & AI videos",
            fontsize=29, color=WHITE, ha="center", va="center",
            fontweight="bold", zorder=6)

    _channel_badge(ax)
    return _save_slide(fig, out)


# ══════════════════════════════════════════════════════════════════════════════
# PIPELINE
# ══════════════════════════════════════════════════════════════════════════════

SLIDE_RENDERERS = [
    _slide_1_hook,
    _slide_2_ai_can,
    _slide_3_code_demo,
    _slide_4_cannot,
    _slide_5_domain,
    _slide_6_split,
    _slide_7_cta,
]

# ══════════════════════════════════════════════════════════════════════════════
# BUILD  — delegates to shared engine (pipeline/build_engine.py)
# ══════════════════════════════════════════════════════════════════════════════

def build_short() -> Path:
    cfg = ShortConfig(
        title       = 'Will AI Replace Data Engineers?',
        output_dir  = OUTPUT_DIR,
        narrations  = NARRATIONS,
        slides      = SLIDE_RENDERERS,
        accent      = ACCENT,
        series_id   = 'S1',
        episode     = 1,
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
