"""
metadata_generator.py — Generates YouTube SEO metadata using Claude.

Outputs per video:
  - 5 title options (using proven formulas)
  - YouTube description (optimised, 150-200 words, keyword front-loaded)
  - Timestamp chapter titles (filled by Varath with actual times)
  - 15 tags (mix of exact-match, broad, brand)
  - 5 hashtags
  - Community post (poll + quick tip + engagement question)
  - Thumbnail brief (text, visual hook, colours)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from rich.console import Console
from . import llm_client

from .config import cfg
from .script_generator import ScriptResult
from .research import ResearchResult

console = Console()


@dataclass
class MetadataResult:
    topic: str
    titles: list[str] = field(default_factory=list)
    description: str = ""
    chapter_titles: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    hashtags: list[str] = field(default_factory=list)
    community_post_poll: str = ""
    community_post_tip: str = ""
    community_post_question: str = ""
    thumbnail_brief: str = ""

    def to_text(self) -> str:
        sep = "─" * 60
        lines = [
            f"YouTube Metadata — {self.topic}",
            "=" * 60,
            "",
            "TITLES (choose one, A/B test two):",
            *[f"  {i+1}. {t}" for i, t in enumerate(self.titles)],
            "",
            sep,
            "DESCRIPTION:",
            self.description,
            "",
            sep,
            "CHAPTER TITLES (fill in the timestamps yourself):",
            *[f"  00:00 {c}" for c in self.chapter_titles],
            "",
            sep,
            "TAGS (paste into YouTube Studio):",
            ", ".join(self.tags),
            "",
            sep,
            "HASHTAGS (add to end of description):",
            " ".join(self.hashtags),
            "",
            sep,
            "COMMUNITY POSTS:",
            "",
            "-- POLL --",
            self.community_post_poll,
            "",
            "-- QUICK TIP --",
            self.community_post_tip,
            "",
            "-- ENGAGEMENT QUESTION --",
            self.community_post_question,
            "",
            sep,
            "THUMBNAIL BRIEF:",
            self.thumbnail_brief,
        ]
        return "\n".join(lines)


def _build_metadata_prompt(
    topic: str,
    script: Optional[ScriptResult],
    research: Optional[ResearchResult],
) -> str:
    script_excerpt = ""
    if script and script.hook:
        script_excerpt = f"\nScript hook:\n{script.hook[:400]}\n"

    title_options = ""
    if script and script.title_options:
        title_options = "\nExisting title options from script:\n" + "\n".join(
            f"  - {t}" for t in script.title_options[:3]
        )
    elif research and research.suggested_title_angles:
        title_options = "\nSuggested title angles from research:\n" + "\n".join(
            f"  - {t}" for t in research.suggested_title_angles[:3]
        )

    competitor_context = ""
    if research and research.competitor_titles:
        competitor_context = "\nCompetitor titles to differentiate from:\n" + "\n".join(
            f"  - {t}" for t in research.competitor_titles[:5]
        )

    return f"""Generate complete YouTube SEO metadata for this video.

Channel: {cfg.CHANNEL_NAME} ({cfg.CHANNEL_HANDLE})
Niche: {cfg.CHANNEL_NICHE}
Theme: Micro-Skilling — one skill, applied today
Audience: {cfg.TARGET_AUDIENCE}

Topic: {topic}
{script_excerpt}
{title_options}
{competitor_context}

Generate the following. Use the EXACT section headers shown below — I will parse your output programmatically.

---

TITLES:
Write 5 title options using these proven YouTube formulas. Front-load the main keyword.
Each title max 60 characters. One per line, no numbering:
[title 1]
[title 2]
[title 3]
[title 4]
[title 5]

DESCRIPTION:
Write a 180-200 word YouTube description. Rules:
- First sentence MUST contain the main keyword (for YouTube search ranking)
- Cover: what they'll learn (3 bullet points inside the description)
- Mention the hands-on demo
- End with a CTA to subscribe
- Do NOT include timestamps here (separate section below)
[description here]

CHAPTERS:
Write 6-8 chapter titles (no timestamps — Varath will add them). One per line:
[chapter title 1]
[chapter title 2]
...

TAGS:
Write exactly 15 tags. Mix: 3 exact-match | 7 broad topic | 3 brand | 2 trending.
Comma-separated on one line:
[tag1, tag2, ...]

HASHTAGS:
Write exactly 5 hashtags (with #). Space-separated:
[#tag1 #tag2 ...]

COMMUNITY_POLL:
Write a YouTube Community poll post (max 150 words). Include:
- A question related to this video's topic
- Exactly 4 poll options
Format:
Question: [the poll question]
Option A: [option]
Option B: [option]
Option C: [option]
Option D: [option]
Caption: [1-2 sentence context under the poll]

COMMUNITY_TIP:
Write a quick tip extracted from this video (max 100 words). Start with an emoji.

COMMUNITY_QUESTION:
Write an engagement question (max 80 words) that a Data/AI professional would want to answer in the comments.

THUMBNAIL_BRIEF:
Describe the thumbnail in 3 lines:
- Main text overlay (max 4 words, 80pt+)
- Visual element (what to show: chart, code, face expression, icon)
- Colour scheme and mood
"""


def _parse_metadata(raw: str) -> dict:
    """Parse Claude's structured metadata response."""

    def section(key: str, text: str = raw) -> str:
        pattern = rf"{key}:\s*\n([\s\S]*?)(?=\n[A-Z_]{{3,}}:|$)"
        m = re.search(pattern, text, re.IGNORECASE)
        return m.group(1).strip() if m else ""

    titles_raw = section("TITLES")
    titles = [l.strip() for l in titles_raw.split("\n") if l.strip() and not l.startswith("[")][:5]

    desc = section("DESCRIPTION").replace("[description here]", "").strip()

    chapters_raw = section("CHAPTERS")
    chapters = [l.strip().lstrip("0123456789.-) ") for l in chapters_raw.split("\n") if l.strip()][:8]

    tags_raw = section("TAGS")
    tags_line = tags_raw.replace("\n", " ").strip()
    tags = [t.strip().strip('"') for t in re.split(r",\s*", tags_line) if t.strip()][:15]

    hashtags_raw = section("HASHTAGS")
    hashtags = re.findall(r"#\w+", hashtags_raw)[:5]

    poll = section("COMMUNITY_POLL")
    tip = section("COMMUNITY_TIP")
    question = section("COMMUNITY_QUESTION")
    thumbnail = section("THUMBNAIL_BRIEF")

    return {
        "titles": titles,
        "description": desc,
        "chapters": chapters,
        "tags": tags,
        "hashtags": hashtags,
        "poll": poll,
        "tip": tip,
        "question": question,
        "thumbnail": thumbnail,
    }


def generate_metadata(
    topic: str,
    script: Optional[ScriptResult] = None,
    research: Optional[ResearchResult] = None,
) -> MetadataResult:
    """
    Generate YouTube metadata for a video.

    Args:
        topic: The video topic string
        script: Optional ScriptResult (enriches the metadata)
        research: Optional ResearchResult (adds competitive context)

    Returns:
        MetadataResult with all YouTube metadata
    """
    result = MetadataResult(topic=topic)
    console.print(f"\n[bold cyan]🏷️  Generating metadata:[/bold cyan] {topic}")
    console.print("  [dim]→ Calling Claude API for SEO metadata...[/dim]")

    prompt = _build_metadata_prompt(topic, script, research)

    console.print(f"  [dim]→ Calling {llm_client.get_provider()} ({llm_client.get_model()})...[/dim]")

    raw = llm_client.chat(prompt, max_tokens=2000, temperature=0.5)
    parsed = _parse_metadata(raw)

    # Use script titles if metadata titles are empty
    result.titles = parsed["titles"] or (script.title_options if script else [])
    result.description = parsed["description"]
    result.chapter_titles = parsed["chapters"]
    result.tags = parsed["tags"]
    result.hashtags = parsed["hashtags"]
    result.community_post_poll = parsed["poll"]
    result.community_post_tip = parsed["tip"]
    result.community_post_question = parsed["question"]
    result.thumbnail_brief = parsed["thumbnail"]

    console.print(
        f"  [green]✓ Metadata generated[/green] — "
        f"{len(result.titles)} titles, "
        f"{len(result.tags)} tags, "
        f"{len(result.chapter_titles)} chapters"
    )

    return result
