"""
research.py — Researches a topic to find trending angles, related questions,
and competitor video ideas before script generation.

Uses:
  - DuckDuckGo search (always available, no API key needed)
  - YouTube Data API v3 (optional — richer data if key is configured)
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Optional

import requests
from bs4 import BeautifulSoup
from rich.console import Console

from .config import cfg

console = Console()


@dataclass
class ResearchResult:
    topic: str
    trending_angles: list[str] = field(default_factory=list)
    related_questions: list[str] = field(default_factory=list)
    competitor_titles: list[str] = field(default_factory=list)
    key_facts: list[str] = field(default_factory=list)
    suggested_hook: str = ""
    suggested_title_angles: list[str] = field(default_factory=list)

    def summary(self) -> str:
        lines = [
            f"Topic: {self.topic}",
            "",
            "Trending Angles:",
            *[f"  • {a}" for a in self.trending_angles],
            "",
            "Related Questions People Ask:",
            *[f"  • {q}" for q in self.related_questions],
            "",
            "Competitor Video Titles:",
            *[f"  • {t}" for t in self.competitor_titles],
            "",
            "Key Facts / Stats:",
            *[f"  • {f}" for f in self.key_facts],
            "",
            f"Suggested Hook: {self.suggested_hook}",
            "",
            "Suggested Title Angles:",
            *[f"  • {t}" for t in self.suggested_title_angles],
        ]
        return "\n".join(lines)


def _ddg_search(query: str, max_results: int = 8) -> list[dict]:
    """DuckDuckGo search via duckduckgo-search library."""
    try:
        try:
            from ddgs import DDGS
        except ImportError:
            from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        return results
    except Exception as e:
        console.print(f"[yellow]DDG search warning: {e}[/yellow]")
        return []


def _youtube_search(query: str, max_results: int = 10) -> list[dict]:
    """Search YouTube using Data API v3 (requires YOUTUBE_API_KEY)."""
    if not cfg.YOUTUBE_API_KEY:
        return []
    try:
        url = "https://www.googleapis.com/youtube/v3/search"
        params = {
            "part": "snippet",
            "q": query,
            "type": "video",
            "maxResults": max_results,
            "order": "viewCount",
            "key": cfg.YOUTUBE_API_KEY,
        }
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        items = resp.json().get("items", [])
        return [
            {
                "title": i["snippet"]["title"],
                "description": i["snippet"]["description"],
                "channel": i["snippet"]["channelTitle"],
            }
            for i in items
        ]
    except Exception as e:
        console.print(f"[yellow]YouTube API warning: {e}[/yellow]")
        return []


def _extract_questions(results: list[dict]) -> list[str]:
    """Pull question-style phrases from search result titles/bodies."""
    question_words = {"how", "why", "what", "when", "which", "can", "should", "is", "are", "do"}
    questions = []
    seen = set()
    for r in results:
        for field in ("title", "body", "description"):
            text = r.get(field, "")
            sentences = re.split(r"[.?!]", text)
            for s in sentences:
                s = s.strip()
                if not s:
                    continue
                first_word = s.split()[0].lower() if s.split() else ""
                if first_word in question_words and len(s) > 20 and s not in seen:
                    questions.append(s.rstrip("?") + "?")
                    seen.add(s)
                    if len(questions) >= 6:
                        return questions
    return questions


def _build_title_angles(topic: str, competitor_titles: list[str]) -> list[str]:
    """Generate title formula variants from the topic."""
    clean = topic.strip()
    angles = [
        f"Why 80% of {clean} Implementations Fail (And How to Fix Yours)",
        f"{clean} Explained in 10 Minutes (With Real Examples)",
        f"I Built a {clean} Pipeline from Scratch — Here's What I Learned",
        f"The Only {clean} Guide You'll Ever Need in 2026",
        f"{clean} vs [Alternative]: Which Should You Use? (With Benchmarks)",
        f"5 {clean} Mistakes Every Developer Makes (And How to Avoid Them)",
    ]
    return angles[:5]


def research_topic(
    topic: str,
    video_length: Optional[int] = None,
) -> ResearchResult:
    """
    Main entry point. Returns a ResearchResult for the given topic.

    Args:
        topic: The video topic, e.g. "Vector Databases for AI Engineers"
        video_length: Target video length in minutes (used for context)
    """
    video_length = video_length or cfg.DEFAULT_VIDEO_LENGTH
    result = ResearchResult(topic=topic)

    console.print(f"\n[bold cyan]🔍 Researching:[/bold cyan] {topic}")

    # 1. DuckDuckGo: general topic research
    console.print("  [dim]→ Searching web for trending angles...[/dim]")
    ddg_results = _ddg_search(f"{topic} tutorial explained 2025 2026", max_results=10)
    ddg_results += _ddg_search(f"{topic} {cfg.CHANNEL_NICHE} best practices", max_results=6)
    time.sleep(0.5)  # be polite

    # 2. YouTube search (if API key available, else DDG for YT titles)
    console.print("  [dim]→ Searching YouTube for competitor videos...[/dim]")
    yt_results = _youtube_search(f"{topic} tutorial", max_results=10)
    if not yt_results:
        # Fallback: DDG YouTube search
        yt_ddg = _ddg_search(f"site:youtube.com {topic} tutorial data engineering AI", max_results=8)
        yt_results = [{"title": r.get("title", ""), "description": r.get("body", "")} for r in yt_ddg]

    # 3. Extract competitor titles
    result.competitor_titles = [
        r["title"] for r in yt_results if r.get("title") and len(r["title"]) > 10
    ][:8]

    # 4. Extract trending angles from titles + snippets
    all_text = []
    for r in ddg_results + yt_results:
        for key in ("title", "body", "description"):
            v = r.get(key, "")
            if v:
                all_text.append(v)

    # Simple keyword extraction for angles
    angle_keywords = []
    combined = " ".join(all_text).lower()
    for phrase in [
        "real-world", "production", "from scratch", "step by step", "beginner",
        "advanced", "best practices", "comparison", "vs", "performance",
        "cost", "scale", "interview", "career", "2025", "2026", "hands-on",
        "python", "sql", "open source", "free", "enterprise",
    ]:
        if phrase in combined:
            angle_keywords.append(phrase)

    result.trending_angles = [
        f"'{kw}' angle is trending for this topic" for kw in angle_keywords[:6]
    ]
    if not result.trending_angles:
        result.trending_angles = [
            "Practical / hands-on implementation focus",
            "Comparison with alternatives",
            "Career and interview relevance",
        ]

    # 5. Extract questions
    result.related_questions = _extract_questions(ddg_results + yt_results)
    if not result.related_questions:
        result.related_questions = [
            f"What is {topic} and why does it matter?",
            f"How does {topic} work under the hood?",
            f"When should I use {topic} vs alternatives?",
            f"How do I get started with {topic} in Python?",
            f"What are the best real-world use cases for {topic}?",
        ]

    # 6. Key facts (pulled from snippets)
    facts = []
    for r in ddg_results[:5]:
        body = r.get("body", "")
        if body and len(body) > 40:
            sentences = [s.strip() for s in body.split(".") if len(s.strip()) > 40]
            facts.extend(sentences[:2])
    result.key_facts = facts[:5] if facts else [
        f"{topic} is increasingly used in production AI/data systems",
        "Companies adopting this technology report significant performance gains",
        "Strong demand in job market for professionals with this skill",
    ]

    # 7. Suggested hook
    result.suggested_hook = (
        f"If you're building data or AI systems and haven't used {topic} yet, "
        f"you're probably doing it the slow way — and costing your team real money. "
        f"In this video I'll show you exactly how to use {topic}, with a real hands-on demo."
    )

    # 8. Title angles
    result.suggested_title_angles = _build_title_angles(topic, result.competitor_titles)

    console.print(f"  [green]✓ Research complete[/green] — "
                  f"{len(result.competitor_titles)} competitor videos, "
                  f"{len(result.related_questions)} questions found")

    return result
