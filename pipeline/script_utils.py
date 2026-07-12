"""
script_utils.py — LLM-driven Short script generator for "Data & AI with Varath".

Turns a single topic string into a complete NARRATIONS list ready to drop
into any Short build script.  Also returns slide type hints, 3 SEO title
options, and a hook-strength score so you can iterate before building.

Usage
-----
    from pipeline.script_utils import generate_short_script

    result = generate_short_script(
        topic      = "3 RAG failures every data engineer makes in production",
        series_id  = "S1",
        episode    = 3,
    )
    print(result.narrations)   # paste into NARRATIONS = [...]
    print(result.word_count)   # must be <= 130
    print(result.hook_score)   # 0.0-1.0 quality signal
    print(result.title_a)      # recommended YouTube title

Philosophy
----------
The prompt enforces Varath\'s voice DNA:
  - Short punchy sentences in the hook (pattern interrupt first)
  - Specific over generic ("500-token chunks" not "suboptimal chunking")
  - Personal framing: "your team", "in production", not "developers often"
  - Word budget: 7 segments × ~17 words = ~119 words / ~57s at +12% TTS rate
  - Each segment maps to exactly one slide (no multi-slide narrations)
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from rich.console import Console

from . import llm_client

console = Console()


# ── Colour palette suggestions per topic mood ─────────────────────────────────
_ACCENT_MAP = {
    "rag":            "#00BCD4",   # teal
    "fine-tun":       "#00BCD4",
    "failure":        "#FF7043",   # deep orange (danger)
    "mistake":        "#FF7043",
    "production":     "#FF7043",
    "context":        "#9C27B0",   # purple
    "prompt":         "#9C27B0",
    "agent":          "#3F51B5",   # indigo
    "airflow":        "#4CAF50",   # green (data pipeline)
    "dbt":            "#009688",   # teal-green
    "spark":          "#FF5722",   # deep orange
    "snowflake":      "#29B5E8",   # snowflake blue
    "data engineer":  "#1E88E5",   # blue
    "llm":            "#AB47BC",   # purple
    "vector":         "#26C6DA",   # cyan
    "embedding":      "#26C6DA",
}

def _suggest_accent(topic: str) -> str:
    tl = topic.lower()
    for kw, color in _ACCENT_MAP.items():
        if kw in tl:
            return color
    return "#00BCD4"   # default teal


# ── Slide type catalogue ──────────────────────────────────────────────────────
SLIDE_TYPES = {
    "hook":       "Pattern-interrupt opener. One provocative statement.",
    "problem":    "The failure / what goes wrong. Real pain.",
    "solution":   "The fix. Concrete and actionable.",
    "comparison": "Side-by-side contrast. A vs B.",
    "numbered":   "N-item list (use for middle slides of 3-failures format).",
    "stat":       "A single powerful number + label + context.",
    "root_cause": "Why the problem exists. Deeper insight.",
    "framework":  "Decision rule or mental model.",
    "examples":   "Real-world scenario cards.",
    "cta":        "Subscribe + link above. One clear ask.",
}


# ── Output dataclass ──────────────────────────────────────────────────────────
@dataclass
class ShortScript:
    topic:       str
    series_id:   str
    episode:     int
    narrations:  list  = field(default_factory=list)   # 7 strings
    slide_types: list  = field(default_factory=list)   # 7 slide type hints
    word_count:  int   = 0
    est_seconds: float = 0.0
    hook_score:  float = 0.0   # 0.0 – 1.0
    title_a:     str   = ""    # recommended title
    title_b:     str   = ""
    title_c:     str   = ""
    accent_color: str  = "#00BCD4"

    @property
    def over_budget(self) -> bool:
        return self.word_count > 130

    def narrations_repr(self) -> str:
        """Return a Python-ready NARRATIONS = [...] block."""
        lines = ["NARRATIONS = ["]
        for i, (nar, st) in enumerate(zip(self.narrations, self.slide_types)):
            lines.append(f"    # Slide {i+1} — {st}")
            lines.append(f"    {repr(nar)},")
            lines.append("")
        lines.append("]")
        return "\n".join(lines)

    def summary(self) -> str:
        hook_label = (
            "STRONG" if self.hook_score >= 0.75 else
            "OK"     if self.hook_score >= 0.50 else
            "WEAK — consider revising"
        )
        budget_label = (
            f"OK ({self.word_count}w / ~{self.est_seconds:.0f}s)"
            if not self.over_budget
            else f"OVER BUDGET ({self.word_count}w — trim {self.word_count - 130}w)"
        )
        return (
            f"Topic:      {self.topic}\n"
            f"Series:     {self.series_id} Episode {self.episode}\n"
            f"Accent:     {self.accent_color}\n"
            f"Hook score: {self.hook_score:.2f} ({hook_label})\n"
            f"Budget:     {budget_label}\n"
            f"Title A:    {self.title_a}\n"
            f"Title B:    {self.title_b}\n"
            f"Title C:    {self.title_c}"
        )


# ── Prompt engineering ────────────────────────────────────────────────────────
_SYSTEM = """
You are the scriptwriter for "Data & AI with Varath" — a YouTube Shorts channel
for senior data and AI engineers.

CHANNEL VOICE DNA (follow exactly):
- Varath sounds like a senior engineer explaining to a peer, not a teacher to a student.
- Hook must create a pattern interrupt. The first sentence must make the viewer stop scrolling.
  Good: "Your RAG chatbot passes every test in dev. In production, it fails."
  Bad:  "Today we are going to talk about RAG failure modes in production."
- Short sentences. 12 words max per sentence in the hook.
- SPECIFIC over generic. Numbers, product names, real scenarios.
  Good: "Fixed 500-token chunks. Tables cut in half."
  Bad:  "Poor chunking strategies reduce answer quality."
- No jargon without payoff. If you say "sidechain compression", give the one-line payoff.
- Each of the 7 segments maps to exactly ONE slide. Never write a segment that spans 2 slides.
- Total word count must be 110-130 words.

SLIDE TYPE GUIDE (pick one per segment):
  hook        — pattern interrupt opener, one provocative setup
  problem     — what goes wrong, real pain the viewer has felt
  solution    — the concrete fix, actionable
  comparison  — side-by-side (A vs B or before/after)
  numbered    — one item in a numbered list (failure #N / tip #N)
  root_cause  — deeper insight: WHY the problem exists
  framework   — decision rule or mental model (use for slide 5 or 6)
  examples    — real-world scenario cards
  stat        — one powerful number with context
  cta         — subscribe + link above (always last)

OUTPUT FORMAT (respond with ONLY this JSON — no markdown wrapper, no explanation):
{
  "narrations": [
    "Segment 1 narration text.",
    "Segment 2 narration text.",
    "Segment 3 narration text.",
    "Segment 4 narration text.",
    "Segment 5 narration text.",
    "Segment 6 narration text.",
    "Segment 7 narration text."
  ],
  "slide_types": ["hook", "numbered", "numbered", "numbered", "root_cause", "framework", "cta"],
  "title_a": "Recommended YouTube title (question hook)",
  "title_b": "Alternative YouTube title (statement hook)",
  "title_c": "SEO keyword title",
  "hook_score": 0.85
}
"""

_USER_TEMPLATE = """
Write a complete YouTube Short script for "Data & AI with Varath".

TOPIC: {topic}
SERIES: {series_id}, Episode {episode}

Requirements:
- Exactly 7 narration segments
- Total 110-130 words across all 7 segments
- Segment 1 must hook the viewer in under 20 words
- Segment 7 must end with "More [topic keyword] on the channel. Link above."
- Use the NARRATIONS format: each segment is one or two short sentences
- Titles must include #shorts at the end
"""


# ── Hook scorer ───────────────────────────────────────────────────────────────
def _score_hook(hook: str) -> float:
    """
    Score the hook narration on pattern-interrupt strength.
    Returns 0.0-1.0. Heuristic, not perfect.
    """
    score = 0.5
    h = hook.lower()

    # Positive signals
    if any(w in h for w in ["fail", "wrong", "mistake", "stop", "never", "always", "secret"]):
        score += 0.15
    if any(h.startswith(p) for p in ["your ", "stop ", "never ", "here\'"]):
        score += 0.10
    if len(hook.split(".")) >= 2:          # at least 2 sentences
        score += 0.10
    if len(hook.split()) <= 25:            # tight word count
        score += 0.05
    # Check for a question or contradiction
    if "?" in hook or " but " in hook or "in production" in h:
        score += 0.10

    # Negative signals
    if "today we" in h or "in this video" in h or "we will" in h:
        score -= 0.30
    if "important" in h or "essential" in h:
        score -= 0.10

    return round(max(0.0, min(1.0, score)), 2)


# ── JSON extractor ────────────────────────────────────────────────────────────
def _parse_response(raw: str, topic: str, series_id: str, episode: int) -> ShortScript:
    """Parse LLM response JSON into a ShortScript."""
    import json

    # Extract JSON from response (may be wrapped in markdown)
    json_match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not json_match:
        raise ValueError(f"LLM returned no JSON.\nRaw response:\n{raw[:500]}")

    data = json.loads(json_match.group())

    narrations  = data.get("narrations", [])
    slide_types = data.get("slide_types", [])
    title_a     = data.get("title_a", "")
    title_b     = data.get("title_b", "")
    title_c     = data.get("title_c", "")
    hook_score  = float(data.get("hook_score", 0.5))

    # Fallback: compute hook score locally
    if narrations:
        hook_score = max(hook_score, _score_hook(narrations[0]))

    # Word count
    all_words = " ".join(narrations).split()
    wc        = len(all_words)
    # Estimated TTS duration at +12% rate (roughly 2.2 words/sec)
    est_sec   = wc / 2.2

    # Pad slide_types if LLM gave fewer than 7
    while len(slide_types) < len(narrations):
        slide_types.append("solution")

    return ShortScript(
        topic        = topic,
        series_id    = series_id,
        episode      = episode,
        narrations   = narrations,
        slide_types  = slide_types,
        word_count   = wc,
        est_seconds  = est_sec,
        hook_score   = hook_score,
        title_a      = title_a,
        title_b      = title_b,
        title_c      = title_c,
        accent_color = _suggest_accent(topic),
    )


# ── Public API ────────────────────────────────────────────────────────────────
def generate_short_script(
    topic:     str,
    series_id: str  = "S1",
    episode:   int  = 1,
    provider:  str | None = None,
    model:     str | None = None,
    temperature: float = 0.75,
) -> ShortScript:
    """
    Generate a complete Short script from a topic string.

    Parameters
    ----------
    topic     : what the Short is about (1-2 sentences is fine)
    series_id : e.g. "S1"
    episode   : episode number within the series
    provider  : LLM provider override (uses LLM_PROVIDER env var if None)
    model     : model override (uses LLM_MODEL env var if None)
    temperature : creativity 0-1 (0.75 = creative but not unhinged)

    Returns
    -------
    ShortScript with .narrations, .word_count, .hook_score, .title_a etc.
    """
    prompt = _USER_TEMPLATE.format(
        topic     = topic,
        series_id = series_id,
        episode   = episode,
    )

    console.print(f"  [dim]Calling LLM for script: {topic[:60]}...[/dim]")
    raw = llm_client.chat(
        prompt      = prompt,
        system      = _SYSTEM,
        max_tokens  = 1200,
        temperature = temperature,
        provider    = provider,
        model       = model,
    )

    result = _parse_response(raw, topic, series_id, episode)

    # Warn if over budget
    if result.over_budget:
        console.print(
            f"  [yellow]⚠ Word budget: {result.word_count}w "
            f"(target 110-130). Consider trimming {result.word_count - 130}w.[/yellow]"
        )
    else:
        console.print(
            f"  [green]OK[/green] Script: {result.word_count}w "
            f"/ ~{result.est_seconds:.0f}s  "
            f"| Hook: {result.hook_score:.2f}"
        )

    return result


# ── CLI ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    topic = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else (
        "3 Airflow scheduling mistakes that corrupt your data warehouse"
    )
    result = generate_short_script(topic, series_id="S1", episode=3)
    print()
    print(result.summary())
    print()
    print(result.narrations_repr())
