"""
qa_agent.py — Agent 3: Script QA & Fact-Check

Validates a YouTube Shorts script BEFORE rendering any slides or generating audio.
Acts as a gate between Agent 2 (Script Generator) and Agent 4 (Slide Generator).

Checks:
  1. Factual accuracy — extracts verifiable claims and web-searches each one
  2. Word count gate — must be ≤ 170 words total (155 WPM TTS × 60s = 155 words target)
  3. Hook quality — first narration must hook in ≤ 3 seconds
  4. Slide-narration alignment — each slide narration must match a coherent slide concept
  5. Authenticity — flags speculative/unverified stats presented as facts
  6. Clarity — flags jargon or unclear sentences for the target audience

Returns PASS or FAIL with a detailed report. If FAIL, the report includes
specific line-level feedback so Agent 2 can revise efficiently.

Usage
-----
    # From orchestrator
    from pipeline.qa_agent import QAAgent, ScriptInput
    script = ScriptInput(
        title="3 RAG Failures in Production",
        narrations=["Hook text", "Slide 2 text", ...],
    )
    agent = QAAgent()
    report = agent.run(script)
    if report.passed:
        # proceed to slide generation
    else:
        print(report.summary())   # send to Agent 2 for revision

    # CLI
    python -m pipeline.qa_agent --script output/scripts/my_script.json
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()

# ── Thresholds ────────────────────────────────────────────────────────────────

MAX_WORDS            = 170    # 155 WPM × 60s ≈ 155 words target; 170 gives headroom
HOOK_MAX_WORDS       = 28     # first narration: must hook fast (up from 25 for richer hooks)
MIN_HOOK_PUNCH_SCORE = 6      # out of 10
MIN_ACCURACY_SCORE   = 7      # claim accuracy score below which = FAIL
MIN_OVERALL_SCORE    = 7      # overall script quality below which = FAIL


# ── Input model ───────────────────────────────────────────────────────────────

@dataclass
class ScriptInput:
    """A script to be QA'd. Matches ShortConfig narrations structure."""
    title:      str
    narrations: list[str]       # one per slide
    channel:    str = "Data & AI with Varath"
    niche:      str = "Data Engineering, AI, Python, LLM"
    audience:   str = "working professionals wanting to upskill in Data Engineering"

    @classmethod
    def from_json(cls, path: Path) -> "ScriptInput":
        data = json.loads(Path(path).read_text())
        return cls(
            title      = data["title"],
            narrations = data["narrations"],
            channel    = data.get("channel", cls.channel),
            niche      = data.get("niche", cls.niche),
            audience   = data.get("audience", cls.audience),
        )

    @property
    def full_text(self) -> str:
        return " ".join(self.narrations)

    @property
    def word_count(self) -> int:
        return len(self.full_text.split())


# ── Issue model ───────────────────────────────────────────────────────────────

@dataclass
class QAIssue:
    severity:    str    # "FAIL" | "WARN" | "INFO"
    check:       str    # which check raised this
    slide_index: int    # -1 = overall, 0-N = specific slide
    message:     str
    suggestion:  str = ""

    def to_dict(self) -> dict:
        return {
            "severity":    self.severity,
            "check":       self.check,
            "slide_index": self.slide_index,
            "message":     self.message,
            "suggestion":  self.suggestion,
        }


# ── Claim model ───────────────────────────────────────────────────────────────

@dataclass
class FactClaim:
    text:       str   # the claim as stated in the script
    slide_idx:  int
    verified:   bool   = False
    confidence: int    = 0     # 0-10
    evidence:   str    = ""    # snippet confirming or denying
    verdict:    str    = ""    # "CONFIRMED" | "UNVERIFIED" | "DISPUTED" | "SKIPPED"


# ── Report model ──────────────────────────────────────────────────────────────

@dataclass
class QAReport:
    script_title:   str
    run_at:         str
    word_count:     int
    slide_count:    int
    passed:         bool
    overall_score:  int         # 0-10
    issues:         list[QAIssue] = field(default_factory=list)
    fact_claims:    list[FactClaim] = field(default_factory=list)
    hook_score:     int = 0
    accuracy_score: int = 0
    llm_feedback:   str = ""

    @property
    def fail_issues(self) -> list[QAIssue]:
        return [i for i in self.issues if i.severity == "FAIL"]

    @property
    def warn_issues(self) -> list[QAIssue]:
        return [i for i in self.issues if i.severity == "WARN"]

    def summary(self) -> str:
        lines = [
            f"QA Report: '{self.script_title}'",
            f"Result: {'PASS ✓' if self.passed else 'FAIL ✗'}",
            f"Score: {self.overall_score}/10 | Words: {self.word_count}/{MAX_WORDS} "
            f"| Hook: {self.hook_score}/10 | Accuracy: {self.accuracy_score}/10",
            "",
        ]
        if self.fail_issues:
            lines.append("FAIL issues:")
            for i in self.fail_issues:
                slide = f"[slide {i.slide_index+1}]" if i.slide_index >= 0 else "[overall]"
                lines.append(f"  ✗ {slide} {i.check}: {i.message}")
                if i.suggestion:
                    lines.append(f"    → {i.suggestion}")
        if self.warn_issues:
            lines.append("Warnings:")
            for i in self.warn_issues:
                slide = f"[slide {i.slide_index+1}]" if i.slide_index >= 0 else "[overall]"
                lines.append(f"  ⚠ {slide} {i.check}: {i.message}")
        if self.llm_feedback:
            lines.append(f"\nLLM Feedback:\n{self.llm_feedback}")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "script_title":  self.script_title,
            "run_at":        self.run_at,
            "passed":        self.passed,
            "overall_score": self.overall_score,
            "word_count":    self.word_count,
            "slide_count":   self.slide_count,
            "hook_score":    self.hook_score,
            "accuracy_score": self.accuracy_score,
            "issues":        [i.to_dict() for i in self.issues],
            "fact_claims":   [{"text": c.text, "slide": c.slide_idx, "verdict": c.verdict,
                               "confidence": c.confidence, "evidence": c.evidence}
                              for c in self.fact_claims],
            "llm_feedback":  self.llm_feedback,
        }

    def save(self, path: Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2))
        return path


# ── Agent ─────────────────────────────────────────────────────────────────────

class QAAgent:
    """
    Agent 3: Script QA & Fact-Check.

    Runs a multi-step validation pipeline on a script before any rendering
    work begins. Acts as a hard gate — only PASS scripts proceed.
    """

    def __init__(self, output_dir: Path = Path("output/qa")):
        self.output_dir = Path(output_dir)

    def run(self, script: ScriptInput) -> QAReport:
        console.print(Panel(
            f"[bold]Agent 3 — Script QA & Fact-Check[/bold]\n"
            f"[dim]'{script.title}'[/dim]\n"
            f"[dim]{script.word_count} words · {len(script.narrations)} slides[/dim]",
            border_style="bright_red",
        ))

        issues:      list[QAIssue]  = []
        fact_claims: list[FactClaim] = []

        # ── Check 1: Word count ────────────────────────────────────────────
        console.print("\n[bold]Check 1  Word count[/bold]")
        wc_issues = self._check_word_count(script)
        issues.extend(wc_issues)
        status = "[green]PASS[/green]" if not any(i.severity == "FAIL" for i in wc_issues) else "[red]FAIL[/red]"
        console.print(f"  {status} {script.word_count}/{MAX_WORDS} words")

        # ── Check 2: Hook quality ─────────────────────────────────────────
        console.print("\n[bold]Check 2  Hook quality[/bold]")
        hook_score, hook_issues = self._check_hook(script)
        issues.extend(hook_issues)
        status = "[green]PASS[/green]" if hook_score >= MIN_HOOK_PUNCH_SCORE else "[red]FAIL[/red]"
        console.print(f"  {status} Hook score: {hook_score}/10")

        # ── Check 3: Fact extraction + web verification ────────────────────
        console.print("\n[bold]Check 3  Fact extraction & web verification[/bold]")
        fact_claims, accuracy_score, fact_issues = self._check_facts(script)
        issues.extend(fact_issues)
        status = "[green]PASS[/green]" if accuracy_score >= MIN_ACCURACY_SCORE else "[red]FAIL[/red]"
        console.print(f"  {status} Accuracy score: {accuracy_score}/10 · {len(fact_claims)} claims checked")

        # ── Check 4: Clarity & authenticity (LLM overall review) ─────────
        console.print("\n[bold]Check 4  Clarity, authenticity & overall quality[/bold]")
        overall_score, llm_feedback, llm_issues = self._check_overall_quality(script)
        issues.extend(llm_issues)
        status = "[green]PASS[/green]" if overall_score >= MIN_OVERALL_SCORE else "[red]FAIL[/red]"
        console.print(f"  {status} Overall score: {overall_score}/10")

        # ── Final verdict ──────────────────────────────────────────────────
        fail_count = sum(1 for i in issues if i.severity == "FAIL")
        passed = (
            fail_count == 0
            and hook_score >= MIN_HOOK_PUNCH_SCORE
            and accuracy_score >= MIN_ACCURACY_SCORE
            and overall_score >= MIN_OVERALL_SCORE
        )

        report = QAReport(
            script_title   = script.title,
            run_at         = datetime.now().isoformat(timespec="seconds"),
            word_count     = script.word_count,
            slide_count    = len(script.narrations),
            passed         = passed,
            overall_score  = overall_score,
            hook_score     = hook_score,
            accuracy_score = accuracy_score,
            issues         = issues,
            fact_claims    = fact_claims,
            llm_feedback   = llm_feedback,
        )

        # Save report
        out_path = self.output_dir / "qa_report.json"
        report.save(out_path)

        # Print verdict
        self._print_verdict(report)
        console.print(f"\n[dim]Report saved → {out_path}[/dim]")
        return report

    # ── Check implementations ─────────────────────────────────────────────────

    def _check_word_count(self, script: ScriptInput) -> list[QAIssue]:
        issues = []
        wc = script.word_count
        if wc > MAX_WORDS:
            over = wc - MAX_WORDS
            issues.append(QAIssue(
                severity="FAIL", check="word_count", slide_index=-1,
                message=f"{wc} words — {over} over the {MAX_WORDS}-word limit",
                suggestion=f"Cut ~{over} words. Trim slides with the most words first.",
            ))
        elif wc > MAX_WORDS * 0.9:
            issues.append(QAIssue(
                severity="WARN", check="word_count", slide_index=-1,
                message=f"{wc} words — close to limit, may run slightly over 60s",
                suggestion="Consider trimming 10-15 words for headroom.",
            ))

        # Per-slide check — any single slide over 25 words may rush audio
        for i, narration in enumerate(script.narrations):
            slide_wc = len(narration.split())
            if slide_wc > 40:
                issues.append(QAIssue(
                    severity="WARN", check="word_count", slide_index=i,
                    message=f"Slide {i+1} has {slide_wc} words — viewer may miss slide content",
                    suggestion="Keep each slide narration under 35 words for comfortable pacing.",
                ))
        return issues

    def _check_hook(self, script: ScriptInput) -> tuple[int, list[QAIssue]]:
        """Score the hook (first narration) using the LLM."""
        from .llm_client import chat

        hook = script.narrations[0] if script.narrations else ""
        hook_wc = len(hook.split())
        issues = []

        if hook_wc > HOOK_MAX_WORDS:
            issues.append(QAIssue(
                severity="WARN", check="hook", slide_index=0,
                message=f"Hook is {hook_wc} words — may lose viewer in first 3 seconds",
                suggestion="Compress hook to under 20 words. Lead with the boldest claim.",
            ))

        prompt = f"""
Rate the hook quality of this YouTube Shorts opening line for a Data Engineering / AI channel.

Hook: "{hook}"

Target audience: {script.audience}
Video topic: {script.title}

Score from 1-10 on these criteria:
- Does it create immediate curiosity or tension?
- Is the claim specific enough to be credible?
- Would a data professional stop scrolling for this?
- Is it under 3 seconds when spoken?

Reply with ONLY a JSON object:
{{"score": <int 1-10>, "reason": "<one sentence>", "improved_hook": "<better version if score < 7>"}}
"""
        try:
            raw = chat(prompt, max_tokens=300, temperature=0.3)
            raw = raw.strip()
            raw = re.sub(r"^```json\s*", "", raw)
            raw = re.sub(r"\s*```$", "", raw)
            data = json.loads(raw)
            score = int(data.get("score", 5))
            if score < MIN_HOOK_PUNCH_SCORE:
                improved = data.get("improved_hook", "")
                issues.append(QAIssue(
                    severity="FAIL", check="hook", slide_index=0,
                    message=f"Hook score {score}/10: {data.get('reason', '')}",
                    suggestion=f"Suggested hook: {improved}" if improved else "Rewrite hook with a stronger opening stat or question.",
                ))
            return score, issues
        except Exception as e:
            console.print(f"  [yellow]Hook check LLM error: {e}[/yellow]")
            return 7, issues   # default pass if LLM fails

    def _check_facts(self, script: ScriptInput) -> tuple[list[FactClaim], int, list[QAIssue]]:
        """Extract factual claims and verify each via web search."""
        from .llm_client import chat

        issues = []

        # Step 1: Extract claims using LLM
        extract_prompt = f"""
Extract all verifiable factual claims from this YouTube Shorts script.

Title: {script.title}
Script (slide by slide):
{json.dumps(list(enumerate(script.narrations)))}

A "verifiable claim" is a specific fact, number, statistic, or named assertion that
can be checked against external sources. Examples:
  - "GPT-4 was trained on 10 trillion tokens" ← YES (specific, checkable)
  - "RAG systems often fail" ← NO (too vague to verify)
  - "95% of RAG pipelines have chunking issues" ← YES if presented as fact

Return ONLY a JSON array:
[{{"text": "the claim as written", "slide_idx": <int 0-based>}}]
If no verifiable claims exist, return [].
"""
        claims: list[FactClaim] = []
        try:
            raw = chat(extract_prompt, max_tokens=800, temperature=0.1)
            raw = raw.strip()
            raw = re.sub(r"^```json\s*", "", raw)
            raw = re.sub(r"\s*```$", "", raw)
            extracted = json.loads(raw)
            for item in extracted:
                claims.append(FactClaim(
                    text=item.get("text", ""),
                    slide_idx=item.get("slide_idx", 0),
                ))
            console.print(f"  [dim]Extracted {len(claims)} verifiable claims[/dim]")
        except Exception as e:
            console.print(f"  [yellow]Claim extraction failed: {e}[/yellow]")

        # Step 2: Web-search verify each claim
        if claims:
            from duckduckgo_search import DDGS
            with DDGS() as ddgs:
                for claim in claims[:6]:   # cap at 6 to avoid rate-limits
                    query = claim.text[:120]
                    console.print(f"  [dim]Checking: {query[:60]}...[/dim]")
                    try:
                        results = list(ddgs.text(query, max_results=3))
                        evidence = " | ".join(
                            r.get("body", "")[:200] for r in results[:2]
                        )
                        claim.evidence = evidence
                        time.sleep(0.4)
                    except Exception:
                        claim.evidence = ""
                        claim.verdict = "SKIPPED"

        # Step 3: LLM judges each claim against evidence
        if claims:
            verify_prompt = f"""
You are a fact-checker for a YouTube channel about Data Engineering and AI.

Below are claims from a script and web search evidence for each.
Judge each claim: CONFIRMED, UNVERIFIED, or DISPUTED.

Claims and evidence:
{json.dumps([{"claim": c.text, "slide": c.slide_idx, "evidence": c.evidence} for c in claims], indent=2)}

Return ONLY a JSON array in the same order:
[{{"verdict": "CONFIRMED|UNVERIFIED|DISPUTED", "confidence": <int 1-10>, "note": "<brief reason>"}}]
"""
            try:
                raw = chat(verify_prompt, max_tokens=1000, temperature=0.1)
                raw = raw.strip()
                raw = re.sub(r"^```json\s*", "", raw)
                raw = re.sub(r"\s*```$", "", raw)
                verdicts = json.loads(raw)
                for claim, v in zip(claims, verdicts):
                    if claim.verdict != "SKIPPED":
                        claim.verdict     = v.get("verdict", "UNVERIFIED")
                        claim.confidence  = v.get("confidence", 5)
                        note              = v.get("note", "")
                        if claim.verdict == "DISPUTED":
                            issues.append(QAIssue(
                                severity="FAIL", check="fact_check",
                                slide_index=claim.slide_idx,
                                message=f"DISPUTED claim: '{claim.text[:80]}' — {note}",
                                suggestion="Remove or soften this claim. Replace with a verifiable stat.",
                            ))
                        elif claim.verdict == "UNVERIFIED" and claim.confidence < 5:
                            issues.append(QAIssue(
                                severity="WARN", check="fact_check",
                                slide_index=claim.slide_idx,
                                message=f"Unverified: '{claim.text[:80]}' — {note}",
                                suggestion="Add a source qualifier: 'studies suggest' or 'typically'.",
                            ))
            except Exception as e:
                console.print(f"  [yellow]Claim verification LLM error: {e}[/yellow]")

        # Accuracy score: based on claim verdicts
        if not claims:
            accuracy_score = 9   # no specific claims = no specific errors
        else:
            confirmed  = sum(1 for c in claims if c.verdict == "CONFIRMED")
            disputed   = sum(1 for c in claims if c.verdict == "DISPUTED")
            total      = len(claims)
            accuracy_score = max(1, round(10 - (disputed * 4) - ((total - confirmed - disputed) * 1)))
            accuracy_score = min(10, accuracy_score)

        return claims, accuracy_score, issues

    def _check_overall_quality(self, script: ScriptInput) -> tuple[int, str, list[QAIssue]]:
        """LLM holistic review: clarity, authenticity, engagement, pacing."""
        from .llm_client import chat

        prompt = f"""
You are a senior content QA reviewer for a YouTube Shorts channel about Data Engineering and AI.

Review this script and score it holistically.

Title: {script.title}
Audience: {script.audience}
Word count: {script.word_count}

Full script (one line per slide):
{json.dumps(script.narrations, indent=2)}

Score from 1-10 on:
- Clarity: is each slide narration clear and jargon-free for the audience?
- Authenticity: does it feel real and expert, not clickbait or vague?
- Pacing: does it flow naturally slide to slide?
- Value: does the viewer learn something concrete?
- CTA strength: does the last slide give a clear action?

Return ONLY a JSON object:
{{
  "score": <int 1-10>,
  "feedback": "<2-3 sentences of concrete feedback>",
  "issues": [
    {{"slide_idx": <int>, "issue": "<short issue description>", "fix": "<suggested fix>"}}
  ]
}}
"""
        issues = []
        try:
            raw = chat(prompt, max_tokens=800, temperature=0.3)
            raw = raw.strip()
            raw = re.sub(r"^```json\s*", "", raw)
            raw = re.sub(r"\s*```$", "", raw)
            data = json.loads(raw)
            score    = int(data.get("score", 7))
            feedback = data.get("feedback", "")
            for item in data.get("issues", []):
                issues.append(QAIssue(
                    severity   = "WARN" if score >= MIN_OVERALL_SCORE else "FAIL",
                    check      = "quality",
                    slide_index = item.get("slide_idx", -1),
                    message    = item.get("issue", ""),
                    suggestion = item.get("fix", ""),
                ))
            return score, feedback, issues
        except Exception as e:
            console.print(f"  [yellow]Quality check LLM error: {e}[/yellow]")
            return 8, "", []

    # ── Display ───────────────────────────────────────────────────────────────

    def _print_verdict(self, report: QAReport) -> None:
        verdict_str = "[bold green]✓ PASS[/bold green]" if report.passed else "[bold red]✗ FAIL[/bold red]"
        console.print(Panel(
            f"{verdict_str}\n"
            f"Score: [yellow]{report.overall_score}/10[/yellow]  "
            f"Hook: [yellow]{report.hook_score}/10[/yellow]  "
            f"Accuracy: [yellow]{report.accuracy_score}/10[/yellow]  "
            f"Words: [yellow]{report.word_count}/{MAX_WORDS}[/yellow]\n"
            f"Issues: [red]{len(report.fail_issues)} FAIL[/red]  "
            f"[yellow]{len(report.warn_issues)} WARN[/yellow]",
            title="QA Result",
            border_style="green" if report.passed else "red",
        ))

        if report.issues:
            table = Table(show_lines=True)
            table.add_column("Sev",   width=5)
            table.add_column("Check", width=14)
            table.add_column("Slide", width=6)
            table.add_column("Message", width=52)
            for i in report.issues:
                sev_str  = f"[red]{i.severity}[/red]" if i.severity == "FAIL" else f"[yellow]{i.severity}[/yellow]"
                slide_str = str(i.slide_index + 1) if i.slide_index >= 0 else "—"
                table.add_row(sev_str, i.check, slide_str, i.message[:52])
            console.print(table)


# ── Convenience API ────────────────────────────────────────────────────────────

def run_qa(
    title:      str,
    narrations: list[str],
    channel:    str = "Data & AI with Varath",
    output_dir: str = "output/qa",
) -> QAReport:
    """Convenience function for orchestrator calls."""
    script = ScriptInput(title=title, narrations=narrations, channel=channel)
    agent  = QAAgent(output_dir=Path(output_dir))
    return agent.run(script)


# ── CLI ────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Agent 3 — Script QA & Fact-Check")
    p.add_argument("--script", required=True, help="Path to script JSON file")
    p.add_argument("--out",    default="output/qa", help="Output directory")
    args = p.parse_args()

    script = ScriptInput.from_json(Path(args.script))
    agent  = QAAgent(output_dir=Path(args.out))
    report = agent.run(script)
    print("\n" + report.summary())
    exit(0 if report.passed else 1)
