"""
script_generator.py — Generates a full micro-skilling video script
using Claude, informed by optional research results.

The prompt is engineered for QUALITY, not just structure.
It includes voice rules, forbidden phrases, and few-shot examples
of what "excellent" looks like so the LLM can't produce generic AI slop.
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


# ─── Voice DNA: what Varath sounds like ──────────────────────────────────────
_VOICE_RULES = """
## Varath's Voice — MANDATORY rules for every sentence

WHAT VARATH SOUNDS LIKE:
- Confident but never arrogant. Like a senior engineer explaining something to a peer.
- Short sentences in the hook. Punchy. One idea per sentence.
- Specific numbers over vague claims: "3 production incidents in one month" not "frequent bugs"
- Personal: uses "I", "we", "my team" — not abstract "developers often..."
- Teaches by contrast: always shows the WRONG WAY first, then the right way
- Uses natural speech bridges: "Here's the thing", "Watch what happens", "Think about it this way", "And that's the key insight"
- Ends explanations with the "so what" — why does this matter RIGHT NOW, today, in their job

FORBIDDEN WORDS AND PHRASES (never use these):
- "delve into", "leverage", "utilize", "in conclusion", "in today's video we will"
- "it's worth noting", "it's important to understand", "as we can see"
- "This is a game-changer", "unlock the power of", "take your skills to the next level"
- ANY sentence starting with "Welcome" or "Today we're going to"
- Passive voice: "X is used by..." → rewrite as "teams use X to..."
- Filler transitions: "Moving on to...", "Let's now discuss...", "Next, we will..."

WHAT MAKES THE HOOK GREAT:
Good hook — starts with pain OR surprise, names a specific number, tells them EXACTLY what they get:
"Your SQL query ran for 8 minutes. Your manager wants it in 30 seconds. I fixed this exact problem last year with one SQL keyword — and I'm going to show you exactly how."

Bad hook — generic setup with no stakes:
"In this video, I'll be explaining SQL window functions, which are a powerful tool that many developers find challenging."

WHAT MAKES THE DEMO GREAT:
- Real business scenario: "Imagine you're building a sales leaderboard for a retail chain..."
- Show the broken/ugly approach first with REAL code, including what goes wrong
- Then show the clean approach — side by side
- Narrate WHILE coding: "So I'm typing SELECT, now I add the OVER clause — watch the difference"
- Include one thing that trips everyone up: "This is where 80% of people get stuck — the frame clause"

WHAT MAKES BUSINESS IMPACT GREAT:
Good: "SQL window functions are on the required skills list for every senior data engineer role paying above $120K. I've been in interviews where this was the question that separated candidates."
Bad: "Learning SQL window functions can improve your career opportunities and make you more valuable to employers."
"""

# ─── The actual prompt factory ────────────────────────────────────────────────
def _build_script_prompt(
    topic: str,
    video_length: int,
    research: Optional[ResearchResult],
) -> str:
    research_block = ""
    if research:
        research_block = f"""
## Research Context — weave these in naturally, don't just list them

Trending angles your audience is searching for:
{chr(10).join(f"  - {a}" for a in research.trending_angles[:4])}

Real questions your audience is already asking:
{chr(10).join(f"  - {q}" for q in research.related_questions[:5])}

What competitors have already covered (be DIFFERENT, not better-of-same):
{chr(10).join(f"  - {t}" for t in research.competitor_titles[:5])}

Specific facts to weave in (these make you credible):
{chr(10).join(f"  - {f}" for f in research.key_facts[:3])}

Suggested hook angle: {research.suggested_hook}
"""

    return f"""You are writing a YouTube video script for the channel "{cfg.CHANNEL_NAME}" ({cfg.CHANNEL_HANDLE}).

## Channel Context
- Niche: {cfg.CHANNEL_NICHE}
- Format: Micro-Skilling — ONE practical skill per video, applied the same day
- Audience: {cfg.TARGET_AUDIENCE}
- Goal: After watching, the viewer can DO something they couldn't do before

{_VOICE_RULES}

{research_block}

## VIDEO TOPIC
{topic}

## TARGET LENGTH
{video_length} minutes (~{video_length * 140} words at speaking pace)

---

## SCRIPT STRUCTURE — follow exactly, including ## headers

### ## HOOK (0–30 seconds, ~60–80 words)
- Start with a SPECIFIC PAIN or a SURPRISING NUMBER. Not a welcome.
- One sentence that names the exact problem. Then why it matters NOW. Then the promise.
- The viewer should think: "That's exactly what I'm dealing with."
- Do NOT use: "Welcome", "In today's video", "Today we'll learn"

### ## CONCEPT (1–3 minutes, ~180–260 words)
- Explain the core mechanism clearly. Use ONE analogy the audience will recognise.
- Include [SCREEN: show X] for every visual. Be specific — "show a before/after diagram of GROUP BY vs OVER()", not "show a diagram"
- Teach by contrast: what does this replace? What was the OLD painful way?
- End with the "aha" sentence — the single insight that makes everything click

### ## DEMO (~{video_length - 4} minutes, the heart of the video)
- Use the EXACT tool/technology named in the topic. No generic alternatives.
- Topics about Microsoft Fabric: real Fabric UI steps — Lakehouse, Dataflow Gen2, PySpark notebook, Semantic Model
- Topics about SQL: real SQL with business scenario — sales, inventory, customers, not toy data
- Topics about Python libraries: real code with a real dataset and real output
- Structure: "Here's the PROBLEM we're solving" → broken/ugly approach → the better way → result
- Include [SCREEN: X] for every screen switch
- WRITE OUT every line of code that appears on screen
- Narrate what you're typing AND WHY — not just what
- Include at least one "gotcha": the thing that trips most people up

### ## BUSINESS IMPACT (1–2 minutes, ~150–200 words)
- Frame as SKILL VALUE FOR THE LEARNER, not product features
- Give ONE career outcome with a real number: salary range, time saved, job posting data
- Give ONE team/company outcome: "When you bring this to your team..."
- Give ONE story or example: "I was in an interview/code review/production incident..."
- End with: "That's what this skill does for your career."

### ## CTA (30 seconds, ~60 words)
- Three beats only: like → next video tease → subscribe reason
- The next video tease must be SPECIFIC: name the topic and the key thing they'll learn
- Subscribe reason must be specific: "I post every Tuesday, and every video is ONE skill you can use that week"
- Do NOT say "smash the like button" or "hit the bell icon"

---

## ADDITIONAL REQUIREMENTS
- Write in first person as Varath
- Every code snippet shown on screen must be written out in full in the script
- At the very top, before the script, output exactly 5 title options:

TITLES:
1. [Outcome + Number]: e.g. "5 SQL Window Functions That Replaced 200 Lines of Python"
2. [Before/After Comparison]: e.g. "Stop Using GROUP BY for This — Use Window Functions Instead"  
3. [Specific Skill + Time]: e.g. "SQL Window Functions in 12 Minutes (With Real Business Examples)"
4. [Career Hook]: e.g. "The SQL Skill That Gets You to Senior in Half the Time"
5. [Curiosity]: e.g. "Why Your SQL Queries Are 10x Slower Than They Need to Be"

Now write the complete, detailed script. Be specific. Be Varath. Make this the best video on this topic on YouTube."""


# ─── Generation logic ─────────────────────────────────────────────────────────
def generate_script(
    topic: str,
    research: Optional[ResearchResult] = None,
    video_length: Optional[int] = None,
) -> ScriptResult:
    video_length = video_length or cfg.DEFAULT_VIDEO_LENGTH
    result = ScriptResult(topic=topic, video_length=video_length)

    console.print(f"\n[bold cyan]Writing script:[/bold cyan] {topic} ({video_length} min)")

    prompt = _build_script_prompt(topic, video_length, research)
    console.print(f"  [dim]-> {llm_client.get_provider()} / {llm_client.get_model()}[/dim]")

    raw = llm_client.chat(prompt, max_tokens=6000, temperature=0.65)
    result.full_script = raw
    result.estimated_word_count = len(raw.split())

    # Extract titles
    title_match = re.search(r"TITLES?:\s*\n((?:\d+\..+\n?){1,5})", raw, re.IGNORECASE)
    if title_match:
        result.title_options = [
            re.sub(r"^\d+\.\s*", "", line).strip()
            for line in title_match.group(1).strip().split("\n")
            if line.strip()
        ]
    if not result.title_options and research:
        result.title_options = research.suggested_title_angles[:5]

    # Extract hook
    hook_match = re.search(r"##\s*HOOK.*?\n([\s\S]*?)(?=##\s*CONCEPT|$)", raw, re.IGNORECASE)
    if hook_match:
        result.hook = hook_match.group(1).strip()[:500]

    # Extract sections
    section_pattern = re.compile(
        r"##\s*(HOOK|CONCEPT|DEMO|BUSINESS IMPACT|CTA)([\s\S]*?)(?=##\s*(?:HOOK|CONCEPT|DEMO|BUSINESS IMPACT|CTA)|$)",
        re.IGNORECASE,
    )
    for m in section_pattern.finditer(raw):
        result.sections[m.group(1).strip().upper()] = m.group(2).strip()

    console.print(
        f"  [green]OK Script done[/green] — {result.estimated_word_count} words, "
        f"{len(result.sections)} sections, {len(result.title_options)} titles"
    )
    return result
