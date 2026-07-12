#!/usr/bin/env python3
"""
build.py -- One-command YouTube Short builder.

Usage
-----
    # LLM generates the script, then builds the video:
    python build.py --topic "5 dbt mistakes every data engineer makes"

    # Specify series / episode:
    python build.py --topic "..." --series S1 --episode 3

    # Override output directory:
    python build.py --topic "..." --output output/custom_dir

    # Dry-run: generate script + show config, do not render:
    python build.py --topic "..." --dry-run

    # Script-only: print NARRATIONS block and exit:
    python build.py --topic "..." --script-only

    # Use a specific LLM provider:
    python build.py --topic "..." --provider groq --model llama-3.3-70b-versatile

Pipeline
--------
    1. generate_short_script() -- LLM creates 7 narrations, slide types, titles
    2. build_slide_renderers() -- builds slide render functions from slide_types
    3. ShortConfig assembled from script + CLI args
    4. build_short(cfg) -- full pipeline (TTS, Ken Burns, SFX, captions, SEO)

Output
------
    output/<slug>/          -- output directory
    output/<slug>/<slug>.mp4
    output/<slug>/youtube_metadata.md
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from pipeline.script_utils  import generate_short_script, ShortScript
from pipeline.build_engine  import ShortConfig, build_short
from pipeline.slide_builder import build_slide_renderers


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Build a YouTube Short from a topic string.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--topic",        required=True, help="Short topic / title idea")
    p.add_argument("--series",       default="S1",  help="Series ID  (default: S1)")
    p.add_argument("--episode",      type=int, default=None,
                   help="Episode number (default: auto)")
    p.add_argument("--output",       default=None,
                   help="Output directory (default: output/<slug>)")
    p.add_argument("--accent",       default=None,
                   help="Hex accent color override")
    p.add_argument("--provider",     default=None,
                   help="LLM provider: claude | groq | ollama | openrouter | together")
    p.add_argument("--model",        default=None, help="LLM model override")
    p.add_argument("--dry-run",      action="store_true",
                   help="Generate script + config only, do not build video")
    p.add_argument("--script-only",  action="store_true",
                   help="Print NARRATIONS block and exit")
    p.add_argument("--no-sfx",       action="store_true", help="Disable whoosh SFX")
    p.add_argument("--no-captions",  action="store_true", help="Disable burned captions")
    p.add_argument("--no-ken-burns", action="store_true", help="Disable Ken Burns motion")
    p.add_argument("--no-seo",       action="store_true", help="Skip SEO metadata")
    p.add_argument("--music",        default=None, help="Path to royalty-free music .mp3")
    p.add_argument("--no-duck",      action="store_true", help="Disable sidechain ducking")
    return p.parse_args()


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text[:60].strip("_")


def main() -> None:
    args = parse_args()

    # 1. Generate script via LLM
    print(f"\n[build.py] Generating script for: {args.topic!r}")
    script: ShortScript = generate_short_script(
        topic     = args.topic,
        series_id = args.series,
        episode   = args.episode or 1,
        provider  = args.provider,
        model     = args.model,
    )
    print(script.summary())

    if args.script_only:
        print("\n" + script.narrations_repr())
        return

    # 2. Build slide renderer functions
    accent = args.accent or script.accent_color
    slides = build_slide_renderers(script, accent=accent)

    # 3. Assemble ShortConfig
    slug       = slugify(args.topic)
    output_dir = Path(args.output) if args.output else ROOT / "output" / slug
    episode    = args.episode or script.episode
    music_path = Path(args.music) if args.music else None

    cfg = ShortConfig(
        title      = script.title_a,
        output_dir = output_dir,
        narrations = script.narrations,
        slides     = slides,
        accent     = accent,
        series_id  = args.series,
        episode    = episode,
        ken_burns  = not args.no_ken_burns,
        sfx        = not args.no_sfx,
        captions   = not args.no_captions,
        seo        = not args.no_seo,
        music_path = music_path,
        duck       = not args.no_duck,
    )

    print("\n[build.py] Config:")
    print(f"  title      : {cfg.title}")
    print(f"  output_dir : {cfg.output_dir}")
    print(f"  accent     : {cfg.accent}")
    print(f"  series/ep  : {cfg.series_id} E{cfg.episode}")
    print(f"  ken_burns  : {cfg.ken_burns}")
    print(f"  sfx        : {cfg.sfx}")
    print(f"  captions   : {cfg.captions}")
    print(f"  seo        : {cfg.seo}")
    print(f"  duck       : {cfg.duck}")
    print(f"  slides     : {len(cfg.slides)}")

    if args.dry_run:
        print("\n[build.py] Dry-run: skipping build.")
        return

    # 4. Build!
    out = build_short(cfg)
    print(f"\n[build.py] Done -> {out}")


if __name__ == "__main__":
    main()
