"""
script_generator.py — Generates a full micro-skilling video script
using the Anthropic Claude API, informed by research results.

Output structure (Micro-Skilling Formula):
  1. Hook         (0–30 sec)
  2. Concept      (1–3 min)  — visual description included
  3. Demo         (3–10 min) — code/tool walkthrough
  4. Business Impact (1–2 min)
  5. CTA          (30 sec)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from rich.console import Console
from . import llm_client

from .config import cfg
from .research import ResearchResult

console = Console()


@dataclass
class ScriptResult:
    topic: str
    video_length: int
    title_options: list[str] = field(default_factory=list)
    full_script: str = ""
    hook: str = ""
    sections: dict[str, str] = field(default_factory=dict)
    estimated_word_count: int = 0

    def to_text(self) -> str:
        lines = [
            f"VIDEO SCRIPT — {self.topic}",
            f"Target length: {self.video_length} minutes",
            "=" * 60,
            "",
            "TITLE OPTIONS:",
            *[f"  {i+1}. {t}" for i, t in enumerate(self.title_options)],
            "",
            "=" * 60,
            "FULL SCRIPT",
            "=" * 60,
            "",
            self.full_script,
        ]
        return "\n".join(lines)


def _build_script_prompt(
    topic: str,
    video_length: int,
    research: Optional[ResearchResult],
) -> str:
    research_block = ""
    if research:
        research_block = f"""
## Research Context (use this to make the script more relevant and differentiated)

Trending angles for this topic:
{chr(10).join(f"  - {a}" for a in research.trending_angles[:4])}

Questions the audience is already asking:
{chr(10).join(f"  - {q}" for q in research.related_questions[:5])}

Competitor videos on this topic (avoid copying, but be aware of what's already out there):
{chr(10).join(f"  - {t}" for t in research.competitor_titles[:5])}

Key facts to weave in:
{chr(10).join(f"  - {f}" for f in research.key_facts[:3])}

Suggested hook: {research.suggested_hook}
"""

    return f"""You are writing a YouTube video script for the channel "{cfg.CHANNEL_NAME}" ({cfg.CHANNEL_HANDLE}).

## Channel Context
- Niche: {cfg.CHANNEL_NICHE}
- Theme: Micro-Skilling — each video teaches ONE skill a professional can apply the same day
- Target audience: {cfg.TARGET_AUDIENCE}
- Tone: Confident, practical, conversational. No jargon without explanation. Like a smart colleague explaining something over coffee.

## Video Topic
{topic}

## Target Length
{video_length} minutes (~{video_length * 140} words at speaking pace)

{research_block}

## Script Structure (MANDATORY — follow exactly)

Write the complete script using this micro-skilling formula. Include [SCREEN DIRECTION] notes in square brackets throughout so Varath knows exactly what to show on screen.

---

### SECTION 1: HOOK (0–30 seconds)
Start with the pain or a surprising stat/fact. Do NOT start with "Welcome" or "In today's video".
Format: Bold opening statement → why this matters → what the viewer will walk away with.

### SECTION 2: CONCEPT EXPLAINED (1–3 minutes)
Explain the core idea clearly. Describe visuals with [SCREEN DIRECTION: show diagram of X] notes.
Use an analogy the audience will recognise. Keep it tight — one concept, no tangents.

### SECTION 3: HANDS-ON DEMO (3–{video_length - 3} minutes)
Walk through real code or a real tool. Use Python / SQL / the relevant tool.
Include [SCREEN DIRECTION: open terminal / switch to VS Code / show output] notes.
Show a realistic example — not a toy dataset. Explain what's happening line by line.

### SECTION 4: BUSINESS IMPACT (1–2 minutes)
Answer: "So what? Why does this matter to my career / my company?"
Give a concrete ROI: time saved, cost reduced, accuracy improved, or job market demand.
Optional: name a real company or use case (e.g. Netflix, Airbnb, a fintech startup).

### SECTION 5: CALL TO ACTION (30 seconds)
Natural, not salesy. Three beats:
1. Ask them to like if this saved them time
2. Tell them what the NEXT video will cover (tease it specifically)
3. Ask them to subscribe with a specific reason why

---

## Additional Requirements
- Add clear section headers in the script (e.g. ## HOOK, ## CONCEPT, ## DEMO, ## BUSINESS IMPACT, ## CTA)
- Every code snippet shown on screen should also be written out in the script
- Include at least 3 [SCREEN DIRECTION] notes per section
- The script should feel like Varath is talking — first person, personal examples where possible
- At the very top of your response, before the script, output exactly 5 title options using these formulas:
  TITLES:
  1. [Number] + [Outcome]: ...
  2. [Comparison]: ...
  3. [How/Why + Stakes]: ...
  4. [Beginner Hook]: ...
  5. [Curiosity/Surprise]: ...

Now write the complete script:"""


def generate_script(
    topic: str,
    research: Optional[ResearchResult] = None,
    video_length: Optional[int] = None,
) -> ScriptResult:
    """
    Generate a full video script for the given topic using Claude.

    Args:
        topic: The video topic string
        research: Optional ResearchResult from research.py
        video_length: Target video length in minutes

    Returns:
        ScriptResult with full script, sections, and title options
    """
    video_length = video_length or cfg.DEFAULT_VIDEO_LENGTH
    result = ScriptResult(topic=topic, video_length=video_length)

    console.print(f"\n[bold cyan]✍️  Generating script:[/bold cyan] {topic} ({video_length} min)")

    prompt = _build_script_prompt(topic, video_length, research)

    console.print(f"  [dim]→ Calling {llm_client.get_provider()} ({llm_client.get_model()})...[/dim]")

    raw = llm_client.chat(prompt, max_tokens=4096, temperature=0.7)
    result.full_script = raw
    result.estimated_word_count = len(raw.split())

    # Extract title options from the top of the response
    title_match = re.search(r"TITLES?:\s*\n((?:\d+\..+\n?){1,5})", raw, re.IGNORECASE)
    if title_match:
        titles_block = title_match.group(1)
        result.title_options = [
            re.sub(r"^\d+\.\s*", "", line).strip()
            for line in titles_block.strip().split("\n")
            if line.strip()
        ]

    # Fall back to research angles if no titles found
    if not result.title_options and research:
        result.title_options = research.suggested_title_angles[:5]

    # Extract hook
    hook_match = re.search(r"##\s*HOOK.*?\n([\s\S]*?)(?=##\s*CONCEPT|$)", raw, re.IGNORECASE)
    if hook_match:
        result.hook = hook_match.group(1).strip()[:500]

    # Split into sections
    section_pattern = re.compile(
        r"##\s*(HOOK|CONCEPT|DEMO|BUSINESS IMPACT|CTA)([\s\S]*?)(?=##\s*(HOOK|CONCEPT|DEMO|BUSINESS IMPACT|CTA)|$)",
        re.IGNORECASE,
    )
    for m in section_pattern.finditer(raw):
        section_name = m.group(1).strip().upper()
        section_text = m.group(2).strip()
        result.sections[section_name] = section_text

    console.print(
        f"  [green]✓ Script generated[/green] — "
        f"{result.estimated_word_count} words, "
        f"{len(result.sections)} sections, "
        f"{len(result.title_options)} title options"
    )

    return result
