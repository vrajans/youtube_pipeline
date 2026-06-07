"""
content_calendar.py — JSON-based content calendar for tracking video lifecycle.

Tracks every video through its stages:
  planned → scripted → recorded → edited → scheduled → published

Storage: a single content_calendar.json file in the project root.

CLI usage (via batch_run.py or directly):
  from pipeline.content_calendar import calendar
  calendar.add("Vector Databases Explained", skill_path="AI & LLM")
  calendar.list_all()
  calendar.update_status("Vector Databases Explained", "scripted")
  calendar.get_this_week()
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.table import Table

from .config import cfg

console = Console()

CALENDAR_FILE = Path("content_calendar.json")

STATUSES = ["planned", "scripted", "recorded", "edited", "scheduled", "published"]

SKILL_PATHS = [
    "Foundations of Data",
    "Python for Data Pros",
    "AI & LLM Engineering",
    "Agentic AI & Automation",
    "Modern Data Stack",
    "BI & Analytics",
]


@dataclass
class VideoEntry:
    id: str
    topic: str
    skill_path: str
    status: str                     # planned / scripted / recorded / edited / scheduled / published
    format: str                     # short / concept / deep_dive / live
    target_length_min: int
    created_date: str               # ISO date
    target_publish_date: str        # ISO date
    publish_date: str               # actual publish date (filled when published)
    video_id: str                   # YouTube video ID
    video_url: str
    output_dir: str                 # local output folder path
    notes: str
    title: str                      # chosen title
    tags: list[str] = field(default_factory=list)


def _today() -> str:
    return date.today().isoformat()


def _next_slot(days_ahead: int = 3) -> str:
    """Return the next Tue or Thu publish date."""
    d = date.today() + timedelta(days=1)
    for _ in range(14):
        if d.weekday() in (1, 3) and (d - date.today()).days >= days_ahead:
            return d.isoformat()
        d += timedelta(days=1)
    return (date.today() + timedelta(days=days_ahead)).isoformat()


class ContentCalendar:
    def __init__(self, path: Path = CALENDAR_FILE):
        self.path = path
        self._entries: list[VideoEntry] = []
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self._entries = [VideoEntry(**e) for e in data]

    def _save(self) -> None:
        data = [asdict(e) for e in self._entries]
        self.path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    # ── CRUD ──────────────────────────────────────────────────────────────────

    def add(
        self,
        topic: str,
        skill_path: str = "AI & LLM Engineering",
        format: str = "concept",
        target_length_min: int = 12,
        target_publish_date: Optional[str] = None,
        notes: str = "",
    ) -> VideoEntry:
        entry = VideoEntry(
            id=str(uuid.uuid4())[:8],
            topic=topic,
            skill_path=skill_path,
            status="planned",
            format=format,
            target_length_min=target_length_min,
            created_date=_today(),
            target_publish_date=target_publish_date or _next_slot(),
            publish_date="",
            video_id="",
            video_url="",
            output_dir="",
            notes=notes,
            title="",
            tags=[],
        )
        self._entries.append(entry)
        self._save()
        console.print(f"  [green]✓ Added to calendar:[/green] {topic} → {entry.target_publish_date}")
        return entry

    def update_status(self, topic_or_id: str, status: str, **kwargs) -> Optional[VideoEntry]:
        if status not in STATUSES:
            console.print(f"  [red]Invalid status '{status}'. Choose: {', '.join(STATUSES)}[/red]")
            return None
        entry = self._find(topic_or_id)
        if not entry:
            console.print(f"  [red]Entry not found: {topic_or_id}[/red]")
            return None
        entry.status = status
        for k, v in kwargs.items():
            if hasattr(entry, k):
                setattr(entry, k, v)
        if status == "published" and not entry.publish_date:
            entry.publish_date = _today()
        self._save()
        console.print(f"  [green]✓ Updated:[/green] '{entry.topic}' → {status}")
        return entry

    def _find(self, topic_or_id: str) -> Optional[VideoEntry]:
        for e in self._entries:
            if e.id == topic_or_id or topic_or_id.lower() in e.topic.lower():
                return e
        return None

    def get(self, topic_or_id: str) -> Optional[VideoEntry]:
        return self._find(topic_or_id)

    def delete(self, topic_or_id: str) -> bool:
        entry = self._find(topic_or_id)
        if entry:
            self._entries.remove(entry)
            self._save()
            console.print(f"  [yellow]Deleted:[/yellow] {entry.topic}")
            return True
        return False

    # ── Queries ───────────────────────────────────────────────────────────────

    def list_all(self, status_filter: Optional[str] = None) -> list[VideoEntry]:
        entries = self._entries
        if status_filter:
            entries = [e for e in entries if e.status == status_filter]
        return entries

    def get_this_week(self) -> list[VideoEntry]:
        today = date.today()
        week_end = today + timedelta(days=7)
        return [
            e for e in self._entries
            if e.target_publish_date and today.isoformat() <= e.target_publish_date <= week_end.isoformat()
        ]

    def get_pipeline(self) -> dict[str, list[VideoEntry]]:
        """Return entries grouped by status — like a Kanban board."""
        pipeline = {s: [] for s in STATUSES}
        for e in self._entries:
            if e.status in pipeline:
                pipeline[e.status].append(e)
        return pipeline

    # ── Display ───────────────────────────────────────────────────────────────

    def print_table(self, entries: Optional[list[VideoEntry]] = None) -> None:
        entries = entries or self._entries
        if not entries:
            console.print("  [dim]No entries in calendar.[/dim]")
            return

        STATUS_COLOUR = {
            "planned":   "dim",
            "scripted":  "cyan",
            "recorded":  "yellow",
            "edited":    "blue",
            "scheduled": "magenta",
            "published": "green",
        }

        table = Table(title="Content Calendar — Data & AI with Varath", show_header=True, header_style="bold cyan")
        table.add_column("ID",      width=8)
        table.add_column("Topic",   width=36)
        table.add_column("Path",    width=22)
        table.add_column("Format",  width=10)
        table.add_column("Status",  width=10)
        table.add_column("Publish", width=12)

        for e in sorted(entries, key=lambda x: x.target_publish_date):
            colour = STATUS_COLOUR.get(e.status, "white")
            table.add_row(
                e.id,
                e.topic[:35],
                e.skill_path[:20],
                e.format,
                f"[{colour}]{e.status}[/{colour}]",
                e.target_publish_date,
            )
        console.print(table)

    def print_pipeline(self) -> None:
        pipeline = self.get_pipeline()
        for status, entries in pipeline.items():
            if entries:
                console.print(f"\n[bold]{status.upper()}[/bold] ({len(entries)})")
                for e in entries:
                    console.print(f"  [{e.id}] {e.topic[:50]} — {e.target_publish_date}")

    def summary(self) -> str:
        total = len(self._entries)
        published = sum(1 for e in self._entries if e.status == "published")
        in_progress = total - published
        this_week = len(self.get_this_week())
        return (
            f"Calendar: {total} total | {published} published | "
            f"{in_progress} in-progress | {this_week} due this week"
        )


# Module-level singleton
calendar = ContentCalendar()
