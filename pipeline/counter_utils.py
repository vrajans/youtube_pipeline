"""
counter_utils.py -- Animated stat counter clip for YouTube Shorts pipeline.

Generates a short video clip (~2-3s) that counts a number from start_val
to end_val with an easing curve -- like "0% -> 73%" or "$0 -> $2.4M".

Usage
-----
    from pipeline.counter_utils import make_counter_clip

    clip = make_counter_clip(
        label       = "RAG improves accuracy by",
        start_val   = 0,
        end_val     = 73,
        unit        = "%",
        duration    = 2.5,
        accent_color = "#00BCD4",
        out_path    = tmp_dir / "stat_counter.mp4",
    )
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

W, H  = 1080, 1920
DPI   = 100
CX    = W // 2
FPS   = 30

BG    = "#05080E"
BG2   = "#091218"
BG3   = "#0E1E26"
WHITE = "#FFFFFF"
GRAY2 = "#9E9E9E"
GRAY3 = "#455A64"


def _ease_out_quad(t):
    return 1 - (1 - t) ** 2


def _ease_out_expo(t):
    if t >= 1.0:
        return 1.0
    return 1 - 2 ** (-10 * t)


def _render_frame(value, label, unit, accent_color, bg_color,
                  suffix_label, is_int, decimal_places, out_path):
    """Render one counter frame as PNG saved to out_path."""
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
    fig.patch.set_facecolor(bg_color)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")

    def _rect(x, y, w, h, color, ec=None, lw=2, alpha=1.0, zorder=3):
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h,
            boxstyle="square,pad=0",
            facecolor=color,
            edgecolor=ec if ec else color,
            linewidth=lw if ec else 0,
            alpha=alpha,
            zorder=zorder,
        ))

    # Accent bars
    _rect(0, 0, W, 14, accent_color, zorder=10)
    _rect(0, H - 14, W, 14, accent_color, zorder=10)

    # Background panel
    _rect(40, 560, W - 80, 800, BG2, ec=accent_color, lw=3, zorder=5)
    _rect(40, 560, W - 80, 10, accent_color, zorder=6)

    # Label
    ax.text(CX, 610, label,
            fontsize=34, color=GRAY2, ha="center", va="top",
            fontweight="bold", zorder=6)

    # Value
    val_str = "{:,}".format(int(round(value))) if is_int else "{:.{}f}".format(value, decimal_places)
    ax.text(CX, 690, "{}{}".format(val_str, unit),
            fontsize=160, color=accent_color, ha="center", va="top",
            fontweight="bold", zorder=6)

    if suffix_label:
        ax.text(CX, 1000, suffix_label,
                fontsize=32, color=WHITE, ha="center", va="top",
                fontweight="bold", zorder=6)

    fig.savefig(str(out_path), dpi=DPI, bbox_inches="tight", pad_inches=0)
    plt.close(fig)


def make_counter_clip(
    label,
    start_val,
    end_val,
    unit="%",
    duration=2.5,
    fps=FPS,
    accent_color="#00BCD4",
    bg_color=BG,
    out_path=None,
    suffix_label="",
    decimal_places=0,
    easing="expo",
):
    """
    Generate an animated counter video clip.

    Returns Path to the written .mp4 file.
    """
    if out_path is None:
        out_path = Path("counter.mp4")
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    ease_fn      = _ease_out_expo if easing == "expo" else _ease_out_quad
    is_int       = (decimal_places == 0)
    n_count      = int(duration * fps)
    hold_frames  = max(1, int(0.4 * fps))
    total_frames = n_count + hold_frames

    with tempfile.TemporaryDirectory() as tmp_dir:
        frames_dir = Path(tmp_dir) / "frames"
        frames_dir.mkdir()

        for i in range(total_frames):
            t     = i / n_count if i < n_count else 1.0
            eased = ease_fn(t)
            val   = start_val + (end_val - start_val) * eased

            _render_frame(
                value=val,
                label=label,
                unit=unit,
                accent_color=accent_color,
                bg_color=bg_color,
                suffix_label=suffix_label,
                is_int=is_int,
                decimal_places=decimal_places,
                out_path=frames_dir / "frame_{:05d}.png".format(i),
            )

        cmd = [
            "ffmpeg", "-y",
            "-framerate", str(fps),
            "-i", str(frames_dir / "frame_%05d.png"),
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "18",
            "-pix_fmt", "yuv420p",
            str(out_path),
        ]
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(
                "make_counter_clip ffmpeg failed:\n{}".format(r.stderr[-600:])
            )

    return out_path


if __name__ == "__main__":
    out = make_counter_clip(
        label="RAG improves accuracy by",
        start_val=0,
        end_val=73,
        unit="%",
        duration=2.5,
        accent_color="#00BCD4",
        out_path=Path("output/counter_test/stat_counter.mp4"),
        suffix_label="in production systems",
    )
    print("Counter clip:", out)
