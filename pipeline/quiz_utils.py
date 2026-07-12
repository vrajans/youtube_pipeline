"""
quiz_utils.py — Quiz slide generator for YouTube Shorts pipeline.

Generates two companion slides:
  1. Question slide — shows the question + 3 options (A/B/C), viewer has ~3s to think
  2. Answer slide   — reveals the correct answer in the accent colour

These are inserted as a "pattern interrupt" between slides 4-5 to boost
completion rate. Viewers stop to think = YouTube counts as engaged view.

Usage
-----
    from pipeline.quiz_utils import make_quiz_slides

    q_slide, a_slide = make_quiz_slides(
        question   = "When should you use RAG instead of fine-tuning?",
        options    = [
            "When you want to change the model's tone",
            "When the information changes or is private",
            "When you need faster inference",
        ],
        correct_idx = 1,             # 0-indexed — option B is correct
        accent_color = "#00BCD4",    # match the Short's identity colour
        out_dir      = tmp_dir,
    )
    # Insert q_slide and a_slide into SLIDE_RENDERERS list

Design
------
  Question slide: dark background, question at top (large), A/B/C option cards below,
                  "Pause and answer!" prompt at bottom.
  Answer slide:   same layout, correct option highlighted in accent colour,
                  wrong options dimmed, "Correct answer:" label.
"""
from __future__ import annotations

from pathlib import Path

# ── Dimensions (same as Short pipeline) ──────────────────────────────────────
W, H = 1080, 1920
DPI  = 100
CX   = W // 2

# ── Palette ───────────────────────────────────────────────────────────────────
BG     = "#05080E"
BG2    = "#091218"
BG3    = "#0E1E26"
BG4    = "#142430"
WHITE  = "#FFFFFF"
GRAY1  = "#E0E0E0"
GRAY2  = "#9E9E9E"
GRAY3  = "#455A64"
GREEN  = "#66BB6A"
RED    = "#EF5350"
YELLOW = "#FFC107"

OPTION_LABELS = ["A", "B", "C", "D"]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_fig(bg: str = BG):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
    fig.patch.set_facecolor(bg)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    return fig, ax


def _save(fig, path: Path) -> Path:
    import matplotlib.pyplot as plt
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, bbox_inches="tight", pad_inches=0)
    plt.close(fig)
    return path


def _rect(ax, x, y, w, h, color, ec=None, lw=2, alpha=1.0, zorder=3):
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h,
        boxstyle="square,pad=0",
        facecolor=color,
        edgecolor=ec if ec else color,
        linewidth=lw if ec else 0,
        alpha=alpha,
        zorder=zorder,
    ))


def _accent_bar(ax, accent: str, y: int = 0, h: int = 14):
    _rect(ax, 0, y, W, h, accent, zorder=10)


def _hex_lighten(hex_color: str, factor: float = 0.15) -> str:
    """Blend hex colour toward white by factor (0=unchanged, 1=white)."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    r2 = int(r + (255 - r) * factor)
    g2 = int(g + (255 - g) * factor)
    b2 = int(b + (255 - b) * factor)
    return f"#{r2:02X}{g2:02X}{b2:02X}"


# ── Option card renderer ───────────────────────────────────────────────────────

def _draw_option_card(
    ax,
    x: int, y: int, w: int, h: int,
    label: str,
    text: str,
    bg: str,
    edge: str,
    label_color: str,
    text_color: str,
    lw: float = 2,
    alpha: float = 1.0,
    zorder: int = 5,
):
    _rect(ax, x, y, w, h, bg, ec=edge, lw=lw, alpha=alpha, zorder=zorder)

    # Left label badge
    _rect(ax, x, y, 70, h, edge, alpha=alpha * 0.9, zorder=zorder + 1)
    ax.text(x + 35, y + h / 2, label,
            fontsize=34, color=WHITE, ha="center", va="center",
            fontweight="bold", alpha=alpha, zorder=zorder + 2)

    # Option text — wrap long lines manually
    words = text.split()
    lines, line = [], []
    for word in words:
        line.append(word)
        if len(" ".join(line)) > 28:   # rough char-width threshold
            lines.append(" ".join(line[:-1]))
            line = [word]
    lines.append(" ".join(line))

    ty = y + (h - len(lines) * 38) / 2
    for ln in lines:
        ax.text(x + 92, ty, ln,
                fontsize=30, color=text_color, ha="left", va="top",
                fontweight="bold", alpha=alpha, zorder=zorder + 2)
        ty += 38


# ── Public API ────────────────────────────────────────────────────────────────

def make_quiz_slides(
    question: str,
    options: list[str],
    correct_idx: int,
    accent_color: str = "#00BCD4",
    out_dir: Path = Path("."),
    prefix: str = "quiz",
) -> tuple[Path, Path]:
    """
    Generate a question slide + answer reveal slide.

    Parameters
    ----------
    question    : str        — The quiz question.
    options     : list[str]  — 2 to 4 answer options.
    correct_idx : int        — 0-indexed index of the correct answer.
    accent_color: str        — Hex colour matching the Short's identity.
    out_dir     : Path       — Directory to write the two PNGs.
    prefix      : str        — Filename prefix (e.g. "quiz" → quiz_q.png, quiz_a.png).

    Returns
    -------
    (question_slide_path, answer_slide_path)
    """
    out_dir = Path(out_dir)
    q_path  = out_dir / f"{prefix}_q.png"
    a_path  = out_dir / f"{prefix}_a.png"

    assert 2 <= len(options) <= 4, "Need 2-4 options"
    assert 0 <= correct_idx < len(options), "correct_idx out of range"

    accd = _hex_lighten(accent_color, -0.3)   # darker shade for bg
    light = _hex_lighten(accent_color, 0.2)   # lighter for text

    # ── QUESTION SLIDE ────────────────────────────────────────────────────────
    fig, ax = _make_fig(BG)
    _accent_bar(ax, accent_color, y=0, h=14)

    # Quiz badge
    _rect(ax, CX - 120, 36, 240, 60, BG3, ec=YELLOW, lw=2, zorder=6)
    ax.text(CX, 56, "QUIZ TIME",
            fontsize=32, color=YELLOW, ha="center", va="top",
            fontweight="bold", zorder=7)

    # Question
    _rect(ax, 30, 130, W - 60, 380, BG2, ec=accent_color, lw=3, zorder=5)
    # Word-wrap question
    words = question.split()
    q_lines, line = [], []
    for word in words:
        line.append(word)
        if len(" ".join(line)) > 30:
            q_lines.append(" ".join(line[:-1]))
            line = [word]
    q_lines.append(" ".join(line))

    qy = 160
    for ln in q_lines:
        ax.text(CX, qy, ln,
                fontsize=36, color=WHITE, ha="center", va="top",
                fontweight="bold", zorder=6)
        qy += 52

    # Option cards
    card_h = 130
    gap    = 18
    cy     = 540
    for i, opt in enumerate(options):
        _draw_option_card(
            ax,
            x=30, y=cy, w=W - 60, h=card_h,
            label=OPTION_LABELS[i],
            text=opt,
            bg=BG3,
            edge=accent_color,
            label_color=accent_color,
            text_color=GRAY1,
        )
        cy += card_h + gap

    # Pause prompt
    pause_y = cy + 40
    _rect(ax, 60, pause_y, W - 120, 90, "#0A1A08", ec=GREEN, lw=2, zorder=5)
    ax.text(CX, pause_y + 18, "Pause and answer!",
            fontsize=32, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, pause_y + 58, "Answer on the next slide.",
            fontsize=26, color=GRAY3, ha="center", va="top", zorder=6)

    _save(fig, q_path)

    # ── ANSWER SLIDE ──────────────────────────────────────────────────────────
    fig, ax = _make_fig(BG)
    _accent_bar(ax, accent_color, y=0, h=14)

    # Correct banner
    _rect(ax, 30, 36, W - 60, 76, "#0A1A08", ec=GREEN, lw=3, zorder=6)
    ax.text(CX, 56, "Correct answer:",
            fontsize=34, color=GREEN, ha="center", va="top",
            fontweight="bold", zorder=7)

    # Question (smaller, dimmed)
    qy = 148
    for ln in q_lines:
        ax.text(CX, qy, ln,
                fontsize=28, color=GRAY2, ha="center", va="top",
                zorder=6)
        qy += 42

    # Option cards — correct highlighted, others dimmed
    cy = qy + 40
    for i, opt in enumerate(options):
        is_correct = i == correct_idx
        _draw_option_card(
            ax,
            x=30, y=cy, w=W - 60, h=card_h,
            label=OPTION_LABELS[i],
            text=opt,
            bg=("#0A1A08" if is_correct else BG2),
            edge=(GREEN if is_correct else GRAY3),
            label_color=(GREEN if is_correct else GRAY3),
            text_color=(WHITE if is_correct else GRAY3),
            lw=(4 if is_correct else 1),
            alpha=(1.0 if is_correct else 0.5),
        )
        if is_correct:
            ax.text(W - 56, cy + card_h / 2, "✓",
                    fontsize=48, color=GREEN, ha="right", va="center",
                    fontweight="bold", zorder=8)
        cy += card_h + gap

    # Explanation / why box
    why_y = cy + 40
    _rect(ax, 30, why_y, W - 60, 200, BG3, ec=accent_color, lw=2, zorder=5)
    ax.text(CX, why_y + 24, "Why?",
            fontsize=30, color=accent_color, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, why_y + 76, options[correct_idx],
            fontsize=28, color=WHITE, ha="center", va="top",
            fontweight="bold", zorder=6)
    ax.text(CX, why_y + 128, "Covered in this Short ↑",
            fontsize=24, color=GRAY2, ha="center", va="top", zorder=6)

    _save(fig, a_path)

    return q_path, a_path


# ── Quick test ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    from pathlib import Path
    q, a = make_quiz_slides(
        question    = "When should you use RAG instead of fine-tuning?",
        options     = [
            "When you want to change the model's tone",
            "When the information changes or is private",
            "When you need faster inference",
        ],
        correct_idx = 1,
        accent_color = "#00BCD4",
        out_dir      = Path("output/quiz_test"),
    )
    print(f"Question slide: {q}")
    print(f"Answer slide:   {a}")
