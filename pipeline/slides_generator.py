"""
slides_generator.py — Auto-generates a .pptx slide deck from the script
using Claude to produce slide-by-slide content, then python-pptx to build the file.

Slide structure per video:
  Slide 1:  Title slide
  Slide 2:  Agenda / What You'll Learn
  Slides 3–4: Concept (with diagram description)
  Slides 5–8: Demo (code + output screenshots)
  Slide 9:  Business Impact
  Slide 10: Key Takeaways
  Slide 11: CTA / Subscribe
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from . import llm_client
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt, Emu
from rich.console import Console

from .config import cfg
from .script_generator import ScriptResult

console = Console()

# Brand colours
DARK_BLUE = RGBColor(0x1E, 0x3A, 0x5F)
ACCENT_BLUE = RGBColor(0x21, 0x96, 0xF3)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT_GRAY = RGBColor(0xF5, 0xF5, 0xF5)
GRAY_TEXT = RGBColor(0x66, 0x66, 0x66)
GREEN = RGBColor(0x27, 0xAE, 0x60)


@dataclass
class SlidesResult:
    topic: str
    slide_count: int = 0
    output_path: Optional[Path] = None
    slide_outlines: list[dict] = field(default_factory=list)


def _hex(color: RGBColor) -> str:
    return f"#{color[0]:02X}{color[1]:02X}{color[2]:02X}"


def _add_slide(prs: Presentation, layout_idx: int = 6) -> object:
    """Add a blank slide."""
    layout = prs.slide_layouts[layout_idx]
    return prs.slides.add_slide(layout)


def _set_bg(slide, color: RGBColor) -> None:
    from pptx.oxml.ns import qn
    from lxml import etree
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_textbox(slide, text: str, left, top, width, height,
                 font_size: int = 24, bold: bool = False,
                 color: RGBColor = WHITE, align=PP_ALIGN.LEFT,
                 wrap: bool = True) -> None:
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = "Arial"


def _add_bullet_box(slide, bullets: list[str], left, top, width, height,
                    font_size: int = 20, color: RGBColor = WHITE) -> None:
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    for i, bullet in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        run = p.add_run()
        run.text = f"• {bullet}"
        run.font.size = Pt(font_size)
        run.font.color.rgb = color
        run.font.name = "Arial"
        p.space_after = Pt(8)


def _add_accent_bar(slide, top_offset=Inches(0.12)) -> None:
    """Add a thin accent bar at the bottom of slide."""
    bar = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE
        Inches(0), Inches(7.3),
        Inches(10), Inches(0.2),
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT_BLUE
    bar.line.fill.background()


def _slide_title(prs: Presentation, topic: str, subtitle: str, channel: str) -> None:
    slide = _add_slide(prs)
    _set_bg(slide, DARK_BLUE)
    # Channel name top-left
    _add_textbox(slide, channel, Inches(0.4), Inches(0.2), Inches(6), Inches(0.4),
                 font_size=14, color=ACCENT_BLUE)
    # Title
    _add_textbox(slide, topic, Inches(0.4), Inches(1.8), Inches(9.2), Inches(2.5),
                 font_size=40, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    # Subtitle
    _add_textbox(slide, subtitle, Inches(0.4), Inches(4.3), Inches(9.2), Inches(0.8),
                 font_size=22, color=ACCENT_BLUE, align=PP_ALIGN.CENTER)
    # "Micro-Skilling" badge
    _add_textbox(slide, "⚡ Micro-Skilling Series", Inches(3.2), Inches(5.2), Inches(3.6), Inches(0.5),
                 font_size=16, color=LIGHT_GRAY, align=PP_ALIGN.CENTER)
    _add_accent_bar(slide)


def _slide_agenda(prs: Presentation, agenda_items: list[str]) -> None:
    slide = _add_slide(prs)
    _set_bg(slide, DARK_BLUE)
    _add_textbox(slide, "What You'll Learn", Inches(0.4), Inches(0.3), Inches(9), Inches(0.8),
                 font_size=32, bold=True, color=WHITE)
    _add_bullet_box(slide, agenda_items, Inches(0.6), Inches(1.4), Inches(8.8), Inches(5.2),
                    font_size=22, color=WHITE)
    _add_accent_bar(slide)


def _slide_section_header(prs: Presentation, section: str, icon: str = "") -> None:
    slide = _add_slide(prs)
    _set_bg(slide, ACCENT_BLUE)
    _add_textbox(slide, f"{icon}  {section}" if icon else section,
                 Inches(0.4), Inches(2.8), Inches(9.2), Inches(1.5),
                 font_size=44, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    _add_accent_bar(slide)


def _slide_content(prs: Presentation, title: str, bullets: list[str],
                   note: str = "", bg: RGBColor = DARK_BLUE) -> None:
    slide = _add_slide(prs)
    _set_bg(slide, bg)
    # Accent left bar
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0.9), Inches(0.12), Inches(5.8))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT_BLUE
    bar.line.fill.background()
    # Title
    _add_textbox(slide, title, Inches(0.3), Inches(0.2), Inches(9.4), Inches(0.7),
                 font_size=28, bold=True, color=WHITE)
    # Bullets
    _add_bullet_box(slide, bullets, Inches(0.5), Inches(1.1), Inches(9.1), Inches(5.0),
                    font_size=20, color=WHITE)
    # Optional note
    if note:
        _add_textbox(slide, f"💡 {note}", Inches(0.4), Inches(6.4), Inches(9.2), Inches(0.6),
                     font_size=14, color=ACCENT_BLUE)
    _add_accent_bar(slide)


def _slide_code(prs: Presentation, title: str, code_lines: list[str], caption: str = "") -> None:
    slide = _add_slide(prs)
    _set_bg(slide, RGBColor(0x1E, 0x1E, 0x2E))  # Dark code background
    _add_textbox(slide, title, Inches(0.4), Inches(0.2), Inches(9.2), Inches(0.6),
                 font_size=26, bold=True, color=WHITE)
    # Code block background
    code_bg = slide.shapes.add_shape(1, Inches(0.3), Inches(1.0), Inches(9.4), Inches(5.2))
    code_bg.fill.solid()
    code_bg.fill.fore_color.rgb = RGBColor(0x0D, 0x1B, 0x2A)
    code_bg.line.color.rgb = ACCENT_BLUE

    # Code text
    txBox = slide.shapes.add_textbox(Inches(0.5), Inches(1.1), Inches(9.0), Inches(5.0))
    tf = txBox.text_frame
    tf.word_wrap = False
    for i, line in enumerate(code_lines[:18]):  # max 18 lines
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        run = p.add_run()
        run.text = line
        run.font.size = Pt(16)
        run.font.name = "Courier New"
        # Simple syntax highlight
        if line.strip().startswith("#"):
            run.font.color.rgb = RGBColor(0x6A, 0x99, 0x55)  # green for comments
        elif any(kw in line for kw in ["def ", "class ", "import ", "from ", "return"]):
            run.font.color.rgb = RGBColor(0x56, 0x9C, 0xD6)  # blue for keywords
        else:
            run.font.color.rgb = RGBColor(0xD4, 0xD4, 0xD4)

    if caption:
        _add_textbox(slide, caption, Inches(0.4), Inches(6.4), Inches(9.2), Inches(0.5),
                     font_size=14, color=ACCENT_BLUE)
    _add_accent_bar(slide)


def _slide_impact(prs: Presentation, stats: list[tuple[str, str]]) -> None:
    """Business impact slide with stat boxes."""
    slide = _add_slide(prs)
    _set_bg(slide, DARK_BLUE)
    _add_textbox(slide, "Business Impact", Inches(0.4), Inches(0.2), Inches(9.2), Inches(0.7),
                 font_size=32, bold=True, color=WHITE)

    box_width = Inches(2.8)
    box_height = Inches(1.8)
    for i, (stat, label) in enumerate(stats[:3]):
        x = Inches(0.5 + i * 3.1)
        y = Inches(1.2)
        box = slide.shapes.add_shape(1, x, y, box_width, box_height)
        box.fill.solid()
        box.fill.fore_color.rgb = ACCENT_BLUE
        box.line.fill.background()
        _add_textbox(slide, stat, x + Inches(0.1), y + Inches(0.1), box_width - Inches(0.2), Inches(0.9),
                     font_size=32, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        _add_textbox(slide, label, x + Inches(0.1), y + Inches(1.0), box_width - Inches(0.2), Inches(0.6),
                     font_size=14, color=WHITE, align=PP_ALIGN.CENTER)

    _add_accent_bar(slide)


def _slide_cta(prs: Presentation, next_topic: str, channel: str) -> None:
    slide = _add_slide(prs)
    _set_bg(slide, DARK_BLUE)
    _add_textbox(slide, "Thanks for Watching!", Inches(0.4), Inches(0.6), Inches(9.2), Inches(0.9),
                 font_size=36, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    bullets = [
        "👍  Like if this saved you time or taught you something new",
        f"🔔  Subscribe — next video: {next_topic}",
        "💬  Comment your biggest question below",
        f"📺  {channel}",
    ]
    _add_bullet_box(slide, bullets, Inches(0.5), Inches(1.8), Inches(9.0), Inches(4.0),
                    font_size=22, color=WHITE)
    _add_textbox(slide, "⚡ New micro-skilling video every week", Inches(2.0), Inches(6.0),
                 Inches(6.0), Inches(0.6), font_size=18, color=ACCENT_BLUE, align=PP_ALIGN.CENTER)
    _add_accent_bar(slide)


def _get_slide_content_from_claude(script: ScriptResult) -> dict:
    """Ask Claude to extract structured slide content from the script."""
    prompt = f"""Extract structured slide content from this video script for a PowerPoint presentation.

Topic: {script.topic}

Script:
{script.full_script[:3000]}...

Return a JSON-like structured response with EXACTLY this format (no markdown, no code blocks, just the structure):

AGENDA:
- item 1
- item 2
- item 3
- item 4

CONCEPT_TITLE: <title for concept slide>
CONCEPT_BULLETS:
- bullet 1
- bullet 2
- bullet 3
- bullet 4

CONCEPT_NOTE: <one-line tip or analogy>

CODE_TITLE: <title for demo/code slide>
CODE_LINES:
line1
line2
line3
line4
line5
line6
line7
line8

CODE_CAPTION: <one-line explanation of what the code does>

IMPACT_STATS:
10x faster | compared to traditional approach
3 hours saved | per week per developer
$50K+ | average salary premium for this skill

KEY_TAKEAWAYS:
- takeaway 1
- takeaway 2
- takeaway 3
- takeaway 4

NEXT_TOPIC: <suggest a logical next video topic that follows from this one>
"""

    raw = llm_client.chat(prompt, max_tokens=1500, temperature=0.3)
    return _parse_slide_content(raw)


def _parse_slide_content(raw: str) -> dict:
    """Parse the structured slide content from Claude's response."""
    result = {
        "agenda": [],
        "concept_title": "Core Concept",
        "concept_bullets": [],
        "concept_note": "",
        "code_title": "Demo: Hands-On Code",
        "code_lines": [],
        "code_caption": "",
        "impact_stats": [],
        "key_takeaways": [],
        "next_topic": "Next topic coming soon",
    }

    def extract_block(key: str, text: str) -> list[str]:
        pattern = rf"{key}:\s*\n((?:[^\n]+\n?)*?)(?=\n[A-Z_]+:|$)"
        m = re.search(pattern, text, re.IGNORECASE)
        if not m:
            return []
        lines = [l.strip().lstrip("- ").strip() for l in m.group(1).strip().split("\n") if l.strip()]
        return lines

    def extract_value(key: str, text: str) -> str:
        m = re.search(rf"{key}:\s*(.+)", text, re.IGNORECASE)
        return m.group(1).strip() if m else ""

    result["agenda"] = extract_block("AGENDA", raw)[:5]
    result["concept_title"] = extract_value("CONCEPT_TITLE", raw) or "Core Concept"
    result["concept_bullets"] = extract_block("CONCEPT_BULLETS", raw)[:5]
    result["concept_note"] = extract_value("CONCEPT_NOTE", raw)
    result["code_title"] = extract_value("CODE_TITLE", raw) or "Demo: Hands-On Code"
    result["code_lines"] = extract_block("CODE_LINES", raw)[:15]
    result["code_caption"] = extract_value("CODE_CAPTION", raw)
    result["key_takeaways"] = extract_block("KEY_TAKEAWAYS", raw)[:5]
    result["next_topic"] = extract_value("NEXT_TOPIC", raw) or "Coming Soon"

    # Impact stats
    impact_raw = extract_block("IMPACT_STATS", raw)
    for line in impact_raw[:3]:
        if "|" in line:
            parts = line.split("|")
            result["impact_stats"].append((parts[0].strip(), parts[1].strip() if len(parts) > 1 else ""))
        else:
            result["impact_stats"].append((line, ""))

    return result


def generate_slides(
    script: ScriptResult,
    output_path: Optional[Path] = None,
) -> SlidesResult:
    """
    Generate a branded .pptx slide deck from a script.

    Args:
        script: ScriptResult from script_generator.py
        output_path: Where to save the .pptx file

    Returns:
        SlidesResult with path to the created file
    """
    result = SlidesResult(topic=script.topic)
    output_path = output_path or cfg.OUTPUT_DIR / f"{_safe_filename(script.topic)}_slides.pptx"

    console.print(f"\n[bold cyan]📊 Generating slides:[/bold cyan] {script.topic}")
    console.print("  [dim]→ Extracting slide content from script via Claude...[/dim]")

    content = _get_slide_content_from_claude(script)

    console.print("  [dim]→ Building PowerPoint deck...[/dim]")

    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)

    title_option = script.title_options[0] if script.title_options else script.topic

    # Build slides
    _slide_title(prs, title_option, script.topic, cfg.CHANNEL_NAME)
    result.slide_count += 1

    _slide_agenda(prs, content["agenda"] or ["What the concept is", "How to implement it", "Real demo", "Business impact"])
    result.slide_count += 1

    _slide_section_header(prs, "The Concept", "🧠")
    result.slide_count += 1

    _slide_content(prs, content["concept_title"], content["concept_bullets"] or ["Core idea here"], content["concept_note"])
    result.slide_count += 1

    _slide_section_header(prs, "Hands-On Demo", "💻")
    result.slide_count += 1

    if content["code_lines"]:
        _slide_code(prs, content["code_title"], content["code_lines"], content["code_caption"])
        result.slide_count += 1

    _slide_section_header(prs, "Business Impact", "📈")
    result.slide_count += 1

    if content["impact_stats"]:
        _slide_impact(prs, content["impact_stats"])
        result.slide_count += 1

    _slide_content(prs, "Key Takeaways", content["key_takeaways"] or ["Summary point 1"], bg=DARK_BLUE)
    result.slide_count += 1

    _slide_cta(prs, content["next_topic"], cfg.CHANNEL_HANDLE)
    result.slide_count += 1

    prs.save(str(output_path))
    result.output_path = output_path

    console.print(f"  [green]✓ Slides saved[/green] — {result.slide_count} slides → {output_path.name}")

    return result


def _safe_filename(text: str) -> str:
    return re.sub(r"[^\w\s-]", "", text).strip().replace(" ", "_")[:60]
