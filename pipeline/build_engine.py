"""
build_engine.py — Shared Short build engine for the YouTube Shorts pipeline.

Replaces the near-identical build_short() function duplicated across every
Short script (short_rag_failures.py, short_rag_vs_finetuning.py, etc.).

Each Short is now a thin config + slide function list — no more copy-paste.

Usage
-----
    from pipeline.build_engine import ShortConfig, build_short

    cfg = ShortConfig(
        title      = "3 RAG Failures Every Data Engineer Makes",
        output_dir = Path("output/rag_failures"),
        narrations = NARRATIONS,
        slides     = SLIDE_RENDERERS,   # list of callables: fn(out: Path) -> Path
        accent     = "#FF7043",
        series_id  = "S1",
        episode    = 2,
    )
    build_short(cfg)

Feature flags
-------------
    ken_burns  : bool = True   -- Ken Burns zoom/pan per slide
    sfx        : bool = True   -- Whoosh SFX at slide transitions
    captions   : bool = True   -- Burned-in standard word-level captions (3 words/group)
    kinetic    : bool = True   -- Kinetic highlight captions (2 words/group, accent-coloured keywords)
    seo        : bool = True   -- Auto-generate youtube_metadata.md
    music      : bool = True   -- Background ambient music (auto-generated pad or cfg.music_path)
    music_path : Path | None   -- Custom royalty-free track; None = auto-generate ambient pad
    duck       : bool = True   -- Sidechain compression ducking on music under voice
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from rich.console import Console
from rich.panel import Panel

from .utils import ffmpeg, ffmpeg_available
from .tts_utils import generate_tts
from .caption_utils import make_ass_captions, ass_filter_path, word_budget_check
from .kinetic_utils import make_kinetic_ass
from .music_utils import mix_music_under_voice
from .seo_utils import generate_seo_metadata
from .motion_utils import ken_burns_vf, ken_burns_modes, generate_whoosh, mix_sfx_at_transitions

console = Console()

W, H   = 1080, 1920
FPS    = 30
FADE   = 0.20


# -- Config -------------------------------------------------------------------

@dataclass
class ShortConfig:
    """Everything needed to build one Short. Pass to build_short()."""

    # Required
    title:      str
    output_dir: Path
    narrations: list          # list[str] -- one per slide
    slides:     list          # list[Callable[[Path], Path]] -- slide render fns

    # Identity
    accent:     str   = "#00BCD4"
    series_id:  str   = "S1"
    episode:    int   = 1
    channel:    str   = "Data & AI with Varath"

    # TTS voice
    voice:  str = "en-IN-PrabhatNeural"
    rate:   str = "+12%"
    volume: str = "+15%"
    pitch:  str = "-2Hz"

    # Feature flags
    ken_burns:   bool = True
    sfx:         bool = True
    captions:    bool = True   # standard 3-word bottom captions
    kinetic:     bool = True   # accent-highlighted kinetic captions (2 words/group)
    seo:         bool = True
    music:       bool = True   # background ambient music
    music_path:  Path | None = None   # None = auto-generate ambient pad
    duck:        bool = True          # sidechain ducking on music

    # Ken Burns
    zoom_amount: float = 0.06

    @property
    def output_path(self) -> Path:
        stem = self.output_dir.name
        return self.output_dir / f"{stem}.mp4"


# -- Engine -------------------------------------------------------------------

def build_short(cfg: ShortConfig) -> Path:
    """
    Build a YouTube Short from a ShortConfig.

    Steps:
      1. Render slide PNGs
      2. Generate TTS audio + word boundaries
      2b. Mix background music under voice (optional)
      3. Encode each slide as a clip (with optional Ken Burns)
      4. xfade-merge clips -> silent video
      5. Burn captions (standard + kinetic, optional)
      6. Mux voice/music audio (with 2s fade-out)
      7. Mix transition SFX (optional)
      8. Generate YouTube SEO metadata (optional)

    Returns the Path to the finished .mp4 file.
    """
    if not ffmpeg_available():
        raise RuntimeError("ffmpeg not found. Install: winget install ffmpeg")

    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    slides_dir = cfg.output_dir / "slides"
    audio_dir  = cfg.output_dir / "audio"
    tmp_dir    = cfg.output_dir / "tmp"
    slides_dir.mkdir(exist_ok=True)
    audio_dir.mkdir(exist_ok=True)
    tmp_dir.mkdir(exist_ok=True)

    feature_str = " | ".join(f for f, v in [
        ("Ken Burns", cfg.ken_burns), ("SFX", cfg.sfx),
        ("Captions", cfg.captions), ("Kinetic", cfg.kinetic),
        ("Music", cfg.music), ("SEO", cfg.seo),
    ] if v)
    console.print(Panel(
        f"[bold]{cfg.title}[/bold]\n"
        f"[dim]{len(cfg.narrations)} slides | "
        f"{cfg.series_id} E{cfg.episode} | "
        f"accent {cfg.accent}[/dim]\n"
        f"[dim cyan]{feature_str}[/dim cyan]",
        title="[bold]Building Short[/bold]",
        border_style="bright_white",
    ))

    # -- Word budget check ----------------------------------------------------
    # Target: 140-165 words → ~54-64s at 155 WPM (+5% rate). Hard cap: 170w.
    total_words, est_secs = word_budget_check(cfg.narrations, rate=cfg.rate, target_sec=60.0)
    ok    = total_words <= 170
    color = "green" if ok else "bold yellow"
    over  = total_words - 170
    warn  = "" if ok else f"  OVER -- trim {over}w"
    console.print(f"  [{color}]Words: {total_words} -> ~{est_secs:.0f}s{warn}[/{color}]")

    # -- Step 1: Render slides ------------------------------------------------
    n_slides = len(cfg.slides)
    console.print(f"\n[bold]Step 1  Rendering {n_slides} slides (1080x1920)[/bold]")
    slide_paths = []
    for i, render_fn in enumerate(cfg.slides):
        out = slides_dir / f"slide_{i+1:02d}.png"
        console.print(f"  [dim]{render_fn.__name__}[/dim]", end="")
        render_fn(out)
        slide_paths.append(out)
        console.print("  [green]OK[/green]")

    # -- Step 2: TTS ----------------------------------------------------------
    console.print("\n[bold]Step 2  TTS + word boundaries[/bold]")
    combined_audio = audio_dir / "combined.mp3"
    full_narration = ". ".join(cfg.narrations)

    total_dur, boundaries = generate_tts(
        full_narration, combined_audio,
        voice=cfg.voice, rate=cfg.rate, volume=cfg.volume, pitch=cfg.pitch,
    )
    dur_label = "under 65s" if total_dur <= 65 else str(round(total_dur)) + "s over 65s"
    dur_icon  = "OK" if total_dur <= 65 else "WARN"
    console.print(
        f"  [green]OK[/green] Audio: {total_dur:.2f}s | "
        f"{len(boundaries)} word boundaries | "
        f"({dur_icon} {dur_label})"
    )

    # Slide timing from word boundaries
    word_counts = [len(n.split()) for n in cfg.narrations]
    cum_idx, running = [], 0
    for i, wc in enumerate(word_counts):
        cum_idx.append(running)
        running += wc + (1 if i < len(word_counts) - 1 else 0)

    slide_starts = []
    for wi in cum_idx:
        if boundaries and wi < len(boundaries):
            slide_starts.append(boundaries[wi]["start"])
        elif boundaries:
            slide_starts.append(boundaries[-1]["start"])
        else:
            slide_starts.append(
                sum(word_counts[:len(slide_starts)]) / max(sum(word_counts), 1) * total_dur
            )

    durations = []
    for i in range(n_slides):
        d = (
            (slide_starts[i + 1] - slide_starts[i])
            if i < n_slides - 1
            else (total_dur - slide_starts[i])
        )
        durations.append(max(d, 0.8))

    console.print("  [dim]Slide timing:[/dim]")
    for i, (s, d, nar) in enumerate(zip(slide_starts, durations, cfg.narrations)):
        console.print(f"    {i+1}: {s:.2f}s - {s+d:.2f}s ({d:.2f}s)  {nar[:45]}...")

    # -- Step 2b: Mix background music under voice ----------------------------
    if cfg.music:
        console.print("\n[bold]Step 2b  Background music mix[/bold]")
        mixed_audio = audio_dir / "mixed.m4a"
        mix_music_under_voice(
            voice_path  = combined_audio,
            out_path    = mixed_audio,
            music_path  = cfg.music_path,   # None → auto-generate ambient pad
            music_db    = -20.0,
            duck        = cfg.duck,
        )
        pad_src = "custom track" if cfg.music_path else "generated ambient pad"
        duck_str = " + sidechain ducking" if cfg.duck else ""
        console.print(f"  [green]OK[/green] Music mixed ({pad_src}{duck_str})")
        audio_for_mux = mixed_audio
    else:
        audio_for_mux = combined_audio

    # -- Step 3: Encode clips + merge + captions + mux ------------------------
    console.print("\n[bold]Step 3  Assembling[/bold]")

    kb_modes = ken_burns_modes(n_slides) if cfg.ken_burns else ["static"] * n_slides

    whoosh_path = tmp_dir / "whoosh.wav"
    if cfg.sfx:
        generate_whoosh(whoosh_path)
        console.print("  [green]OK[/green] Whoosh SFX generated")

    clip_paths = []
    for i, (slide, dur) in enumerate(zip(slide_paths, durations)):
        clip = tmp_dir / f"clip_{i+1:02d}.mp4"

        if cfg.ken_burns:
            vf = ken_burns_vf(
                dur, fps=FPS, W=W, H=H,
                mode=kb_modes[i],
                zoom_amount=cfg.zoom_amount,
                fade_in=(FADE if i == 0 else 0.0),
            )
            tune_args = []
        else:
            vf = (
                f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
                f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=black,fps={FPS}"
            )
            if i == 0:
                vf += f",fade=in:st=0:d={FADE}"
            tune_args = ["-tune", "stillimage"]

        cmd = [
            ffmpeg(), "-y",
            "-loop", "1", "-i", str(slide),
            *tune_args,
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-t", f"{dur:.4f}",
            "-vf", vf,
            "-pix_fmt", "yuv420p",
            "-an", str(clip),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if proc.returncode != 0:
            raise RuntimeError(f"Clip {i+1} failed:\n{proc.stderr[-600:]}")
        clip_paths.append(clip)
        mode_str = kb_modes[i]
        console.print(f"  [green]OK[/green] Clip {i+1} ({mode_str}): {dur:.2f}s")

    # xfade merge
    silent_video     = tmp_dir / "silent_video.mp4"
    transition_times = []
    n = len(clip_paths)

    if n == 1:
        import shutil as _sh
        _sh.copy(clip_paths[0], silent_video)
    else:
        fc_parts, offset, prev_lbl = [], durations[0] - FADE, "[0:v]"
        for j in range(1, n):
            out_lbl = f"[v{j}]" if j < n - 1 else "[outv]"
            fc_parts.append(
                f"{prev_lbl}[{j}:v]xfade=transition=fade"
                f":duration={FADE}:offset={offset:.4f}{out_lbl}"
            )
            transition_times.append(offset)
            offset  += durations[j] - FADE
            prev_lbl = out_lbl
        xfade_cmd = [ffmpeg(), "-y"]
        for cp in clip_paths:
            xfade_cmd += ["-i", str(cp)]
        xfade_cmd += [
            "-filter_complex", ";".join(fc_parts),
            "-map", "[outv]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-pix_fmt", "yuv420p",
            str(silent_video),
        ]
        proc = subprocess.run(xfade_cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if proc.returncode != 0:
            raise RuntimeError(f"xfade failed:\n{proc.stderr[-800:]}")
        mode_label = "Ken Burns + crossfade" if cfg.ken_burns else "crossfade"
        console.print(f"  [green]OK[/green] Merged: {mode_label}")

    # Burn captions
    if cfg.captions or cfg.kinetic:
        console.print("  Burning captions...")
        captioned_video = tmp_dir / "captioned_video.mp4"

        vf_filters = []

        # Standard 3-word captions (bottom bar)
        if cfg.captions:
            captions_file = tmp_dir / "captions.ass"
            make_ass_captions(boundaries, total_dur, captions_file, words_per_group=3)
            vf_filters.append(f"ass={ass_filter_path(captions_file)}")

        # Kinetic accent-highlighted captions (2-word groups, keyword colours)
        if cfg.kinetic:
            kinetic_file = tmp_dir / "kinetic.ass"
            make_kinetic_ass(
                boundaries     = boundaries,
                audio_duration = total_dur,
                out_path       = kinetic_file,
                narrations     = cfg.narrations,
                accent_color   = cfg.accent,
            )
            vf_filters.append(f"ass={ass_filter_path(kinetic_file)}")

        vf_str = ",".join(vf_filters)
        burn_cmd = [
            ffmpeg(), "-y",
            "-i", str(silent_video),
            "-vf", vf_str,
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-pix_fmt", "yuv420p",
            str(captioned_video),
        ]
        proc = subprocess.run(burn_cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if proc.returncode != 0:
            raise RuntimeError(f"Caption burn failed:\n{proc.stderr[-800:]}")
        layers = []
        if cfg.captions: layers.append("standard")
        if cfg.kinetic:  layers.append("kinetic")
        console.print(f"  [green]OK[/green] Captions burned in ({' + '.join(layers)})")
    else:
        captioned_video = silent_video

    # Mux audio (with 2s fade-out to avoid abrupt end)
    console.print("  Muxing audio...")
    mux_video  = tmp_dir / "muxed.mp4"
    fade_start = max(0.0, total_dur - 2.0)
    mux_cmd = [
        ffmpeg(), "-y",
        "-i", str(captioned_video),
        "-i", str(audio_for_mux),
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-af", f"afade=t=out:st={fade_start:.3f}:d=2.0",
        "-map", "0:v", "-map", "1:a",
        "-shortest",
        "-movflags", "+faststart",
        str(mux_video),
    ]
    proc = subprocess.run(mux_cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if proc.returncode != 0:
        raise RuntimeError(f"Mux failed:\n{proc.stderr[-800:]}")

    # Mix transition SFX
    # Filter out transitions within 3s of video end — the audio is already
    # fading there, and a full-volume whoosh on top sounds jarring/broken.
    safe_sfx_times = [t for t in transition_times if t < total_dur - 3.0]
    if cfg.sfx and safe_sfx_times and whoosh_path.exists():
        console.print("  Mixing transition SFX...")
        skipped = len(transition_times) - len(safe_sfx_times)
        mix_sfx_at_transitions(
            video_path       = mux_video,
            out_path         = cfg.output_path,
            whoosh_path      = whoosh_path,
            transition_times = safe_sfx_times,
            sfx_db           = -20.0,
        )
        skip_note = f" (skipped {skipped} near end)" if skipped else ""
        console.print(f"  [green]OK[/green] SFX at {len(safe_sfx_times)} transitions{skip_note}")
    else:
        import shutil as _sh
        _sh.copy(mux_video, cfg.output_path)

    size_mb = cfg.output_path.stat().st_size / 1e6
    console.print(
        f"\n[bold green]Short ready![/bold green]  {cfg.output_path.name}  "
        f"({size_mb:.1f} MB)  {total_dur:.1f}s"
    )

    # SEO metadata
    if cfg.seo:
        console.print("\n[bold]Generating SEO metadata...[/bold]")
        seo_path = generate_seo_metadata(
            video_title  = cfg.title,
            narrations   = cfg.narrations,
            output_dir   = cfg.output_dir,
            accent_color = cfg.accent,
            series_id    = cfg.series_id,
            episode      = cfg.episode,
            channel      = cfg.channel,
        )
        console.print(f"  [green]OK[/green] SEO metadata -> {seo_path.name}")

    return cfg.output_path
