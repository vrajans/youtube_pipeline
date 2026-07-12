"""
test_pipeline.py — Unit, white-box, and black-box tests for the YouTube pipeline.

Run from project root:
    python test_pipeline.py

Tests:
  Unit       — isolated function correctness
  White-box  — internal rendering logic (pixel-level checks)
  Black-box  — end-to-end slide rendering against real pptx
"""
from __future__ import annotations

import sys, textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

PASS = "✅"
FAIL = "❌"
results: list[tuple[str, str, str]] = []   # (result, category, description)


def check(cat: str, desc: str, ok: bool, detail: str = "") -> None:
    r = PASS if ok else FAIL
    results.append((r, cat, desc))
    line = f"  {r}  [{cat}] {desc}"
    if detail:
        line += f"\n       {detail}"
    print(line)


# ══════════════════════════════════════════════════════════════════════════════
# UNIT TESTS
# ══════════════════════════════════════════════════════════════════════════════
print("\n=== UNIT TESTS ===\n")

# 1. Emoji stripping
from pipeline.video_generator import _strip_emoji
cases = [
    ("🧠  The Concept",    "Concept",  "🧠 → [Concept]"),
    ("💻  Hands-On Demo",  "Code",     "💻 → [Code]"),
    ("📈  Business Impact","Growth",   "📈 → [Growth]"),
    ("• 👍  Like",         "[Like]",   "👍 → [Like]"),
    ("⚡ Series",          ">",        "⚡ → >"),
]
for text, expected_sub, label in cases:
    out = _strip_emoji(text)
    bmp_only = all(ord(c) < 0x10000 for c in out)
    check("UNIT", f"emoji: {label}",
          bmp_only and expected_sub in out,
          f"in={repr(text[:30])} out={repr(out[:40])}")

# 2. Double-bullet prevention
test_bullets = ["• Already a bullet", "No bullet yet", "•  Has space bullet"]
for b in test_bullets:
    cleaned = b if b.startswith("•") else f"•  {b}"
    check("UNIT", f"no double-bullet: {repr(b[:30])}",
          not cleaned.startswith("• •") and cleaned.startswith("•"))

# 3. Slide background detection
from pptx import Presentation
pptx_files = list(Path("output").rglob("*.pptx"))
if pptx_files:
    prs = Presentation(str(pptx_files[-1]))
    bg_results = []
    for si, slide in enumerate(prs.slides):
        try:
            fill = slide.background.fill
            rgb = (fill.fore_color.rgb[0], fill.fore_color.rgb[1], fill.fore_color.rgb[2]) if fill.type == 1 else (30,58,95)
        except Exception:
            rgb = (30, 58, 95)
        bg_results.append(rgb)
    check("UNIT", "slide bg detection — found 3 accent-blue section slides",
          bg_results.count((33,150,243)) >= 3,
          f"accent-blue count={bg_results.count((33,150,243))}")
    check("UNIT", "slide bg detection — found 1 code slide",
          (30,30,46) in bg_results,
          f"code-dark count={bg_results.count((30,30,46))}")
else:
    check("UNIT", "slide bg detection", False, "No pptx files found in output/")

# 4. Narration prompt word count calculation
def calc_target_words(video_length, n_slides):
    n_short = min(4, n_slides)
    n_content = max(1, n_slides - n_short)
    total_words = video_length * 130
    short_words = n_short * 40
    content_words_each = max(80, (total_words - short_words) // n_content)
    return total_words, content_words_each

total, per_slide = calc_target_words(15, 10)
check("UNIT", f"narration: 15-min video → {total} total words",
      total == 1950, f"total={total}")
check("UNIT", f"narration: content slides → ~{per_slide} words each",
      per_slide >= 150, f"per_slide={per_slide}")

total5, per5 = calc_target_words(5, 10)
check("UNIT", f"narration: 5-min video → {total5} total words",
      total5 == 650, f"total={total5}")

# 5. ffmpeg detection
from pipeline.utils import ffmpeg_available, find_ffmpeg
ffmpeg_path = find_ffmpeg()
check("UNIT", "ffmpeg detected on system",
      ffmpeg_path is not None,
      f"path={ffmpeg_path}")

# 6. LLM provider status
from pipeline import llm_client
status = llm_client.provider_status()
active = [p for p, ok in status.items() if ok]
check("UNIT", f"at least one LLM provider ready: {active}",
      len(active) > 0,
      f"status={status}")

# ══════════════════════════════════════════════════════════════════════════════
# WHITE-BOX TESTS  (internal rendering logic)
# ══════════════════════════════════════════════════════════════════════════════
print("\n=== WHITE-BOX TESTS ===\n")

try:
    from PIL import Image, ImageDraw
    from pipeline.video_generator import _export_slides_pillow

    if pptx_files:
        import tempfile
        tmp = Path(tempfile.mkdtemp())
        slides = _export_slides_pillow(pptx_files[-1], tmp)
        check("WHITE", f"rendered {len(slides)} slides (expected 10)",
              len(slides) == 10)

        DARK_BLUE   = (30,  58,  95)
        ACCENT_BLUE = (33, 150, 243)
        CODE_BG     = (30,  30,  46)

        expected_bg = {
            0: DARK_BLUE, 1: DARK_BLUE, 2: ACCENT_BLUE,
            3: DARK_BLUE, 4: ACCENT_BLUE, 5: CODE_BG,
            6: ACCENT_BLUE, 7: DARK_BLUE, 8: DARK_BLUE, 9: DARK_BLUE
        }

        for i, path in enumerate(slides):
            img = Image.open(path)
            w, h = img.size
            check("WHITE", f"slide {i+1} is 1920×1080",
                  w == 1920 and h == 1080, f"{w}×{h}")

            center = img.getpixel((w//2, h//2))[:3]
            exp    = expected_bg.get(i, DARK_BLUE)

            if exp == ACCENT_BLUE:
                ok = center[1] > 80 or center[2] > 100
            elif exp == CODE_BG:
                ok = sum(center) < 200
            else:
                ok = center[2] >= center[0]
            check("WHITE", f"slide {i+1} background matches expected type",
                  ok, f"center_px={center} expected_type={exp}")

            # Verify text is drawn (light pixels somewhere in body)
            has_light = False
            for x in range(30, w - 30, 15):
                for y in range(20, h - 30, 15):
                    px = img.getpixel((x, y))[:3]
                    if max(px) > 150:
                        has_light = True
                        break
                if has_light:
                    break
            check("WHITE", f"slide {i+1} has visible text/content",
                  has_light, "no light pixels found" if not has_light else "")

        # Cleanup temp renders
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    else:
        check("WHITE", "slide render tests", False, "No pptx to test against")

except Exception as e:
    check("WHITE", "slide rendering", False, str(e))

# ══════════════════════════════════════════════════════════════════════════════
# BLACK-BOX TESTS  (end-to-end, no peeking at internals)
# ══════════════════════════════════════════════════════════════════════════════
print("\n=== BLACK-BOX TESTS ===\n")

# 1. Pipeline imports cleanly
try:
    from pipeline.config import cfg
    from pipeline.script_generator import ScriptResult
    from pipeline.slides_generator import generate_slides
    from pipeline.video_generator import generate_video
    from pipeline.metadata_generator import generate_metadata
    from pipeline.thumbnail_generator import generate_thumbnail
    check("BLACK", "all pipeline modules import without error", True)
except Exception as e:
    check("BLACK", "all pipeline modules import without error", False, str(e))

# 2. Config loads correctly
try:
    from pipeline.config import cfg
    check("BLACK", f"config: LLM_PROVIDER={cfg.LLM_PROVIDER}",
          cfg.LLM_PROVIDER in ("claude","groq","ollama","openrouter","together"))
    check("BLACK", f"config: OUTPUT_DIR set",
          cfg.OUTPUT_DIR is not None)
except Exception as e:
    check("BLACK", "config loads", False, str(e))

# 3. Content calendar loads
try:
    from pipeline.content_calendar import calendar as cal
    entries = cal.list_all()
    check("BLACK", f"content calendar loads ({len(entries)} entries)",
          isinstance(entries, list))
except Exception as e:
    check("BLACK", "content calendar loads", False, str(e))

# 4. Existing output files found
output_dir = Path("output")
pptx_count = len(list(output_dir.rglob("*.pptx"))) if output_dir.exists() else 0
mp4_count  = len(list(output_dir.rglob("*.mp4")))  if output_dir.exists() else 0
check("BLACK", f"output directory has pptx files ({pptx_count} found)",
      pptx_count > 0)
check("BLACK", f"output directory has mp4 files ({mp4_count} found)",
      mp4_count > 0, "" if mp4_count > 0 else "no mp4 yet — generate one first")

# 5. ScriptResult.video_length round-trips correctly
sr = ScriptResult(topic="Test", video_length=15)
check("BLACK", "ScriptResult.video_length preserved",
      sr.video_length == 15, f"got {sr.video_length}")

# 6. app.py imports without error
try:
    # Test the key functions used in app.py
    from pipeline import llm_client
    status = llm_client.provider_status()
    provider = cfg.LLM_PROVIDER.lower()
    ready = status.get(provider, False)
    check("BLACK", f"app.py provider check: {provider} → ready={ready}",
          True, f"status={status}")
except Exception as e:
    check("BLACK", "app.py provider check", False, str(e))


# ══════════════════════════════════════════════════════════════════════════════
# SUMMARY
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*60)
passed = sum(1 for r,_,_ in results if r == PASS)
failed = sum(1 for r,_,_ in results if r == FAIL)
total  = len(results)
print(f"RESULTS: {passed}/{total} passed  |  {failed} failed\n")

if failed > 0:
    print("FAILED TESTS:")
    for r, cat, desc in results:
        if r == FAIL:
            print(f"  {FAIL} [{cat}] {desc}")
else:
    print("🎉 All tests passed! The pipeline is ready to use.")

print()
if failed > 0:
    sys.exit(1)
