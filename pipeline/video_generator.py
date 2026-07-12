"""
video_generator.py — Auto-generate an MP4 video from a script.

Pipeline:
  1. Generate professional 1920x1080 slide images (matplotlib, DIRECT — no pptx rendering)
  2. Split narration per slide via LLM
  3. Generate TTS audio per slide (edge-tts by default)
  4. Combine each slide image + audio into a video clip (ffmpeg)
  5. Concatenate all clips into the final .mp4

TTS Options (set TTS_ENGINE in .env):
  - edge_tts   : Microsoft Edge neural voices — FREE, high quality ✓ default
  - elevenlabs : ElevenLabs API — premium, voice cloning
  - gtts        : Google TTS — free, basic quality
  - pyttsx3     : Offline Windows SAPI voices

Requirements:
  pip install edge-tts Pillow matplotlib
  ffmpeg on PATH (https://ffmpeg.org/)
"""

from __future__ import annotations

import asyncio
import os
import re
import shutil
import subprocess
import tempfile
import textwrap as tw
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

from .config import cfg
from .script_generator import ScriptResult
from .utils import ffmpeg, ffprobe, ffmpeg_available
from . import llm_client

console = Console()


def _run_async(coro):
    """Run an async coroutine from sync code (thread-safe, works inside Streamlit)."""
    result = [None]
    exc    = [None]

    def _runner():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result[0] = loop.run_until_complete(coro)
        except Exception as e:
            exc[0] = e
        finally:
            loop.close()

    t = threading.Thread(target=_runner, daemon=True)
    t.start()
    t.join()
    if exc[0]:
        raise exc[0]
    return result[0]


# ── TTS voices ────────────────────────────────────────────────────────────────
EDGE_VOICES = {
    "male_indian":   "en-IN-PrabhatNeural",
    "female_indian": "en-IN-NeerjaNeural",
    "male_us":       "en-US-GuyNeural",
    "female_us":     "en-US-JennyNeural",
    "male_uk":       "en-GB-RyanNeural",
}

DEFAULT_VOICE = os.getenv("TTS_VOICE", "male_indian")
TTS_ENGINE    = os.getenv("TTS_ENGINE", "edge_tts")

VIDEO_W, VIDEO_H = 1920, 1080
FPS              = 30


@dataclass
class SlideNarration:
    slide_index: int
    slide_title: str
    narration: str
    audio_path: Optional[Path] = None
    image_path: Optional[Path] = None
    duration_sec: float = 0.0


@dataclass
class VideoResult:
    topic: str
    success: bool = False
    output_path: Optional[Path] = None
    total_duration_sec: float = 0.0
    slide_count: int = 0
    error: str = ""

    @property
    def duration_str(self) -> str:
        m, s = divmod(int(self.total_duration_sec), 60)
        return f"{m}:{s:02d}"


# ══════════════════════════════════════════════════════════════════════════════
# STEP 1 — Professional slide image generation (matplotlib, direct)
# ══════════════════════════════════════════════════════════════════════════════

def _strip_emoji(text: str) -> str:
    """Replace common emojis with ASCII equivalents."""
    SUBS = {
        '👍': '[Like]', '🔔': '[Subscribe]', '💬': '[Comment]',
        '📺': '', '⚡': '>', '🧠': '[Concept]', '💻': '[Code]',
        '📈': '[Growth]', '💡': 'Tip:', '✅': 'OK', '❌': 'No',
        '🎬': '[Video]', '📊': '[Chart]', '🔍': '[Search]',
        '🌟': '*', '🚀': '>>', '✨': '*', '🎯': '[Target]',
        '⭐': '*', '🏆': '[Top]', '🔥': '!!', '📝': '[Note]',
        '🔧': '[Config]', '📌': '>', '🌐': '[Web]', '💰': '$',
    }
    for emoji, sub in SUBS.items():
        text = text.replace(emoji, sub)
    return ''.join(c for c in text if ord(c) < 0xFFFF)



def _generate_slides_direct(
    script: "ScriptResult",
    content: dict,
    output_dir: "Path",
    diagram_path=None,
) -> "list[Path]":
    """
    Generate 10 professional 1920x1080 slide images using matplotlib.
    Every slide delivers value — no section filler cards.

      1  Title + Hook stat
      2  Agenda — What You'll Learn
      3  Before / After comparison
      4  Concept deep-dive + process flow
      5  Process flow — full screen
      6  Code walkthrough (VS Code style)
      7  Common pitfalls
      8  Business impact stats
      9  Key takeaways
     10  Call to action
    """
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.patches import Rectangle, FancyBboxPatch
    except ImportError:
        raise RuntimeError("matplotlib not available — pip install matplotlib")

    output_dir.mkdir(parents=True, exist_ok=True)

    # ── Palette ────────────────────────────────────────────────────────────────
    BG     = "#0F1B2E"
    BG2    = "#162035"
    BG3    = "#1A2B42"
    ACCENT = "#2196F3"
    ACCD   = "#1565C0"
    ACCL   = "#64B5F6"
    WHITE  = "#FFFFFF"
    GRAY1  = "#E3F2FD"
    GRAY2  = "#90CAF9"
    GRAY3  = "#4A6680"
    GREEN  = "#4CAF50"
    GRND   = "#2E7D32"
    YELLOW = "#FFC107"
    CODEBG = "#0A0F1A"
    RED    = "#E53935"
    REDBG  = "#1C0A0A"
    GRENBG = "#0A1C0A"

    W, H, M = 1920, 1080, 72
    SX  = M + 20;  SX2 = W - M - 20;  SW = SX2 - SX
    TY  = 140;     FY  = H - 72;      CH = FY - TY

    # ── Drawing helpers ────────────────────────────────────────────────────────

    def _fig(bg=BG):
        fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
        fig.patch.set_facecolor(bg)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(0, W); ax.set_ylim(H, 0)
        ax.axis("off"); ax.set_facecolor(bg)
        return fig, ax

    def _txt(ax, text, x, y, size=34, color=WHITE, bold=False, ha="left",
             wrap_px=None, line_h=None, clip=False):
        if not text:
            return y
        text = _strip_emoji(str(text))
        if not text:
            return y
        lh = line_h or (size * 1.45)
        weight = "bold" if bold else "normal"
        if wrap_px:
            # 0.72 for bold, 0.62 for non-bold — calibrated to DejaVu Sans at 100dpi
            ppc = size * (0.72 if bold else 0.62)
            chars = max(8, int((wrap_px * 0.85) / ppc))
            lines = tw.wrap(text, width=chars) or [text]
        else:
            lines = [text]
        for i, line in enumerate(lines):
            ax.text(x, y + i * lh, line, fontsize=size, color=color,
                    fontweight=weight, ha=ha, va="top", zorder=5, clip_on=clip)
        return y + len(lines) * lh

    def _rect(ax, x, y, rw, rh, fc, ec=None, lw=1.5, alpha=1.0, zorder=4):
        ax.add_patch(Rectangle((x, y), rw, rh, facecolor=fc,
                                edgecolor=ec or fc, linewidth=lw,
                                alpha=alpha, zorder=zorder))

    def _fbox(ax, x, y, bw, bh, fc=ACCENT, ec=None, lw=2.0, radius=12, zorder=4):
        ax.add_patch(FancyBboxPatch(
            (x, y), bw, bh, boxstyle=f"round,pad={radius}",
            facecolor=fc, edgecolor=ec or fc, linewidth=lw, zorder=zorder))

    def _hline(ax, x1, y, x2, color=ACCENT, h=4):
        ax.add_patch(Rectangle((x1, y), x2 - x1, h, color=color, zorder=5))

    counter = [0]

    def _save(fig, name):
        counter[0] += 1
        p = output_dir / f"slide_{counter[0]:03d}.png"
        plt.savefig(str(p), dpi=100, facecolor=fig.get_facecolor(),
                    bbox_inches=None, pad_inches=0)
        plt.close(fig)
        return p

    def _std_borders(ax):
        B, T = 6, 10
        _rect(ax, B, B,         W - 2*B, T,    ACCENT, zorder=10)
        _rect(ax, B, H - B - T, W - 2*B, T,    ACCENT, zorder=10)
        _rect(ax, B, B,         T, H - 2*B,    ACCENT, zorder=10)
        _rect(ax, W - B - T, B, T, H - 2*B,    ACCENT, zorder=10)

    def _footer(ax):
        _rect(ax, 16, H - 54, W - 32, 38, "#080E1C", zorder=3)
        ax.text(W // 2, H - 35, f"{channel}  |  {channel_hdl}",
                fontsize=17, color=GRAY3, ha="center", va="center", zorder=5)

    def _title_bar(ax, title, right_label=""):
        """Draw header, return content-start y."""
        y_end = _txt(ax, title, SX, 22, size=50, bold=True,
                     wrap_px=SW - (220 if right_label else 0))
        hy = max(96, int(y_end) + 6)
        _hline(ax, SX, hy, SX + min(len(_strip_emoji(str(title))) * 30, 560), h=5)
        if right_label:
            ax.text(SX2, 22, right_label, fontsize=19, color=GRAY2,
                    ha="right", va="top", zorder=5)
        return hy + 18

    # ── Parse content ──────────────────────────────────────────────────────────
    title_text  = _strip_emoji(content.get("title_option") or script.topic)
    hook_stat   = _strip_emoji(content.get("hook_stat") or "")
    agenda      = list(content.get("agenda") or ["Learn the core concept",
                        "See a Before/After comparison", "Walk through real code",
                        "Avoid common mistakes", "Apply it today"])[:5]
    c_title     = content.get("concept_title") or "Core Concept"
    c_buls      = list(content.get("concept_bullets") or [])[:5]
    c_note      = content.get("concept_note") or ""
    proc_steps  = list(content.get("process_steps") or [])[:4]
    bef_label   = content.get("before_label") or "Without"
    bef_code    = list(content.get("before_code") or [])[:8]
    aft_label   = content.get("after_label") or "With"
    aft_code    = list(content.get("after_code") or [])[:6]
    cd_title    = content.get("code_title") or "Hands-On Demo"
    cd_lines    = list(content.get("code_lines") or [])[:19]
    cd_cap      = content.get("code_caption") or ""
    pitfalls    = list(content.get("pitfalls") or [])[:3]
    impacts     = list(content.get("impact_stats") or [
        ("10x", "Faster than manual approach"),
        ("3h/wk", "Saved per developer"), ("$50K+", "Salary premium")])[:3]
    takeaways   = list(content.get("key_takeaways") or [])[:5]
    next_topic  = content.get("next_topic") or "More coming soon"
    channel     = cfg.CHANNEL_NAME
    channel_hdl = getattr(cfg, "CHANNEL_HANDLE", f"@{channel.replace(' ', '')}")
    video_len   = getattr(script, "video_length", 12)

    images = []

    # ══════════════════════════════════════════════════════════════════════════
    # Slide 1 — TITLE + HOOK STAT
    # ══════════════════════════════════════════════════════════════════════════
    def _s1():
        fig, ax = _fig(BG)
        _std_borders(ax)

        # Channel & series branding top
        ax.text(SX, 26, channel, fontsize=22, color=ACCENT,
                fontweight="bold", ha="left", va="top", zorder=5)
        ax.text(SX2, 26, "Micro-Skilling Series", fontsize=20, color=GRAY2,
                ha="right", va="top", zorder=5)
        _hline(ax, 0, 68, W, h=2, color=ACCD)

        # Main title
        n_ch = len(title_text)
        t_sz = 76 if n_ch < 36 else 64 if n_ch < 55 else 52
        y = _txt(ax, title_text, W // 2, 100, size=t_sz, bold=True,
                 ha="center", wrap_px=1720, line_h=int(t_sz * 1.35))
        y += 22
        _hline(ax, W // 2 - 280, y, W // 2 + 280, h=5)
        y += 30

        # Duration + series badges
        bdg_w, bdg_h, bdg_gap = 280, 52, 36
        items = [(f"~{video_len} min", ACCD, ACCL), ("Data & AI Series", ACCENT, WHITE)]
        bx = W // 2 - (len(items) * bdg_w + (len(items) - 1) * bdg_gap) // 2
        for txt, fc, tc in items:
            _rect(ax, bx, y, bdg_w, bdg_h, fc=fc, ec=ACCL, lw=2, zorder=5)
            ax.text(bx + bdg_w // 2, y + bdg_h // 2, txt, fontsize=22,
                    color=tc, fontweight="bold", ha="center", va="center", zorder=6)
            bx += bdg_w + bdg_gap
        y += bdg_h + 18

        # Keyword tags
        stop = {"learn","using","guide","build","with","from","this","that",
                "your","into","what","when","how","for","the","and"}
        kws = [w.strip(":.,-") for w in title_text.split()
               if len(w) > 4 and w.lower().strip(":.,-") not in stop][:5]
        if kws:
            tag_w = 160
            kx = W // 2 - (len(kws) * tag_w + (len(kws) - 1) * 10) // 2
            for kw in kws:
                _rect(ax, kx, y, tag_w - 10, 38, fc=BG3, ec=GRAY3, lw=1, zorder=5)
                ax.text(kx + (tag_w - 10) // 2, y + 19, kw[:16], fontsize=17,
                        color=GRAY2, ha="center", va="center", zorder=6)
                kx += tag_w
        y += 56

        # Hook stat — the key new element
        if hook_stat:
            hs_top    = max(y, 480)
            hs_txt_x  = SX + 28          # text starts here
            hs_txt_px = SX2 - hs_txt_x - 50   # pixels available (stop well before right border)
            hs_h      = 120              # tall enough for 2 wrapped lines at size 26
            _rect(ax, SX, hs_top, SW, hs_h, fc=ACCD, ec=ACCENT, lw=0, zorder=4)
            _rect(ax, SX, hs_top, 8, hs_h, fc=ACCENT, ec="none", lw=0, zorder=5)
            _txt(ax, hook_stat, hs_txt_x, hs_top + 18, size=26, color=GRAY1,
                 bold=False, wrap_px=hs_txt_px, line_h=38)
            stat_bot = hs_top + hs_h + 12
        else:
            stat_bot = max(y, 480)

        # Agenda preview — 3 items below the hook
        prev_items = agenda[:3]
        prev_top   = max(stat_bot, 598)
        avail_h    = FY - prev_top - 8
        item_h     = avail_h // max(len(prev_items), 1)
        icon_cols  = [GREEN, ACCENT, "#FF9800"]
        bdg_sz     = min(48, item_h - 18)

        for pi, item in enumerate(prev_items):
            ry = prev_top + pi * item_h
            cy = ry + item_h // 2
            _rect(ax, SX, ry, SW, item_h - 4, fc=(BG3 if pi % 2 == 0 else BG2),
                  ec="none", lw=0, zorder=3)
            bx2 = SX + 14
            by2 = cy - bdg_sz // 2
            _rect(ax, bx2, by2, bdg_sz, bdg_sz, fc=icon_cols[pi], ec="none", lw=0, zorder=5)
            ax.text(bx2 + bdg_sz // 2, cy, str(pi + 1), fontsize=int(bdg_sz * 0.55),
                    color=WHITE, fontweight="bold", ha="center", va="center", zorder=6)
            _txt(ax, _strip_emoji(item), bx2 + bdg_sz + 18, cy - int(item_h * 0.28),
                 size=29, color=GRAY1, bold=True,
                 wrap_px=SX2 - bx2 - bdg_sz - 40, line_h=44)

        # Footer
        _rect(ax, 0, H - 60, W, 60, "#070D18", zorder=3)
        ax.text(SX, H - 30, channel_hdl, fontsize=20, color=GRAY2,
                ha="left", va="center", zorder=5)
        ax.text(SX2, H - 30, f"Topic: {_strip_emoji(script.topic)[:55]}",
                fontsize=17, color=GRAY3, ha="right", va="center", zorder=5)
        return _save(fig, "title")

    images.append(_s1())

    # ══════════════════════════════════════════════════════════════════════════
    # Slide 2 — AGENDA
    # ══════════════════════════════════════════════════════════════════════════
    def _s2():
        fig, ax = _fig(BG)
        _std_borders(ax)
        _title_bar(ax, "What You'll Learn",
                   right_label=f"{video_len} min  •  {len(agenda)} topics")

        slot_top, slot_bot = 118, 1026
        slot_h  = (slot_bot - slot_top) // max(len(agenda), 1)
        bdg_col = [ACCENT, "#1976D2", "#1565C0", GREEN, YELLOW]

        TXT_X2 = SX + 88
        AVAIL2 = SX2 - TXT_X2 - 24   # pixels available for text
        for i, item in enumerate(agenda):
            sy  = slot_top + i * slot_h
            cy  = sy + slot_h // 2
            _fbox(ax, SX, cy - 34, 68, 68,
                  fc=bdg_col[i % len(bdg_col)], ec=bdg_col[i % len(bdg_col)],
                  lw=0, radius=16, zorder=5)
            ax.text(SX + 34, cy, str(i + 1), fontsize=30, color=WHITE,
                    fontweight="bold", ha="center", va="center", zorder=6)
            # Use _txt which applies the correct bold ppc=size*0.72 formula
            _txt(ax, _strip_emoji(item), TXT_X2, cy - 28, size=34, color=GRAY1,
                 bold=True, wrap_px=AVAIL2, line_h=50)
            if i < len(agenda) - 1:
                _hline(ax, SX, sy + slot_h - 6, SX2, h=1, color=ACCD)

        _footer(ax)
        return _save(fig, "agenda")

    images.append(_s2())

    # ══════════════════════════════════════════════════════════════════════════
    # Slide 3 — BEFORE / AFTER COMPARISON
    # ══════════════════════════════════════════════════════════════════════════
    def _s3():
        fig, ax = _fig(BG)
        _std_borders(ax)
        _title_bar(ax, "Before vs After")

        mid  = W // 2
        pad  = 24
        PW   = mid - SX - pad       # panel width
        code_top  = TY + 10
        code_bot  = FY - 10
        code_h    = code_bot - code_top
        lh_code   = 46

        # Left "BEFORE" panel
        _rect(ax, SX, code_top, PW, code_h, fc=REDBG, ec=RED, lw=2, zorder=4)
        _rect(ax, SX, code_top, PW, 44, fc=RED, ec="none", lw=0, zorder=5)
        ax.text(SX + PW // 2, code_top + 22, f"BEFORE  —  {bef_label}",
                fontsize=22, color=WHITE, fontweight="bold",
                ha="center", va="center", zorder=6)

        cy = code_top + 56
        for line in (bef_code or ["# No example provided"])[:8]:
            if cy > code_bot - lh_code:
                break
            ax.text(SX + 18, cy, line[:40], fontsize=20, color="#FF8A80",
                    ha="left", va="top", zorder=5, fontfamily="monospace")
            cy += lh_code

        # Right "AFTER" panel
        rx = mid + pad
        RW = SX2 - rx
        _rect(ax, rx, code_top, RW, code_h, fc=GRENBG, ec=GREEN, lw=2, zorder=4)
        _rect(ax, rx, code_top, RW, 44, fc=GREEN, ec="none", lw=0, zorder=5)
        ax.text(rx + RW // 2, code_top + 22, f"AFTER  —  {aft_label}",
                fontsize=22, color=WHITE, fontweight="bold",
                ha="center", va="center", zorder=6)

        cy2 = code_top + 56
        for line in (aft_code or ["# No example provided"])[:6]:
            if cy2 > code_bot - lh_code:
                break
            ax.text(rx + 18, cy2, line[:40], fontsize=20, color="#A5D6A7",
                    ha="left", va="top", zorder=5, fontfamily="monospace")
            cy2 += lh_code

        # Line count badges at the bottom of each panel
        for bx3, lines_list, col in [
            (SX + PW - 180, bef_code, RED),
            (rx + RW - 180, aft_code, GREEN),
        ]:
            n = len(lines_list)
            if n:
                by3 = code_bot - 40
                _rect(ax, bx3, by3, 170, 34, fc=col, ec="none", lw=0, zorder=6)
                ax.text(bx3 + 85, by3 + 17, f"{n} lines", fontsize=18,
                        color=WHITE, fontweight="bold",
                        ha="center", va="center", zorder=7)

        _footer(ax)
        return _save(fig, "before_after")

    images.append(_s3())

    # ══════════════════════════════════════════════════════════════════════════
    # Slide 4 — CONCEPT DEEP-DIVE + PROCESS FLOW (right panel uses proc_steps)
    # ══════════════════════════════════════════════════════════════════════════
    def _s4():
        fig, ax = _fig(BG)
        _std_borders(ax)

        # Vertical divider
        _rect(ax, W // 2 - 1, 90, 2, H - 152, ACCD, alpha=0.5, zorder=3)

        # Left panel — concept
        L_MAX = W // 2 - 40
        L_X   = SX
        L_W   = L_MAX - L_X

        y_te = _txt(ax, c_title, L_X, 22, size=44, bold=True, wrap_px=L_W)
        hy4  = max(90, int(y_te) + 6)
        _hline(ax, L_X, hy4, L_X + min(len(_strip_emoji(c_title)) * 26, 500), h=5)

        bullets = list(c_buls or ["Core concept"])[:5]
        bul_top = max(116, hy4 + 22)
        bul_bot = 820 if c_note else 960   # leave room for inline tip
        bul_slot = (bul_bot - bul_top) // max(len(bullets), 1)

        for bi, bul in enumerate(bullets):
            bby = bul_top + bi * bul_slot
            _rect(ax, L_X, bby + 4, 6, 32, ACCENT, zorder=5)
            # wrap_px anchored to text start x → L_MAX-20 right stop (100px gap before divider at W//2)
            _txt(ax, bul, L_X + 20, bby, size=26, color=GRAY1,
                 wrap_px=L_MAX - (L_X + 20) - 100, line_h=40, clip=True)

        if c_note:
            # Inline tip — narrow bar above footer so it never crowds step 4
            tip_y = FY - 88
            _hline(ax, L_X, tip_y, L_MAX - 20, h=2, color=ACCD)
            _txt(ax, f"Tip: {c_note}", L_X, tip_y + 8,
                 size=16, color=ACCL, wrap_px=L_W - 120, line_h=24)

        # Right panel — Architecture diagram (step boxes + arrows)
        RX  = W // 2 + 20
        RW  = SX2 - RX

        ax.text(RX + RW // 2, 30, "Architecture Flow", fontsize=20,
                color=GRAY2, fontweight="bold", ha="center", va="top", zorder=5)
        _hline(ax, RX + 30, 60, SX2 - 30, h=1, color=ACCD)

        steps = proc_steps or [f"Step {i+1}" for i in range(4)]
        n  = min(len(steps), 4)
        # Fit all step boxes within the slide — stop at FY-8 to clear footer/border
        _r_top  = 76
        _r_bot  = FY - 8          # ≈ 1000
        _r_gap  = 20
        bh4 = (_r_bot - _r_top - (n - 1) * _r_gap) // n
        ag4 = _r_gap
        bw4 = RW - 44
        bx4 = RX + 22
        s_cols = [ACCENT, "#1976D2", GREEN, "#C62828"]
        s_lite = [ACCL, "#64B5F6", "#81C784", "#EF9A9A"]

        for i, step in enumerate(steps[:n]):
            by4 = 76 + i * (bh4 + ag4)
            # Drop shadow
            _rect(ax, bx4 + 4, by4 + 4, bw4, bh4, "#030810", alpha=0.7, zorder=3)
            # Main card
            _rect(ax, bx4, by4, bw4, bh4, fc=BG3, ec=s_cols[i], lw=2, zorder=4)
            # Left colour bar
            _rect(ax, bx4, by4, 8, bh4, fc=s_cols[i], ec="none", lw=0, zorder=5)
            # Step number circle
            circ_x, circ_y = bx4 + 24, by4 + bh4 // 2
            _fbox(ax, circ_x - 22, circ_y - 22, 44, 44,
                  fc=s_cols[i], ec=s_cols[i], lw=0, radius=22, zorder=5)
            ax.text(circ_x, circ_y, str(i + 1), fontsize=22,
                    color=WHITE, fontweight="bold",
                    ha="center", va="center", zorder=6)

            step_clean = _strip_emoji(str(step))
            if ":" in step_clean:
                lbl4, dsc4 = step_clean.split(":", 1)
            elif " — " in step_clean:
                lbl4, dsc4 = step_clean.split(" — ", 1)
            elif " - " in step_clean:
                lbl4, dsc4 = step_clean.split(" - ", 1)
            else:
                lbl4, dsc4 = step_clean, ""

            ax.text(bx4 + 58, by4 + 16, lbl4.strip()[:38], fontsize=21,
                    color=s_lite[i], fontweight="bold",
                    ha="left", va="top", zorder=6)
            if dsc4.strip():
                _txt(ax, dsc4.strip(), bx4 + 58, by4 + 46,
                     size=17, color=GRAY2, wrap_px=bw4 - 70, line_h=24)

            # Connector arrow
            if i < n - 1:
                mid_x4 = bx4 + bw4 // 2
                ax.annotate("",
                    xy=(mid_x4, by4 + bh4 + ag4 - 4),
                    xytext=(mid_x4, by4 + bh4 + 4),
                    arrowprops=dict(arrowstyle="-|>", color=s_cols[i],
                                   lw=2.5, mutation_scale=18), zorder=6)

        _footer(ax)
        return _save(fig, "concept")

    images.append(_s4())

    # ══════════════════════════════════════════════════════════════════════════
    # Slide 5 — PROCESS FLOW FULL SCREEN (replaces section header)
    # ══════════════════════════════════════════════════════════════════════════
    def _s5():
        fig, ax = _fig(BG)
        _std_borders(ax)
        content_y = _title_bar(ax, "How It Works — Step by Step")

        steps = proc_steps or [f"Step {i+1}" for i in range(4)]
        n   = min(len(steps), 4)
        gap = 44
        bw  = (SW - gap * (n - 1)) // n
        # Compact card height — no big empty lower half
        bh  = min(330, FY - content_y - 10)
        # Position cards in upper third (feels more natural on screen)
        by5 = content_y + max(24, (FY - content_y - bh) // 3)
        box_cols = [ACCENT, "#1976D2", GREEN, "#C62828"]
        bdr_cols = [ACCL, "#64B5F6", "#81C784", "#EF9A9A"]
        icon_syms = ["▶", "⚙", "✔", "★"]   # play, gear, check, star

        # Swimlane connector line at top of cards
        lane_y = by5 + 8
        ax.plot([SX, SX2], [lane_y, lane_y], color=ACCD, lw=1.5,
                linestyle="--", zorder=3, alpha=0.5)

        for i, step in enumerate(steps[:n]):
            bx5 = SX + i * (bw + gap)
            cy5 = by5 + bh // 2

            # Shadow
            _rect(ax, bx5 + 6, by5 + 6, bw, bh, "#030810", alpha=0.75, zorder=3)
            # Card background
            _rect(ax, bx5, by5, bw, bh, fc=BG3, ec=bdr_cols[i], lw=2.5, zorder=4)
            # Top colour band
            header_h = 56
            _rect(ax, bx5, by5, bw, header_h, fc=box_cols[i], ec="none", lw=0, zorder=5)

            # Icon in header
            ax.text(bx5 + bw // 2 - 28, by5 + header_h // 2, icon_syms[i],
                    fontsize=28, color=WHITE, ha="center", va="center", zorder=6, alpha=0.85)
            # Step number in header
            ax.text(bx5 + bw // 2 + 18, by5 + header_h // 2, str(i + 1),
                    fontsize=30, color=WHITE, fontweight="bold",
                    ha="center", va="center", zorder=6)

            # Ghost number watermark — centred in remaining card space
            ghost_cy = by5 + header_h + (bh - header_h) // 2
            ax.text(bx5 + bw // 2, ghost_cy, str(i + 1), fontsize=110,
                    color=box_cols[i], fontweight="bold", alpha=0.10,
                    ha="center", va="center", zorder=3)

            # Step text — split label / description
            step_clean = _strip_emoji(str(step))
            if ":" in step_clean:
                label, desc = step_clean.split(":", 1)
            elif " — " in step_clean:
                label, desc = step_clean.split(" — ", 1)
            elif " - " in step_clean:
                label, desc = step_clean.split(" - ", 1)
            else:
                label, desc = f"Step {i+1}", step_clean

            lbl_y = by5 + header_h + 28
            ax.text(bx5 + bw // 2, lbl_y, label.strip().upper(), fontsize=22,
                    color=bdr_cols[i], fontweight="bold",
                    ha="center", va="top", zorder=6)
            _txt(ax, desc.strip(), bx5 + bw // 2, lbl_y + 40, size=21,
                 color=GRAY2, ha="center", wrap_px=bw - 60, line_h=32, clip=True)

            # Connector arrow
            if i < n - 1:
                arr_y = by5 + bh // 2
                ax.annotate("",
                    xy=(bx5 + bw + gap - 4, arr_y),
                    xytext=(bx5 + bw + 4, arr_y),
                    arrowprops=dict(arrowstyle="-|>", color=bdr_cols[i],
                                   lw=3, mutation_scale=22), zorder=6)

        _footer(ax)
        return _save(fig, "process_flow")

    images.append(_s5())

    # ══════════════════════════════════════════════════════════════════════════
    # Slide 6 — CODE WALKTHROUGH (VS Code style)
    # ══════════════════════════════════════════════════════════════════════════
    def _s6():
        fig, ax = _fig(CODEBG)

        # === TAB BAR ===
        _rect(ax, 0, 0, W, 96, "#111827", zorder=3)
        _rect(ax, 0, 0, W, 4, ACCENT, zorder=10)
        for di, dc in enumerate(["#FF5F57", "#FEBC2E", "#28C840"]):
            _fbox(ax, SX + di * 30, 34, 20, 20, fc=dc, ec=dc, lw=0, radius=10, zorder=5)
        tab_x = SX + 3 * 30 + 20
        _fbox(ax, tab_x, 22, 260, 46, fc="#1F2937", ec=ACCL, lw=1.5, radius=6, zorder=5)
        ax.text(tab_x + 130, 45, "demo.py", fontsize=17, color=GRAY1,
                ha="center", va="center", zorder=6, fontfamily="monospace")

        # Code title
        _txt(ax, cd_title, SX, 108, size=36, bold=True)
        _hline(ax, SX, 158, SX + min(len(_strip_emoji(cd_title)) * 22, 660), h=3)

        # === MINI ARCHITECTURE DIAGRAM (shows what the code builds) ===
        diag_steps = (proc_steps or [])[:4]
        diag_top = 168
        diag_h   = 108
        if diag_steps:
            nd = len(diag_steps)
            dg = 28
            dbw = (SW - dg * (nd - 1)) // nd
            dcols = [ACCENT, "#1976D2", GREEN, "#C62828"]
            dlite = [ACCL, "#64B5F6", "#81C784", "#EF9A9A"]
            for i, step in enumerate(diag_steps):
                dx6 = SX + i * (dbw + dg)
                _rect(ax, dx6, diag_top, dbw, diag_h, fc="#080E1C", ec=dcols[i], lw=2, zorder=4)
                _rect(ax, dx6, diag_top, dbw, 6, fc=dcols[i], ec="none", lw=0, zorder=5)
                step_c = _strip_emoji(str(step))
                if ":" in step_c:
                    lbl6 = step_c.split(":", 1)[0].strip()
                elif " — " in step_c:
                    lbl6 = step_c.split(" — ", 1)[0].strip()
                elif " - " in step_c:
                    lbl6 = step_c.split(" - ", 1)[0].strip()
                else:
                    lbl6 = f"Step {i+1}"
                ax.text(dx6 + 14, diag_top + 32, str(i + 1), fontsize=26,
                        color=dcols[i], fontweight="bold", ha="left", va="center", zorder=5)
                lbl_chs6 = max(6, int((dbw - 50) / 10))
                for li6, ln6 in enumerate((tw.wrap(lbl6, width=lbl_chs6) or [lbl6])[:2]):
                    ax.text(dx6 + 48, diag_top + 16 + li6 * 28, ln6, fontsize=16,
                            color=dlite[i], fontweight="bold", ha="left", va="top", zorder=5)
                if i < nd - 1:
                    ax.annotate("",
                        xy=(dx6 + dbw + dg - 4, diag_top + diag_h // 2),
                        xytext=(dx6 + dbw + 4, diag_top + diag_h // 2),
                        arrowprops=dict(arrowstyle="-|>", color=dcols[i],
                                       lw=2, mutation_scale=14), zorder=6)
            code_top = diag_top + diag_h + 12
        else:
            code_top = 178

        # === CODE SECTION ===
        code_h = H - code_top - 70
        _rect(ax, M, code_top, W - 2 * M, code_h, "#080E1C", zorder=3)
        _rect(ax, M, code_top, W - 2 * M, 4, ACCENT, zorder=4)
        gutter_w = 60
        _rect(ax, M, code_top, gutter_w, code_h, "#0D1420", zorder=4)
        _rect(ax, M + gutter_w, code_top, 2, code_h, "#1F2937", zorder=4)

        KWORD = "#569CD6"; COMMENT = "#6A9955"; STRING = "#CE9178"
        BUILTIN = "#DCDCAA"; DEFAULT = "#D4D4D4"; NUMBER = "#B5CEA8"

        avail_lines = max(8, int((code_h - 16) / 40))
        lhc = max(36, min(42, int((code_h - 16) // max(len(cd_lines or [1]), 1))))
        cy6 = code_top + 14
        for ln_i, code_line in enumerate((cd_lines or [])[:avail_lines]):
            if cy6 > H - 80:
                break
            ax.text(M + gutter_w - 8, cy6 + 2, str(ln_i + 1),
                    fontsize=16, color="#4A5568", ha="right", va="top",
                    zorder=5, fontfamily="monospace")
            s = code_line.strip()
            if s.startswith("#"):
                col = COMMENT
            elif re.match(r"^\s*(def |class |async def )", code_line):
                col = KWORD
            elif any(kw in code_line for kw in
                     ["import ","from ","return ","if ","elif ","else:",
                      "for ","while ","with ","try:","except ","raise ",
                      "async ","await "]):
                col = KWORD
            elif re.search(r'["\']', s) and "def " not in code_line:
                col = STRING
            elif re.match(r"^\s*\w[\w.]*\s*=\s*", code_line) and "==" not in code_line:
                col = BUILTIN
            elif re.match(r"^\s*\d", s):
                col = NUMBER
            else:
                col = DEFAULT
            ax.text(M + gutter_w + 12, cy6, code_line[:85], fontsize=21,
                    color=col, ha="left", va="top", zorder=5, fontfamily="monospace")
            cy6 += lhc

        if cd_cap:
            _rect(ax, M, H - 64, W - 2 * M, 48, "#111827", zorder=3)
            ax.text(M + 20, H - 40, f"//  {cd_cap}", fontsize=20, color=ACCL,
                    ha="left", va="center", zorder=5, fontfamily="monospace")

        return _save(fig, "code")

    images.append(_s6())

    # ══════════════════════════════════════════════════════════════════════════
    # Slide 7 — COMMON PITFALLS (replaces section header)
    # ══════════════════════════════════════════════════════════════════════════
    def _s7():
        fig, ax = _fig(BG)
        _std_borders(ax)
        _title_bar(ax, "Common Mistakes to Avoid",
                   right_label=f"{len(pitfalls or [1,2,3])} pitfalls")

        items = pitfalls or [
            "Forgetting cleanup — not using with means no guaranteed teardown",
            "Swallowing exceptions — returning True in __exit__ hides bugs silently",
            "Overcomplicating it — contextlib.contextmanager is simpler for generators",
        ]

        slot_h = CH // max(len(items), 1)

        for pi, pit in enumerate(items[:3]):
            py  = TY + pi * slot_h
            cy7 = py + slot_h // 2

            # Row background
            row_bg = "#1C0E0E" if pi % 2 == 0 else "#1A1016"
            _rect(ax, SX, py, SW, slot_h - 8, fc=row_bg, ec="#3D1515", lw=1, zorder=3)

            # X badge
            _fbox(ax, SX + 10, cy7 - 36, 72, 72, fc=RED, ec="#C62828", lw=2, radius=14, zorder=5)
            ax.text(SX + 46, cy7, "✗", fontsize=40, color=WHITE,
                    fontweight="bold", ha="center", va="center", zorder=6)

            # Mistake text — split on " — " if present for bold label
            pit_clean = _strip_emoji(str(pit))
            PTXT_X = SX + 100
            PTXT_W = SX2 - PTXT_X - 24   # correct right margin
            if " — " in pit_clean:
                label7, detail = pit_clean.split(" — ", 1)
                # Use _txt so bold ppc formula kicks in
                lbl_bot = _txt(ax, label7, PTXT_X, cy7 - 24, size=28, color=RED,
                               bold=True, wrap_px=PTXT_W, line_h=38)
                _txt(ax, detail, PTXT_X, max(cy7 + 16, lbl_bot + 4), size=22,
                     color=GRAY2, wrap_px=PTXT_W, line_h=32)
            else:
                _txt(ax, pit_clean, PTXT_X, cy7 - 24, size=26, color=GRAY1,
                     bold=True, wrap_px=PTXT_W, line_h=38)

        _footer(ax)
        return _save(fig, "pitfalls")

    images.append(_s7())

    # ══════════════════════════════════════════════════════════════════════════
    # Slide 8 — BUSINESS IMPACT STATS
    # ══════════════════════════════════════════════════════════════════════════
    def _s8():
        fig, ax = _fig(BG)
        _std_borders(ax)
        _title_bar(ax, "Business Impact")

        stat_list = impacts[:3]
        n_cards   = len(stat_list)
        gap       = 36
        card_w    = (SW - gap * (n_cards - 1)) // n_cards
        card_y    = TY + 6
        card_h    = FY - card_y - 10

        for i, item in enumerate(stat_list):
            if isinstance(item, (list, tuple)) and len(item) >= 2:
                val, lbl = str(item[0]), str(item[1])
            else:
                parts = str(item).split("|")
                val = parts[0].strip(); lbl = parts[1].strip() if len(parts) > 1 else ""

            cx8 = SX + i * (card_w + gap)
            cy8 = card_y + card_h // 2
            val_clean = _strip_emoji(val)[:12]

            # Ghost stat for depth
            ax.text(cx8 + card_w // 2, cy8 + card_h * 0.12, val_clean,
                    fontsize=260, color=ACCD, fontweight="bold",
                    ha="center", va="center", alpha=0.07, zorder=3)
            # Shadow + card
            _rect(ax, cx8 + 8, card_y + 8, card_w, card_h, "#040A14", zorder=3)
            _rect(ax, cx8, card_y, card_w, card_h, fc=BG3, ec=ACCL, lw=2.5, zorder=4)
            _rect(ax, cx8 + 16, card_y + 16, card_w - 32, 10, ACCENT, zorder=5)
            _rect(ax, cx8 + 16, card_y + card_h - 26, card_w - 32, 10, ACCD, zorder=5)

            v_sz      = 118 if len(val_clean) <= 4 else 96 if len(val_clean) <= 6 else 76
            val_h     = int(v_sz * 1.3)
            lbl_lines = tw.wrap(_strip_emoji(lbl), width=22)[:3]
            lbl_h     = len(lbl_lines) * 52
            start_y   = cy8 - (val_h + 20 + lbl_h) // 2

            ax.text(cx8 + card_w // 2, start_y, val_clean, fontsize=v_sz,
                    color=WHITE, fontweight="bold", ha="center", va="top", zorder=6)
            sep_y = start_y + val_h + 8
            _hline(ax, cx8 + 48, sep_y, cx8 + card_w - 48, h=3, color=ACCD)
            for li, ll in enumerate(lbl_lines):
                ax.text(cx8 + card_w // 2, sep_y + 18 + li * 52, ll,
                        fontsize=32, color=GRAY2, ha="center", va="top", zorder=6)

        _footer(ax)
        return _save(fig, "impact")

    images.append(_s8())

    # ══════════════════════════════════════════════════════════════════════════
    # Slide 9 — KEY TAKEAWAYS
    # ══════════════════════════════════════════════════════════════════════════
    def _s9():
        fig, ax = _fig(BG)
        _std_borders(ax)
        _title_bar(ax, "Key Takeaways",
                   right_label=f"{len(takeaways or [1])} lessons learned")

        items_tw = list(takeaways or ["You now know the core pattern"])[:5]
        slot_h   = (FY - 118) // max(len(items_tw), 1)

        TXT_X9 = SX + 86
        AVAIL9 = SX2 - TXT_X9 - 24
        for ti, item in enumerate(items_tw):
            ty9 = 118 + ti * slot_h
            cy9 = ty9 + slot_h // 2
            _fbox(ax, SX, cy9 - 34, 68, 68, fc=GREEN, ec=GRND, lw=2, radius=16, zorder=5)
            ax.text(SX + 34, cy9, "✓", fontsize=32, color=WHITE,
                    fontweight="bold", ha="center", va="center", zorder=6)
            # Use _txt for correct bold wrap calculation
            _txt(ax, _strip_emoji(item), TXT_X9, cy9 - 30, size=32, color=GRAY1,
                 bold=True, wrap_px=AVAIL9, line_h=46)
            if ti < len(items_tw) - 1:
                _hline(ax, SX, ty9 + slot_h - 8, SX2, h=1, color=ACCD)

        _footer(ax)
        return _save(fig, "takeaways")

    images.append(_s9())

    # ══════════════════════════════════════════════════════════════════════════
    # Slide 10 — CALL TO ACTION
    # ══════════════════════════════════════════════════════════════════════════
    def _s10():
        fig, ax = _fig(BG)
        _std_borders(ax)

        _rect(ax, 0, 0, W, 108, "#080E1C", zorder=3)
        _txt(ax, "Thanks for Watching!", W // 2, 20, size=62, bold=True, ha="center")
        _hline(ax, W // 2 - 320, 108, W // 2 + 320, h=3)

        cta_items = [
            ("LIKE",      "If this saved you time or taught you something new",   ACCENT, "#0D1F35"),
            ("SUBSCRIBE", f"Next: {_strip_emoji(next_topic)}",                    GREEN,  "#0D2418"),
            ("COMMENT",   "Drop your biggest question below — I read every one",  YELLOW, "#2A1F00"),
            ("FOLLOW",    f"{channel_hdl}  — new micro-skill every week",         ACCL,   "#0D1E2D"),
        ]
        cta_top  = 116
        cta_bot  = H - 82
        cta_slot = (cta_bot - cta_top) // len(cta_items)
        tag_w    = 230
        desc_x   = SX + tag_w + 40
        desc_w   = SX2 - desc_x - 20

        for ci, (tag, desc, col, row_bg) in enumerate(cta_items):
            ry  = cta_top + ci * cta_slot
            rh  = cta_slot - 10
            _rect(ax, SX, ry, SW, rh, fc=row_bg, ec=col, lw=2, zorder=4)
            _rect(ax, SX, ry, 8, rh, fc=col, ec="none", lw=0, zorder=5)
            pill_y = ry + (rh - 62) // 2
            _rect(ax, SX + 16, pill_y, tag_w, 62, fc=col, ec="none", lw=0, zorder=5)
            ax.text(SX + 16 + tag_w // 2, ry + rh // 2, tag, fontsize=26,
                    color=WHITE, fontweight="bold", ha="center", va="center", zorder=6)
            desc_y = ry + (rh - 36) // 2
            _txt(ax, desc, desc_x, desc_y, size=29, color=GRAY1,
                 wrap_px=desc_w, line_h=42, clip=True)

        _rect(ax, 0, H - 72, W, 72, "#040A14", zorder=3)
        _hline(ax, 0, H - 72, W, h=3, color=ACCENT)
        ax.text(W // 2, H - 36, f"> New micro-skilling video every week  |  {channel_hdl}",
                fontsize=21, color=ACCENT, ha="center", va="center", zorder=5)

        return _save(fig, "cta")

    images.append(_s10())

    console.print(
        f"  [green]✓ Generated {len(images)} professional slides (matplotlib)[/green]"
    )
    return images




# ══════════════════════════════════════════════════════════════════════════════
# Legacy PIL renderer kept for fallback
# ══════════════════════════════════════════════════════════════════════════════

def _export_slides_libreoffice(pptx_path: Path, output_dir: Path) -> list[Path]:
    lo_candidates = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        "soffice", "libreoffice",
    ]
    lo_exe = next((c for c in lo_candidates if shutil.which(c) or Path(c).exists()), None)
    if not lo_exe:
        raise FileNotFoundError("LibreOffice not found")
    cmd = [lo_exe, "--headless", "--invisible",
           "--convert-to", "png", "--outdir", str(output_dir), str(pptx_path)]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        raise RuntimeError(f"LibreOffice error: {result.stderr[:300]}")
    stem = pptx_path.stem
    return sorted(output_dir.glob(f"{stem}*.png"))


def _export_slides_pillow(pptx_path: Path, output_dir: Path) -> list[Path]:
    """Pillow-based fallback renderer (kept for backward compat)."""
    import textwrap
    from io import BytesIO
    from pptx import Presentation
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        raise ImportError("Pillow not installed")

    C_DARK   = (30,  58,  95)
    C_ACCENT = (33, 150, 243)
    C_CODE   = (30,  30,  46)
    C_WHITE  = (255, 255, 255)
    C_LGRAY  = (200, 220, 240)
    C_LBLUE  = (168, 205, 239)

    def _font(size, bold=False, mono=False):
        tries = (
            [r"C:\Windows\Fonts\cour.ttf", r"C:\Windows\Fonts\consola.ttf"] if mono
            else [r"C:\Windows\Fonts\ariblk.ttf", r"C:\Windows\Fonts\arialbd.ttf"] if bold
            else [r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\calibri.ttf"]
        )
        for p in tries:
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
        return ImageFont.load_default()

    def _lh(draw, text, font):
        bb = draw.textbbox((0, 0), text or "A", font=font)
        return bb[3] - bb[1]

    def _draw_wrap(draw, text, x, y, font, color, w_chars, gap=10, max_y=None):
        for line in textwrap.wrap(text, width=w_chars) or [text]:
            if max_y and y >= max_y:
                break
            draw.text((x, y), line, font=font, fill=color)
            y += _lh(draw, line, font) + gap
        return y

    def _draw_center(draw, text, cx, y, font, color, w_chars, gap=14):
        for line in textwrap.wrap(text, width=w_chars) or [text]:
            bb = draw.textbbox((0, 0), line, font=font)
            lw = bb[2] - bb[0]
            draw.text((cx - lw // 2, y), line, font=font, fill=color)
            y += (bb[3] - bb[1]) + gap
        return y

    def _slide_bg(slide):
        try:
            fill = slide.background.fill
            if fill.type == 1:
                rgb = fill.fore_color.rgb
                return (rgb[0], rgb[1], rgb[2])
        except Exception:
            pass
        return C_DARK

    def _borders(draw):
        draw.rectangle([0, 0, VIDEO_W, 12], fill=C_ACCENT)
        draw.rectangle([0, 0, 12, VIDEO_H], fill=C_ACCENT)
        draw.rectangle([0, VIDEO_H-12, VIDEO_W, VIDEO_H], fill=C_ACCENT)

    prs = Presentation(str(pptx_path))
    images: list[Path] = []
    for si, slide in enumerate(prs.slides):
        bg   = _slide_bg(slide)
        img  = Image.new("RGB", (VIDEO_W, VIDEO_H), bg)
        draw = ImageDraw.Draw(img)
        _borders(draw)
        pic_imgs, txt_shapes = [], []
        for shape in slide.shapes:
            if shape.shape_type == 13:
                try:
                    pic_imgs.append(Image.open(BytesIO(shape.image.blob)).convert("RGB"))
                except Exception:
                    pass
            elif shape.has_text_frame and shape.text_frame.text.strip():
                txt_shapes.append(shape)
        if bg == C_ACCENT:
            all_text = " ".join(_strip_emoji(s.text_frame.text.strip()) for s in txt_shapes).strip()
            if all_text:
                f = _font(90, bold=True)
                _draw_center(draw, all_text, VIDEO_W//2,
                             (VIDEO_H - len(textwrap.wrap(all_text, 22)) * 110) // 2,
                             f, C_WHITE, w_chars=22, gap=20)
            sub = _font(38)
            sub_text = "▶  Let's dive in"
            bb = draw.textbbox((0, 0), sub_text, font=sub)
            draw.text((VIDEO_W//2 - (bb[2]-bb[0])//2, VIDEO_H*3//4), sub_text,
                      font=sub, fill=(220, 240, 255))
        elif bg == C_CODE:
            y = 20
            for s_idx, shape in enumerate(txt_shapes):
                paras = shape.text_frame.paragraphs
                is_code = any((p.runs and (p.runs[0].font.name or "").lower() in
                               ("courier new", "courier", "consolas", "lucida console"))
                              for p in paras)
                if s_idx == 0:
                    y = _draw_wrap(draw, _strip_emoji(shape.text_frame.text.strip()).lstrip("*"),
                                   30, y, _font(50, bold=True), C_WHITE, w_chars=48, gap=12)
                    y += 10
                    draw.rectangle([20, y, VIDEO_W-20, VIDEO_H-60], fill=(12, 12, 24))
                    draw.rectangle([20, y, VIDEO_W-20, y+3], fill=C_ACCENT)
                    y += 18
                elif is_code:
                    f_mono = _font(26, mono=True)
                    for para in paras:
                        if y > VIDEO_H - 80:
                            break
                        line = para.text
                        if not line:
                            y += 10
                            continue
                        s = line.strip()
                        col = ((106,153,85) if s.startswith("#")
                               else (86,156,214) if any(kw in line for kw in
                                    ["def ","class ","import ","from ","return","if ","for "])
                               else (220,220,170) if "=" in line and "==" not in line
                               else (212,212,212))
                        draw.text((40, y), line[:88], font=f_mono, fill=col)
                        y += _lh(draw, "A", f_mono) + 6
        else:
            text_right = VIDEO_W - 40
            if pic_imgs:
                pic = pic_imgs[0]
                scale = min((VIDEO_W//2-60)/max(pic.width,1), (VIDEO_H-140)/max(pic.height,1))
                nw, nh = max(1,int(pic.width*scale)), max(1,int(pic.height*scale))
                pic = pic.resize((nw, nh), Image.LANCZOS)
                img.paste(pic, (VIDEO_W//2+30, (VIDEO_H-nh)//2+20))
                text_right = VIDEO_W//2 - 20
            chars = max(18, (text_right - 50) // 18)
            n_centered = sum(1 for sh in txt_shapes
                             if sh.text_frame.paragraphs
                             and sh.text_frame.paragraphs[0].alignment == 2)
            is_impact = n_centered >= 4
            if is_impact:
                f_title = _font(52, bold=True)
                y = _draw_wrap(draw, _strip_emoji(txt_shapes[0].text_frame.text.strip()),
                               30, 20, f_title, C_WHITE, w_chars=50, gap=12)
                y += 8
                draw.rectangle([30, y, 350, y+4], fill=C_ACCENT)
                y += 24
                stat_shapes = txt_shapes[1:]
                stat_pairs, i = [], 0
                while i < len(stat_shapes) and len(stat_pairs) < 3:
                    val = _strip_emoji(stat_shapes[i].text_frame.text.strip())
                    lbl = _strip_emoji(stat_shapes[i+1].text_frame.text.strip()) if i+1 < len(stat_shapes) else ""
                    stat_pairs.append((val, lbl))
                    i += 2
                bw_p, bh_p = VIDEO_W//3-50, 210
                for col_i, (val, lbl) in enumerate(stat_pairs[:3]):
                    bx = 30 + col_i*(bw_p+40)
                    draw.rectangle([bx, y+20, bx+bw_p, y+20+bh_p], fill=C_ACCENT)
                    draw.rectangle([bx, y+20, bx+bw_p, y+20+bh_p], outline=(66,176,255), width=3)
                    cx = bx + bw_p//2
                    fv = _font(50, bold=True)
                    vb = draw.textbbox((0,0), val[:12], font=fv)
                    draw.text((cx-(vb[2]-vb[0])//2, y+38), val[:12], font=fv, fill=C_WHITE)
                    fl = _font(20)
                    for li, ll in enumerate(textwrap.wrap(lbl, width=22)[:4]):
                        lb = draw.textbbox((0,0), ll, font=fl)
                        draw.text((cx-(lb[2]-lb[0])//2, y+110+li*26), ll, font=fl, fill=C_LBLUE)
            else:
                y = 20
                first_title_done = False
                for shape in txt_shapes:
                    if y > VIDEO_H - 60:
                        break
                    paras = [p for p in shape.text_frame.paragraphs if p.text.strip()]
                    if not paras:
                        continue
                    first_bold = paras[0].runs[0].font.bold if paras[0].runs else None
                    is_title_shape = (first_bold is True) and not first_title_done
                    if is_title_shape:
                        first_title_done = True
                        title_text_s = _strip_emoji(paras[0].text.strip()).lstrip("*").strip()
                        # Auto-fit font size: start at 60, shrink until title fits 2 lines
                        title_font_size = 60
                        title_avail_w = text_right - 28
                        # Approx px per char at size 60 bold ≈ 36px; shrink to fit
                        while title_font_size > 32:
                            approx_chars = max(18, int(title_avail_w / (title_font_size * 0.60)))
                            wrapped = textwrap.wrap(title_text_s, width=approx_chars) or [title_text_s]
                            if len(wrapped) <= 2:
                                break
                            title_font_size -= 4
                        f_t = _font(title_font_size, bold=True)
                        title_chars = max(18, int(title_avail_w / (title_font_size * 0.60)))
                        y = _draw_wrap(draw, title_text_s, 28, y, f_t, C_WHITE,
                                       w_chars=title_chars, gap=14, max_y=VIDEO_H-280)
                        y += 10
                        draw.rectangle([28, y, min(380, text_right-30), y+4], fill=C_ACCENT)
                        y += 22
                        for para in paras[1:]:
                            if y > VIDEO_H - 80:
                                break
                            t_s = _strip_emoji(para.text.strip())
                            if not t_s:
                                continue
                            ft = _font(28)
                            if para.alignment == 2:
                                _draw_center(draw, t_s, VIDEO_W//2, y, ft, C_LBLUE, w_chars=chars, gap=10)
                            else:
                                _draw_wrap(draw, t_s, 50, y, ft, C_LBLUE, w_chars=chars, gap=10, max_y=VIDEO_H-80)
                            y += _lh(draw, "A", ft) + 14
                    else:
                        f_b = _font(34)
                        f_note = _font(26)
                        for para in paras:
                            if y > VIDEO_H - 70:
                                break
                            raw = para.text.strip()
                            if not raw:
                                continue
                            cleaned = _strip_emoji(raw)
                            if not cleaned:
                                continue
                            is_note = cleaned.lower().startswith("tip:")
                            if is_note:
                                _draw_wrap(draw, cleaned, 50, y, f_note, C_ACCENT,
                                           w_chars=chars, gap=8, max_y=VIDEO_H-70)
                                y += _lh(draw, "A", f_note) * 2 + 10
                            else:
                                if not cleaned.startswith("•"):
                                    cleaned = f"•  {cleaned}"
                                y = _draw_wrap(draw, cleaned, 50, y, f_b, C_LGRAY,
                                               w_chars=chars-2, gap=10, max_y=VIDEO_H-70)
                                y += 6
        f_num = _font(24)
        draw.text((VIDEO_W-72, VIDEO_H-50), str(si+1), font=f_num, fill=C_ACCENT)
        out_path = output_dir / f"slide_{si+1:03d}.png"
        img.save(str(out_path), "PNG")
        images.append(out_path)
    return images


def export_slides_to_images(pptx_path: Path, output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, fn in [("LibreOffice", _export_slides_libreoffice),
                     ("Pillow renderer", _export_slides_pillow)]:
        try:
            console.print(f"  [dim]→ Trying {name}...[/dim]")
            imgs = fn(pptx_path, output_dir)
            if imgs:
                console.print(f"  [green]✓ Exported via {name}[/green]")
                return imgs
        except Exception as e:
            console.print(f"  [yellow]  {name} failed: {e!s:.80}[/yellow]")
    raise RuntimeError("All slide export methods failed.")


# ══════════════════════════════════════════════════════════════════════════════
# STEP 2 — Split script into per-slide narration
# ══════════════════════════════════════════════════════════════════════════════

def _split_narration(
    script: ScriptResult,
    slide_titles: list[str],
    video_length: int = 12,
    slide_content: dict | None = None,
) -> list[SlideNarration]:
    """
    Write per-slide spoken narration.

    slide_content is the full structured dict from _get_slide_content_from_claude().
    When provided, each slide's narration is written to COMPLEMENT what's on screen
    (not just recite it), because the LLM knows exactly what text/code is visible.
    """
    console.print("  [dim]-> Writing per-slide narration...[/dim]")

    n_slides = len(slide_titles)
    total_words = video_length * 130   # ~130 wpm TTS pace

    # Build a rich description of each slide's visible content
    sc = slide_content or {}
    slide_descriptions = []
    for i, title in enumerate(slide_titles):
        sn = i + 1
        if sn == 1:
            desc = (f"Title card: \"{sc.get('title_option') or script.topic}\". "
                    f"Hook stat visible: \"{sc.get('hook_stat', '')}\". "
                    "This is the first thing the viewer sees.")
        elif sn == 2:
            items = sc.get("agenda", [])
            desc = f"Agenda slide. Bullet points on screen: {items}"
        elif sn == 3:
            desc = (f"Before/After comparison. "
                    f"Left panel: \"{sc.get('before_label', 'Before')}\" with code. "
                    f"Right panel: \"{sc.get('after_label', 'After')}\" with cleaner code.")
        elif sn == 4:
            desc = (f"Concept explanation slide titled \"{sc.get('concept_title', '')}\". "
                    f"Bullets on screen: {sc.get('concept_bullets', [])}. "
                    f"Tip box: \"{sc.get('concept_note', '')}\". "
                    "Right panel shows an architecture diagram of the concept.")
        elif sn == 5:
            steps = sc.get("process_steps", [])
            desc = (f"Step-by-step process flow. Four cards on screen showing: {steps}. "
                    "Each card has a numbered icon and a brief description.")
        elif sn == 6:
            lines = sc.get("code_lines", [])
            desc = (f"Code walkthrough slide titled \"{sc.get('code_title', '')}\". "
                    f"VS Code style editor showing {len(lines)} lines of code. "
                    f"Top mini-diagram shows pipeline flow. "
                    f"Caption: \"{sc.get('code_caption', '')}\". "
                    "Viewer is seeing the ACTUAL CODE, so narration should walk through it line by line.")
        elif sn == 7:
            pitfalls = sc.get("pitfalls", [])
            desc = f"Common mistakes slide. Three pitfall cards on screen: {pitfalls}"
        elif sn == 8:
            stats = sc.get("impact_stats", [])
            desc = (f"Business impact / stats slide. "
                    f"Three metric boxes on screen with: {stats}. "
                    "Narration should give CONTEXT behind each number — what does it mean for their career?")
        elif sn == 9:
            tko = sc.get("key_takeaways", [])
            desc = f"Key takeaways slide. Bullets on screen: {tko}"
        else:
            desc = f"Call to action slide — subscribe, like, next video: {sc.get('next_topic', 'coming soon')}"
        slide_descriptions.append(f"Slide {sn} ({title}):\n  WHAT IS ON SCREEN: {desc}")

    slides_context = "\n\n".join(slide_descriptions)

    # Word budgets per slide type
    BUDGETS = {
        1: 55,   # title — hook must land fast
        2: 50,   # agenda — quick preview
        3: 200,  # before/after — walk through both sides
        4: 220,  # concept — deep explanation
        5: 160,  # process flow — cover each step
        6: 240,  # code — line-by-line narration
        7: 170,  # pitfalls — explain why each hurts
        8: 160,  # impact — make the numbers meaningful
        9: 130,  # takeaways — land the key actions
        10: 55,  # CTA — brief, genuine
    }
    budget_lines = "\n".join(
        f"  SLIDE_{i+1}: ~{BUDGETS.get(i+1, 130)} words"
        for i in range(n_slides)
    )

    prompt = f"""You are writing SPOKEN NARRATION for a professional YouTube video by Varath (Data & AI educator).
Topic: {script.topic}
Target length: {video_length} minutes (~{total_words} total words at 130 wpm)

## VARATH'S VOICE — mandatory
- Short punchy sentences. No sentence over 25 words.
- Teach by contrast: always say what NOT to do before the right way
- Use "I", "my team", "imagine you're..." — never abstract third person
- Natural speech only: "Here's the thing", "Watch what happens", "And that's the key"
- FORBIDDEN: "delve", "leverage", "it's important to note", "in conclusion", "as we can see"
- FORBIDDEN: starting any slide with "In this slide" or "Now let's look at"
- FORBIDDEN: repeating what's already visible on screen — ADD context, don't ECHO text

## WHAT'S ON EACH SLIDE (write narration to COMPLEMENT this, not repeat it)
{slides_context}

## FULL SCRIPT FOR REFERENCE
---
{(script.full_script or script.topic)[:5000]}
---

## WORD BUDGETS
{budget_lines}
Total: ~{total_words} words

## OUTPUT FORMAT — exactly this, no preamble, no commentary:

SLIDE_1:
[spoken narration for slide 1 — natural English, no bullets, no markdown]

SLIDE_2:
[spoken narration for slide 2]

...and so on for all {n_slides} slides.

Write narration that EARNS the viewer's attention on every slide. Make slide 6 (the code) a genuine walkthrough where Varath explains WHAT each line does and WHY. Make slide 8 (impact) land with real career stakes, not vague promises."""

    raw = llm_client.chat(prompt, max_tokens=8192, temperature=0.35)

    narrations: list[SlideNarration] = []
    pattern = re.compile(r"SLIDE_(\d+):\s*\n([\s\S]*?)(?=SLIDE_\d+:|$)", re.IGNORECASE)
    for m in pattern.finditer(raw):
        idx  = int(m.group(1)) - 1
        text = m.group(2).strip()
        text = re.sub(r"\[.*?\]", "", text).strip()     # strip [SCREEN] notes
        text = re.sub(r"[*#`]", "", text).strip()
        if 0 <= idx < n_slides:
            narrations.append(SlideNarration(
                slide_index=idx,
                slide_title=slide_titles[idx],
                narration=text or f"Let's look at {slide_titles[idx]}.",
            ))

    found = {n.slide_index for n in narrations}
    for i, title in enumerate(slide_titles):
        if i not in found:
            narrations.append(SlideNarration(
                slide_index=i,
                slide_title=title,
                narration=f"Here we have {title}.",
            ))

    narrations.sort(key=lambda x: x.slide_index)
    total = sum(len(n.narration.split()) for n in narrations)
    console.print(
        f"  [green]OK Narration[/green] — {len(narrations)} slides, "
        f"{total} words (~{total//130:.0f} min)"
    )
    return narrations


# ══════════════════════════════════════════════════════════════════════════════
# STEP 3 — Text-to-Speech
# ══════════════════════════════════════════════════════════════════════════════

async def _tts_edge(text: str, output_path: Path, voice_key: str = DEFAULT_VOICE) -> float:
    import edge_tts
    voice = EDGE_VOICES.get(voice_key, EDGE_VOICES["male_indian"])
    communicate = edge_tts.Communicate(text, voice, rate="+22%", volume="+15%", pitch="-2Hz")
    await communicate.save(str(output_path))
    return _get_audio_duration(output_path)


def _tts_elevenlabs(text: str, output_path: Path) -> float:
    import requests
    api_key  = os.getenv("ELEVENLABS_API_KEY", "")
    voice_id = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")
    if not api_key:
        raise ValueError("ELEVENLABS_API_KEY not set")
    resp = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
        json={"text": text, "model_id": "eleven_multilingual_v2",
              "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}},
        headers={"Accept": "audio/mpeg", "Content-Type": "application/json",
                 "xi-api-key": api_key},
        timeout=60,
    )
    resp.raise_for_status()
    output_path.write_bytes(resp.content)
    return _get_audio_duration(output_path)


def _tts_gtts(text: str, output_path: Path) -> float:
    from gtts import gTTS
    mp3_path = output_path.with_suffix(".mp3")
    gTTS(text=text, lang="en", tld="co.in", slow=False).save(str(mp3_path))
    subprocess.run([ffmpeg(), "-y", "-i", str(mp3_path), str(output_path)],
                   capture_output=True, check=True)
    mp3_path.unlink(missing_ok=True)
    return _get_audio_duration(output_path)


def _tts_pyttsx3(text: str, output_path: Path) -> float:
    import pyttsx3
    engine = pyttsx3.init()
    engine.setProperty("rate", 165)
    engine.setProperty("volume", 1.0)
    for v in engine.getProperty("voices"):
        if "indian" in v.name.lower() or "india" in v.id.lower():
            engine.setProperty("voice", v.id)
            break
    engine.save_to_file(text, str(output_path))
    engine.runAndWait()
    return _get_audio_duration(output_path)


def _get_audio_duration(audio_path: Path) -> float:
    try:
        r = subprocess.run(
            [ffprobe(), "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)],
            capture_output=True, text=True, timeout=10,
        )
        return float(r.stdout.strip())
    except Exception:
        return 5.0


_TTS_PRONOUNCE = [
    # Microsoft product names
    (r"\bPower BI\b",          "Power B.I."),
    (r"\bPowerBI\b",           "Power B.I."),
    (r"\bBI\b",                "B.I."),
    (r"\bAI\b",                "A.I."),
    (r"\bML\b",                "M.L."),
    (r"\bAPI\b",               "A.P.I."),
    (r"\bSQL\b",               "S.Q.L."),
    (r"\bNoSQL\b",             "No S.Q.L."),
    (r"\bETL\b",               "E.T.L."),
    (r"\bELT\b",               "E.L.T."),
    (r"\bDAX\b",               "D.A.X."),
    (r"\bKPI\b",               "K.P.I."),
    (r"\bROI\b",               "R.O.I."),
    # Pronunciation fixes
    (r"\bvisualization\b",     "vizualization"),
    (r"\bvisualizations\b",    "vizualizations"),
    (r"\bvisualize\b",         "vizualize"),
    (r"\bvisualizing\b",       "vizualizing"),
    (r"\bMicrosoft Fabric\b",  "Microsoft Fabric"),
    (r"\bLakehouse\b",         "Lake house"),
    (r"\bDataflow\b",          "Data flow"),
    (r"\bOneLake\b",           "One Lake"),
]

def _preprocess_tts(text: str) -> str:
    """Fix pronunciations before passing to TTS engine."""
    import re as _re
    for pattern, replacement in _TTS_PRONOUNCE:
        text = _re.sub(pattern, replacement, text, flags=_re.IGNORECASE)
    return text


def generate_tts_audio(narration: SlideNarration, output_dir: Path) -> float:
    import time as _time
    if not narration.narration.strip():
        narration.narration = f"Slide {narration.slide_index + 1}: {narration.slide_title}"
    tts_text = _preprocess_tts(narration.narration)
    audio_path = output_dir / f"audio_{narration.slide_index:03d}.wav"
    max_retries = 3
    last_err = None
    for attempt in range(max_retries):
        try:
            if TTS_ENGINE == "edge_tts":
                duration = _run_async(_tts_edge(tts_text, audio_path))
            elif TTS_ENGINE == "elevenlabs":
                duration = _tts_elevenlabs(tts_text, audio_path)
            elif TTS_ENGINE == "gtts":
                duration = _tts_gtts(tts_text, audio_path)
            elif TTS_ENGINE == "pyttsx3":
                duration = _tts_pyttsx3(tts_text, audio_path)
            else:
                duration = _run_async(_tts_edge(tts_text, audio_path))
            last_err = None
            break   # success
        except Exception as e:
            last_err = e
            if attempt < max_retries - 1:
                console.print(
                    f"  [yellow]TTS retry {attempt+1}/3 slide {narration.slide_index+1}: {e}[/yellow]"
                )
                _time.sleep(2)
    if last_err:
        console.print(
            f"  [red]TTS failed slide {narration.slide_index+1} after {max_retries} attempts: {last_err}[/red]"
        )
        duration = max(5.0, len(narration.narration.split()) / 2.5)
        subprocess.run(
            [ffmpeg(), "-y", "-f", "lavfi",
             "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
             "-t", str(duration), str(audio_path)],
            capture_output=True,
        )
    narration.audio_path   = audio_path
    narration.duration_sec = duration
    return duration


# ══════════════════════════════════════════════════════════════════════════════
# STEP 4 — Build per-slide video clips
# ══════════════════════════════════════════════════════════════════════════════

def _build_slide_clip(narration: SlideNarration, output_path: Path) -> bool:
    if not narration.image_path or not narration.audio_path:
        return False
    dur = max(narration.duration_sec + 0.5, 3.0)
    fade = 0.3
    vf   = f"fade=t=in:st=0:d={fade},fade=t=out:st={dur-fade}:d={fade}"
    cmd  = [
        ffmpeg(), "-y",
        "-loop", "1", "-i", str(narration.image_path),
        "-i",    str(narration.audio_path),
        "-c:v",  "libx264", "-tune", "stillimage",
        "-preset", "ultrafast", "-crf", "23",
        "-vf",  vf,
        "-c:a", "aac", "-b:a", "128k",
        "-af",  "aresample=48000",
        "-t",   str(dur),
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        "-shortest",
        str(output_path),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    return r.returncode == 0


# ══════════════════════════════════════════════════════════════════════════════
# STEP 5 — Branded intro / outro clips (PIL-based, kept simple)
# ══════════════════════════════════════════════════════════════════════════════

def _create_intro_clip(topic: str, output_path: Path, duration: float = 4.0) -> bool:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return False
    img  = Image.new("RGB", (VIDEO_W, VIDEO_H), (30, 58, 95))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, VIDEO_W, 12], fill=(33, 150, 243))
    draw.rectangle([0, VIDEO_H-12, VIDEO_W, VIDEO_H], fill=(33, 150, 243))
    def lf(size, bold=False):
        try:
            from PIL import ImageFont as IF
            return IF.truetype(
                r"C:\Windows\Fonts\ariblk.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
                size)
        except Exception:
            from PIL import ImageFont as IF
            return IF.load_default()
    draw.text((VIDEO_W//2, 220), cfg.CHANNEL_NAME,
              font=lf(56, bold=True), fill=(168,205,239), anchor="mm")
    lines = tw.wrap(topic.upper(), width=30)
    y = VIDEO_H//2 - (len(lines)*90)//2
    for line in lines:
        draw.text((VIDEO_W//2, y), line, font=lf(72, bold=True), fill=(255,255,255), anchor="mm")
        y += 90
    draw.text((VIDEO_W//2, VIDEO_H-120), "> Micro-Skilling Series",
              font=lf(38), fill=(33,150,243), anchor="mm")
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        img_path = Path(tf.name)
    img.save(str(img_path))
    cmd = [ffmpeg(), "-y", "-loop", "1", "-i", str(img_path),
           "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
           "-c:v", "libx264", "-tune", "stillimage", "-preset", "ultrafast", "-crf", "23",
           "-c:a", "aac", "-b:a", "128k", "-t", str(duration),
           "-vf", f"fade=t=in:st=0:d=0.5,fade=t=out:st={duration-0.5}:d=0.5",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output_path)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    img_path.unlink(missing_ok=True)
    return r.returncode == 0


def _create_outro_clip(output_path: Path, next_topic: str = "", duration: float = 5.0) -> bool:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return False
    img  = Image.new("RGB", (VIDEO_W, VIDEO_H), (30, 58, 95))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, VIDEO_W, 12], fill=(33, 150, 243))
    draw.rectangle([0, VIDEO_H-12, VIDEO_W, VIDEO_H], fill=(33, 150, 243))
    def lf(size, bold=False):
        try:
            from PIL import ImageFont as IF
            return IF.truetype(
                r"C:\Windows\Fonts\ariblk.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
                size)
        except Exception:
            from PIL import ImageFont as IF
            return IF.load_default()
    draw.text((VIDEO_W//2, 280), "Thanks for Watching!",
              font=lf(80, True), fill=(255,255,255), anchor="mm")
    draw.text((VIDEO_W//2, 420), "Like · Subscribe · Comment",
              font=lf(50), fill=(33,150,243), anchor="mm")
    if next_topic:
        draw.text((VIDEO_W//2, 580), f"Next: {next_topic[:60]}",
                  font=lf(40), fill=(168,205,239), anchor="mm")
    draw.text((VIDEO_W//2, VIDEO_H-120), cfg.CHANNEL_HANDLE,
              font=lf(44), fill=(168,205,239), anchor="mm")
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        img_path = Path(tf.name)
    img.save(str(img_path))
    cmd = [ffmpeg(), "-y", "-loop", "1", "-i", str(img_path),
           "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
           "-c:v", "libx264", "-tune", "stillimage", "-preset", "fast", "-crf", "18",
           "-c:a", "aac", "-b:a", "192k", "-t", str(duration),
           "-vf", f"fade=t=in:st=0:d=0.5,fade=t=out:st={duration-0.5}:d=0.5",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output_path)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    img_path.unlink(missing_ok=True)
    return r.returncode == 0


# ===============================================================================
# STEP 6 - Concatenate all clips
# ===============================================================================

def _concatenate_clips(clip_paths: list[Path], output_path: Path) -> bool:
    list_file = output_path.parent / "concat_list.txt"
    with list_file.open("w", encoding="utf-8") as f:
        for clip in clip_paths:
            f.write(f"file '{clip.resolve().as_posix()}'\n")

    def _run_concat(extra_args):
        cmd = ([ffmpeg(), "-y",
                "-f", "concat", "-safe", "0",
                "-i", str(list_file.resolve().as_posix())]
               + extra_args
               + ["-movflags", "+faststart", str(output_path)])
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            tail = "\n".join(r.stderr.split("\n")[-8:])
            console.print(f"  [dim red]{tail}[/dim red]")
        return r.returncode

    rc = _run_concat(["-c", "copy"])
    if rc != 0:
        console.print("  [yellow]Stream copy failed -- re-encoding (ultrafast)...[/yellow]")
        rc = _run_concat(["-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
                          "-c:a", "aac", "-b:a", "128k"])
    list_file.unlink(missing_ok=True)
    return rc == 0


# ===============================================================================
# MAIN ENTRY POINT
# ===============================================================================

def generate_video(
    script: ScriptResult,
    pptx_path: Optional[Path] = None,
    output_path: Optional[Path] = None,
    next_topic: str = "",
    voice: str = DEFAULT_VOICE,
    add_intro: bool = False,
    add_outro: bool = False,
    screen_recording: Optional[Path] = None,
    _slide_content_override: dict | None = None,
    _narration_override: list[str] | None = None,
) -> VideoResult:
    """
    Generate a complete MP4 video from a script.

    screen_recording (optional): path to an OBS/screen recording (.mp4).
      When provided it replaces slide 6 (code walkthrough) in the final video.
      B-roll transitions from Pexels are inserted around it automatically
      if PEXELS_API_KEY is set in .env (free key at pexels.com/api).

    pptx_path is optional and kept only for backward compatibility.
    """
    result = VideoResult(topic=script.topic)

    if not ffmpeg_available():
        result.error = "ffmpeg not found. Install: winget install ffmpeg"
        console.print(f"  [red]X {result.error}[/red]")
        return result

    slug = re.sub(r"[^\w\s-]", "", script.topic).strip().replace(" ", "_")[:60]
    if output_path:
        base = output_path.parent
    elif pptx_path:
        base = pptx_path.parent.parent
    else:
        base = Path("output") / slug
    out_dir = base / "video_build"
    out_dir.mkdir(parents=True, exist_ok=True)

    if output_path:
        final_path = output_path
    elif pptx_path:
        final_path = pptx_path.parent / f"{slug}_video.mp4"
    else:
        final_path = base / f"{slug}_video.mp4"

    console.print(f"\n[bold cyan]Generating video:[/bold cyan] {script.topic}")
    video_length = getattr(script, "video_length", 12)
    console.print(f"  [dim]TTS: {TTS_ENGINE} | Voice: {EDGE_VOICES.get(voice, voice)} | Target: {video_length} min[/dim]")

    # STEP 1: Slide images
    console.print("\n[bold]Step 1/5 -- Generating professional slide images[/bold]")
    slides_dir = out_dir / "slides"
    if slides_dir.exists():
        shutil.rmtree(slides_dir, ignore_errors=True)
    slides_dir.mkdir(parents=True, exist_ok=True)

    from .slides_generator import _get_slide_content_from_claude, _parse_slide_content
    if _slide_content_override:
        console.print("  [dim]-> Using pre-built slide content (bypass LLM extraction)[/dim]")
        slide_content = _slide_content_override
    else:
        console.print("  [dim]-> Extracting structured content via LLM...[/dim]")
        try:
            slide_content = _get_slide_content_from_claude(script)
        except Exception as e:
            console.print(f"  [yellow]Content extraction warning ({e}), using defaults[/yellow]")
            slide_content = _parse_slide_content("")

    title_opt = ""
    if getattr(script, "title_options", None):
        title_opt = script.title_options[0] if script.title_options else ""
    slide_content["title_option"] = title_opt or script.topic
    slide_content["next_topic"]   = next_topic or slide_content.get("next_topic", "")

    diagram_path = None
    try:
        from . import diagram_generator
        diag_dir  = out_dir / "diagrams"
        diag_dir.mkdir(exist_ok=True)
        diag_slug = re.sub(r"[^\w]", "_", script.topic)[:40]
        diagram_path = diagram_generator.generate_diagram(
            script.topic,
            script.full_script or script.topic,
            diag_dir / f"{diag_slug}_diagram.png",
        )
    except Exception as e:
        console.print(f"  [yellow]Diagram skipped: {e}[/yellow]")

    try:
        slide_images = _generate_slides_direct(script, slide_content, slides_dir, diagram_path)
    except Exception as e:
        console.print(f"  [yellow]Direct render failed ({e})[/yellow]")
        if pptx_path and pptx_path.exists():
            console.print("  [yellow]Falling back to pptx export...[/yellow]")
            slide_images = export_slides_to_images(pptx_path, slides_dir)
        else:
            result.error = f"Slide generation failed: {e}"
            console.print(f"  [red]X {result.error}[/red]")
            return result

    result.slide_count = len(slide_images)

    slide_titles = [
        slide_content.get("title_option", script.topic),
        "What You'll Learn",
        "The Concept",
        slide_content.get("concept_title", "Core Concept"),
        "Hands-On Demo",
        slide_content.get("code_title", "Code Walkthrough"),
        "Business Impact",
        "Business Impact Stats",
        "Key Takeaways",
        "Call to Action",
    ]
    slide_titles = (slide_titles + ["Slide"] * len(slide_images))[:len(slide_images)]

    # STEP 2: Narration
    console.print("\n[bold]Step 2/5 -- Splitting narration per slide[/bold]")
    if _narration_override:
        # Use pre-written narrations — bypasses LLM for guaranteed length + quality
        narrations = []
        for i, text in enumerate(_narration_override[:len(slide_images)]):
            narrations.append(SlideNarration(
                slide_index=i,
                slide_title=slide_titles[i] if i < len(slide_titles) else f"Slide {i+1}",
                narration=text.strip(),
            ))
        total_w = sum(len(n.narration.split()) for n in narrations)
        console.print(f"  [dim]-> Using pre-built narrations ({total_w} words)[/dim]")
        console.print(f"  [green]OK[/green] Narration — {len(narrations)} slides, "
                      f"{total_w} words (~{total_w//130} min)")
    else:
        narrations = _split_narration(script, slide_titles, video_length=video_length, slide_content=slide_content)
    for i, n in enumerate(narrations):
        if i < len(slide_images):
            n.image_path = slide_images[i]

    # STEP 3: TTS
    console.print(f"\n[bold]Step 3/5 -- Generating TTS audio ({TTS_ENGINE})[/bold]")
    audio_dir = out_dir / "audio"
    audio_dir.mkdir(exist_ok=True)
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
                  BarColumn(), console=console) as progress:
        task = progress.add_task("Generating audio...", total=len(narrations))
        for narration in narrations:
            generate_tts_audio(narration, audio_dir)
            progress.advance(task)
    total_dur = sum(n.duration_sec for n in narrations)
    mm, ss = divmod(int(total_dur), 60)
    console.print(f"  [green]OK Audio complete[/green] -- {mm}:{ss:02d} total narration")

    # STEP 4: Build slide clips
    console.print("\n[bold]Step 4/5 -- Building slide video clips[/bold]")
    clips_dir = out_dir / "clips"
    clips_dir.mkdir(exist_ok=True)
    clip_paths = []
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
                  BarColumn(), console=console) as progress:
        task = progress.add_task("Building clips...", total=len(narrations))
        for i, narration in enumerate(narrations):
            out_clip = clips_dir / f"clip_{i:03d}.mp4"
            ok = _build_slide_clip(narration, out_clip)
            if ok and out_clip.exists():
                clip_paths.append(out_clip)
            progress.advance(task)
    console.print(f"  [green]OK[/green] {len(clip_paths)} clips built")

    # STEP 4b: B-roll + screen recording injection
    console.print("\n[bold]Step 4b/5 -- Injecting B-roll & screen recording[/bold]")
    try:
        from . import broll as _broll
        from .config import cfg as _cfg
        ff = ffmpeg()

        # Fetch B-roll clips from Pexels (skipped gracefully if no API key)
        broll_raw = _broll.fetch_broll(
            topic=script.topic,
            api_key=getattr(_cfg, "PEXELS_API_KEY", ""),
            count=2,
        )

        # Prepare (scale/trim) each B-roll clip
        broll_clips: list[Path] = []
        for idx, br_src in enumerate(broll_raw):
            br_dest = clips_dir / f"broll_{idx:02d}.mp4"
            prepared = _broll.prepare_broll_clip(br_src, br_dest, duration=5.0, ffmpeg_bin=ff)
            if prepared:
                broll_clips.append(prepared)
                console.print(f"  [green]✓[/green] B-roll {idx+1}: {br_src.name}")

        # Prepare screen recording if provided
        rec_clip: Path | None = None
        if screen_recording and Path(screen_recording).exists():
            rec_dest = clips_dir / "screen_recording.mp4"
            rec_clip = _broll.prepare_screen_recording(
                Path(screen_recording), rec_dest, ffmpeg_bin=ff
            )
        elif screen_recording:
            console.print(f"  [yellow]⚠ Screen recording not found: {screen_recording}[/yellow]")

        # Build the final sequence
        # Layout: [slides 0-4] → [broll 0?] → [rec OR slide 5] → [broll 1?] → [slides 6-9]
        DEMO_IDX = 5   # slide index 5 = code walkthrough (slide 6)
        pre_demo  = [p for p in clip_paths if clip_paths.index(p) < DEMO_IDX]
        post_demo = [p for p in clip_paths if clip_paths.index(p) > DEMO_IDX]
        demo_clip = rec_clip if rec_clip else (clip_paths[DEMO_IDX] if DEMO_IDX < len(clip_paths) else None)

        final_sequence: list[Path] = []
        final_sequence.extend(pre_demo)
        if broll_clips:
            final_sequence.append(broll_clips[0])
        if demo_clip:
            final_sequence.append(demo_clip)
        if len(broll_clips) > 1:
            final_sequence.append(broll_clips[1])
        final_sequence.extend(post_demo)

        if final_sequence:
            clip_paths = final_sequence
            src_label  = "screen recording" if rec_clip else "slide 6"
            broll_label = f"{len(broll_clips)} B-roll clip(s)" if broll_clips else "no B-roll"
            console.print(f"  [green]✓[/green] Sequence: {len(pre_demo)} intro + {broll_label} + {src_label} + {len(post_demo)} outro")

    except Exception as e:
        console.print(f"  [yellow]⚠ B-roll/recording injection skipped: {e}[/yellow]")

    # STEP 5: Concatenate
    console.print("\n[bold]Step 5/5 -- Concatenating final video[/bold]")
    if not clip_paths:
        raise RuntimeError("No clips were generated -- cannot concatenate.")
    ok = _concatenate_clips(clip_paths, final_path)
    if not ok:
        console.print("  [red]X Concatenation failed[/red]")
        return result
    result.output_path        = final_path
    result.success            = True
    result.slide_count        = len(clip_paths)
    result.total_duration_sec = sum(n.duration_sec for n in narrations)
    mins = result.total_duration_sec / 60 if result.total_duration_sec else 0
    console.print(f"  [green]✓[/green] Final video: [bold]{final_path}[/bold]")
    console.print(f"  [green]✓[/green] Duration: {result.duration_str} ({len(clip_paths)} clips)")
    console.print(f"\n[bold green]VIDEO COMPLETE[/bold green] -> {final_path}")

    # STEP 6: YouTube SEO package (titles, description, tags, thumbnail)
    console.print("\n[bold]Step 6/5 -- YouTube SEO package[/bold]")
    try:
        from .youtube_seo import generate_seo_package
        seo_dir = final_path.parent.parent   # output/<topic>/
        seo = generate_seo_package(
            topic=script.topic,
            slide_content=slide_content,
            narrations=narrations,
            out_dir=seo_dir,
            video_length=getattr(script, "video_length", 13),
        )
        console.print(f"  [green]✓[/green] SEO text : {seo['seo_path']}")
        if seo["thumb_path"]:
            console.print(f"  [green]✓[/green] Thumbnail: {seo['thumb_path']}")
    except Exception as _seo_err:
        console.print(f"  [yellow]⚠ SEO skipped: {_seo_err}[/yellow]")

    return result
