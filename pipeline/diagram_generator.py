"""
diagram_generator.py — Auto-generate relevant diagrams for slides.

Generates:
  - Architecture diagrams (showing system components and flows)
  - Data pipeline diagrams
  - Comparison charts
  - Process flow diagrams

Uses matplotlib and PIL for simple, clean diagram generation.
"""

import io
import re
from pathlib import Path
from typing import Optional, Tuple

try:
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False

from PIL import Image, ImageDraw, ImageFont
from rich.console import Console

console = Console()

# Colors matching brand
DARK_BLUE = "#1E3A5F"
ACCENT_BLUE = "#2196F3"
WHITE = "#FFFFFF"
GRAY = "#666666"
LIGHT_GRAY = "#F5F5F5"
GREEN = "#27AE60"


def _get_diagram_type(script_content: str) -> str:
    """Infer diagram type from script content."""
    script_lower = script_content.lower()
    
    if any(word in script_lower for word in ["architecture", "component", "system", "module"]):
        return "architecture"
    elif any(word in script_lower for word in ["pipeline", "flow", "process", "step"]):
        return "pipeline"
    elif any(word in script_lower for word in ["compare", "vs", "versus", "advantage", "benefit"]):
        return "comparison"
    elif any(word in script_lower for word in ["workflow", "sequence", "stage", "phase"]):
        return "workflow"
    else:
        return "generic"


def _create_architecture_diagram(output_path: Path, topic: str = "") -> bool:
    """Create a system architecture diagram."""
    if not MATPLOTLIB_AVAILABLE:
        return False
    
    try:
        fig, ax = plt.subplots(1, 1, figsize=(10, 6), dpi=100)
        fig.patch.set_facecolor(DARK_BLUE)
        ax.set_facecolor(DARK_BLUE)
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 6)
        ax.axis("off")

        # Title
        ax.text(5, 5.6, "System Architecture", fontsize=20, weight="bold",
                ha="center", color=WHITE)
        
        # Components (boxes)
        components = [
            ("Data\nSource", 1.5, 3.5, ACCENT_BLUE),
            ("Processing\nEngine", 4, 3.5, ACCENT_BLUE),
            ("Storage", 6.5, 3.5, ACCENT_BLUE),
            ("API\nEndpoint", 9, 3.5, ACCENT_BLUE),
        ]
        
        for comp_name, x, y, color in components:
            box = FancyBboxPatch((x - 0.6, y - 0.5), 1.2, 1.0,
                                boxstyle="round,pad=0.1", 
                                edgecolor=WHITE, facecolor=color,
                                linewidth=2, alpha=0.9)
            ax.add_patch(box)
            ax.text(x, y, comp_name, fontsize=11, weight="bold",
                   ha="center", va="center", color=WHITE)
        
        # Arrows connecting components
        for i in range(len(components) - 1):
            x1 = components[i][1] + 0.6
            x2 = components[i + 1][1] - 0.6
            y = components[i][2]
            arrow = FancyArrowPatch((x1, y), (x2, y),
                                  arrowstyle="-|>", mutation_scale=20,
                                  color=ACCENT_BLUE, linewidth=2.5)
            ax.add_patch(arrow)
        
        # Feedback loop
        arrow_back = FancyArrowPatch((8.4, 3), (2.1, 3),
                                    arrowstyle="-|>", mutation_scale=15,
                                    color=GREEN, linewidth=2, linestyle="dashed",
                                    connectionstyle="arc3,rad=.5")
        ax.add_patch(arrow_back)
        ax.text(5, 1.8, "Feedback Loop", fontsize=10, ha="center",
               color=GREEN, weight="bold")
        
        plt.tight_layout()
        plt.savefig(str(output_path), facecolor=DARK_BLUE, bbox_inches="tight", dpi=100)
        plt.close()
        return True
    except Exception as e:
        console.print(f"  [yellow]Warning: Architecture diagram failed: {e}[/yellow]")
        return False


def _create_pipeline_diagram(output_path: Path, steps: list[str] = None) -> bool:
    """Create a data pipeline flow diagram."""
    if not MATPLOTLIB_AVAILABLE:
        return False
    
    try:
        fig, ax = plt.subplots(1, 1, figsize=(12, 5), dpi=100)
        fig.patch.set_facecolor(DARK_BLUE)
        ax.set_facecolor(DARK_BLUE)
        ax.set_xlim(0, 12)
        ax.set_ylim(0, 5)
        ax.axis("off")

        # Title
        ax.text(6, 4.6, "Data Pipeline", fontsize=20, weight="bold",
                ha="center", color=WHITE)

        # Default pipeline stages
        if not steps:
            steps = ["Ingest", "Transform", "Aggregate", "Visualize"]

        step_positions = [(i + 1.5) for i in range(len(steps))]
        box_width = 1.8 / len(steps) * 2

        for i, step in enumerate(steps):
            x = 2 + i * 2.2
            y = 2.5
            # Box
            box = FancyBboxPatch((x - 0.8, y - 0.5), 1.6, 1.0,
                                boxstyle="round,pad=0.08",
                                edgecolor=WHITE, facecolor=ACCENT_BLUE,
                                linewidth=2, alpha=0.85)
            ax.add_patch(box)
            ax.text(x, y, step, fontsize=12, weight="bold",
                   ha="center", va="center", color=WHITE)

            # Arrow to next step
            if i < len(steps) - 1:
                arrow = FancyArrowPatch((x + 0.8, y), (x + 1.4, y),
                                      arrowstyle="-|>", mutation_scale=20,
                                      color=ACCENT_BLUE, linewidth=2.5)
                ax.add_patch(arrow)

        plt.tight_layout()
        plt.savefig(str(output_path), facecolor=DARK_BLUE, bbox_inches="tight", dpi=100)
        plt.close()
        return True
    except Exception as e:
        console.print(f"  [yellow]Warning: Pipeline diagram failed: {e}[/yellow]")
        return False


def _create_comparison_diagram(output_path: Path, 
                               items: list[Tuple[str, str, str]] = None) -> bool:
    """Create a comparison chart (Traditional vs Modern approach)."""
    if not MATPLOTLIB_AVAILABLE:
        return False
    
    try:
        fig, ax = plt.subplots(1, 1, figsize=(11, 6), dpi=100)
        fig.patch.set_facecolor(DARK_BLUE)
        ax.set_facecolor(DARK_BLUE)
        ax.set_xlim(0, 11)
        ax.set_ylim(0, 6)
        ax.axis("off")

        # Title
        ax.text(5.5, 5.6, "Traditional vs Modern", fontsize=20, weight="bold",
                ha="center", color=WHITE)

        # Comparison items
        if not items:
            items = [
                ("Speed", "Slow", "Fast"),
                ("Cost", "High", "Low"),
                ("Scalability", "Limited", "Unlimited"),
            ]

        y_start = 4.8
        for i, (label, traditional, modern) in enumerate(items):
            y = y_start - (i * 1.3)
            
            # Label
            ax.text(0.5, y, label, fontsize=12, weight="bold", color=WHITE, va="center")
            
            # Traditional box
            trad_box = FancyBboxPatch((2.0, y - 0.35), 2.5, 0.7,
                                     boxstyle="round,pad=0.05",
                                     edgecolor="#FF6B6B", facecolor="#FF6B6B",
                                     linewidth=2, alpha=0.7)
            ax.add_patch(trad_box)
            ax.text(3.25, y, traditional, fontsize=11, weight="bold",
                   ha="center", va="center", color=WHITE)
            
            # VS
            ax.text(5.5, y, "VS", fontsize=11, weight="bold",
                   ha="center", va="center", color=ACCENT_BLUE)
            
            # Modern box
            modern_box = FancyBboxPatch((6.5, y - 0.35), 2.5, 0.7,
                                       boxstyle="round,pad=0.05",
                                       edgecolor=GREEN, facecolor=GREEN,
                                       linewidth=2, alpha=0.7)
            ax.add_patch(modern_box)
            ax.text(7.75, y, modern, fontsize=11, weight="bold",
                   ha="center", va="center", color=WHITE)

        plt.tight_layout()
        plt.savefig(str(output_path), facecolor=DARK_BLUE, bbox_inches="tight", dpi=100)
        plt.close()
        return True
    except Exception as e:
        console.print(f"  [yellow]Warning: Comparison diagram failed: {e}[/yellow]")
        return False


def _create_generic_diagram(output_path: Path) -> bool:
    """Create a generic concept diagram."""
    if not MATPLOTLIB_AVAILABLE:
        return False
    
    try:
        fig, ax = plt.subplots(1, 1, figsize=(10, 6), dpi=100)
        fig.patch.set_facecolor(DARK_BLUE)
        ax.set_facecolor(DARK_BLUE)
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 6)
        ax.axis("off")

        # Title
        ax.text(5, 5.5, "Key Concept", fontsize=20, weight="bold",
                ha="center", color=WHITE)

        # Central concept
        center_box = FancyBboxPatch((4, 3.5), 2, 1.2,
                                   boxstyle="round,pad=0.1",
                                   edgecolor=WHITE, facecolor=ACCENT_BLUE,
                                   linewidth=3, alpha=0.9)
        ax.add_patch(center_box)
        ax.text(5, 4.1, "Core Concept", fontsize=13, weight="bold",
               ha="center", va="center", color=WHITE)

        # Supporting elements around center
        elements = [
            ("Efficiency", 1.5, 4.5, GREEN),
            ("Scalability", 8.5, 4.5, GREEN),
            ("Performance", 1.5, 1.5, GREEN),
            ("Integration", 8.5, 1.5, GREEN),
        ]

        for elem_name, x, y, color in elements:
            elem_box = FancyBboxPatch((x - 0.7, y - 0.4), 1.4, 0.8,
                                     boxstyle="round,pad=0.05",
                                     edgecolor=color, facecolor=color,
                                     linewidth=1.5, alpha=0.6)
            ax.add_patch(elem_box)
            ax.text(x, y, elem_name, fontsize=10, weight="bold",
                   ha="center", va="center", color=WHITE)
            
            # Connect to center
            if x < 5:
                arrow = FancyArrowPatch((x + 0.7, y), (4, 4.1),
                                      arrowstyle="->", mutation_scale=15,
                                      color=GRAY, linewidth=1.5, alpha=0.5)
            else:
                arrow = FancyArrowPatch((x - 0.7, y), (6, 4.1),
                                      arrowstyle="->", mutation_scale=15,
                                      color=GRAY, linewidth=1.5, alpha=0.5)
            ax.add_patch(arrow)

        plt.tight_layout()
        plt.savefig(str(output_path), facecolor=DARK_BLUE, bbox_inches="tight", dpi=100)
        plt.close()
        return True
    except Exception as e:
        console.print(f"  [yellow]Warning: Generic diagram failed: {e}[/yellow]")
        return False


def generate_diagram(topic: str, script_content: str, output_path: Optional[Path] = None) -> Optional[Path]:
    """
    Auto-generate a relevant diagram for a video topic.
    
    Args:
        topic: Video topic name
        script_content: Full script content
        output_path: Where to save the diagram
    
    Returns:
        Path to generated diagram, or None if failed
    """
    if not MATPLOTLIB_AVAILABLE:
        console.print("  [yellow]matplotlib not available, skipping diagrams[/yellow]")
        return None
    
    output_path = output_path or Path(f"/tmp/diagram_{topic[:30]}.png")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    diagram_type = _get_diagram_type(script_content)
    
    console.print(f"  → Generating {diagram_type} diagram...")
    
    if diagram_type == "architecture":
        ok = _create_architecture_diagram(output_path, topic)
    elif diagram_type == "pipeline":
        ok = _create_pipeline_diagram(output_path)
    elif diagram_type == "comparison":
        ok = _create_comparison_diagram(output_path)
    else:
        ok = _create_generic_diagram(output_path)
    
    if ok and output_path.exists():
        console.print(f"  ✓ Diagram generated → {output_path.name}")
        return output_path
    
    return None
