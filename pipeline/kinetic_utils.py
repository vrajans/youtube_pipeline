"""
kinetic_utils.py — Kinetic word-highlight captions for YouTube Shorts pipeline.

Produces an ASS subtitle file where:
  • 2 words shown at a time (tighter pacing than the 3-word standard captions)
  • Font size 70pt (vs 54pt standard) — more visual impact
  • KEY WORDS rendered in the accent colour (auto-detected from ALL_CAPS in narration)
  • Subtle semi-transparent dark background box
  • Positioned at y=1480 — above the subscribe bar, below the main slide content

This is separate from the standard bottom captions (caption_utils.py) and is
designed to draw the eye and increase completion rate on Shorts.

Usage
-----
    from pipeline.kinetic_utils import make_kinetic_ass, KEY_WORD_DEFAULTS

    captions = make_kinetic_ass(
        boundaries   = boundaries,       # from generate_tts()
        audio_duration = total_dur,
        narrations   = NARRATIONS,       # used to detect ALL_CAPS key words
        out_path     = tmp_dir / "kinetic.ass",
        accent_color = "#00BCD4",        # teal for RAG video
    )
    # In ffmpeg: -vf "ass=captions.ass,ass=kinetic.ass"
    # Note: stack two ASS filters for both layers

Key word detection
------------------
Words are highlighted in accent colour if they:
  1. Appear in ALL_CAPS in any of the NARRATIONS strings, OR
  2. Are in the KEY_WORD_DEFAULTS domain list (RAG, LLM, etc.), OR
  3. Are explicitly passed via extra_keywords

ASS colour format: &HAABBGGRR  (alpha, blue, green, red — reversed from HTML)
"""
from __future__ import annotations

import re
from pathlib import Path

from pipeline.caption_utils import _ts   # reuse the timestamp formatter


# ── Domain keyword list always highlighted ─────────────────────────────────────
KEY_WORD_DEFAULTS: frozenset[str] = frozenset({
    # AI / LLM concepts
    "RAG", "LLM", "GPT", "AI", "ML", "NLP", "BERT", "RLHF",
    "FINE-TUNING", "FINETUNING", "FINETUNE",
    "CONTEXT", "EMBEDDING", "VECTOR", "TOKEN", "PROMPT",
    "AGENT", "AGENTS", "RETRIEVAL", "AUGMENTED",
    # Data engineering
    "DBT", "AIRFLOW", "SPARK", "KAFKA", "SNOWFLAKE", "DATABRICKS",
    "PIPELINE", "ETL", "ELT", "WAREHOUSE", "LAKEHOUSE",
    # Impact words
    "WRONG", "RIGHT", "NEVER", "ALWAYS", "CRITICAL", "KEY", "BEST",
    "READ", "BEHAVE", "SEE", "FORGET",
})


# ── HTML hex → ASS colour ──────────────────────────────────────────────────────

def _hex_to_ass(hex_color: str, alpha: int = 0) -> str:
    """
    Convert HTML hex colour to ASS colour format.

    ASS format: &HAABBGGRR  (alpha=0 → opaque, alpha=255 → transparent)
    Example: "#00BCD4" → "&H00D4BC00"
    """
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"&H{alpha:02X}{b:02X}{g:02X}{r:02X}"


# ── ASS style block ────────────────────────────────────────────────────────────

def _ass_header(accent_ass: str, background_ass: str = "&H90000000") -> str:
    """
    Generate the ASS header with two styles:
      KineticNormal — white text, large, bottom-center
      KineticKey    — accent-color text, slightly larger, for key words
    """
    return f"""\
[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: KineticNormal,Arial,70,&H00FFFFFF,&H000000FF,&H00000000,{background_ass},1,0,0,0,100,100,0.5,0,3,0,0,2,60,60,200,1
Style: KineticKey,Arial,76,{accent_ass},&H000000FF,&H00000000,{background_ass},1,0,0,0,100,100,0.5,0,3,0,0,2,60,60,200,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


# ── Key word detector ─────────────────────────────────────────────────────────

def _collect_key_words(narrations: list[str], extra_keywords: set[str] | None = None) -> frozenset[str]:
    """
    Build the set of words to highlight in accent colour.

    Detects all ALL_CAPS words in narrations + KEY_WORD_DEFAULTS + extra_keywords.
    Normalises to uppercase for case-insensitive matching.
    """
    detected: set[str] = set()

    # Scan narrations for ALL_CAPS words (≥3 chars to skip "A", "I", etc.)
    for narration in narrations:
        for word in narration.split():
            clean = re.sub(r"[^A-Za-z0-9\-]", "", word)   # strip punctuation
            if clean == clean.upper() and len(clean) >= 3:
                detected.add(clean.upper())

    result = detected | KEY_WORD_DEFAULTS
    if extra_keywords:
        result |= {k.upper() for k in extra_keywords}
    return frozenset(result)


# ── Main public function ───────────────────────────────────────────────────────

def make_kinetic_ass(
    boundaries: list[dict],
    audio_duration: float,
    out_path: Path,
    narrations: list[str] | None = None,
    accent_color: str = "#9C27B0",
    extra_keywords: set[str] | None = None,
    words_per_group: int = 2,
) -> Path:
    """
    Build a kinetic ASS subtitle file from TTS word boundaries.

    Parameters
    ----------
    boundaries     : list of {"word": str, "start": float}
                     Word-level timing from generate_tts().
    audio_duration : float — total audio length (seconds).
    out_path       : Path  — where to write the .ass file.
    narrations     : list[str] | None — narration strings used for key word detection.
                     Pass NARRATIONS list from the Short script.
    accent_color   : str   — hex colour for key words (e.g. "#00BCD4" for teal).
    extra_keywords : set[str] | None — additional words to highlight.
    words_per_group: int   — words shown per caption entry (default 2 for kinetic style).

    Returns
    -------
    Path — the written .ass file.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    accent_ass = _hex_to_ass(accent_color)
    key_words  = _collect_key_words(narrations or [], extra_keywords)

    header = _ass_header(accent_ass)

    if not boundaries:
        out_path.write_text(header, encoding="utf-8")
        return out_path

    # Group words into chunks of words_per_group
    groups: list[tuple[list[str], float, float]] = []
    for i in range(0, len(boundaries), words_per_group):
        chunk = boundaries[i : i + words_per_group]
        words = [b["word"] for b in chunk]
        start = chunk[0]["start"]
        end   = (boundaries[i + words_per_group]["start"]
                 if i + words_per_group < len(boundaries)
                 else audio_duration)
        end   = max(end, start + 0.35)    # min 350ms display
        groups.append((words, start, end))

    lines = [header]
    for words, start, end in groups:
        # Build ASS text with inline colour codes for key words
        parts = []
        for word in words:
            clean_key = re.sub(r"[^A-Za-z0-9\-]", "", word).upper()
            ass_safe  = word.replace("{", "").replace("}", "")
            if clean_key in key_words:
                # Switch to accent colour, then reset to white
                parts.append(f"{{\\c{accent_ass}&}}{ass_safe}{{\\c&H00FFFFFF&}}")
            else:
                parts.append(ass_safe)
        text = " ".join(parts)

        lines.append(
            f"Dialogue: 0,{_ts(start)},{_ts(end)},KineticNormal,,0,0,0,,{text}\n"
        )

    out_path.write_text("".join(lines), encoding="utf-8")
    return out_path
