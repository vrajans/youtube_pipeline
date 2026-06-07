#!/usr/bin/env python3
"""
batch_run.py — Weekly batch mode: generate a full week of content in one run.

Usage:
    # Auto-pick 5 topics from a predefined list
    python batch_run.py

    # Provide your own topics
    python batch_run.py --topics "Vector DBs" "RAG Pipelines" "DuckDB vs Spark"

    # Dry run — show what would be generated without calling APIs
    python batch_run.py --dry-run

    # Skip slides for speed
    python batch_run.py --no-slides

Each topic goes through the full pipeline:
  Research → Script → Slides → Thumbnail → Metadata → Calendar entry
"""

import sys
from datetime import date, timedelta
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

# ── Default topic bank (pulled from the 90-day calendar in the playbook) ──────
DEFAULT_TOPICS = [
    ("SQL Index Deep Dive: B-Tree vs Hash vs Bitmap",            "Foundations of Data",      "deep_dive", 15),
    ("Build a RAG Pipeline from Scratch in 15 Minutes",          "AI & LLM Engineering",     "deep_dive", 15),
    ("Power BI vs Microsoft Fabric: Which to Learn in 2026?",    "BI & Analytics",           "concept",   10),
    ("Build Your First AI Agent in Python",                       "Agentic AI & Automation",  "deep_dive", 20),
    ("DuckDB vs Spark: Real Benchmarks, Real Decisions",          "Foundations of Data",      "concept",   12),
    ("Vector Databases: Pinecone vs ChromaDB vs Weaviate",       "AI & LLM Engineering",     "concept",   12),
    ("dbt Explained: Transform Data Like a Senior Engineer",      "Modern Data Stack",        "concept",   12),
    ("LLM Fine-Tuning: When It Helps and When It Doesn't",       "AI & LLM Engineering",     "deep_dive", 18),
    ("MCP Protocol: What Every AI Developer Must Know",           "Agentic AI & Automation",  "concept",   10),
    ("Medallion Architecture: Bronze, Silver, Gold Pattern",      "Modern Data Stack",        "concept",   12),
    ("LangChain vs LlamaIndex: Which Should You Use?",           "AI & LLM Engineering",     "concept",   10),
    ("Pandas vs Polars: Speed Test with Real Data",               "Python for Data Pros",     "concept",   10),
    ("Data Lakehouse Architecture: Complete Guide",               "Modern Data Stack",        "deep_dive", 20),
    ("Python Decorators for Data Engineers",                      "Python for Data Pros",     "concept",    8),
    ("Agentic AI: Complete End-to-End Project Build",             "Agentic AI & Automation",  "deep_dive", 30),
]


def _next_publish_slots(n: int) -> list[str]:
    """Return the next n Tue/Thu publish dates."""
    slots = []
    d = date.today() + timedelta(days=1)
    while len(slots) < n:
        if d.weekday() in (1, 3):
            slots.append(d.isoformat())
        d += timedelta(days=1)
    return slots


def run_topic(
    topic: str,
    skill_path: str,
    fmt: str,
    length: int,
    publish_date: str,
    no_slides: bool,
    skip_research: bool,
    dry_run: bool,
) -> dict:
    """Run the full pipeline for one topic. Returns a summary dict."""
    import re

    slug = re.sub(r"[^\w\s-]", "", topic).strip().replace(" ", "_")[:60]
    out_dir = cfg.OUTPUT_DIR / slug / date.today().isoformat()
    out_dir.mkdir(parents=True, exist_ok=True)

    summary = {"topic": topic, "status": "planned", "out_dir": str(out_dir)}

    if dry_run:
        console.print(f"  [yellow]DRY RUN[/yellow] — would process: {topic}")
        calendar.add(topic, skill_path=skill_path, format=fmt,
                     target_length_min=length, target_publish_date=publish_date)
        summary["status"] = "planned"
        return summary

    try:
        # 1. Research
        research = None
        if not skip_research:
            research = research_topic(topic, length)
            (out_dir / f"{slug}_research.txt").write_text(research.summary(), encoding="utf-8")

        # 2. Script
        script = generate_script(topic, research=research, video_length=length)
        (out_dir / f"{slug}_script.txt").write_text(script.to_text(), encoding="utf-8")

        # 3. Slides
        if not no_slides:
            generate_slides(script, output_path=out_dir / f"{slug}_slides.pptx")

        # 4. Thumbnail
        title_for_thumb = script.title_options[0] if script.title_options else topic
        generate_thumbnail(topic, main_text=title_for_thumb, output_path=out_dir / f"{slug}_thumbnail.png")

        # 5. Metadata
        metadata = generate_metadata(topic, script=script, research=research)
        (out_dir / f"{slug}_metadata.txt").write_text(metadata.to_text(), encoding="utf-8")

        # 6. Calendar
        entry = calendar.add(
            topic,
            skill_path=skill_path,
            format=fmt,
            target_length_min=length,
            target_publish_date=publish_date,
        )
        calendar.update_status(entry.id, "scripted",
                               title=script.title_options[0] if script.title_options else topic,
                               output_dir=str(out_dir),
                               tags=metadata.tags)

        summary["status"] = "scripted"
        summary["title"] = script.title_options[0] if script.title_options else topic

    except Exception as e:
        summary["status"] = "error"
        summary["error"] = str(e)
        console.print(f"  [red]✗ Error processing '{topic}': {e}[/red]")

    return summary


@click.command()
@click.option("--topics", "-t", multiple=True, help="Topics to process. Omit to use default topic bank.")
@click.option("--count", "-n", default=5, show_default=True, help="Number of topics from the default bank.")
@click.option("--length", "-l", default=None, type=int, help="Override video length for all topics.")
@click.option("--no-slides", is_flag=True, default=False, help="Skip slide generation.")
@click.option("--skip-research", is_flag=True, default=False, help="Skip web research phase.")
@click.option("--dry-run", is_flag=True, default=False, help="Plan only — no API calls.")
def batch(topics, count, length, no_slides, skip_research, dry_run):
    """
    Generate a full week of YouTube content in one batch run.

    Run every Sunday to prepare the upcoming week's content.
    """
    try:
        cfg.validate()
    except ValueError as e:
        console.print(f"\n[bold red]Setup Error:[/bold red] {e}\n")
        sys.exit(1)

    # Build topic list
    if topics:
        topic_list = [(t, "AI & LLM Engineering", "concept", length or cfg.DEFAULT_VIDEO_LENGTH)
                      for t in topics]
    else:
        # Filter out already-planned topics
        existing = {e.topic.lower() for e in calendar.list_all()}
        available = [(t, sp, fmt, ln) for t, sp, fmt, ln in DEFAULT_TOPICS
                     if t.lower() not in existing]
        topic_list = available[:count]

    if not topic_list:
        console.print("[yellow]No new topics to process. All default topics are already in the calendar.[/yellow]")
        return

    publish_slots = _next_publish_slots(len(topic_list))

    console.print()
    console.print(Panel(
        f"[bold white]Mode:[/bold white] {'DRY RUN' if dry_run else 'FULL PIPELINE'}\n"
        f"[bold white]Topics:[/bold white] {len(topic_list)}\n"
        f"[bold white]Slides:[/bold white] {'No' if no_slides else 'Yes'}\n"
        f"[bold white]Publish slots:[/bold white] {', '.join(publish_slots)}",
        title="[bold cyan]Weekly Batch Run — Data & AI with Varath",
        border_style="cyan",
    ))

    results = []
    for i, (topic, skill_path, fmt, ln) in enumerate(topic_list):
        console.print(Rule(f"[cyan]Topic {i+1}/{len(topic_list)}: {topic[:50]}[/cyan]"))
        r = run_topic(
            topic=topic,
            skill_path=skill_path,
            fmt=fmt,
            length=length or ln,
            publish_date=publish_slots[i],
            no_slides=no_slides,
            skip_research=skip_research,
            dry_run=dry_run,
        )
        results.append(r)

    # Summary
    console.print()
    console.print(Rule("[bold green]Batch Complete[/bold green]"))
    success = sum(1 for r in results if r["status"] in ("scripted", "planned"))
    console.print(f"\n[green]{success}/{len(results)} topics processed successfully.[/green]")
    console.print()
    calendar.print_table(calendar.get_this_week() or calendar.list_all(status_filter="scripted"))
    console.print(f"\n[dim]{calendar.summary()}[/dim]")


if __name__ == "__main__":
    batch()
