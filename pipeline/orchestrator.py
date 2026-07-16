"""
orchestrator.py — Full Agent Pipeline Orchestrator

Every video build goes through this. Topic in → MP4 out.

Flow
----
    Agent 1 (Research)     →  finds trending topics around your subject
         ↓
    Agent 2 (Script)       →  generates 7 narrations from top topic
         ↓
    Agent 3 (QA)           →  validates script; HARD FAIL blocks everything
         ↓
    Agent 4 (SlideLayout)  →  LLM converts narrations → slide structures (any topic)
         OR load a pre-built slide script if --slide-script is given
         ↓
    Step 5  (TTS)          →  per-slide MP3 + combined.mp3
         ↓
    Step 6  (Remotion)     →  slide_data.json with real frame timing
         ↓
    Step 7  (Render)       →  npx remotion render → final MP4

Usage
-----
    # Any topic — fully automatic (no slide script needed)
    python -m pipeline.orchestrator --topic "Power BI vs Excel" --series PowerBI --episode 1

    # Research picks topic for you
    python -m pipeline.orchestrator --series PowerBI --episode 1

    # Use a hand-crafted slide script (S2 style)
    python -m pipeline.orchestrator --slide-script short_ai_agents.py

    # Dry run (no slides / video)
    python -m pipeline.orchestrator --topic "Power BI Filters" --dry-run

Available series: S2, PowerBI, Python, DataEng, MLOps
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule

console = Console()

PIPELINE_ROOT = Path(__file__).parent.parent
REMOTION_DIR  = PIPELINE_ROOT / "remotion"


# ─────────────────────────────────────────────────────────────────────────────
# Result wrapper
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class PipelineResult:
    topic:          str
    narrations:     list
    qa_passed:      bool
    qa_score:       int
    qa_word_count:  int
    slides_built:   list
    run_at:         str
    error:          str = ""
    video_path:     str = ""

    def summary(self) -> str:
        lines = [
            f"Topic     : {self.topic}",
            f"QA        : {'PASS' if self.qa_passed else 'FAIL'}  "
            f"Score {self.qa_score}/10  Words {self.qa_word_count}/170",
            f"Slides    : {len(self.slides_built)} built",
        ]
        if self.video_path:
            lines.append(f"Video     : {self.video_path}")
        if self.error:
            lines.append(f"Error     : {self.error}")
        return "\n".join(lines)

    def save(self, path: Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "run_at":        self.run_at,
            "topic":         self.topic,
            "narrations":    self.narrations,
            "qa_passed":     self.qa_passed,
            "qa_score":      self.qa_score,
            "qa_word_count": self.qa_word_count,
            "slides_built":  [str(p) for p in self.slides_built],
            "video_path":    self.video_path,
            "error":         self.error,
        }
        path.write_text(json.dumps(data, indent=2))


# ─────────────────────────────────────────────────────────────────────────────
# Orchestrator
# ─────────────────────────────────────────────────────────────────────────────

class Orchestrator:
    """
    Full pipeline: Research → Script → QA → Slides → TTS → Remotion MP4.

    When slide_script is None (default), SlideLayoutAgent auto-generates
    slide structures from narrations using LLM — works for any topic.

    When slide_script is provided, it loads the pre-built layout from that file
    (legacy mode for hand-crafted S2 videos).
    """

    def __init__(
        self,
        topic:        Optional[str] = None,
        slide_script: Optional[str] = None,
        series:       str  = "default",
        episode:      int  = 1,
        channel:      str  = "Data & AI with Varath",
        dry_run:      bool = False,
        slides_only:  bool = False,
        qa_skip:      bool = False,
        interactive:  bool = False,
    ):
        self.topic        = topic
        self.slide_script = slide_script   # None = use SlideLayoutAgent
        self.series       = series
        self.episode      = episode
        self.channel      = channel
        self.dry_run      = dry_run
        self.slides_only  = slides_only
        self.qa_skip      = qa_skip
        self.interactive  = interactive

    # ── Public ────────────────────────────────────────────────────────────────

    def run(self) -> PipelineResult:
        run_at = datetime.now().isoformat(timespec="seconds")
        mode   = "pre-built script" if self.slide_script else "auto-layout (any topic)"
        console.print(Panel(
            f"[bold]YouTube Shorts — Full Agent Pipeline[/bold]\n"
            f"[dim]Series: {self.series}  Episode: {self.episode}  Mode: {mode}[/dim]\n"
            f"[dim]Research → Script → QA → Slides → TTS → Remotion MP4[/dim]",
            border_style="bright_cyan",
        ))

        narrations: list[str] = []
        topic = self.topic or ""

        try:
            # ── Step 1: Research ──────────────────────────────────────────────
            if not topic:
                console.print(Rule("[bold yellow]Step 1  Agent 1 — Research[/bold yellow]"))
                topic, research_context = self._run_research()
                console.print(f"  [green]Top topic:[/green] {topic}")
            else:
                console.print(Rule("[bold yellow]Step 1  Topic supplied — skipping research[/bold yellow]"))
                research_context = f"Topic: {topic}"
                console.print(f"  [dim]Using: {topic}[/dim]")

            # ── Step 2: Script ────────────────────────────────────────────────
            console.print(Rule("[bold yellow]Step 2  Agent 2 — Script Generation[/bold yellow]"))
            narrations = self._run_script(topic, research_context)
            narrations = self._review_script(topic, narrations, research_context)

            # ── Step 3: QA Gate ───────────────────────────────────────────────
            console.print(Rule("[bold yellow]Step 3  Agent 3 — QA Gate[/bold yellow]"))
            qa_report = self._run_qa(topic, narrations)

            if not qa_report.passed and self.qa_skip:
                console.print(f"  [bold yellow]QA FAILED — continuing anyway (--qa-skip)[/bold yellow]")
            elif not qa_report.passed:
                console.print(f"  [bold red]QA FAILED — pipeline stopped.[/bold red]")
                return PipelineResult(
                    topic=topic, narrations=narrations, qa_passed=False,
                    qa_score=qa_report.overall_score,
                    qa_word_count=qa_report.word_count,
                    slides_built=[], run_at=run_at,
                    error="QA gate failed — revise script before building slides",
                )

            console.print(
                f"  [bold green]QA PASSED[/bold green]  "
                f"Score {qa_report.overall_score}/10  "
                f"Hook {qa_report.hook_score}/10  "
                f"Words {qa_report.word_count}/170"
            )

            if self.dry_run:
                console.print(Rule("[bold yellow]Steps 4-7  SKIPPED (dry-run)[/bold yellow]"))
                return PipelineResult(
                    topic=topic, narrations=narrations, qa_passed=True,
                    qa_score=qa_report.overall_score,
                    qa_word_count=qa_report.word_count,
                    slides_built=[], run_at=run_at,
                )

            # ── Step 4: Slide Layout ──────────────────────────────────────────
            console.print(Rule("[bold yellow]Step 4  Agent 4 — Slide Layout[/bold yellow]"))
            slide_data_dict, png_slides = self._run_slide_layout(topic, narrations)

            # ── Step 5: TTS ───────────────────────────────────────────────────
            video_path: Optional[Path] = None
            if not self.slides_only:
                console.print(Rule("[bold yellow]Step 5  TTS — Generating narration audio[/bold yellow]"))
                tts_paths, durations = self._run_tts_pipeline(narrations)

                # ── Step 6: Remotion JSON export ──────────────────────────────
                console.print(Rule("[bold yellow]Step 6  Remotion — Exporting slide_data.json[/bold yellow]"))
                json_path = self._write_remotion_json(slide_data_dict, narrations, durations)

                # ── Step 7: Remotion render ───────────────────────────────────
                console.print(Rule("[bold yellow]Step 7  Remotion — Rendering MP4[/bold yellow]"))
                try:
                    video_path = self._run_remotion_render(json_path, topic)
                    if video_path and Path(video_path).exists():
                        console.print(f"  [bold green]Video ready:[/bold green] {video_path}")
                except Exception as ve:
                    import traceback
                    console.print(f"  [yellow]Render error: {ve}[/yellow]")
                    console.print(traceback.format_exc())

            # ── Step 8: YouTube metadata & SEO ────────────────────────────────
            console.print(Rule("[bold yellow]Step 8  YouTube Metadata & SEO[/bold yellow]"))
            try:
                from .youtube_metadata import YouTubeMetadataGenerator
                meta_dir = PIPELINE_ROOT / "output" / f"{self.series}_E{self.episode}"
                meta_path = YouTubeMetadataGenerator(
                    series=self.series,
                    episode=self.episode,
                    channel=self.channel,
                ).generate(topic, narrations, meta_dir)
                console.print(f"  [green]Upload sheet:[/green] {meta_path}")
            except Exception as me:
                console.print(f"  [yellow]Metadata generation skipped: {me}[/yellow]")

            result = PipelineResult(
                topic=topic, narrations=narrations, qa_passed=True,
                qa_score=qa_report.overall_score,
                qa_word_count=qa_report.word_count,
                slides_built=png_slides,
                video_path=str(video_path) if video_path else "",
                run_at=run_at,
            )
            result.save(PIPELINE_ROOT / "output" / "pipeline_run.json")
            console.print(Panel(result.summary(),
                                title="[bold green]Pipeline Complete[/bold green]",
                                border_style="green"))
            return result

        except Exception as e:
            import traceback
            console.print(f"[red]Pipeline error: {e}[/red]")
            console.print(traceback.format_exc())
            return PipelineResult(
                topic=topic or "unknown", narrations=narrations,
                qa_passed=False, qa_score=0, qa_word_count=0,
                slides_built=[], run_at=run_at, error=str(e),
            )

    # ── Step implementations ──────────────────────────────────────────────────

    def _run_research(self) -> tuple:
        """Returns (topic_title, ResearchResult) — ResearchResult matches script_generator's type."""
        from .research_agent import ResearchAgent
        from .research import ResearchResult as ScriptResearch
        agent  = ResearchAgent()
        result = agent.run()
        top    = result.top_topic()
        if not top:
            raise RuntimeError("Research agent returned no topics")
        # Map research_agent.TopicIdea → research.ResearchResult (what generate_script expects)
        script_research = ScriptResearch(
            topic            = top.title,
            trending_angles  = top.keywords[:4],
            related_questions= [f"What is {top.title}?", f"How does {top.title} work?",
                                 f"When to use {top.title}?"],
            competitor_titles= [],
            key_facts        = top.evidence[:3],
            suggested_hook   = top.hook_angle,
        )
        return top.title, script_research

    def _run_script(self, topic: str, research_context) -> list:
        """
        Generate exactly 7 Shorts-optimised narrations (140-165 words total).
        At +5% TTS rate (155 WPM), 155 words ≈ 60 seconds.
        Uses a direct LLM call with a Shorts-specific prompt instead of the
        long-form script_generator, which targets 60-minute videos.
        """
        import re as _re
        from .llm_client import chat

        # Build research hint if available
        if hasattr(research_context, "suggested_hook") and research_context.suggested_hook:
            hook_hint = f"Hook angle: {research_context.suggested_hook}"
            angles    = "\n".join(
                f"- {a}" for a in (research_context.trending_angles or [])[:3]
            )
            context_block = f"{hook_hint}\nTrending angles:\n{angles}"
        else:
            context_block = ""

        prompt = f"""You are Agent 2 — Shorts Script Writer for the YouTube channel "Data & AI with Varath".
Your goal: write a 60-second script that makes someone STOP scrolling, watch to the end, and follow.

Topic: {topic}
{context_block}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SLIDE 1 — HOOK (20–25 words, CRITICAL)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
The hook decides if the viewer stays. It MUST create tension or curiosity that only the rest
of the video resolves. Use EXACTLY ONE of these proven formulas:

  COUNTER-INTUITIVE  — "The most popular way to [do X] is actually [bad outcome]. Here is why."
  PAIN POINT         — "Your [tool/code/report] [bad symptom] because of this one mistake."
  CURIOSITY GAP      — "Here is what nobody tells you about [topic]. Most people never find this."
  DIRECT CHALLENGE   — "If you are still [doing old way], stop. There is a much faster approach."
  NUMBERS            — "[N] [topic] tricks that [specific desirable outcome] in under a minute."
  SOCIAL PROOF FLIP  — "Senior [role] professionals never [common thing]. Here is what they do instead."

Hook MUST:
  ✓ Name the SPECIFIC topic (not "this tool" — say Power BI, DAX, Python, etc.)
  ✓ Create a knowledge gap the viewer NEEDS to fill
  ✓ Be 20–25 words (enough to land the tension, not enough to resolve it)
  ✗ NOT start with "I"
  ✗ NOT be generic ("Power BI is amazing", "Data is important" — these FAIL)
  ✗ NO statistics or percentages (they fail fact-checking)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SLIDES 2–5 — BODY (20–25 words each)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Each slide delivers ONE concrete, actionable insight. Think: "what would a senior expert do
differently here that a beginner doesn't know?" Teach that.
  ✓ Specific — name the feature, function, pattern, or technique
  ✓ Useful — viewer can apply it this week
  ✗ No filler ("In this video", "Today we'll", "As we can see")

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SLIDE 6 — CONTRAST (20–25 words)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Old way vs new way. Make the difference concrete and dramatic.
  Format: "Old way: [specific painful thing]. New way: [specific better thing]. [outcome]."

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SLIDE 7 — CTA (15–18 words)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
One specific action the viewer can do TODAY. End with "Follow for more."
  Format: "Try [specific thing] on your next [project/query/report]. You will [outcome]. Follow for more."

WORD COUNT: 140–165 words TOTAL. TTS runs at ~155 WPM — 155 words = exactly 60 seconds. Do not go below 140.
FORMAT RULES: No markdown. Plain text only. No emojis.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
EXAMPLE (SQL Window Functions — do NOT copy, just learn the style):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Most SQL developers use GROUP BY for every aggregation. Window functions do the same job without collapsing your rows. Here is why that matters.
2. A window function runs a calculation across a set of rows related to the current row. The rows stay visible. Your result appears alongside them.
3. ROW_NUMBER assigns a unique rank per row. RANK allows ties. DENSE_RANK removes gaps after ties. Pick the right one for your use case.
4. Running totals, moving averages, and lag comparisons all become one-liners with window functions. No self-joins. No subqueries. Just clean SQL.
5. Most teams still use correlated subqueries for these patterns. Window functions run faster and are easier to read and maintain.
6. Old way: three nested subqueries to get the previous month value. New way: LAG function, one line, done in seconds.
7. Add one window function to your next query this week. You will never go back. Follow for more SQL tips.

Now write 7 narrations for: {topic}

Return ONLY 7 numbered lines, no headers, no explanation:
1.
2.
3.
4.
5.
6.
7."""

        console.print(f"  [dim]-> {__import__('pipeline.llm_client', fromlist=['get_provider']).get_provider()} / {__import__('pipeline.llm_client', fromlist=['get_model']).get_model()}[/dim]")
        raw = chat(prompt, temperature=0.6, max_tokens=800)

        # Strip markdown formatting the LLM sometimes adds
        raw_clean = _re.sub(r"\*\*(.+?)\*\*", r"\1", raw)
        raw_clean = _re.sub(r"_(.+?)_", r"\1", raw_clean)

        narrations = []
        for line in raw_clean.strip().split("\n"):
            m = _re.match(r"^\d+[\.\)]\s*(.+)", line.strip())
            if m:
                text = m.group(1).strip()
                if len(text) > 10:   # skip accidental empty numbered lines
                    narrations.append(text)

        if len(narrations) < 5:
            raise RuntimeError(
                f"Shorts script returned only {len(narrations)} narrations. "
                f"LLM response:\n{raw[:400]}"
            )
        return narrations[:7]

    def _review_script(self, topic: str, narrations: list, research_context) -> list:
        """
        Show generated narrations and optionally loop for human feedback.

        Auto mode (--interactive not set):
          - Prints narrations in full and continues immediately.

        Interactive mode (--interactive):
          - Displays narrations with word counts.
          - Prompts: approve / give feedback / edit a slide / quit.
          - On feedback: calls LLM again with the feedback baked into the prompt.
          - Loops up to MAX_REVISIONS times until approved or user quits.
        """
        MAX_REVISIONS = 5

        def _print_script(narrations: list):
            from rich.panel import Panel
            from rich.text  import Text

            total = sum(len(n.split()) for n in narrations)
            est_s = round(total / 155 * 60)   # 155 WPM at +5% rate

            body = Text()
            labels = ["HOOK", "    ", "    ", "    ", "    ", "CTRST", "CTA "]
            for i, n in enumerate(narrations, 1):
                wc    = len(n.split())
                label = labels[i - 1] if i <= len(labels) else "    "
                # colour-coded: hook=cyan, cta=green, body=white, contrast=yellow
                if i == 1:
                    nc = "bold cyan"
                elif i == 7:
                    nc = "bold green"
                elif i == 6:
                    nc = "bold yellow"
                else:
                    nc = "white"
                body.append(f"S{i} ", style="bold yellow")
                body.append(f"[{label}] ", style="dim")
                body.append(f"({wc}w)  ", style="dim")
                body.append(n, style=nc)
                body.append("\n")
                if i < len(narrations):
                    body.append("\n")

            console.print(Panel(
                body,
                title=f"[bold cyan]Generated Script — {total} words (~{est_s}s)[/bold cyan]",
                border_style="cyan",
                padding=(1, 2),
            ))

        _print_script(narrations)

        if not self.interactive:
            return narrations

        # ── Interactive review loop ───────────────────────────────────────────
        from .llm_client import chat
        import re as _re

        for revision in range(MAX_REVISIONS):
            from rich.rule import Rule
            console.print(Rule(
                "[bold green]Script Review[/bold green]  "
                "[dim]y=approve  e<N>=edit slide  feedback=regenerate  q=quit[/dim]",
                style="green",
            ))
            try:
                raw_input = input("  > ").strip()
            except (EOFError, KeyboardInterrupt):
                console.print("\n  [yellow]Review skipped — using current script.[/yellow]")
                return narrations

            # Approve
            if raw_input.lower() in ("y", "yes", "ok", "approve", ""):
                console.print("  [bold green]Script approved. Continuing...[/bold green]\n")
                return narrations

            # Quit
            if raw_input.lower() in ("q", "quit", "exit"):
                console.print("  [bold red]Pipeline cancelled by user.[/bold red]")
                raise SystemExit(0)

            # Edit a single slide inline: e2, e3, etc.
            m = _re.match(r"^e(\d)$", raw_input.lower())
            if m:
                idx = int(m.group(1)) - 1
                if 0 <= idx < len(narrations):
                    console.print(f"  [dim]Current S{idx+1}:[/dim] {narrations[idx]}")
                    try:
                        new_text = input(f"  New S{idx+1}: ").strip()
                    except (EOFError, KeyboardInterrupt):
                        new_text = ""
                    if new_text:
                        narrations[idx] = new_text
                        console.print(f"  [green]S{idx+1} updated.[/green]")
                    _print_script(narrations)
                    continue
                else:
                    console.print(f"  [yellow]Invalid slide number. Use e1–e7.[/yellow]")
                    continue

            # Feedback → regenerate with LLM
            feedback = raw_input
            console.print(f"\n  [cyan]Regenerating with feedback: '{feedback}'...[/cyan]")

            current = "\n".join(f"{i+1}. {n}" for i, n in enumerate(narrations))
            prompt = f"""You are Agent 2 — Shorts Script Writer for "Data & AI with Varath".

Topic: {topic}

Current script (revision {revision+1}):
{current}

Creator feedback:
{feedback}

INSTRUCTIONS:
- Apply the feedback to improve the script.
- Keep narrations that are already good; only change what the feedback targets.
- Return EXACTLY 7 numbered narrations.

WORD COUNT: 140–165 words total. Slide 1: 20–25w. Slides 2–5: 20–25w each. Slide 6: 20–25w. Slide 7: 15–18w.

HOOK RULES (Slide 1):
- Must create tension or curiosity using one of: counter-intuitive claim, pain point, curiosity gap, direct challenge, numbers, or social proof flip.
- Must name the specific tool/topic. Must NOT start with "I". NO stats or percentages.

QUALITY RULES:
- Be SPECIFIC to {topic}. Generic lines ("Data is important") FAIL.
- NO statistics or percentages — they fail fact-checking.
- No markdown. Plain text only.
- Slide 6: "Old way: [x]. New way: [y]." format.
- Slide 7: End with "Follow for more."

Return ONLY 7 numbered lines:
1.
2.
3.
4.
5.
6.
7."""
            raw = chat(prompt, temperature=0.5, max_tokens=800)
            raw_clean = _re.sub(r"\*\*(.+?)\*\*", r"\1", raw)
            raw_clean = _re.sub(r"_(.+?)_", r"\1", raw_clean)

            new_narrations = []
            for line in raw_clean.strip().split("\n"):
                match = _re.match(r"^\d+[\.\)]\s*(.+)", line.strip())
                if match:
                    text = match.group(1).strip()
                    if len(text) > 10:
                        new_narrations.append(text)

            if len(new_narrations) >= 5:
                narrations = new_narrations[:7]
                _print_script(narrations)
            else:
                console.print("  [yellow]Regeneration returned too few narrations — keeping current script.[/yellow]")

        console.print(f"  [yellow]Max revisions ({MAX_REVISIONS}) reached — using current script.[/yellow]")
        return narrations

    def _run_qa(self, topic: str, narrations: list):
        from .qa_agent import QAAgent, ScriptInput
        return QAAgent().run(ScriptInput(title=topic, narrations=narrations))

    def _run_slide_layout(self, topic: str, narrations: list) -> tuple:
        """
        Returns (slide_data_dict, png_slides_list).

        If --slide-script provided: imports the pre-built script, calls build_slides()
        for PNGs and export_remotion_json() for the data dict.

        Otherwise: calls SlideLayoutAgent to auto-generate from narrations (any topic).
        """
        if self.slide_script:
            # Legacy mode — hand-crafted slide script
            console.print(f"  [dim]Using pre-built script: {self.slide_script}[/dim]")
            mod = self._import_module(self.slide_script, "_slide_mod")

            png_slides: list = []
            if hasattr(mod, "build_slides"):
                result = mod.build_slides()
                png_slides = [Path(p) for p in result if p is not None]
                console.print(f"  [green]{len(png_slides)} PNG slides built[/green]")

            if hasattr(mod, "export_remotion_json"):
                json_path = Path(mod.export_remotion_json(audio_path="audio/combined.mp3"))
                slide_data_dict = json.loads(json_path.read_text())
            else:
                raise RuntimeError(f"{self.slide_script} missing export_remotion_json()")

            return slide_data_dict, png_slides

        else:
            # Auto-layout mode — works for any topic
            from .slide_layout_agent import SlideLayoutAgent
            agent = SlideLayoutAgent(
                series=self.series, episode=self.episode, channel=self.channel,
            )
            slide_data_dict = agent.run(topic, narrations)
            console.print(f"  [green]Auto-layout complete[/green]")
            return slide_data_dict, []   # no PNG slides in auto mode

    def _run_tts_pipeline(self, narrations: list) -> tuple:
        """Generate per-slide MP3 files and combine into combined.mp3."""
        from .tts_utils import generate_tts
        from .utils import ffmpeg

        audio_dir = REMOTION_DIR / "public" / "audio"
        audio_dir.mkdir(parents=True, exist_ok=True)

        paths: list     = []
        durations: list = []

        for i, narration in enumerate(narrations, 1):
            mp3_path = audio_dir / f"s{i}.mp3"
            console.print(f"  [cyan]TTS slide {i}/{len(narrations)}…[/cyan]")
            dur, _ = generate_tts(narration, mp3_path)
            paths.append(mp3_path)
            durations.append(dur)
            console.print(f"  [dim]  s{i}.mp3 — {dur:.1f}s[/dim]")

        combined  = audio_dir / "combined.mp3"
        list_file = audio_dir / "concat_list.txt"
        list_file.write_text(
            "\n".join(f"file '{p.name}'" for p in paths), encoding="utf-8"
        )
        subprocess.run(
            [ffmpeg(), "-y", "-f", "concat", "-safe", "0",
             "-i", str(list_file), "-c", "copy", str(combined)],
            cwd=str(audio_dir), capture_output=True, check=True,
        )
        list_file.unlink(missing_ok=True)

        total = sum(durations)
        console.print(f"  [bold green]combined.mp3 ready — {total:.1f}s total[/bold green]")
        return paths, durations

    def _write_remotion_json(self, slide_data_dict: dict,
                              narrations: list, durations: list) -> Path:
        """
        Patch frame timing using real TTS durations, then write slide_data.json.
        Returns path to the written file.
        """
        fps = 30

        # Resolve nested {"data": ...} or flat format
        data_root = slide_data_dict.get("data", slide_data_dict)
        slides    = data_root.get("slides", [])

        # Update narrations from script agent (may differ from pre-built)
        for i, slide in enumerate(slides):
            if i < len(narrations):
                slide["narration"] = narrations[i]

        # Patch start_frame / duration_frames from real TTS durations
        start = 0
        for i, slide in enumerate(slides):
            dur_s      = durations[i] if i < len(durations) else 3.0
            dur_frames = max(60, math.ceil(dur_s * fps) + 15)
            slide["start_frame"]     = start
            slide["duration_frames"] = dur_frames
            start += dur_frames

        data_root["audio_path"] = "audio/combined.mp3"

        out = REMOTION_DIR / "public" / "slide_data.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(slide_data_dict, indent=2), encoding="utf-8")

        console.print(
            f"  [green]slide_data.json written — "
            f"{len(slides)} slides, {start} frames ({start/fps:.1f}s)[/green]"
        )
        return out

    def _run_remotion_render(self, json_path: Path, topic: str) -> Optional[Path]:
        """Call Remotion CLI to render the final MP4."""
        from .remotion_exporter import render_with_remotion
        # Use series+episode as output folder
        folder  = f"{self.series}_E{self.episode}" if self.series != "default" \
                  else self.topic.lower().replace(" ", "_")[:30] if self.topic \
                  else "output"
        out_mp4 = PIPELINE_ROOT / "output" / folder / f"E{self.episode}_remotion.mp4"
        return render_with_remotion(json_path, out_mp4=out_mp4)

    def _import_module(self, slide_script: str, module_name: str):
        """Import a slide script without triggering __main__."""
        import importlib.util as _ilu
        path = PIPELINE_ROOT / slide_script
        if not path.exists():
            raise FileNotFoundError(f"Slide script not found: {path}")
        spec = _ilu.spec_from_file_location(module_name, str(path))
        mod  = _ilu.module_from_spec(spec)
        mod.__file__ = str(path)
        spec.loader.exec_module(mod)
        return mod

    @staticmethod
    def _parse_narrations(script_result) -> list:
        if hasattr(script_result, "narrations") and script_result.narrations:
            return script_result.narrations
        text  = getattr(script_result, "full_script", str(script_result))
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        return [l for l in lines
                if not l.startswith("=") and not l.startswith("VIDEO SCRIPT")
                and not l.startswith("TITLE") and not l.startswith("Target")
                and len(l) > 20][:7]


# ─────────────────────────────────────────────────────────────────────────────
# Convenience wrapper
# ─────────────────────────────────────────────────────────────────────────────

def run_pipeline(
    topic:        Optional[str] = None,
    slide_script: Optional[str] = None,
    series:       str  = "default",
    episode:      int  = 1,
    channel:      str  = "Data & AI with Varath",
    dry_run:      bool = False,
    slides_only:  bool = False,
    qa_skip:      bool = False,
    interactive:  bool = False,
) -> PipelineResult:
    """
    Entry point for every video build.

    Examples
    --------
    # Any new topic — fully automatic
    run_pipeline(topic="Power BI vs Excel", series="PowerBI", episode=1)

    # Let research pick the topic
    run_pipeline(series="PowerBI", episode=2)

    # Pre-built S2 script
    run_pipeline(slide_script="short_ai_agents.py", series="S2", episode=1)
    """
    return Orchestrator(
        topic=topic, slide_script=slide_script,
        series=series, episode=episode, channel=channel,
        dry_run=dry_run, slides_only=slides_only, qa_skip=qa_skip,
        interactive=interactive,
    ).run()


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="YouTube Shorts Full Pipeline — Topic in, MP4 out")
    p.add_argument("--topic",        type=str, default=None,
                   help="Topic to build (skips research if provided)")
    p.add_argument("--series",       type=str, default="default",
                   help="Series name: S2, PowerBI, Python, DataEng, MLOps")
    p.add_argument("--episode",      type=int, default=1,
                   help="Episode number (default: 1)")
    p.add_argument("--channel",      type=str, default="Data & AI with Varath",
                   help="Channel name shown on slides")
    p.add_argument("--slide-script", type=str, default=None,
                   help="Optional: pre-built slide script (e.g. short_ai_agents.py)")
    p.add_argument("--dry-run",      action="store_true",
                   help="Research + Script + QA only, no slides/video")
    p.add_argument("--slides-only",  action="store_true",
                   help="Build slides but skip TTS and Remotion render")
    p.add_argument("--qa-skip",      action="store_true",
                   help="Skip QA gate and continue to slides/video even on QA failure")
    p.add_argument("--interactive",  action="store_true",
                   help="Pause after script generation for human review, feedback, or edits")
    args = p.parse_args()

    result = run_pipeline(
        topic        = args.topic,
        slide_script = args.slide_script,
        series       = args.series,
        episode      = args.episode,
        channel      = args.channel,
        dry_run      = args.dry_run,
        slides_only  = args.slides_only,
        qa_skip      = args.qa_skip,
        interactive  = args.interactive,
    )
    sys.exit(0 if result.qa_passed else 1)
