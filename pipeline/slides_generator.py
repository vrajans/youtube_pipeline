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
from . import diagram_generator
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
                 wrap: bool = True, font_name: str = "Segoe UI", line_spacing: float = 1.2) -> None:
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = text
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font_name


def _add_bullet_box(slide, bullets: list[str], left, top, width, height,
                    font_size: int = 20, color: RGBColor = WHITE, font_name: str = "Segoe UI") -> None:
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    for i, bullet in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.level = 0
        run = p.add_run()
        run.text = f"• {bullet}"
        run.font.size = Pt(font_size)
        run.font.color.rgb = color
        run.font.name = font_name
        p.space_before = Pt(4)
        p.space_after = Pt(12)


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


def _add_image(slide, image_path: Path, left, top, width, height=None) -> None:
    """Add an image to the slide with proper sizing."""
    try:
        if not Path(image_path).exists():
            return
        if height is None:
            height = width  # Square by default
        slide.shapes.add_picture(str(image_path), left, top, width=width, height=height)
    except Exception as e:
        console.print(f"  [yellow]Warning: Could not add image {image_path}: {e}[/yellow]")


def _slide_title(prs: Presentation, topic: str, subtitle: str, channel: str) -> None:
    slide = _add_slide(prs)
    _set_bg(slide, DARK_BLUE)
    # Channel name top-left
    _add_textbox(slide, channel, Inches(0.4), Inches(0.3), Inches(6), Inches(0.4),
                 font_size=13, color=ACCENT_BLUE, font_name="Segoe UI")
    # Title - improved sizing and alignment
    _add_textbox(slide, topic, Inches(0.5), Inches(1.5), Inches(9.0), Inches(3.0),
                 font_size=54, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Segoe UI", line_spacing=1.3)
    # Subtitle
    _add_textbox(slide, subtitle, Inches(0.5), Inches(4.4), Inches(9.0), Inches(0.8),
                 font_size=24, color=ACCENT_BLUE, align=PP_ALIGN.CENTER, font_name="Segoe UI")
    # "Micro-Skilling" badge with better positioning
    _add_textbox(slide, "⚡ Micro-Skilling Series", Inches(3.0), Inches(5.4), Inches(4.0), Inches(0.5),
                 font_size=16, bold=True, color=LIGHT_GRAY, align=PP_ALIGN.CENTER, font_name="Segoe UI")
    _add_accent_bar(slide)


def _slide_agenda(prs: Presentation, agenda_items: list[str]) -> None:
    slide = _add_slide(prs)
    _set_bg(slide, DARK_BLUE)
    # Title with improved sizing
    _add_textbox(slide, "What You'll Learn", Inches(0.5), Inches(0.4), Inches(9.0), Inches(0.8),
                 font_size=40, bold=True, color=WHITE, font_name="Segoe UI")
    # Accent line
    line = slide.shapes.add_shape(1, Inches(0.5), Inches(1.2), Inches(2.0), Inches(0.08))
    line.fill.solid()
    line.fill.fore_color.rgb = ACCENT_BLUE
    line.line.fill.background()
    # Bullets with improved spacing
    _add_bullet_box(slide, agenda_items, Inches(0.7), Inches(1.5), Inches(8.6), Inches(5.3),
                    font_size=24, color=WHITE, font_name="Segoe UI")
    _add_accent_bar(slide)


def _slide_section_header(prs: Presentation, section: str, icon: str = "") -> None:
    slide = _add_slide(prs)
    _set_bg(slide, ACCENT_BLUE)
    # Add gradient background
    _add_textbox(slide, f"{icon}  {section}" if icon else section,
                 Inches(0.5), Inches(2.5), Inches(9.0), Inches(2.0),
                 font_size=52, bold=True, color=WHITE, align=PP_ALIGN.CENTER, 
                 font_name="Segoe UI", line_spacing=1.2)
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
    # Title with improved sizing and spacing
    _add_textbox(slide, title, Inches(0.4), Inches(0.25), Inches(9.2), Inches(0.75),
                 font_size=36, bold=True, color=WHITE, font_name="Segoe UI")
    # Accent line under title
    line = slide.shapes.add_shape(1, Inches(0.4), Inches(1.05), Inches(2.2), Inches(0.06))
    line.fill.solid()
    line.fill.fore_color.rgb = ACCENT_BLUE
    line.line.fill.background()
    # Bullets with improved spacing
    _add_bullet_box(slide, bullets, Inches(0.7), Inches(1.3), Inches(8.8), Inches(4.8),
                    font_size=22, color=WHITE, font_name="Segoe UI")
    # Optional note with better styling
    if note:
        note_box = slide.shapes.add_shape(1, Inches(0.4), Inches(6.3), Inches(9.2), Inches(0.8))
        note_box.fill.solid()
        note_box.fill.fore_color.rgb = RGBColor(0x2B, 0x4C, 0x7E)
        note_box.line.color.rgb = ACCENT_BLUE
        note_box.line.width = Pt(1)
        _add_textbox(slide, f"💡 {note}", Inches(0.55), Inches(6.38), Inches(9.0), Inches(0.7),
                     font_size=16, color=ACCENT_BLUE, font_name="Segoe UI")
    _add_accent_bar(slide)


def _slide_code(prs: Presentation, title: str, code_lines: list[str], caption: str = "") -> None:
    slide = _add_slide(prs)
    _set_bg(slide, RGBColor(0x1E, 0x1E, 0x2E))  # Dark code background
    # Title with improved sizing
    _add_textbox(slide, title, Inches(0.4), Inches(0.25), Inches(9.2), Inches(0.65),
                 font_size=32, bold=True, color=WHITE, font_name="Segoe UI")
    # Code block background with border
    code_bg = slide.shapes.add_shape(1, Inches(0.3), Inches(1.05), Inches(9.4), Inches(5.5))
    code_bg.fill.solid()
    code_bg.fill.fore_color.rgb = RGBColor(0x0D, 0x1B, 0x2A)
    code_bg.line.color.rgb = ACCENT_BLUE
    code_bg.line.width = Pt(2)

    # Code text with improved formatting
    txBox = slide.shapes.add_textbox(Inches(0.5), Inches(1.15), Inches(9.0), Inches(5.3))
    tf = txBox.text_frame
    tf.word_wrap = False
    for i, line in enumerate(code_lines[:20]):  # max 20 lines
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        run = p.add_run()
        run.text = line
        run.font.size = Pt(17)
        run.font.name = "Courier New"
        # Simple syntax highlight
        if line.strip().startswith("#"):
            run.font.color.rgb = RGBColor(0x6A, 0x99, 0x55)  # green for comments
        elif any(kw in line for kw in ["def ", "class ", "import ", "from ", "return", "if ", "for ", "while "]):
            run.font.color.rgb = RGBColor(0x56, 0x9C, 0xD6)  # blue for keywords
        else:
            run.font.color.rgb = RGBColor(0xD4, 0xD4, 0xD4)
        p.space_after = Pt(2)

    if caption:
        caption_box = slide.shapes.add_shape(1, Inches(0.4), Inches(6.65), Inches(9.2), Inches(0.65))
        caption_box.fill.solid()
        caption_box.fill.fore_color.rgb = RGBColor(0x2B, 0x4C, 0x7E)
        caption_box.line.fill.background()
        _add_textbox(slide, caption, Inches(0.55), Inches(6.73), Inches(9.0), Inches(0.55),
                     font_size=15, color=ACCENT_BLUE, font_name="Segoe UI")
    _add_accent_bar(slide)


def _slide_impact(prs: Presentation, stats: list[tuple[str, str]]) -> None:
    """Business impact slide with stat boxes."""
    slide = _add_slide(prs)
    _set_bg(slide, DARK_BLUE)
    _add_textbox(slide, "Business Impact", Inches(0.5), Inches(0.25), Inches(9.0), Inches(0.75),
                 font_size=40, bold=True, color=WHITE, font_name="Segoe UI")
    # Accent line
    line = slide.shapes.add_shape(1, Inches(0.5), Inches(1.05), Inches(2.2), Inches(0.06))
    line.fill.solid()
    line.fill.fore_color.rgb = ACCENT_BLUE
    line.line.fill.background()

    box_width = Inches(2.8)
    box_height = Inches(2.0)
    for i, (stat, label) in enumerate(stats[:3]):
        x = Inches(0.6 + i * 3.1)
        y = Inches(1.4)
        box = slide.shapes.add_shape(1, x, y, box_width, box_height)
        box.fill.solid()
        box.fill.fore_color.rgb = ACCENT_BLUE
        box.line.color.rgb = RGBColor(0x42, 0xB0, 0xFF)
        box.line.width = Pt(2)
        _add_textbox(slide, stat, x + Inches(0.1), y + Inches(0.2), box_width - Inches(0.2), Inches(0.95),
                     font_size=36, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Segoe UI")
        _add_textbox(slide, label, x + Inches(0.1), y + Inches(1.1), box_width - Inches(0.2), Inches(0.7),
                     font_size=15, color=LIGHT_GRAY, align=PP_ALIGN.CENTER, font_name="Segoe UI")

    _add_accent_bar(slide)


def _slide_content_with_image(prs: Presentation, title: str, bullets: list[str],
                              image_path: Optional[Path] = None, note: str = "") -> None:
    """Content slide with text bullets on left and image on right."""
    slide = _add_slide(prs)
    _set_bg(slide, DARK_BLUE)
    
    # Accent left bar
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0.9), Inches(0.12), Inches(5.8))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT_BLUE
    bar.line.fill.background()
    
    # Title
    _add_textbox(slide, title, Inches(0.4), Inches(0.25), Inches(9.2), Inches(0.75),
                 font_size=36, bold=True, color=WHITE, font_name="Segoe UI")
    # Accent line under title
    line = slide.shapes.add_shape(1, Inches(0.4), Inches(1.05), Inches(2.2), Inches(0.06))
    line.fill.solid()
    line.fill.fore_color.rgb = ACCENT_BLUE
    line.line.fill.background()
    
    # Content area split: left for text, right for image
    if image_path and Path(image_path).exists():
        # Text on left (narrower)
        _add_bullet_box(slide, bullets, Inches(0.7), Inches(1.3), Inches(4.3), Inches(4.8),
                        font_size=20, color=WHITE, font_name="Segoe UI")
        # Image on right
        try:
            _add_image(slide, image_path, Inches(5.2), Inches(1.3), Inches(4.3), Inches(4.8))
        except Exception as e:
            console.print(f"  [yellow]Warning: Could not add image to slide: {e}[/yellow]")
    else:
        # No image, use full width for text
        _add_bullet_box(slide, bullets, Inches(0.7), Inches(1.3), Inches(8.8), Inches(4.8),
                        font_size=22, color=WHITE, font_name="Segoe UI")
    
    # Optional note with better styling
    if note:
        note_box = slide.shapes.add_shape(1, Inches(0.4), Inches(6.3), Inches(9.2), Inches(0.8))
        note_box.fill.solid()
        note_box.fill.fore_color.rgb = RGBColor(0x2B, 0x4C, 0x7E)
        note_box.line.color.rgb = ACCENT_BLUE
        note_box.line.width = Pt(1)
        _add_textbox(slide, f"💡 {note}", Inches(0.55), Inches(6.38), Inches(9.0), Inches(0.7),
                     font_size=16, color=ACCENT_BLUE, font_name="Segoe UI")
    _add_accent_bar(slide)


def _slide_cta(prs: Presentation, next_topic: str, channel: str) -> None:
    slide = _add_slide(prs)
    _set_bg(slide, DARK_BLUE)
    _add_textbox(slide, "Thanks for Watching!", Inches(0.5), Inches(0.4), Inches(9.0), Inches(1.0),
                 font_size=44, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Segoe UI")
    # Accent line
    line = slide.shapes.add_shape(1, Inches(3.2), Inches(1.5), Inches(3.6), Inches(0.08))
    line.fill.solid()
    line.fill.fore_color.rgb = ACCENT_BLUE
    line.line.fill.background()
    
    bullets = [
        "👍  Like if this saved you time or taught you something new",
        f"🔔  Subscribe — next video: {next_topic}",
        "💬  Comment your biggest question below",
        f"📺  {channel}",
    ]
    _add_bullet_box(slide, bullets, Inches(0.6), Inches(1.9), Inches(8.8), Inches(4.2),
                    font_size=22, color=WHITE, font_name="Segoe UI")
    _add_textbox(slide, "⚡ New micro-skilling video every week", Inches(2.0), Inches(6.15),
                 Inches(6.0), Inches(0.6), font_size=18, color=ACCENT_BLUE, align=PP_ALIGN.CENTER, 
                 font_name="Segoe UI", bold=True)
    _add_accent_bar(slide)


def _get_slide_content_from_claude(script: ScriptResult) -> dict:
    """Ask Claude to extract structured slide content from the script."""
    prompt = f"""You are building a professional YouTube Data & AI micro-skilling video for the channel "Data & AI with Varath".
Target audience: working data/AI professionals who want practical, immediately applicable skills.
Extract rich, specific slide content from this script. Be concrete — no generic placeholder text.

Topic: {script.topic}

Script:
{script.full_script[:4000]}

Return EXACTLY this format (no markdown, no code blocks, no extra text):

HOOK_STAT: <one striking fact/stat that opens with pain or surprise, e.g. "80% of Python resource leaks trace back to missing cleanup code — and the fix is 2 lines">

AGENDA:
- <action-oriented outcome 1, e.g. "Understand exactly what X does under the hood">
- <action-oriented outcome 2, e.g. "See a real Before/After comparison with production code">
- <action-oriented outcome 3, e.g. "Write your own X in under 30 lines">
- <action-oriented outcome 4, e.g. "Spot and avoid the 3 mistakes every beginner makes">
- <action-oriented outcome 5, e.g. "Know when X saves you time vs when to skip it">

CONCEPT_TITLE: <concise title, e.g. "How X Works Under the Hood">
CONCEPT_BULLETS:
- <specific mechanism with detail, e.g. "X calls __enter__ on entry and __exit__ on exit — even if an exception is raised">
- <include numbers/facts where possible>
- <third specific idea>
- <fourth specific idea>
- <analogy that makes it click, e.g. "Like a hotel: check-in sets up the room, check-out cleans up — regardless of what you did inside">

CONCEPT_NOTE: <one practical tip that changes how they use it, e.g. "return False in __exit__ lets exceptions propagate — return True silently swallows them">

PROCESS_STEPS:
- <Step 1: verb + what happens, e.g. "Enter: __enter__ runs, resource is acquired">
- <Step 2: verb + what happens, e.g. "Execute: your with-block runs safely">
- <Step 3: verb + what happens, e.g. "Exit: __exit__ always runs, cleanup guaranteed">
- <Step 4: verb + what happens, e.g. "Handle: exceptions are caught, re-raised, or suppressed">

BEFORE_LABEL: <3-4 words, e.g. "Without context manager">
BEFORE_CODE:
<realistic professional code — NOT toy examples. Show actual DB/file/API/lock pattern>
<line 2>
<line 3>
<line 4>
<line 5>
<line 6 — show the repetitive try/finally/close pain>

AFTER_LABEL: <3-4 words, e.g. "With context manager">
AFTER_CODE:
<same operation, now clean — noticeably fewer lines>
<line 2>
<line 3>
<line 4 — automatic cleanup, no try/finally>

CODE_TITLE: <specific action title, e.g. "Writing a Production-Ready File Processor">
CODE_LINES:
# <filename.py>
<import 1>
<import 2>

# Step 1: <what this does>
<code>
<code>

# Step 2: <what this does>
<code>
<code>
<code>

# Step 3: <what this does>
<code>
<code>

<result or print>

CODE_CAPTION: <one sentence: what this code accomplishes and its real-world value>

PITFALLS:
- <Mistake 1 — specific action + consequence, e.g. "Returning True in __exit__ silently swallows ALL exceptions — bugs disappear but are never fixed">
- <Mistake 2 — specific action + consequence>
- <Mistake 3 — specific action + consequence>

IMPACT_STATS:
<specific number, e.g. "73%"> | <concise label with context, e.g. "less code vs equivalent try/finally">
<specific number, e.g. "4.2h"> | <concise label, e.g. "saved per week on resource cleanup bugs">
<specific number, e.g. "$50K+"> | <concise label, e.g. "salary premium for senior Python engineers">

KEY_TAKEAWAYS:
- <concrete action they can take TODAY>
- <specific knowledge that changes how they code>
- <career/business value with a number if possible>
- <next practice step, e.g. "Replace your next try/finally with a context manager — takes 2 minutes">
- <meta insight that sticks>

NEXT_TOPIC: <logical follow-on video, e.g. "Python Decorators — wrap any function with one line">
"""

    raw = llm_client.chat(prompt, max_tokens=2500, temperature=0.3)
    return _parse_slide_content(raw)


def _parse_slide_content(raw: str) -> dict:
    """Parse the structured slide content from Claude's response."""
    result = {
        "hook_stat": "",
        "agenda": [],
        "concept_title": "Core Concept",
        "concept_bullets": [],
        "concept_note": "",
        "process_steps": [],
        "before_label": "Without",
        "before_code": [],
        "after_label": "With",
        "after_code": [],
        "code_title": "Demo: Hands-On Code",
        "code_lines": [],
        "code_caption": "",
        "pitfalls": [],
        "impact_stats": [],
        "key_takeaways": [],
        "next_topic": "Next topic coming soon",
    }

    def extract_block(key: str, text: str) -> list[str]:
        pattern = rf"^{key}:\s*\n((?:(?!^[A-Z_]{{3,}}:)[\s\S])*)"
        m = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if not m:
            return []
        lines = [l.strip().lstrip("- ").strip() for l in m.group(1).strip().split("\n") if l.strip()]
        return lines

    def extract_value(key: str, text: str) -> str:
        m = re.search(rf"^{key}:\s*(.+)", text, re.IGNORECASE | re.MULTILINE)
        return m.group(1).strip() if m else ""

    result["hook_stat"]       = extract_value("HOOK_STAT", raw)
    result["agenda"]          = extract_block("AGENDA", raw)[:5]
    result["concept_title"]   = extract_value("CONCEPT_TITLE", raw) or "Core Concept"
    result["concept_bullets"] = extract_block("CONCEPT_BULLETS", raw)[:5]
    result["concept_note"]    = extract_value("CONCEPT_NOTE", raw)
    result["process_steps"]   = extract_block("PROCESS_STEPS", raw)[:4]
    result["before_label"]    = extract_value("BEFORE_LABEL", raw) or "Without"
    result["before_code"]     = extract_block("BEFORE_CODE", raw)[:8]
    result["after_label"]     = extract_value("AFTER_LABEL", raw) or "With"
    result["after_code"]      = extract_block("AFTER_CODE", raw)[:6]
    result["code_title"]      = extract_value("CODE_TITLE", raw) or "Demo: Hands-On Code"
    result["code_lines"]      = extract_block("CODE_LINES", raw)[:19]
    result["code_caption"]    = extract_value("CODE_CAPTION", raw)
    result["pitfalls"]        = extract_block("PITFALLS", raw)[:3]
    result["key_takeaways"]   = extract_block("KEY_TAKEAWAYS", raw)[:5]
    result["next_topic"]      = extract_value("NEXT_TOPIC", raw) or "Coming Soon"

    # Impact stats — "number | label" format
    impact_raw = extract_block("IMPACT_STATS", raw)
    for line in impact_raw[:3]:
        if "|" in line:
            parts = line.split("|", 1)
            result["impact_stats"].append((parts[0].strip(), parts[1].strip()))
        elif line:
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
    
    # Generate diagram for concept slide
    diagram_dir = output_path.parent / "diagrams"
    diagram_dir.mkdir(exist_ok=True)
    diagram_path = None
    try:
        diagram_path = diagram_generator.generate_diagram(
            script.topic,
            script.full_script,
            diagram_dir / f"{_safe_filename(script.topic)}_diagram.png"
        )
    except Exception as e:
        console.print(f"  [yellow]Note: Diagram generation skipped ({e})[/yellow]")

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

    # Concept slide with diagram
    _slide_content_with_image(prs, content["concept_title"], 
                             content["concept_bullets"] or ["Core idea here"],
                             image_path=diagram_path,
                             note=content["concept_note"])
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
