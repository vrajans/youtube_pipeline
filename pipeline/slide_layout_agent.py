"""
slide_layout_agent.py — Auto-generates Remotion slide structures from narrations.

Uses LLM to convert any topic + 7 narrations into structured slide data.
No pre-built slide script required — works for ANY topic.

Slide type mapping (position-based, fixed for 7-slide shorts):
  1 -> hook         (creates curiosity, introduces topic)
  2 -> flow_steps   (process / how it works)
  3 -> cards        (tools / options / details)
  4 -> impact       (problem / pain points)
  5 -> cards        (solutions / guardrails)
  6 -> comparison   (myth vs reality / before vs after)
  7 -> cta          (call to action)
"""
from __future__ import annotations

import json
import re
from typing import Optional

from rich.console import Console

console = Console()

# Fixed position -> slide type (works for almost all 60-second educational shorts)
SLIDE_TYPE_SEQUENCE = [
    "hook",         # 1
    "flow_steps",   # 2
    "cards",        # 3
    "impact",       # 4
    "cards",        # 5
    "comparison",   # 6
    "cta",          # 7
]


# -- Series Registry -----------------------------------------------------------
# Add any new series here. label = shown on slides. accent = brand colour.

SERIES_REGISTRY = {
    # AI / ML
    "S2":          {"label": "S2",   "accent": "#5C6BC0", "bg": "#060814"},
    "LLM":         {"label": "LLM",  "accent": "#AB47BC", "bg": "#0A0614"},
    "LangChain":   {"label": "LC",   "accent": "#1C7C54", "bg": "#030F07"},
    "LangGraph":   {"label": "LG",   "accent": "#FF6D00", "bg": "#0F0700"},
    "LangSmith":   {"label": "LS",   "accent": "#0288D1", "bg": "#030B0F"},
    "MLOps":       {"label": "ML",   "accent": "#00BCD4", "bg": "#030C0D"},
    # Data Engineering
    "DataEng":     {"label": "DE",   "accent": "#FF6B35", "bg": "#0F0600"},
    "Databricks":  {"label": "DBX",  "accent": "#FF3621", "bg": "#0F0300"},
    "Snowflake":   {"label": "SNF",  "accent": "#29B5E8", "bg": "#030A0F"},
    "dbt":         {"label": "dbt",  "accent": "#FF694A", "bg": "#0F0400"},
    "PySpark":     {"label": "PS",   "accent": "#E25A1C", "bg": "#0F0500"},
    "Fabric":      {"label": "FAB",  "accent": "#0078D4", "bg": "#030710"},
    "Azure":       {"label": "AZ",   "accent": "#0072C6", "bg": "#030710"},
    "SQL":         {"label": "SQL",  "accent": "#00758F", "bg": "#030A0B"},
    # Programming
    "Python":      {"label": "PY",   "accent": "#FFD43B", "bg": "#0A0900"},
    # BI / Analytics
    "PowerBI":     {"label": "PBI",  "accent": "#F2C811", "bg": "#0A0900"},
    # Default
    "default":     {"label": "S1",   "accent": "#00BCD4", "bg": "#060814"},
}


def get_series_config(series: str) -> dict:
    return SERIES_REGISTRY.get(series, SERIES_REGISTRY["default"])


# -- Main Agent ----------------------------------------------------------------

class SlideLayoutAgent:
    """
    Converts topic + narrations into Remotion slide_data JSON using LLM.
    Works for any topic without a pre-built slide script.
    """

    def __init__(self, series: str = "default", episode: int = 1,
                 channel: str = "Data & AI with Varath"):
        self.series  = series
        self.episode = episode
        self.channel = channel
        cfg          = get_series_config(series)
        self.accent  = cfg["accent"]
        self.bg      = cfg["bg"]
        self.label   = cfg["label"]

    def run(self, topic: str, narrations: list) -> dict:
        """
        Returns a dict in Remotion {"data": ShortData} format.
        """
        console.print(f"  [cyan]SlideLayoutAgent: generating slides for '{topic}'...[/cyan]")

        slide_contents = self._generate_slide_content(topic, narrations)

        slides = []
        for i, (slide_type, narration, content) in enumerate(
            zip(SLIDE_TYPE_SEQUENCE, narrations, slide_contents), start=1
        ):
            slide = {
                "id":              i,
                "type":            slide_type,
                "start_frame":     0,
                "duration_frames": 90,
                "narration":       narration,
            }
            slide.update(content)
            slides.append(slide)

        data = {
            "title":      topic,
            "series":     self.label,
            "episode":    self.episode,
            "accent":     self.accent,
            "bg":         self.bg,
            "channel":    self.channel,
            "fps":        30,
            "audio_path": "audio/combined.mp3",
            "slides":     slides,
        }

        console.print(f"  [green]Slide layout ready -- {len(slides)} slides[/green]")
        return {"data": data}

    def _generate_slide_content(self, topic: str, narrations: list) -> list:
        """Call LLM once to generate all 7 slides visual content."""
        from .llm_client import chat

        n_list = "\n".join(f"{i+1}. {n}" for i, n in enumerate(narrations))
        accent = self.accent

        prompt = (
            "You are a YouTube Shorts slide designer. Convert these narrations into slide visual content.\n\n"
            f"Topic: {topic}\n"
            f"Channel: {self.channel}\n"
            f"Accent color: {accent}\n\n"
            f"Narrations:\n{n_list}\n\n"
            "Slide assignments (FIXED):\n"
            "1 -> hook        (intrigue, curiosity, myth vs truth)\n"
            "2 -> flow_steps  (how it works, numbered process)\n"
            "3 -> cards       (key features, tools, or options)\n"
            "4 -> impact      (the real problem, pain points)\n"
            "5 -> cards       (solutions, fixes, guardrails)\n"
            "6 -> comparison  (old way vs new way, OR hype vs reality)\n"
            "7 -> cta         (stop/start, direct action)\n\n"
            "Return ONLY a valid JSON array of exactly 7 objects. Use these structures:\n\n"
            'hook: {"heading":"3-5 WORD UPPERCASE HOOK","subheading":"SECONDARY LINE",'
            '"pills":[{"label":"MYTH: phrase","color":"purple"},{"label":"TRUTH: phrase","color":"green"}],'
            '"tagline":"One teaser sentence."}\n\n'
            'flow_steps: {"heading":"HOW IT WORKS","steps":[{"title":"1. VERB NOUN","body":"8 words max.","color":"#5C6BC0"},'
            '{"title":"2. VERB NOUN","body":"8 words max.","color":"#CE93D8"},'
            '{"title":"3. VERB NOUN","body":"8 words max.","color":"#69F0AE"},'
            '{"title":"4. VERB NOUN","body":"8 words max.","color":"#F0883E"}],"repeat_label":"cycle description"}\n\n'
            'cards (slides 3+5): {"heading":"SECTION TITLE","subheading":"optional","cards":['
            '{"title":"CARD","body":"8 words max.","color":"#29B6F6"},'
            '{"title":"CARD","body":"8 words max.","color":"#69F0AE"},'
            '{"title":"CARD","body":"8 words max.","color":"#FFD54F"},'
            '{"title":"CARD","body":"8 words max.","color":"#CE93D8"}],"tagline":"conclusion."}\n\n'
            'impact: {"heading":"THE REAL PROBLEM","subheading":"context","impact_lines":["It is","ONE BIG WORD."],'
            '"cards":[{"title":"SYMPTOM ONE","body":"8 words max.","color":"#EF5350"},'
            '{"title":"SYMPTOM TWO","body":"8 words max.","color":"#FFD54F"},'
            '{"title":"SYMPTOM THREE","body":"8 words max.","color":"#CE93D8"}]}\n\n'
            'comparison: {"heading":"THE REAL PICTURE",'
            '"left_card":{"title":"OLD WAY","body":"8 words max.","color":"#CE93D8","bg":"#1A0A2E"},'
            '"right_card":{"title":"NEW WAY","body":"8 words max.","color":"#69F0AE","bg":"#0A1A0A"},'
            '"vs_label":"VS","tagline":"conclusion line."}\n\n'
            f'cta: {{"stop_card":{{"title":"STOP DOING","body":"8 words max.","color":"#EF5350"}},'
            f'"start_card":{{"title":"START DOING","body":"8 words max.","color":"#69F0AE"}},'
            f'"action_card":{{"title":"YOUR ACTION NOW","body":"8 words max.","color":"{accent}"}},'
            f'"channel_tag":"Follow: {self.channel}"}}\n\n'
            "Rules:\n"
            "- ALL headings and card titles UPPERCASE\n"
            "- Headings max 5 words\n"
            "- Card/step body max 8 words\n"
            "- Pills: MYTH:/TRUTH: or HYPE:/TRUTH:\n"
            "- Make content specific to the topic\n"
            "- Return ONLY the JSON array, no explanation, no markdown code fences\n"
        )

        try:
            raw = chat(prompt, temperature=0.4, max_tokens=3000)
            raw = re.sub(r"^```[a-z]*\n?", "", raw.strip(), flags=re.MULTILINE)
            raw = re.sub(r"\n?```$", "", raw.strip(), flags=re.MULTILINE)
            slides_content = json.loads(raw.strip())
            if isinstance(slides_content, list) and len(slides_content) == 7:
                console.print("  [green]LLM slide content generated[/green]")
                return slides_content
            console.print(
                f"  [yellow]LLM returned {len(slides_content)} items, expected 7 -- using fallback[/yellow]"
            )
        except Exception as e:
            console.print(f"  [yellow]LLM slide generation failed: {e} -- using fallback[/yellow]")

        return self._fallback_content(topic)

    def _fallback_content(self, topic: str) -> list:
        """Rule-based fallback if LLM fails."""
        heading = " ".join(topic.upper().split()[:4])
        ac = self.accent
        ch = self.channel
        return [
            {
                "heading": heading, "subheading": "THE REAL STORY.",
                "pills": [
                    {"label": "HYPE: sounds simple.", "color": "purple"},
                    {"label": "TRUTH: more nuance.", "color": "green"},
                ],
                "tagline": "Here is what actually happens.",
            },
            {
                "heading": "HOW IT WORKS",
                "steps": [
                    {"title": "1. UNDERSTAND", "body": "Learn the core concept.", "color": "#5C6BC0"},
                    {"title": "2. SET UP",     "body": "Configure your environment.", "color": "#CE93D8"},
                    {"title": "3. BUILD",      "body": "Create your first output.", "color": "#69F0AE"},
                    {"title": "4. SHIP",       "body": "Deploy and iterate fast.", "color": "#F0883E"},
                ],
                "repeat_label": "Repeat to improve",
            },
            {
                "heading": "KEY CAPABILITIES",
                "cards": [
                    {"title": "SPEED",    "body": "Results in minutes not days.", "color": "#29B6F6"},
                    {"title": "SCALE",    "body": "Handles any data volume.", "color": "#69F0AE"},
                    {"title": "SIMPLIFY", "body": "Less code, same outcome.", "color": "#FFD54F"},
                    {"title": "INTEGRATE","body": "Works with existing stack.", "color": "#CE93D8"},
                ],
                "tagline": "Built for real-world teams.",
            },
            {
                "heading": "THE REAL PROBLEM", "subheading": "most teams hit",
                "impact_lines": ["It is", "ADOPTION."],
                "cards": [
                    {"title": "NO STANDARDS",  "body": "Everyone does it differently.", "color": "#EF5350"},
                    {"title": "SLOW FEEDBACK",  "body": "Errors found too late.", "color": "#FFD54F"},
                    {"title": "HIDDEN COSTS",   "body": "Tech debt grows silently.", "color": "#CE93D8"},
                ],
            },
            {
                "heading": "HOW TO WIN",
                "cards": [
                    {"title": "START SMALL",  "body": "One use case, one team.", "color": "#69F0AE"},
                    {"title": "AUTOMATE",     "body": "Remove one manual step.", "color": "#FFD54F"},
                    {"title": "MEASURE",      "body": "Track time saved weekly.", "color": "#CE93D8"},
                ],
                "tagline": "Prove value before scaling.",
            },
            {
                "heading": "THE REAL PICTURE",
                "left_card":  {"title": "THE OLD WAY", "body": "Manual, slow, error-prone.", "color": "#CE93D8", "bg": "#1A0A2E"},
                "right_card": {"title": "THE NEW WAY", "body": "Automated, fast, reliable.", "color": "#69F0AE", "bg": "#0A1A0A"},
                "vs_label": "VS",
                "tagline": "The switch takes one sprint.",
            },
            {
                "stop_card":   {"title": "STOP WAITING", "body": "For the perfect setup.", "color": "#EF5350"},
                "start_card":  {"title": "START NOW",    "body": "Ship something small today.", "color": "#69F0AE"},
                "action_card": {"title": "YOUR ACTION",  "body": "Comment your first use case.", "color": ac},
                "channel_tag": f"Follow: {ch}",
            },
        ]
