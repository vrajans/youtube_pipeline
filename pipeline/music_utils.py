"""
music_utils.py — Background music mixer for YouTube Shorts pipeline.

Adds a soft ambient pad at a controlled dB level under TTS voice audio.
Default: -20 dB for music (barely audible, sets mood without distracting from narration).

Usage
-----
    from pipeline.music_utils import mix_music_under_voice

    # Option A — your own royalty-free track (recommended for production):
    mixed = mix_music_under_voice(voice_path, out_path, music_path="assets/music/lofi.mp3")

    # Option B — built-in generated ambient pad (no external file needed):
    mixed = mix_music_under_voice(voice_path, out_path)  # generates ambient pad automatically

Royalty-free music sources
--------------------------
    YouTube Audio Library  : studio.youtube.com/channel/music
    Free Music Archive      : freemusicarchive.org (CC0 / CC-BY)
    Pixabay Music           : pixabay.com/music
    Place any .mp3 in:      assets/music/  and pass music_path=MUSIC_DIR/"yourfile.mp3"
"""
from __future__ import annotations

import subprocess
from pathlib import Path

# Default location for user-provided royalty-free tracks
MUSIC_DIR = Path(__file__).parent.parent / "assets" / "music"


# ── Helpers ────────────────────────────────────────────────────────────────────

def _db_to_scalar(db: float) -> float:
    """Convert dB to linear volume scalar.  0 dB → 1.0,  -20 dB → 0.1"""
    return 10 ** (db / 20.0)


def _probe_duration(path: Path) -> float:
    """Return audio file duration in seconds via ffprobe."""
    r = subprocess.run(
        ["ffprobe", "-v", "quiet",
         "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1",
         str(path)],
        capture_output=True, text=True,
    )
    return float(r.stdout.strip())


# ── Ambient pad generator ──────────────────────────────────────────────────────

def generate_ambient_pad(
    duration: float,
    out_path: Path,
    root_hz: float = 220.0,
    style: str = "minor",
) -> Path:
    """
    Generate a soft ambient chord pad using ffmpeg's aevalsrc filter.
    No external files required — pure synthesis from sine waves.

    Creates a three-note chord with slow amplitude modulation ("breathing"
    pad sound). Suitable as a placeholder background track.

    Parameters
    ----------
    duration : float    — desired length in seconds
    out_path : Path     — output .mp3 file path
    root_hz  : float    — root frequency (220 Hz = A3 is warm and non-distracting)
    style    : str      — "minor" (default, moody/professional) or "major" (brighter)

    Returns
    -------
    Path — the written audio file.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Chord ratios: minor = 1 : 1.2 : 1.5  (root, minor-third, fifth)
    #               major = 1 : 1.25 : 1.5  (root, major-third, fifth)
    ratio2 = 1.2 if style == "minor" else 1.25
    ratio3 = 1.5

    f1 = root_hz
    f2 = root_hz * ratio2
    f3 = root_hz * ratio3

    # Slow breathing envelope: (sin(2πt*speed)+1)/2 oscillates 0→1 at `speed` Hz
    # We use three slightly different speeds so the modulation feels organic.
    expr_l = (
        f"0.10*sin(2*PI*t*{f1:.2f})*((sin(2*PI*t*0.20)+1.0)/2.0+0.30)"
        f"+0.07*sin(2*PI*t*{f2:.2f})*((sin(2*PI*t*0.27)+1.0)/2.0+0.25)"
        f"+0.05*sin(2*PI*t*{f3:.2f})*((sin(2*PI*t*0.17)+1.0)/2.0+0.20)"
    )
    # Right channel: slightly detuned (+3 cents) for stereo width
    f1r = f1 * 1.0017
    f2r = f2 * 1.0017
    f3r = f3 * 1.0017
    expr_r = (
        f"0.10*sin(2*PI*t*{f1r:.2f})*((sin(2*PI*t*0.21)+1.0)/2.0+0.30)"
        f"+0.07*sin(2*PI*t*{f2r:.2f})*((sin(2*PI*t*0.26)+1.0)/2.0+0.25)"
        f"+0.05*sin(2*PI*t*{f3r:.2f})*((sin(2*PI*t*0.18)+1.0)/2.0+0.20)"
    )

    gen_dur = duration + 3.0      # generate slightly longer, trim with fade-out
    fade_out_start = duration - 2.0

    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", f"aevalsrc=exprs='{expr_l}|{expr_r}':c=stereo:s=44100",
        "-t", f"{gen_dur:.3f}",
        "-af", (
            f"afade=t=in:st=0:d=1.5,"
            f"afade=t=out:st={fade_out_start:.2f}:d=2.0,"
            "alimiter=limit=0.95:attack=5:release=50"   # prevent clipping
        ),
        "-c:a", "libmp3lame", "-b:a", "128k",
        str(out_path),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"generate_ambient_pad failed:\n{r.stderr[-500:]}")
    return out_path


# ── Music / voice mixer ────────────────────────────────────────────────────────

def mix_music_under_voice(
    voice_path: Path,
    out_path: Path,
    music_path: Path | None = None,
    music_db: float = -20.0,
    voice_db: float = 0.0,
    fade_out_sec: float = 1.5,
    duck: bool = True,
    duck_ratio: float = 6.0,
    duck_threshold: float = 0.015,
    duck_attack_ms: float = 80.0,
    duck_release_ms: float = 400.0,
) -> Path:
    """
    Mix background music under the TTS voice audio, with optional sidechain ducking.

    Ducking (duck=True) automatically lowers the music when the voice is present
    using ffmpeg's sidechaincompress filter. The voice acts as the sidechain
    signal — when narration is loud, music is compressed (ducked). When narration
    is silent, music returns to normal level. This gives the mix a professional
    radio/podcast feel without manual volume automation.

    Parameters
    ----------
    voice_path      : Path        — TTS narration file (mp3/aac/wav)
    out_path        : Path        — output mixed audio file (.mp3 / .m4a)
    music_path      : Path | None — royalty-free track; None auto-generates ambient pad
    music_db        : float       — music level in dB before ducking (default -20 dB)
    voice_db        : float       — voice level in dB (default 0 dB → unchanged)
    fade_out_sec    : float       — music fade-out at end in seconds
    duck            : bool        — enable sidechain compression ducking (default True)
    duck_ratio      : float       — compression ratio (6:1 = significant ducking)
    duck_threshold  : float       — sidechain threshold 0-1 (0.015 triggers on quiet speech)
    duck_attack_ms  : float       — compressor attack in ms (80ms = responsive)
    duck_release_ms : float       — compressor release in ms (400ms = smooth recovery)

    Returns
    -------
    Path — the written mixed audio file.
    """
    voice_path = Path(voice_path)
    out_path   = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    duration = _probe_duration(voice_path)

    # Auto-generate ambient pad if no music file provided
    if music_path is None:
        ambient = out_path.parent / "_ambient_pad.mp3"
        generate_ambient_pad(duration, ambient)
        music_path = ambient
    else:
        music_path = Path(music_path)
        if not music_path.exists():
            raise FileNotFoundError(
                f"Music file not found: {music_path}\n"
                f"Add a royalty-free track or leave music_path=None for auto-generated pad."
            )

    v_vol      = _db_to_scalar(voice_db)
    m_vol      = _db_to_scalar(music_db)
    fade_start = max(0.0, duration - fade_out_sec)

    if duck:
        # Sidechain ducking
        # Filter graph:
        #   [0:a] voice -> volume -> split into [v_out] (final) and [v_sc] (sidechain)
        #   [1:a] music -> volume -> trim -> fade -> sidechaincompress keyed by [v_sc] -> [m_duck]
        #   amix [v_out] + [m_duck]
        filter_complex = (
            f"[0:a]volume={v_vol:.6f},asplit=2[v_out][v_sc];"
            f"[1:a]volume={m_vol:.6f},"
            f"atrim=0:{duration:.3f},"
            f"afade=t=out:st={fade_start:.2f}:d={fade_out_sec:.2f}[m_trim];"
            f"[m_trim][v_sc]sidechaincompress="
            f"threshold={duck_threshold:.4f}:"
            f"ratio={duck_ratio:.1f}:"
            f"attack={duck_attack_ms:.0f}:"
            f"release={duck_release_ms:.0f}:"
            f"makeup=1[m_duck];"
            f"[v_out][m_duck]amix=inputs=2:normalize=0[mixed];"
            f"[mixed]atrim=0:{duration:.3f},asetpts=PTS-STARTPTS[out]"
        )
    else:
        # Static mix (original behaviour)
        filter_complex = (
            f"[0:a]volume={v_vol:.6f}[v];"
            f"[1:a]volume={m_vol:.6f},"
            f"atrim=0:{duration:.3f},"
            f"afade=t=out:st={fade_start:.2f}:d={fade_out_sec:.2f}[m];"
            f"[v][m]amix=inputs=2:normalize=0[mixed];"
            f"[mixed]atrim=0:{duration:.3f},asetpts=PTS-STARTPTS[out]"
        )

    cmd = [
        "ffmpeg", "-y",
        "-i", str(voice_path),
        "-stream_loop", "-1", "-i", str(music_path),
        "-filter_complex", filter_complex,
        "-map", "[out]",
        "-c:a", "aac", "-b:a", "192k",
        "-t", f"{duration:.3f}",
        str(out_path),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        # Ducking may fail if the ffmpeg build does not include sidechaincompress.
        # Fall back to static mix silently.
        if duck and "sidechaincompress" in r.stderr:
            return mix_music_under_voice(
                voice_path, out_path, music_path,
                music_db=music_db, voice_db=voice_db,
                fade_out_sec=fade_out_sec, duck=False,
            )
        raise RuntimeError(f"mix_music_under_voice failed:\n{r.stderr[-600:]}")
    return out_path
