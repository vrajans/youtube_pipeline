"""
video_generator.py — Auto-generate an MP4 video from a script + slide deck.

Pipeline:
  1. Split the video script into per-slide narration chunks (via Claude)
  2. Export each .pptx slide to a PNG image
  3. Generate TTS audio for each slide's narration (edge-tts by default)
  4. Combine each slide image + audio into a video clip (ffmpeg)
  5. Concatenate all clips into a final .mp4
  6. Add a branded intro frame and outro frame

TTS Options (set TTS_ENGINE in .env):
  - edge_tts   : Microsoft Edge neural voices — FREE, high quality, Indian English voices ✓
  - elevenlabs : ElevenLabs API — premium quality, voice cloning (needs ELEVENLABS_API_KEY)
  - gtts        : Google TTS — free, basic quality (fallback)
  - pyttsx3     : Offline Windows SAPI voices (no internet needed)

Slide Export Options (auto-detected in order):
  1. LibreOffice headless (install from https://www.libreoffice.org/)
  2. PowerPoint COM via comtypes (Windows + PowerPoint installed)
  3. Pillow-based renderer (built-in fallback — basic but always works)

Requirements:
  pip install edge-tts Pillow
  ffmpeg on PATH (https://ffmpeg.org/)

Usage:
  from pipeline.video_generator import generate_video
  result = generate_video(script, slides_path, output_path)
"""

from __future__ import annotations

import asyncio
import os
import re
import shutil
import subprocess
import tempfile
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
    """
    Run an async coroutine safely regardless of whether an event loop is
    already running (e.g. inside Streamlit or Jupyter).
    Always spawns a fresh thread with its own event loop.
    """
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


# ── TTS voices (edge-tts) ─────────────────────────────────────────────────────
EDGE_VOICES = {
    "male_indian":    "en-IN-PrabhatNeural",    # Indian English male  ← default for Varath
    "female_indian":  "en-IN-NeerjaNeural",     # Indian English female
    "male_us":        "en-US-GuyNeural",        # US English male
    "female_us":      "en-US-JennyNeural",      # US English female
    "male_uk":        "en-GB-RyanNeural",       # UK English male
}

DEFAULT_VOICE = os.getenv("TTS_VOICE", "male_indian")
TTS_ENGINE    = os.getenv("TTS_ENGINE", "edge_tts")   # edge_tts | elevenlabs | gtts | pyttsx3

# Video settings
VIDEO_W, VIDEO_H = 1920, 1080
FPS              = 30
SLIDE_W, SLIDE_H = 1920, 1080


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
# STEP 1 — Split script into per-slide narration
# ══════════════════════════════════════════════════════════════════════════════

def _split_narration(script: ScriptResult, slide_titles: list[str]) -> list[SlideNarration]:
    """
    Ask Claude to split the video script into per-slide narration chunks.
    Each chunk will be read aloud while the corresponding slide is shown.
    """
    console.print("  [dim]→ Splitting script into per-slide narration via Claude...[/dim]")

    slide_list = "\n".join(f"  Slide {i+1}: {t}" for i, t in enumerate(slide_titles))

    prompt = f"""You are preparing narration for a YouTube video: "{script.topic}"

The video has {len(slide_titles)} slides:
{slide_list}

Here is the full video script:
---
{script.full_script[:6000]}
---

Split the script into exactly {len(slide_titles)} narration chunks — one per slide.
Each chunk should:
- Be the spoken narration while that slide is shown on screen
- Sound natural when read aloud (no markdown, no bullet symbols, no [SCREEN DIRECTION] tags)
- Be appropriately timed (title/agenda slides: 15-20 seconds, content slides: 45-90 seconds)
- Flow naturally from one slide to the next

Output ONLY the narration chunks in this exact format (no other text):
SLIDE_1:
[narration text for slide 1]

SLIDE_2:
[narration text for slide 2]

...and so on for all {len(slide_titles)} slides."""

    raw = llm_client.chat(prompt, max_tokens=4096, temperature=0.3)

    # Parse SLIDE_N: blocks
    narrations: list[SlideNarration] = []
    pattern = re.compile(r"SLIDE_(\d+):\s*\n([\s\S]*?)(?=SLIDE_\d+:|$)", re.IGNORECASE)
    matches = list(pattern.finditer(raw))

    for m in matches:
        idx  = int(m.group(1)) - 1
        text = m.group(2).strip()
        # Strip any leftover markdown artifacts
        text = re.sub(r"\[.*?\]", "", text).strip()
        text = re.sub(r"[*#`]", "", text).strip()
        if 0 <= idx < len(slide_titles):
            narrations.append(SlideNarration(
                slide_index=idx,
                slide_title=slide_titles[idx],
                narration=text or f"Now let's look at {slide_titles[idx]}.",
            ))

    # Fill any missing slides
    found_indices = {n.slide_index for n in narrations}
    for i, title in enumerate(slide_titles):
        if i not in found_indices:
            narrations.append(SlideNarration(
                slide_index=i,
                slide_title=title,
                narration=f"Here we can see {title}. Let's take a closer look.",
            ))

    narrations.sort(key=lambda x: x.slide_index)
    console.print(f"  [green]✓ Narration split[/green] — {len(narrations)} slides")
    return narrations


# ══════════════════════════════════════════════════════════════════════════════
# STEP 2 — Export slides to PNG images
# ══════════════════════════════════════════════════════════════════════════════

def _export_slides_libreoffice(pptx_path: Path, output_dir: Path) -> list[Path]:
    """Export slides using LibreOffice headless (best quality, free)."""
    lo_candidates = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        "soffice",
        "libreoffice",
    ]
    lo_exe = next((c for c in lo_candidates if shutil.which(c) or Path(c).exists()), None)
    if not lo_exe:
        raise FileNotFoundError("LibreOffice not found")

    # Convert to PNG via LibreOffice
    cmd = [
        lo_exe, "--headless", "--invisible",
        "--convert-to", "png",
        "--outdir", str(output_dir),
        str(pptx_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        raise RuntimeError(f"LibreOffice error: {result.stderr[:300]}")

    # LibreOffice names them: filename1.png, filename2.png ...
    stem = pptx_path.stem
    images = sorted(output_dir.glob(f"{stem}*.png"))
    return images


def _export_slides_powerpoint_com(pptx_path: Path, output_dir: Path) -> list[Path]:
    """Export slides using PowerPoint COM automation (Windows + Office required)."""
    try:
        import comtypes.client
    except ImportError:
        raise ImportError("comtypes not installed: pip install comtypes")

    powerpoint = comtypes.client.CreateObject("Powerpoint.Application")
    powerpoint.Visible = 1
    try:
        prs = powerpoint.Presentations.Open(str(pptx_path.resolve()), WithWindow=False)
        images = []
        for i, slide in enumerate(prs.Slides):
            out_path = output_dir / f"slide_{i+1:03d}.png"
            slide.Export(str(out_path), "PNG", VIDEO_W, VIDEO_H)
            images.append(out_path)
        prs.Close()
    finally:
        powerpoint.Quit()

    return sorted(images)


def _export_slides_pillow(pptx_path: Path, output_dir: Path) -> list[Path]:
    """
    Pillow fallback: render slides as images using python-pptx shape data.
    Produces simple but readable slide images (text only, no complex formatting).
    """
    from pptx import Presentation
    from pptx.util import Pt
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        raise ImportError("Pillow not installed: pip install Pillow")

    prs = Presentation(str(pptx_path))

    # Brand colours
    BG      = (30,  58,  95)
    ACCENT  = (33, 150, 243)
    WHITE   = (255, 255, 255)
    LGRAY   = (200, 220, 240)

    def load_font(size: int, bold: bool = False):
        candidates = (
            [r"C:\Windows\Fonts\ariblk.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
            if bold else
            [r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\calibri.ttf"]
        )
        for p in candidates:
            try:
                from PIL import ImageFont as IF
                return IF.truetype(p, size)
            except Exception:
                pass
        from PIL import ImageFont as IF
        return IF.load_default()

    images = []
    for slide_idx, slide in enumerate(prs.slides):
        img    = Image.new("RGB", (VIDEO_W, VIDEO_H), BG)
        draw   = ImageDraw.Draw(img)

        # Accent bars
        draw.rectangle([0, 0, VIDEO_W, 10],  fill=ACCENT)
        draw.rectangle([0, VIDEO_H-10, VIDEO_W, VIDEO_H], fill=ACCENT)
        draw.rectangle([0, 0, 10, VIDEO_H], fill=ACCENT)

        # Extract text from shapes
        texts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    t = para.text.strip()
                    if t:
                        texts.append((t, para.runs[0].font.size if para.runs else None))

        if not texts:
            texts = [(f"Slide {slide_idx + 1}", None)]

        # Render first text as title, rest as bullets
        y = 80
        for i, (text, font_size_emu) in enumerate(texts):
            if i == 0:
                font = load_font(72, bold=True)
                colour = WHITE
            else:
                font = load_font(40)
                colour = LGRAY
                text = f"• {text}"

            import textwrap
            for line in textwrap.wrap(text, width=40):
                draw.text((60, y), line, font=font, fill=colour)
                bbox = draw.textbbox((0, 0), line, font=font)
                y += (bbox[3] - bbox[1]) + 16
            y += 20
            if y > VIDEO_H - 100:
                break

        # Slide number
        draw.text((VIDEO_W - 80, VIDEO_H - 55),
                  str(slide_idx + 1), font=load_font(28), fill=ACCENT)

        out_path = output_dir / f"slide_{slide_idx+1:03d}.png"
        img.save(str(out_path), "PNG")
        images.append(out_path)

    return images


def export_slides_to_images(pptx_path: Path, output_dir: Path) -> list[Path]:
    """
    Try all slide export methods in priority order.
    Returns sorted list of slide PNG paths.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    methods = [
        ("LibreOffice",    _export_slides_libreoffice),
        ("PowerPoint COM", _export_slides_powerpoint_com),
        ("Pillow renderer", _export_slides_pillow),
    ]
    for name, fn in methods:
        try:
            console.print(f"  [dim]→ Trying slide export via {name}...[/dim]")
            images = fn(pptx_path, output_dir)
            if images:
                console.print(f"  [green]✓ Exported {len(images)} slides via {name}[/green]")
                return images
        except Exception as e:
            console.print(f"  [yellow]  {name} failed: {e!s:.80}[/yellow]")

    raise RuntimeError(
        "All slide export methods failed.\n"
        "Install LibreOffice (https://www.libreoffice.org/) for best results."
    )


# ══════════════════════════════════════════════════════════════════════════════
# STEP 3 — Text-to-Speech audio generation
# ══════════════════════════════════════════════════════════════════════════════

async def _tts_edge(text: str, output_path: Path, voice_key: str = DEFAULT_VOICE) -> float:
    """Generate audio using Microsoft Edge TTS (free, high quality)."""
    import edge_tts

    voice = EDGE_VOICES.get(voice_key, EDGE_VOICES["male_indian"])
    communicate = edge_tts.Communicate(text, voice, rate="+5%", volume="+10%")
    await communicate.save(str(output_path))

    # Get duration via ffprobe
    return _get_audio_duration(output_path)


def _tts_elevenlabs(text: str, output_path: Path) -> float:
    """Generate audio using ElevenLabs API (premium, voice cloning capable)."""
    api_key = os.getenv("ELEVENLABS_API_KEY", "")
    voice_id = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")  # default: Rachel

    if not api_key:
        raise ValueError("ELEVENLABS_API_KEY not set in .env")

    import requests
    headers = {
        "Accept": "audio/mpeg",
        "Content-Type": "application/json",
        "xi-api-key": api_key,
    }
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
    }
    resp = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
        json=payload, headers=headers, timeout=60,
    )
    resp.raise_for_status()
    output_path.write_bytes(resp.content)
    return _get_audio_duration(output_path)


def _tts_gtts(text: str, output_path: Path) -> float:
    """Generate audio using gTTS (Google TTS, free, basic quality)."""
    from gtts import gTTS
    mp3_path = output_path.with_suffix(".mp3")
    tts = gTTS(text=text, lang="en", tld="co.in", slow=False)
    tts.save(str(mp3_path))
    # Convert mp3 → wav via ffmpeg
    subprocess.run(
        [ffmpeg(), "-y", "-i", str(mp3_path), str(output_path)],
        capture_output=True, check=True,
    )
    mp3_path.unlink(missing_ok=True)
    return _get_audio_duration(output_path)


def _tts_pyttsx3(text: str, output_path: Path) -> float:
    """Generate audio using pyttsx3 (offline Windows SAPI voices)."""
    import pyttsx3
    engine = pyttsx3.init()
    engine.setProperty("rate", 165)   # words per minute
    engine.setProperty("volume", 1.0)
    # Try to pick an Indian English voice if available
    voices = engine.getProperty("voices")
    for v in voices:
        if "indian" in v.name.lower() or "india" in v.id.lower():
            engine.setProperty("voice", v.id)
            break
    engine.save_to_file(text, str(output_path))
    engine.runAndWait()
    return _get_audio_duration(output_path)


def _get_audio_duration(audio_path: Path) -> float:
    """Get audio duration in seconds using ffprobe."""
    try:
        result = subprocess.run(
            [ffprobe(), "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)],
            capture_output=True, text=True, timeout=10,
        )
        return float(result.stdout.strip())
    except Exception:
        return 5.0


def generate_tts_audio(narration: SlideNarration, output_dir: Path) -> float:
    """Generate TTS audio for one slide's narration. Returns duration in seconds."""
    if not narration.narration.strip():
        narration.narration = f"Slide {narration.slide_index + 1}: {narration.slide_title}"

    audio_path = output_dir / f"audio_{narration.slide_index:03d}.wav"

    try:
        if TTS_ENGINE == "edge_tts":
            duration = _run_async(_tts_edge(narration.narration, audio_path))
        elif TTS_ENGINE == "elevenlabs":
            duration = _tts_elevenlabs(narration.narration, audio_path)
        elif TTS_ENGINE == "gtts":
            duration = _tts_gtts(narration.narration, audio_path)
        elif TTS_ENGINE == "pyttsx3":
            duration = _tts_pyttsx3(narration.narration, audio_path)
        else:
            duration = _run_async(_tts_edge(narration.narration, audio_path))

    except Exception as e:
        console.print(f"  [yellow]TTS warning slide {narration.slide_index}: {e}[/yellow]")
        # Create a silent audio file as fallback
        duration = max(5.0, len(narration.narration.split()) / 2.5)
        subprocess.run(
            [ffmpeg(), "-y", "-f", "lavfi",
             "-i", f"anullsrc=channel_layout=stereo:sample_rate=44100",
             "-t", str(duration), str(audio_path)],
            capture_output=True,
        )

    narration.audio_path = audio_path
    narration.duration_sec = duration
    return duration


# ══════════════════════════════════════════════════════════════════════════════
# STEP 4 — Build per-slide video clips
# ══════════════════════════════════════════════════════════════════════════════

def _build_slide_clip(narration: SlideNarration, output_path: Path) -> bool:
    """
    Combine a slide image + audio into a video clip using ffmpeg.
    Adds a subtle Ken Burns zoom effect and fade-in/fade-out.
    """
    if not narration.image_path or not narration.audio_path:
        return False

    dur = max(narration.duration_sec + 0.5, 3.0)

    # Ken Burns zoom: zoom from 1.0 to 1.05 over the clip duration
    zoom_expr = (
        f"zoompan=z='min(zoom+0.0003,1.05)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        f":d={int(dur * FPS)}:s={VIDEO_W}x{VIDEO_H}:fps={FPS}"
    )

    # Fade in/out
    fade_dur = min(0.5, dur / 4)
    vf = (
        f"{zoom_expr},"
        f"fade=t=in:st=0:d={fade_dur},"
        f"fade=t=out:st={dur - fade_dur}:d={fade_dur}"
    )

    cmd = [
        ffmpeg(), "-y",
        "-loop", "1",
        "-i", str(narration.image_path),
        "-i", str(narration.audio_path),
        "-c:v", "libx264",
        "-tune", "stillimage",
        "-preset", "ultrafast",
        "-crf", "23",
        "-vf", vf,
        "-c:a", "aac",
        "-b:a", "128k",
        "-af", "aresample=48000",
        "-t", str(dur),
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        "-shortest",
        str(output_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    return result.returncode == 0


# ══════════════════════════════════════════════════════════════════════════════
# STEP 5 — Create branded intro & outro
# ══════════════════════════════════════════════════════════════════════════════

def _create_intro_clip(topic: str, output_path: Path, duration: float = 4.0) -> bool:
    """Create a branded 4-second intro clip."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return False

    img  = Image.new("RGB", (VIDEO_W, VIDEO_H), (30, 58, 95))
    draw = ImageDraw.Draw(img)

    # Accent bars
    draw.rectangle([0, 0, VIDEO_W, 12], fill=(33, 150, 243))
    draw.rectangle([0, VIDEO_H - 12, VIDEO_W, VIDEO_H], fill=(33, 150, 243))

    def load_font(size, bold=False):
        candidates = (
            [r"C:\Windows\Fonts\ariblk.ttf"] if bold
            else [r"C:\Windows\Fonts\arial.ttf"]
        )
        for p in candidates:
            try:
                from PIL import ImageFont as IF
                return IF.truetype(p, size)
            except Exception:
                pass
        from PIL import ImageFont as IF
        return IF.load_default()

    channel_font = load_font(56, bold=True)
    topic_font   = load_font(72, bold=True)
    tag_font     = load_font(38)

    # Channel name
    draw.text((VIDEO_W // 2, 220), cfg.CHANNEL_NAME,
              font=channel_font, fill=(168, 205, 239), anchor="mm")
    # Topic
    import textwrap
    lines = textwrap.wrap(topic.upper(), width=30)
    y = VIDEO_H // 2 - (len(lines) * 90) // 2
    for line in lines:
        draw.text((VIDEO_W // 2, y), line, font=topic_font, fill=(255, 255, 255), anchor="mm")
        y += 90
    # Tag
    draw.text((VIDEO_W // 2, VIDEO_H - 120), "⚡ Micro-Skilling Series",
              font=tag_font, fill=(33, 150, 243), anchor="mm")

    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        img_path = Path(tf.name)
    img.save(str(img_path))

    cmd = [
        ffmpeg(), "-y",
        "-loop", "1", "-i", str(img_path),
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
        "-c:v", "libx264", "-tune", "stillimage",
        "-preset", "ultrafast",
        "-crf", "23",
        "-c:a", "aac", "-b:a", "128k",
        "-t", str(duration),
        "-vf", f"fade=t=in:st=0:d=0.5,fade=t=out:st={duration-0.5}:d=0.5",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(output_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    img_path.unlink(missing_ok=True)
    return result.returncode == 0


def _create_outro_clip(output_path: Path, next_topic: str = "", duration: float = 5.0) -> bool:
    """Create a branded 5-second outro clip."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return False

    img  = Image.new("RGB", (VIDEO_W, VIDEO_H), (30, 58, 95))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, VIDEO_W, 12], fill=(33, 150, 243))
    draw.rectangle([0, VIDEO_H - 12, VIDEO_W, VIDEO_H], fill=(33, 150, 243))

    def load_font(size, bold=False):
        try:
            from PIL import ImageFont as IF
            p = r"C:\Windows\Fonts\ariblk.ttf" if bold else r"C:\Windows\Fonts\arial.ttf"
            return IF.truetype(p, size)
        except Exception:
            from PIL import ImageFont as IF
            return IF.load_default()

    draw.text((VIDEO_W // 2, 280), "Thanks for Watching!",
              font=load_font(80, True), fill=(255, 255, 255), anchor="mm")
    draw.text((VIDEO_W // 2, 420),
              "Like · Subscribe · Comment",
              font=load_font(50), fill=(33, 150, 243), anchor="mm")
    if next_topic:
        draw.text((VIDEO_W // 2, 580),
                  f"Next: {next_topic[:60]}",
                  font=load_font(40), fill=(168, 205, 239), anchor="mm")
    draw.text((VIDEO_W // 2, VIDEO_H - 120), cfg.CHANNEL_HANDLE,
              font=load_font(44), fill=(168, 205, 239), anchor="mm")

    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        img_path = Path(tf.name)
    img.save(str(img_path))

    cmd = [
        ffmpeg(), "-y",
        "-loop", "1", "-i", str(img_path),
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
        "-c:v", "libx264", "-tune", "stillimage",
        "-preset", "fast",
        "-crf", "18",
        "-c:a", "aac", "-b:a", "192k",
        "-t", str(duration),
        "-vf", f"fade=t=in:st=0:d=0.5,fade=t=out:st={duration-0.5}:d=0.5",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(output_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    img_path.unlink(missing_ok=True)
    return result.returncode == 0


# ══════════════════════════════════════════════════════════════════════════════
# STEP 6 — Concatenate all clips
# ══════════════════════════════════════════════════════════════════════════════

def _concatenate_clips(clip_paths: list[Path], output_path: Path) -> bool:
    """Concatenate video clips using ffmpeg concat demuxer."""
    # Write concat list file
    list_file = output_path.parent / "concat_list.txt"
    with list_file.open("w") as f:
        for clip in clip_paths:
            f.write(f"file '{clip.resolve().as_posix()}'\n")

    # Try fast copy first (if clips have identical format)
    cmd = [
        ffmpeg(), "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(list_file.resolve().as_posix()),
        "-c", "copy",
        "-movflags", "+faststart",
        str(output_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

    if result.returncode != 0:
        # Fall back to ultrafast re-encoding
        console.print("  [yellow]Re-encoding clips for compatibility (ultrafast)...[/yellow]")
        cmd = [
            ffmpeg(), "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(list_file.resolve().as_posix()),
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-crf", "23",
            "-c:a", "aac",
            "-b:a", "128k",
            "-movflags", "+faststart",
            str(output_path),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)

        if result.returncode != 0:
            stderr_lines = result.stderr.split('\n')
            error_detail = '\n'.join(stderr_lines[-10:] if len(stderr_lines) > 10 else stderr_lines)
            console.print(f"  [red]ffmpeg concat error:[/red]\n{error_detail}")
    
    list_file.unlink(missing_ok=True)
    return result.returncode == 0


# ══════════════════════════════════════════════════════════════════════════════
# MAIN ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

def generate_video(
    script: ScriptResult,
    pptx_path: Path,
    output_path: Optional[Path] = None,
    next_topic: str = "",
    voice: str = DEFAULT_VOICE,
    add_intro: bool = True,
    add_outro: bool = True,
) -> VideoResult:
    """
    Generate a complete MP4 video from a script and slide deck.

    Args:
        script:      ScriptResult from script_generator.py
        pptx_path:   Path to the .pptx slide deck (from slides_generator.py)
        output_path: Where to save the final .mp4
        next_topic:  Topic of next video (shown on outro slide)
        voice:       TTS voice key — see EDGE_VOICES dict above
        add_intro:   Add branded intro clip (4 sec)
        add_outro:   Add branded outro clip (5 sec)

    Returns:
        VideoResult with output path, duration, and success flag
    """
    result = VideoResult(topic=script.topic)

    # Pre-flight checks
    if not ffmpeg_available():
        result.error = (
            "ffmpeg not found. Install: winget install ffmpeg"
        )
        console.print(f"  [red]✗ {result.error}[/red]")
        return result

    if not pptx_path.exists():
        result.error = f"Slide deck not found: {pptx_path}"
        console.print(f"  [red]✗ {result.error}[/red]")
        return result

    slug = re.sub(r"[^\w\s-]", "", script.topic).strip().replace(" ", "_")[:60]
    out_dir = (output_path or pptx_path.parent).parent / "video_build"
    out_dir.mkdir(parents=True, exist_ok=True)

    final_path = output_path or pptx_path.parent / f"{slug}_video.mp4"

    console.print(f"\n[bold cyan]🎬 Generating video:[/bold cyan] {script.topic}")
    console.print(f"  [dim]TTS engine: {TTS_ENGINE} | Voice: {EDGE_VOICES.get(voice, voice)}[/dim]")

    # ── Export slides ──────────────────────────────────────────────────────────
    console.print("\n[bold]Step 1/5 — Exporting slides to images[/bold]")
    slides_dir = out_dir / "slides"
    try:
        slide_images = export_slides_to_images(pptx_path, slides_dir)
    except Exception as e:
        result.error = str(e)
        console.print(f"  [red]✗ Slide export failed: {e}[/red]")
        return result

    result.slide_count = len(slide_images)

    # ── Get slide titles from pptx ─────────────────────────────────────────────
    from pptx import Presentation
    prs = Presentation(str(pptx_path))
    slide_titles = []
    for slide in prs.slides:
        title = ""
        for shape in slide.shapes:
            if shape.has_text_frame and shape.text.strip():
                title = shape.text.strip().split("\n")[0][:60]
                break
        slide_titles.append(title or f"Slide {len(slide_titles)+1}")

    # Pad/trim to match exported images
    slide_titles = (slide_titles + [""] * len(slide_images))[:len(slide_images)]

    # ── Split narration ────────────────────────────────────────────────────────
    console.print("\n[bold]Step 2/5 — Splitting narration per slide[/bold]")
    narrations = _split_narration(script, slide_titles)

    # Attach image paths
    for i, narration in enumerate(narrations):
        if i < len(slide_images):
            narration.image_path = slide_images[i]

    # ── Generate TTS ───────────────────────────────────────────────────────────
    console.print(f"\n[bold]Step 3/5 — Generating TTS audio ({TTS_ENGINE})[/bold]")
    audio_dir = out_dir / "audio"
    audio_dir.mkdir(exist_ok=True)

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
                  BarColumn(), console=console) as progress:
        task = progress.add_task("Generating audio...", total=len(narrations))
        for narration in narrations:
            generate_tts_audio(narration, audio_dir)
            progress.advance(task)

    total_dur = sum(n.duration_sec for n in narrations)
    console.print(f"  [green]✓ Audio complete[/green] — total narration: {total_dur:.0f}s")

    # ── Build slide clips ──────────────────────────────────────────────────────
    console.print("\n[bold]Step 4/5 — Building slide video clips[/bold]")
    clips_dir = out_dir / "clips"
    clips_dir.mkdir(exist_ok=True)
    clip_paths: list[Path] = []

    # Intro
    if add_intro:
        intro_path = clips_dir / "000_intro.mp4"
        if _create_intro_clip(script.topic, intro_path):
            clip_paths.append(intro_path)

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
                  BarColumn(), console=console) as progress:
        task = progress.add_task("Building clips...", total=len(narrations))
        for narration in narrations:
            clip_path = clips_dir / f"clip_{narration.slide_index:03d}.mp4"
            ok = _build_slide_clip(narration, clip_path)
            if ok:
                clip_paths.append(clip_path)
            else:
                console.print(f"  [yellow]Warning: clip {narration.slide_index} failed[/yellow]")
            progress.advance(task)

    # Outro
    if add_outro:
        outro_path = clips_dir / "999_outro.mp4"
        if _create_outro_clip(outro_path, next_topic=next_topic):
            clip_paths.append(outro_path)

    # ── Concatenate ────────────────────────────────────────────────────────────
    console.print(f"\n[bold]Step 5/5 — Concatenating {len(clip_paths)} clips[/bold]")
    ok = _concatenate_clips(clip_paths, final_path)

    if ok and final_path.exists():
        size_mb = final_path.stat().st_size / 1e6
     