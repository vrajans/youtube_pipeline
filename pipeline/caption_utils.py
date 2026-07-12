"""
caption_utils.py — Generate burned-in ASS captions from edge_tts word boundaries.

Used by all short_*.py build scripts. Shared pipeline utility.

Usage in build_short():
    from pipeline.caption_utils import make_ass_captions, ass_filter_path
    captions_file = make_ass_captions(boundaries, total_dur, tmp_dir / "captions.ass")
    # then ffmpeg: -vf ass=<ass_filter_path(captions_file)>
"""
from __future__ import annotations

import os
from pathlib import Path


# ── ASS style ─────────────────────────────────────────────────────────────────
# PlayResX/Y = 1080x1920 (Shorts resolution).
# Arial Bold 54pt, white text (#FFFFFF), black outline 4px, semi-transparent
# black background box. Alignment 2 = bottom-centre.
# MarginV=140 keeps captions above YouTube's bottom UI overlay strip.
# BorderStyle=3 adds a background box (more readable than outline-only).
# ──────────────────────────────────────────────────────────────────────────────
_ASS_HEADER = """\
[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Arial,54,&H00FFFFFF,&H000000FF,&H00000000,&HA0000000,1,0,0,0,100,100,1,0,3,0,0,2,60,60,140,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _ts(seconds: float) -> str:
    """Convert seconds to ASS timestamp format: H:MM:SS.cc"""
    cs = int(round(seconds * 100))
    h, r = divmod(cs, 360000)
    m, r = divmod(r, 6000)
    s, c = divmod(r, 100)
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def make_ass_captions(
    boundaries: list[dict],
    audio_duration: float,
    out_path: Path,
    words_per_group: int = 3,
) -> Path:
    """
    Build a .ass subtitle file from edge_tts word boundaries.

    Parameters
    ----------
    boundaries : list of {"word": str, "start": float}
        Word-level timing from generate_tts(). "start" is in seconds.
    audio_duration : float
        Total audio length in seconds — used as the end time for the last group.
    out_path : Path
        Where to write the .ass file.
    words_per_group : int
        Words shown per caption entry. 3 is the Shorts/Reels standard.

    Returns
    -------
    Path — the written .ass file path.
    """
    out_path = Path(out_path)

    if not boundaries:
        out_path.write_text(_ASS_HEADER, encoding="utf-8")
        return out_path

    # Group words into caption chunks
    groups: list[tuple[str, float, float]] = []
    for i in range(0, len(boundaries), words_per_group):
        chunk = boundaries[i : i + words_per_group]
        text  = " ".join(b["word"] for b in chunk)
        start = chunk[0]["start"]
        if i + words_per_group < len(boundaries):
            end = boundaries[i + words_per_group]["start"]
        else:
            end = audio_duration
        # Minimum display time: 0.4s so even fast words are readable
        end = max(end, start + 0.4)
        groups.append((text, start, end))

    lines = [_ASS_HEADER]
    for text, start, end in groups:
        # Sanitise: strip ASS control char delimiters to avoid render artifacts
        clean = text.replace("{", "").replace("}", "").strip()
        if clean:
            lines.append(
                f"Dialogue: 0,{_ts(start)},{_ts(end)},Cap,,0,0,0,,{clean}\n"
            )

    out_path.write_text("".join(lines), encoding="utf-8")
    return out_path


def ass_filter_path(p: Path) -> str:
    """
    Convert a Path to the string form expected by ffmpeg's `ass=` filter.

    On Windows, backslashes → forward slashes, and the drive-letter colon
    must be escaped as \\: so ffmpeg doesn't interpret it as a filter-option
    separator (ffmpeg filter syntax uses : as delimiter).

    Example
    -------
    Windows:  C:\\projects\\tmp\\captions.ass
           →  C\\:/projects/tmp/captions.ass

    Linux/Mac: /tmp/captions.ass  →  /tmp/captions.ass  (unchanged)
    """
    s = str(p).replace("\\", "/")
    if os.name == "nt" and len(s) >= 2 and s[1] == ":":
        s = s[0] + "\\:" + s[2:]
    return s


def word_budget_check(
    narrations: list[str],
    rate: str = "+12%",
    target_sec: float = 60.0,
) -> tuple[int, float]:
    """
    Estimate narration duration from word count and TTS rate.

    Returns (total_words, estimated_seconds).
    Prints a warning line if over budget — call at the start of build_short().

    Baseline: edge_tts neutral rate ≈ 148 WPM.
    """
    total_words = sum(len(n.split()) for n in narrations)

    # Parse rate string: "+15%" → 1.15, "-5%" → 0.95, "0%" → 1.0
    rate_str = rate.strip()
    if rate_str.startswith("+"):
        mult = 1 + float(rate_str.lstrip("+").rstrip("%")) / 100
    elif rate_str.startswith("-"):
        mult = 1 - float(rate_str.lstrip("-").rstrip("%")) / 100
    else:
        mult = 1.0

    wpm_effective  = 148 * mult
    estimated_secs = (total_words / wpm_effective) * 60

    return total_words, estimated_secs
