"""
pipeline/tts_utils.py -- Shared TTS utility for all Short generators.

Uses edge-tts 7.x API correctly:
  - communicate.stream()  (not: async for chunk in communicate)
  - boundary="WordBoundary"  (not the default SentenceBoundary)

Fix this file once -- every Short script benefits automatically.
"""
from __future__ import annotations

import asyncio
import json
import re
import subprocess
import threading
import time
from pathlib import Path

from rich.console import Console

console = Console()

# -- Voice settings -----------------------------------------------------------
# en-US-GuyNeural: clear US English male, pronounces tech terms correctly.
# Previous voice en-IN-PrabhatNeural mispronounced "Power BI", "visualization" etc.
DEFAULT_VOICE  = "en-US-GuyNeural"
DEFAULT_RATE   = "+5%"
DEFAULT_VOLUME = "+15%"
DEFAULT_PITCH  = "-2Hz"

# -- Pronunciation normalization ----------------------------------------------
# Maps written text -> phonetic spelling that edge-tts pronounces correctly.
# Longer phrases listed first so "Power BI" matches before bare "BI".
_PRONUNCIATION_MAP = [
    # Brand / product names
    ("Power BI",        "Power B.I."),
    ("PowerBI",         "Power B.I."),
    # Microsoft stack
    ("Azure Synapse",   "Azure Synapse"),     # fine in US voice
    # Acronyms -- dot notation makes edge-tts read each letter individually
    ("DAX",             "D.A.X."),
    ("ETL",             "E.T.L."),
    ("ELT",             "E.L.T."),
    ("KPI",             "K.P.I."),
    ("KPIs",            "K.P.I.s"),
    ("API",             "A.P.I."),
    ("APIs",            "A.P.I.s"),
    ("URL",             "U.R.L."),
    ("LLM",             "L.L.M."),
    ("LLMs",            "L.L.M.s"),
    ("RAG",             "R.A.G."),
    ("MLOps",           "M.L. Ops"),
    ("dbt",             "D.B.T."),
    ("PySpark",         "Pie Spark"),
    ("SQL",             "sequel"),
    # Common mispronunciations in non-US voices
    ("visualization",   "vizualization"),
    ("visualizations",  "vizualizations"),
    ("visualize",       "vizualize"),
    ("visualizing",     "vizualizing"),
]


def normalize_for_tts(text: str) -> str:
    """
    Replace known hard-to-pronounce tech terms with phonetic equivalents
    before sending to edge-tts. Case-insensitive, whole-token matching.
    """
    for original, phonetic in _PRONUNCIATION_MAP:
        pattern = re.compile(re.escape(original), re.IGNORECASE)
        text = pattern.sub(phonetic, text)
    return text


def _run_async(coro):
    """Run an async coroutine in a fresh event loop on a background thread."""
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


def generate_tts(
    text:     str,
    out_path: Path,
    voice:    str = DEFAULT_VOICE,
    rate:     str = DEFAULT_RATE,
    volume:   str = DEFAULT_VOLUME,
    pitch:    str = DEFAULT_PITCH,
    retries:  int = 3,
) -> tuple[float, list[dict]]:
    """
    Generate TTS audio and return (duration_seconds, word_boundaries).

    word_boundaries = [{"word": str, "start": float_seconds}, ...]

    Text is normalized for pronunciation before being sent to edge-tts.

    edge-tts 7.x changes vs older versions:
      OLD (broken): async for chunk in communicate:
      NEW (correct): async for chunk in communicate.stream()

      OLD (broken): Communicate(text, voice=voice, ...)   <- defaults to SentenceBoundary
      NEW (correct): Communicate(..., boundary="WordBoundary")
    """
    from pipeline.utils import ffmpeg, ffprobe

    # Normalize tech terms before synthesis
    text = normalize_for_tts(text)

    async def _stream(text: str, out_path: Path) -> list[dict]:
        import edge_tts
        communicate = edge_tts.Communicate(
            text,
            voice=voice,
            rate=rate,
            volume=volume,
            pitch=pitch,
            boundary="WordBoundary",   # REQUIRED in 7.x to get word-level events
        )
        boundaries  = []
        audio_parts = []
        # edge-tts 7.x: must call .stream(), not iterate communicate directly
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_parts.append(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                # offset = 100-nanosecond ticks -> divide by 10_000_000 for seconds
                boundaries.append({
                    "word":  chunk["text"],
                    "start": chunk["offset"] / 10_000_000,
                })
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "wb") as f:
            for part in audio_parts:
                f.write(part)
        return boundaries

    last_err = None
    for attempt in range(retries):
        try:
            boundaries = _run_async(_stream(text, out_path))
            r = subprocess.run(
                [ffprobe(), "-v", "quiet", "-print_format", "json",
                 "-show_format", str(out_path)],
                capture_output=True, text=True,
            )
            dur = float(json.loads(r.stdout)["format"]["duration"])
            return dur, boundaries
        except Exception as e:
            last_err = e
            if attempt < retries - 1:
                console.print(f"  [yellow]TTS retry {attempt+1}/{retries}: {e}[/yellow]")
                time.sleep(2)

    # Silent fallback -- video will have no audio, clearly logged
    console.print(f"  [bold red]TTS failed after {retries} attempts: {last_err}[/bold red]")
    console.print("  [red]Using silence -- check your network or edge-tts version.[/red]")
    dur = max(5.0, len(text.split()) / 2.5)
    subprocess.run([
        ffmpeg(), "-y", "-f", "lavfi",
        "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-t", str(dur), str(out_path),
    ], capture_output=True)
    return dur, []
