#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
main.py — YouTube Content Pipeline CLI
Channel: Data & AI with Varath (@DataAndAIwithVarath)

SINGLE VIDEO (most common):
    python main.py "Vector Databases for AI Engineers"
    python main.py "RAG Pipeline from Scratch" --length 15
    python main.py "DuckDB vs Spark" --length 8 --no-slides
    python main.py "SQL Indexing Deep Dive" --skip-research

AUTO-GENERATE VIDEO (no recording needed):
    python main.py "Vector Databases" --generate-video
    python main.py "RAG Pipeline" --generate-video --voice female_indian
    python main.py "DuckDB vs Spark" --generate-video --tts elevenlabs

WITH UPLOAD (after recording):
    python main.py "My Topic" --upload my_video.mp4
    python main.py "My Topic" --upload my_video.mp4 --dry-run

SHORTS:
    python main.py "My Topic" --clip my_video.mp4 --clip-start 120

OPEN DASHBOARD (web UI):
    python main.py --dashboard

Environment:
    Copy .env.example to .env and fill in ANTHROPIC_API_KEY before running.
"""

import os
import re
import sys
from datetime import datetime
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule

sys.path.insert(0, str(Path(__file__).parent))

from pipeline.config import cfg
from pipeline.research import research_topic
from pipeline.script_generator import generate_script
from pipeline.slides_generator import generate_slides
from pipeline.thumbnail_generator import generate_thumbnail
from pipeline.metadata_generator import generate_metadata
from pipeline.content_calendar import calendar, SKILL_PATHS

console = Console()


def _safe_filename(text: str) -> str:
    return re.sub(r"[^\w\s-]", "", text).strip().replace(" ", "_")[:60]


def _save_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")
    console.print(f"  [dim]Saved: {path.name}[/dim]")


def _print_summary(topic: str, output_dir: Path, files: list[Path]) -> None:
    from rich.table import Table
    console.print()
    console.print(Rule("[bold green]Pipeline Complete[/bold green]"))
    console.print()

    table = Table(title=f"Output Files — {topic[:50]}", show_header=True, header_style="bold cyan")
    table.add_column("File", style="white")
    table.add_column("Size", justify="right", style="dim")
    table.add_column("Description", style="dim")

    descriptions = {
        "_script.txt":    "Full video script with screen directions",
        "_metadata.txt":  "Titles, description, tags, chapters, community posts",
        "_slides.pptx":   "Branded PowerPoint slide deck",
        "_research.txt":  "Research notes, competitor analysis, topic angles",
        "_thumbnail.png": "1280x720 branded thumbnail image",
    }

    for f in files:
        if f.exists():
            size_kb = f.stat().st_size / 1024
            desc = next((v for k, v in descriptions.items() if f.name.endswith(k)), "")
            table.add_row(f.name, f"{size_kb:.1f} KB", desc)

    console.print(table)
    console.print()
    console.print(Panel(
        "[bold]Next steps:[/bold]\n"
        "1. Review [cyan]_script.txt[/cyan] — personalise the DEMO section\n"
        "2. Open [cyan]_slides.pptx[/cyan] — add your screenshots to demo slides\n"
        "3. Open [cyan]_thumbnail.png[/cyan] — refine in Canva if needed\n"
        "4. Paste from [cyan]_metadata.txt[/cyan] into YouTube Studio after upload\n"
        "5. Record, edit, then run: [cyan]python main.py \"<topic>\" --upload <video.mp4>[/cyan]\n\n"
        f"[dim]Output: {output_dir}[/dim]",
        title="[bold green]What to do next",
        border_style="green",
    ))


@click.command()
@click.argument("topic", required=False)
@click.option("--length", "-l", default=None, type=int,
              help=f"Target video length in minutes (default: {cfg.DEFAULT_VIDEO_LENGTH})")
@click.option("--skill-path", "-s", default=SKILL_PATHS[2],
              help="Skill path for content calendar")
@click.option("--no-slides",       is_flag=True, default=False, help="Skip slide deck generation")
@click.option("--no-thumbnail",    is_flag=True, default=False, help="Skip thumbnail generation")
@click.option("--skip-research",   is_flag=True, default=False, help="Skip web research phase")
@click.option("--add-to-calendar", is_flag=True, default=True,  help="Add video to content calendar")
@click.option("--upload",          default=None, type=click.Path(), metavar="VIDEO_FILE",
              help="Path to recorded .mp4 — upload to YouTube after generation")
@click.option("--dry-run",         is_flag=True, default=False, help="Validate only; no uploads")
@click.option("--clip",            default=None, type=click.Path(), metavar="VIDEO_FILE",
              help="Path to recorded .mp4 — create a 60-sec Short from it")
@click.option("--clip-start",      default=60,   type=int,
              help="Start time in seconds for Short clip (default: 60)")
@click.option("--clip-duration",   default=58,   type=int,
              help="Duration in seconds for Short (default: 58)")
@click.option("--output-dir", "-o", default=None, type=click.Path(),
              help="Output directory (default: ./output/<slug>/<date>)")
@click.option("--generate-video",  is_flag=True, default=False,
              help="Auto-generate MP4 video from slides + TTS (no recording needed)")
@click.option("--voice",           default="male_indian",
              type=click.Choice(["male_indian","female_indian","male_us","female_us","male_uk"]),
              help="TTS voice for video generation (default: male_indian)")
@click.option("--tts",             default=None,
              help="TTS engine override: edge_tts | elevenlabs | gtts | pyttsx3")
@click.option("--dashboard",       is_flag=True, default=False,
              help="Launch the Streamlit web dashboard")
def run(topic, length, skill_path, no_slides, no_thumbnail, skip_research,
        add_to_calendar, upload, dry_run, clip, clip_start, clip_duration,
        output_dir, generate_video, voice, tts, dashboard):
    """
    Generate a complete YouTube video package for a given TOPIC.

    Examples:\n
      python main.py "Vector Databases for AI Engineers"\n
      python main.py "RAG Pipeline" --length 15 --upload my_video.mp4\n
      python main.py --dashboard
    """

    # ── Dashboard shortcut ────────────────────────────────────────────────────
    if dashboard:
        import subprocess
        console.print("[cyan]Launching Streamlit dashboard...[/cyan]")
        subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py"], check=True)
        return

    if not topic:
        console.print("[red]Please provide a TOPIC or use --dashboard[/red]")
        ctx = click.get_current_context()
        click.echo(ctx.get_help())
        sys.exit(1)

    # ── Validate ──────────────────────────────────────────────────────────────
    try:
        cfg.validate()
    except ValueError as e:
        console.print(f"\n[bold red]Setup Error:[/bold red] {e}\n")
        sys.exit(1)

    video_length = length or cfg.DEFAULT_VIDEO_LENGTH
    slug = _safe_filename(topic)
    date_str = datetime.now().strftime("%Y-%m-%d")
    out_dir = Path(output_dir) if output_dir else cfg.OUTPUT_DIR / slug / date_str
    out_dir.mkdir(parents=True, exist_ok=True)

    console.print(f"[cyan]Processing: {topic}[/cyan]\n")


if __name__ == "__main__":
    run()

