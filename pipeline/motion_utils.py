"""
motion_utils.py -- Ken Burns camera motion + transition SFX for YouTube Shorts.

Replaces the static "scale+pad" ffmpeg filter with cinematic slow zoom/pan.
Also provides a utility to generate a whoosh SFX for slide transitions.

Why Ken Burns matters
---------------------
Static slides shown for 5-8s feel like PowerPoint. A 6% slow zoom-in makes the
same slide feel like a produced video. YouTube's algorithm rewards watch-time --
motion graphics signal "high production value" and viewers stay longer.

Usage
-----
    from pipeline.motion_utils import ken_burns_vf, ken_burns_modes, generate_whoosh

    # In build_short() clip encoding loop:
    mode = modes[i]
    vf = ken_burns_vf(dur, mode=mode, fade_in=(0.2 if i == 0 else 0.0))

    # Generate a transition whoosh SFX (once per project):
    sfx = generate_whoosh(out_path=tmp_dir / "whoosh.wav")
"""
from __future__ import annotations

import subprocess
from pathlib import Path


# -- Ken Burns ----------------------------------------------------------------

# Cycle of modes used across slides for natural variety
_MODE_CYCLE = [
    "zoom_in",
    "pan_right",
    "zoom_out",
    "pan_left",
    "zoom_in",
    "pan_up",
    "zoom_out",
]


def ken_burns_modes(n: int) -> list:
    """Return n Ken Burns mode strings cycling through variety."""
    return [_MODE_CYCLE[i % len(_MODE_CYCLE)] for i in range(n)]


def ken_burns_vf(
    dur: float,
    fps: int = 30,
    W: int = 1080,
    H: int = 1920,
    mode: str = "zoom_in",
    zoom_amount: float = 0.06,
    fade_in: float = 0.0,
    fade_out: float = 0.0,
) -> str:
    """
    Return an ffmpeg -vf filter string applying a Ken Burns effect to a looped
    static image input.

    The source image is scaled to 1.15x before zoompan so the filter never
    reads outside the image boundary (no black borders at any zoom level).

    Parameters
    ----------
    dur         : clip duration in seconds
    fps         : frames per second (match pipeline FPS)
    W, H        : output width / height in pixels
    mode        : "zoom_in" | "zoom_out" | "pan_right" | "pan_left" | "pan_up"
    zoom_amount : total zoom change over the clip (0.06 = 6%, subtle)
    fade_in     : fade-in duration in seconds (0 = none)
    fade_out    : fade-out duration in seconds (0 = none)

    Returns
    -------
    str -- comma-separated ffmpeg filter chain for use as -vf argument
    """
    n = max(2, int(dur * fps))
    scale_f = 1.0 + zoom_amount + 0.09
    sw = int(W * scale_f)
    sh = int(H * scale_f)

    za = f"{zoom_amount:.5f}"
    nf = str(n - 1)

    if mode == "zoom_in":
        z = f"1+{za}*min(in,{nf})/{nf}"
        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"

    elif mode == "zoom_out":
        z = f"1+{za}*(1-min(in,{nf})/{nf})"
        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"

    elif mode == "pan_right":
        z = f"1+{za}"
        x = f"(iw-iw/zoom)*min(in,{nf})/{nf}"
        y = "ih/2-(ih/zoom/2)"

    elif mode == "pan_left":
        z = f"1+{za}"
        x = f"(iw-iw/zoom)*(1-min(in,{nf})/{nf})"
        y = "ih/2-(ih/zoom/2)"

    elif mode == "pan_up":
        z = f"1+{za}"
        x = "iw/2-(iw/zoom/2)"
        y = f"(ih-ih/zoom)*min(in,{nf})/{nf}"

    else:
        z = "1"
        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"

    filters = [
        f"scale={sw}:{sh}:flags=lanczos",
        f"zoompan=z='{z}':x='{x}':y='{y}':d={n}:s={W}x{H}:fps={fps}",
    ]

    if fade_in > 0:
        filters.append(f"fade=in:st=0:d={fade_in:.3f}")
    if fade_out > 0:
        filters.append(f"fade=out:st={dur - fade_out:.3f}:d={fade_out:.3f}")

    return ",".join(filters)


# -- Transition SFX -----------------------------------------------------------

def generate_whoosh(
    out_path: Path,
    duration: float = 0.18,
    freq_start: float = 900.0,
    freq_end: float = 180.0,
) -> Path:
    """
    Generate a short downward frequency-sweep "whoosh" SFX using ffmpeg.

    Royalty-free, programmatically generated -- no external assets needed.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    t_d = duration
    freq_expr = f"{freq_start} + ({freq_end} - {freq_start}) * t / {t_d:.4f}"
    env_expr  = f"exp(-4*t/{t_d:.4f})"
    expr      = f"0.35*sin(2*PI*({freq_expr})*t)*{env_expr}"

    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", f"aevalsrc=exprs='{expr}':c=mono:s=44100",
        "-t", f"{t_d:.4f}",
        "-af", (
            f"afade=t=in:st=0:d=0.01,"
            f"afade=t=out:st={t_d - 0.04:.4f}:d=0.04,"
            "alimiter=limit=0.9:attack=1:release=10"
        ),
        str(out_path),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError(f"generate_whoosh failed:\n{r.stderr[-400:]}")
    return out_path


def mix_sfx_at_transitions(
    video_path: Path,
    out_path: Path,
    whoosh_path: Path,
    transition_times: list,
    sfx_db: float = -18.0,
) -> Path:
    """
    Mix a whoosh SFX at each transition time into an existing video.

    Uses asplit to create N independent copies of the whoosh audio, then
    positions each with adelay and mixes all with the original audio via amix.

    NOTE: [1:a] can only be consumed once in a filter_complex. Using asplit
    avoids the "stream already consumed / hang" bug that occurs when the same
    input label is referenced multiple times.

    Parameters
    ----------
    video_path       : input video file (with audio already muxed)
    out_path         : output video file
    whoosh_path      : the whoosh .wav generated by generate_whoosh()
    transition_times : list of float -- seconds at which each xfade starts
    sfx_db           : volume of the SFX relative to 0 dBFS (default -18 dB)
    """
    if not transition_times:
        import shutil
        shutil.copy(video_path, out_path)
        return Path(out_path)

    video_path  = Path(video_path)
    out_path    = Path(out_path)
    whoosh_path = Path(whoosh_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    vol = 10 ** (sfx_db / 20.0)
    n   = len(transition_times)

    # 1. Split whoosh into N independent copies (each label used exactly once)
    split_labels = "".join(f"[w{i}]" for i in range(n))
    filter_parts = [f"[1:a]asplit={n}{split_labels}"]

    # 2. Position each copy at its transition time via adelay
    for idx, t in enumerate(transition_times):
        delay_ms = int(t * 1000)
        filter_parts.append(
            f"[w{idx}]volume={vol:.4f},adelay={delay_ms}|{delay_ms}[sfx{idx}]"
        )

    # 3. Mix original audio + all N positioned SFX copies
    sfx_labels = "".join(f"[sfx{i}]" for i in range(n))
    filter_parts.append(
        f"[0:a]{sfx_labels}amix=inputs={n + 1}:normalize=0[aout]"
    )

    filter_complex = ";".join(filter_parts)

    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-i", str(whoosh_path),
        "-filter_complex", filter_complex,
        "-map", "0:v",
        "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        str(out_path),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError(f"mix_sfx_at_transitions failed:\n{r.stderr[-600:]}")
    return out_path


# -- Quick self-test ----------------------------------------------------------

if __name__ == "__main__":
    modes = ken_burns_modes(7)
    print("Ken Burns modes:", modes)
    for i, m in enumerate(modes):
        vf = ken_burns_vf(6.0, mode=m, fade_in=(0.2 if i == 0 else 0.0))
        print(f"  Slide {i+1} ({m}): {vf[:80]}...")

    sfx = generate_whoosh(Path("output/_test/whoosh.wav"))
    print(f"\nWhoosh SFX: {sfx}  ({sfx.stat().st_size / 1024:.0f} KB)")
