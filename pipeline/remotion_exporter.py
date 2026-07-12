"""
remotion_exporter.py — Exports slide_data.json for Remotion renderer.

Usage
-----
    from pipeline.remotion_exporter import RemotionExporter, render_with_remotion

    exporter = RemotionExporter(short_data)
    json_path = exporter.export("remotion/public/slide_data.json")
    mp4_path  = render_with_remotion(json_path, out_mp4="output/ai_agents/s2e1.mp4")
"""
from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional

from rich.console import Console

console = Console()

REMOTION_DIR = Path(__file__).parent.parent / "remotion"


# ── Data classes mirror TypeScript types ──────────────────────────────────────

@dataclass
class PillData:
    label: str
    color: str   # "purple" | "green" | "red" | "yellow" | "cyan" | "orange"

@dataclass
class CardData:
    title: str
    body:  str
    color: str
    bg:    Optional[str] = None

@dataclass
class StepData:
    title: str
    body:  str
    color: str

@dataclass
class SlideData:
    id:              int
    type:            str
    start_frame:     int
    duration_frames: int
    narration:       str
    heading:         Optional[str]      = None
    subheading:      Optional[str]      = None
    tagline:         Optional[str]      = None
    pills:           list               = field(default_factory=list)
    steps:           list               = field(default_factory=list)
    repeat_label:    Optional[str]      = None
    cards:           list               = field(default_factory=list)
    impact_lines:    list               = field(default_factory=list)
    warning_card:    Optional[CardData] = None
    left_card:       Optional[CardData] = None
    right_card:      Optional[CardData] = None
    vs_label:        Optional[str]      = None
    stop_card:       Optional[CardData] = None
    start_card:      Optional[CardData] = None
    action_card:     Optional[CardData] = None
    channel_tag:     Optional[str]      = None

@dataclass
class ShortData:
    title:      str
    series:     str
    episode:    int
    accent:     str
    bg:         str
    channel:    str
    fps:        int
    audio_path: str
    slides:     list = field(default_factory=list)


# ── Exporter ──────────────────────────────────────────────────────────────────

class RemotionExporter:
    def __init__(self, data: ShortData):
        self.data = data

    def export(self, path="remotion/public/slide_data.json") -> Path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)

        def _clean(obj):
            if isinstance(obj, list):
                return [_clean(i) for i in obj]
            if hasattr(obj, "__dataclass_fields__"):
                return {k: _clean(v) for k, v in asdict(obj).items()
                        if v is not None and v != []}
            return obj

        payload = _clean(self.data)
        # Wrap in {"data": ...} to match Remotion composition's defaultProps shape
        out.write_text(json.dumps({"data": payload}, indent=2), encoding="utf-8")
        console.print(f"  [green]Remotion JSON exported:[/green] {out}")
        return out

    def copy_audio(self, src_audio: Path) -> Path:
        dest = REMOTION_DIR / "public" / "audio" / src_audio.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src_audio, dest)
        console.print(f"  [dim]Audio copied to {dest}[/dim]")
        return dest


# ── Renderer ──────────────────────────────────────────────────────────────────

def render_with_remotion(json_path, out_mp4="output/short_remotion.mp4", fps=30):
    """
    Render slide_data.json to MP4 via Remotion CLI.
    JSON must be in {"data": ShortData} format.
    Requires: npm install done inside remotion/
    """
    json_path = Path(json_path)
    out_mp4   = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    # Ensure JSON is in remotion/public/
    public_json = REMOTION_DIR / "public" / "slide_data.json"
    public_json.parent.mkdir(parents=True, exist_ok=True)
    if json_path.resolve() != public_json.resolve():
        shutil.copy(json_path, public_json)

    # Compute total frames from JSON
    raw    = json.loads(public_json.read_text())
    slides = raw.get("data", raw).get("slides", [])
    if slides:
        last         = max(slides, key=lambda s: s["start_frame"] + s["duration_frames"])
        total_frames = last["start_frame"] + last["duration_frames"]
    else:
        total_frames = 630

    console.print(
        f"  [cyan]Rendering {total_frames} frames "
        f"({total_frames / fps:.1f}s) @ {fps}fps via Remotion...[/cyan]"
    )

    # On Windows, npm CLI tools need the .cmd extension when called via subprocess
    import sys as _sys
    npx = "npx.cmd" if _sys.platform == "win32" else "npx"

    cmd = [
        npx, "remotion", "render",
        "src/index.ts", "Short",
        str(out_mp4.resolve()),
        "--props=public/slide_data.json",
        "--frames=0-" + str(total_frames - 1),
        "--log=verbose",
    ]

    result = subprocess.run(cmd, cwd=str(REMOTION_DIR), text=True)

    if result.returncode != 0:
        raise RuntimeError("Remotion render failed (exit " + str(result.returncode) + ")")

    console.print(f"  [bold green]Remotion MP4 ready:[/bold green] {out_mp4}")
    return out_mp4
