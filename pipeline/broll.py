"""
broll.py — Free B-roll fetcher (Pexels API) + ffmpeg processor.

Free API key at: https://www.pexels.com/api/
Add to .env:  PEXELS_API_KEY=your_key_here

Downloaded clips are cached in .broll_cache/ so the same keyword
search never hits the network twice.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
import subprocess
import urllib.parse
import urllib.request
from typing import Optional

from rich.console import Console

console = Console()

PEXELS_VIDEO_API = "https://api.pexels.com/videos/search"
_CACHE_DIR = pathlib.Path(__file__).parent.parent / ".broll_cache"

# ── keyword extraction ─────────────────────────────────────────────────────────
_STOP = {
    "with","and","the","for","how","to","a","an","in","of","using",
    "end","guide","real","world","business","use","case","example",
    "practical","complete","full","introduction","overview",
}

def _keywords(topic: str, n: int = 4) -> str:
    words = [w for w in re.split(r"[\W_]+", topic.lower()) if w and w not in _STOP]
    return " ".join(words[:n])


# ── Pexels download ────────────────────────────────────────────────────────────

def fetch_broll(
    topic: str,
    api_key: str,
    count: int = 2,
    min_duration: int = 4,
) -> list[pathlib.Path]:
    """
    Search Pexels for B-roll clips matching *topic* and return local paths.

    Clips are cached in .broll_cache/ — subsequent calls with the same
    topic are instant (no network hit).
    """
    if not api_key:
        console.print("  [yellow]⚠ PEXELS_API_KEY not set — B-roll skipped[/yellow]")
        console.print("  [dim]Get a free key at pexels.com/api and add to .env[/dim]")
        return []

    _CACHE_DIR.mkdir(exist_ok=True)
    kw = _keywords(topic)
    cache_key = hashlib.md5(f"{kw}_{count}".encode()).hexdigest()[:10]
    cache_meta = _CACHE_DIR / f"{cache_key}.json"

    # Return cached paths if all files still exist
    if cache_meta.exists():
        cached = [pathlib.Path(p) for p in json.loads(cache_meta.read_text())]
        if all(p.exists() for p in cached):
            console.print(f"  [dim]B-roll: using cache for '{kw}'[/dim]")
            return cached

    console.print(f"  [cyan]→ Fetching Pexels B-roll:[/cyan] '{kw}'")
    params = urllib.parse.urlencode({
        "query": kw,
        "per_page": min(count * 4, 20),
        "size": "medium",
        "orientation": "landscape",
    })
    req = urllib.request.Request(
        f"{PEXELS_VIDEO_API}?{params}",
        headers={"Authorization": api_key},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read())
    except Exception as exc:
        console.print(f"  [yellow]⚠ Pexels API error: {exc}[/yellow]")
        return []

    paths: list[pathlib.Path] = []
    for vid in data.get("videos", []):
        if vid.get("duration", 0) < min_duration:
            continue
        # Prefer file closest to 1920px width
        files = sorted(
            vid.get("video_files", []),
            key=lambda f: abs(f.get("width", 0) - 1920),
        )
        if not files:
            continue
        url  = files[0]["link"].split("?")[0]          # strip tracking params
        dest = _CACHE_DIR / f"pexels_{vid['id']}.mp4"
        if not dest.exists():
            try:
                console.print(f"  [dim]Downloading {dest.name}...[/dim]")
                urllib.request.urlretrieve(url, dest)
            except Exception as exc:
                console.print(f"  [yellow]⚠ Download failed: {exc}[/yellow]")
                continue
        paths.append(dest)
        if len(paths) >= count:
            break

    if paths:
        cache_meta.write_text(json.dumps([str(p) for p in paths]))
    return paths


# ── ffmpeg processing ──────────────────────────────────────────────────────────

def prepare_broll_clip(
    src: pathlib.Path,
    dest: pathlib.Path,
    duration: float = 5.0,
    ffmpeg_bin: str = "ffmpeg",
) -> Optional[pathlib.Path]:
    """
    Scale *src* to 1920×1080, trim to *duration* seconds, and add a
    silent audio track.  Returns *dest* on success, None on failure.
    """
    # Scale + pad to 1920×1080 preserving aspect ratio, add silent audio
    vf = (
        "scale=1920:1080:force_original_aspect_ratio=decrease,"
        "pad=1920:1080:(ow-iw)/2:(oh-ih)/2:black"
    )
    cmd = [
        ffmpeg_bin, "-y",
        "-i", str(src),
        "-t", str(duration),
        "-vf", vf,
        "-r", "30",
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        "-map", "0:v:0", "-map", "1:a:0",
        "-movflags", "+faststart",
        str(dest),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        console.print(f"  [yellow]⚠ B-roll prep failed for {src.name}[/yellow]")
        return None
    return dest


def prepare_screen_recording(
    src: pathlib.Path,
    dest: pathlib.Path,
    ffmpeg_bin: str = "ffmpeg",
) -> Optional[pathlib.Path]:
    """
    Scale a screen recording (any resolution) to 1920×1080 with letterboxing.
    Audio is kept as-is.  Returns *dest* on success, None on failure.
    """
    vf = (
        "scale=1920:1080:force_original_aspect_ratio=decrease,"
        "pad=1920:1080:(ow-iw)/2:(oh-ih)/2:black"
    )
    cmd = [
        ffmpeg_bin, "-y",
        "-i", str(src),
        "-vf", vf,
        "-r", "30",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        str(dest),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        console.print(f"  [red]✗ Screen recording prep failed[/red]")
        tail = "\n".join(r.stderr.split("\n")[-6:])
        console.print(f"  [dim red]{tail}[/dim red]")
        return None
    console.print(f"  [green]✓ Screen recording ready:[/green] {dest.name}")
    return dest
