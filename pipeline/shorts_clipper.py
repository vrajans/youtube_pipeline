"""
shorts_clipper.py — Extracts a 60-second YouTube Short from a longer video.

Uses ffmpeg (must be installed separately) to:
  - Crop a selected time window from the source video
  - Convert to vertical 9:16 format (1080x1920) — standard Shorts format
  - Add a text overlay (topic title) at the top
  - Add the channel name badge at the bottom
  - Output as a ready-to-upload .mp4

Requirements:
  - ffmpeg must be installed and on PATH:
      Windows: https://ffmpeg.org/download.html
      Or: winget install ffmpeg

Usage:
  from pipeline.shorts_clipper import clip_short
  result = clip_short("my_video.mp4", start_sec=120, topic="Vector DBs Explained")
"""

from __future__ import annotations

import re
import subprocess
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from rich.console import Console

from .config import cfg
from .utils import ffmpeg, ffmpeg_available

console = Console()


@dataclass
class ShortClipResult:
    source_path: Path
    success: bool = False
    output_path: Optional[Path] = None
    start_sec: int = 0
    duration_sec: int = 58
    error: str = ""


def _ffmpeg_available() -> bool:
    return ffmpeg_available()


def _safe_filename(text: str) -> str:
    return re.sub(r"[^\w\s-]", "", text).strip().replace(" ", "_")[:60]


def _escape_drawtext(text: str) -> str:
    """Escape special characters for ffmpeg drawtext filter."""
    return (
        text.replace("\\", "\\\\")
            .replace("'", "\\'")
            .replace(":", "\\:")
            .replace("[", "\\[")
            .replace("]", "\\]")
    )


def clip_short(
    source_video: Path,
    start_sec: int = 60,
    duration_sec: int = 58,
    topic: str = "",
    output_path: Optional[Path] = None,
    add_text_overlay: bool = True,
) -> ShortClipResult:
    """
    Clip a Short from a longer video.

    Args:
        source_video:     Path to the source .mp4 (your recorded long-form video)
        start_sec:        Start time in seconds (pick the best section manually)
        duration_sec:     Duration of the Short (max 58s to stay under 60s)
        topic:            Video topic — used for text overlay
        output_path:      Where to save the Short. Defaults to <slug>_short.mp4
        add_text_overlay: If True, adds title text and channel badge overlay

    Returns:
        ShortClipResult with success flag and output path
    """
    result = ShortClipResult(source_path=source_video, start_sec=start_sec, duration_sec=duration_sec)

    if not source_video.exists():
        result.error = f"Source video not found: {source_video}"
        console.print(f"  [red]✗ {result.error}[/red]")
        return result

    if not _ffmpeg_available():
        result.error = (
            "ffmpeg not found on PATH.\n"
            "Install it from https://ffmpeg.org/download.html\n"
            "Or run: winget install ffmpeg"
        )
        console.print(f"  [red]✗ {result.error}[/red]")
        return result

    slug = _safe_filename(topic) if topic else source_video.stem
    output_path = output_path or (cfg.OUTPUT_DIR / slug / f"{slug}_short.mp4")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    console.print(f"\n[bold cyan]✂️  Clipping Short:[/bold cyan] {topic or source_video.name}")
    console.print(f"  [dim]→ Source: {source_video.name} | Start: {start_sec}s | Duration: {duration_sec}s[/dim]")

    # ── Build ffmpeg filter chain ──────────────────────────────────────────────
    # Step 1: Trim the clip
    # Step 2: Crop to square from centre, then scale to 1080x1920 (9:16 vertical)
    # Step 3: Add text overlays if requested

    # Crop: take a vertical centre crop — for landscape 16:9 video,
    # crop height to full height, width = height * 9/16
    crop_filter = (
        "crop=ih*9/16:ih:(iw-ih*9/16)/2:0,"
        "scale=1080:1920:force_original_aspect_ratio=decrease,"
        "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black"
    )

    filters = [crop_filter]

    if add_text_overlay and topic:
        # Wrap long topics to 2 lines for overlay
        words = topic.split()
        mid = len(words) // 2
        line1 = " ".join(words[:mid]).upper()
        line2 = " ".join(words[mid:]).upper()
        title_escaped1 = _escape_drawtext(line1)
        title_escaped2 = _escape_drawtext(line2)
        channel_escaped = _escape_drawtext(cfg.CHANNEL_NAME)

        # Background box behind title
        filters.append(
            "drawbox=x=0:y=60:w=iw:h=180:color=0x1E3A5F@0.85:t=fill"
        )
        # Title line 1
        filters.append(
            f"drawtext=text='{title_escaped1}'"
            ":fontsize=72:fontcolor=white:x=(w-text_w)/2:y=80"
            ":fontfile='C\\\\:/Windows/Fonts/ariblk.ttf'"
            ":shadowx=2:shadowy=2:shadowcolor=black"
        )
        # Title line 2
        filters.append(
            f"drawtext=text='{title_escaped2}'"
            ":fontsize=72:fontcolor=white:x=(w-text_w)/2:y=155"
            ":fontfile='C\\\\:/Windows/Fonts/ariblk.ttf'"
            ":shadowx=2:shadowy=2:shadowcolor=black"
        )
        # Channel badge background at bottom
        filters.append(
            "drawbox=x=0:y=h-110:w=iw:h=80:color=0x2196F3@0.9:t=fill"
        )
        # Channel name
        filters.append(
            f"drawtext=text='{channel_escaped}'"
            ":fontsize=48:fontcolor=white:x=(w-text_w)/2:y=h-98"
            ":fontfile='C\\\\:/Windows/Fonts/arialbd.ttf'"
        )
        # "Shorts" badge top-right
        filters.append(
            "drawtext=text='#Shorts'"
            ":fontsize=38:fontcolor=0x2196F3:x=w-220:y=h-160"
            ":fontfile='C\\\\:/Windows/Fonts/arialbd.ttf'"
        )

    filter_complex = ",".join(filters)

    cmd = [
        ffmpeg(),
        "-y",                           # overwrite output
        "-ss", str(start_sec),          # seek to start (fast seek)
        "-i", str(source_video),        # input file
        "-t", str(duration_sec),        # duration
        "-vf", filter_complex,          # video filter chain
        "-c:v", "libx264",              # H.264 video codec
        "-preset", "fast",              # encoding speed
        "-crf", "20",                   # quality (lower = better, 18-23 good)
        "-c:a", "aac",                  # audio codec
        "-b:a", "192k",                 # audio bitrate
        "-movflags", "+faststart",      # web optimised
        "-pix_fmt", "yuv420p",          # max compatibility
        str(output_path),
    ]

    console.print("  [dim]→ Running ffmpeg...[/dim]")

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if proc.returncode != 0:
            result.error = f"ffmpeg error:\n{proc.stderr[-800:]}"
            console.print(f"  [red]✗ ffmpeg failed[/red]\n{result.error}")
            return result

        result.success = True
        result.output_path = output_path
        size_mb = output_path.stat().st_size / 1e6
        console.print(
            f"  [green]✓ Short created[/green] — "
            f"{duration_sec}s vertical video, {size_mb:.1f} MB → {output_path.name}"
        )

    except subprocess.TimeoutExpired:
        result.error = "ffmpeg timed out after 5 minutes"
        console.print(f"  [red]✗ {result.error}[/red]")
    except Exception as e:
        result.error = str(e)
        console.print(f"  [red]✗ Error: {e}[/red]")

    return result


def auto_clip_multiple(
    source_video: Path,
    topic: str,
    clip_starts: list[int],
    duration_sec: int = 58,
    output_dir: Optional[Path] = None,
) -> list[ShortClipResult]:
    """
    Create multiple Short clips from different sections of the same video.

    Args:
        source_video: Source video path
        topic:        Video topic
        clip_starts:  List of start times in seconds, e.g. [60, 300, 600]
        duration_sec: Duration for each clip (max 58)
        output_dir:   Where to save clips (defaults to output/<slug>/)

    Returns:
        List of ShortClipResult
    """
    slug = _safe_filename(topic)
    out_dir = output_dir or (cfg.OUTPUT_DIR / slug)
    out_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for i, start in enumerate(clip_starts):
        out_path = out_dir / f"{slug}_short_{i+1}_t{start}s.mp4"
        r = clip_short(
            source_video=source_video,
            start_sec=start,
            duration_sec=duration_sec,
            topic=topic,
            output_path=out_path,
        )
        results.append(r)

    successful = sum(1 for r in results if r.success)
    console.print(
        f"\n  [green]Auto-clip complete[/green] — {successful}/{len(clip_starts)} clips created"
    )
    return results
