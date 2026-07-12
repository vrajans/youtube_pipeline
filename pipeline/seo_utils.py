"""
seo_utils.py -- Auto-generate YouTube upload metadata alongside video builds.

Called at the end of build_short() in every Short script. Produces a
youtube_metadata.md file in the same output directory as the video,
containing everything needed to upload and optimise the video on YouTube.

Auto-derived from the script's own content (no AI call needed):
  - Hook extracted from narration[0]
  - Key terms from ALL_CAPS words across all narrations
  - Titles, description, tags, thumbnail notes, pinned comment

Usage
-----
    from pipeline.seo_utils import generate_seo_metadata

    # At the end of build_short(), after the video is written:
    generate_seo_metadata(
        video_title  = "RAG vs Fine-Tuning: When to Use Which?",
        narrations   = NARRATIONS,
        output_dir   = OUTPUT_DIR,
        accent_color = ACCENT,
        series_id    = "S1",
        episode      = 1,
        channel      = "Data & AI with Varath",
    )
"""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path


# Standard channel hashtags always included
_CHANNEL_TAGS = [
    "DataEngineering", "AIEngineering", "MachineLearning", "DataScience",
    "GenerativeAI", "LLM", "shorts", "youtubeshorts",
    "DataAndAIWithVarath",
]

# Core topic tag clusters -- matched by keyword presence in narrations
_TOPIC_CLUSTERS = {
    "RAG": ["RAG", "RetrievalAugmentedGeneration", "VectorDatabase",
            "Embeddings", "LLMRetrieval", "PrivateData"],
    "FINE-TUNING": ["FineTuning", "LLMFineTuning", "ModelTraining",
                    "LLMBehavior", "OutputFormat"],
    "CONTEXT": ["ContextEngineering", "ContextWindow", "PromptEngineering",
                "LLMContext", "SystemPrompt"],
    "AGENT": ["AIAgents", "LLMAgents", "AgentWorkflow", "AutomationAI"],
    "DBT": ["dbt", "DataBuild", "DataTransformation", "DataModeling", "SQL"],
    "AIRFLOW": ["ApacheAirflow", "WorkflowOrchestration", "DataPipeline", "ETL"],
    "SPARK": ["ApacheSpark", "BigData", "DistributedComputing"],
    "SNOWFLAKE": ["Snowflake", "CloudDataWarehouse", "DataWarehouse"],
    "LLM": ["LargeLanguageModels", "ChatGPT", "GPT", "Claude", "AIModels"],
    "PIPELINE": ["DataPipeline", "ETL", "ELT", "DataEngineering"],
}


def _extract_key_terms(narrations: list[str]) -> list[str]:
    """Extract ALL_CAPS words (>=3 chars) from narrations as key terms."""
    terms = set()
    for n in narrations:
        for word in n.split():
            clean = re.sub(r"[^A-Za-z0-9\-]", "", word)
            if clean == clean.upper() and len(clean) >= 3 and not clean.isdigit():
                terms.add(clean)
    return sorted(terms)


def _pick_topic_tags(narrations: list[str], key_terms: list[str]) -> list[str]:
    """Select topic-specific tags based on what key terms appear in narrations."""
    all_text = " ".join(narrations).upper()
    tags = []
    for keyword, cluster_tags in _TOPIC_CLUSTERS.items():
        if keyword in all_text or keyword in key_terms:
            tags.extend(cluster_tags)
    return list(dict.fromkeys(tags))  # deduplicate, preserve order


def _extract_hook(narration_0: str) -> str:
    """First sentence of the opening narration."""
    sentences = re.split(r"[.!?]", narration_0.strip())
    return sentences[0].strip() if sentences else narration_0[:80]


def _make_titles(video_title: str, hook: str, key_terms: list[str]) -> tuple[str, str, str]:
    """Generate 3 title variants. A = recommended."""
    # Title A: use the exact video_title + #shorts
    a = "{} #shorts".format(video_title)

    # Title B: hook as question or reframe
    hook_clean = hook.rstrip(".")
    if "?" in hook_clean:
        b = "{} #AIEngineering #shorts".format(hook_clean)
    else:
        b = "{}. Here's the truth. #shorts".format(hook_clean)

    # Title C: keyword-first SEO title
    primary = key_terms[0].title() if key_terms else video_title.split()[0]
    c = "{} Explained in 60 Seconds #DataEngineering #shorts".format(primary)

    return a, b, c


def _make_description(video_title: str, narrations: list[str],
                      channel: str, key_terms: list[str]) -> str:
    """Build a short description from narration content + CTAs."""
    hook = _extract_hook(narrations[0])
    # Take the key insight line -- last meaningful narration before the CTA
    insight_narration = narrations[-2] if len(narrations) >= 2 else narrations[0]
    insight = insight_narration.strip().rstrip(".")

    # Build hashtag line from key terms + channel tags
    hashtags = ["#" + t for t in (_CHANNEL_TAGS + key_terms[:6])]
    hashtag_line = " ".join(hashtags[:16])

    desc = """{hook}

{insight}

Full breakdown + code examples on the channel.

---
Subscribe for 2-min AI engineering concepts every week
Like if this changed how you think about it

{hashtags}""".format(hook=hook, insight=insight, hashtags=hashtag_line)
    return desc


def _make_tags(topic_tags: list[str], key_terms: list[str]) -> str:
    """Produce the flat comma-separated tag string for YouTube."""
    base = [
        "AI engineering", "data engineering", "machine learning",
        "generative AI", "LLM tutorial", "AI for engineers",
        "tech shorts", "data science shorts", "AI explained",
    ]
    kt_tags = [t.lower().replace("-", " ") for t in key_terms[:8]]
    topic_lower = [t.lower() for t in topic_tags[:10]]
    all_tags = list(dict.fromkeys(base + kt_tags + topic_lower))
    return ", ".join(all_tags[:30])


def _make_thumbnail_notes(video_title: str, key_terms: list[str],
                          accent_color: str) -> str:
    primary = key_terms[0] if key_terms else video_title.split()[0]
    secondary = key_terms[1] if len(key_terms) > 1 else ""
    return """Layout: Split or bold-text card
- Main text : "{primary}" (large, accent colour {accent})
- Sub-text  : "{secondary}" or key insight phrase
- Background: dark ({bg}) with accent border
- Face cam  : optional top-right corner, reacting expression
- Avoid     : putting the full title on thumbnail -- use the insight instead""".format(
        primary=primary,
        secondary=secondary,
        accent=accent_color,
        bg="#05080E",
    )


def _make_pinned_comment(narrations: list[str], key_terms: list[str]) -> str:
    """Build an engagement-driving pinned comment from the script mental model."""
    hook = _extract_hook(narrations[0])
    # Collect 2-3 key lines from the middle slides
    lines = []
    for n in narrations[1:-1]:
        sentences = re.split(r"[.!?]", n.strip())
        for s in sentences:
            s = s.strip()
            if len(s) > 20 and any(k in s.upper() for k in key_terms[:4]):
                lines.append(s)
                break
        if len(lines) >= 3:
            break

    comment_lines = ["The mental model that makes this click:", ""]
    for line in lines:
        comment_lines.append(line)
    comment_lines += [
        "",
        "What are you building? Drop it below",
    ]
    return "\n".join(comment_lines)


def generate_seo_metadata(
    video_title:  str,
    narrations:   list[str],
    output_dir:   Path,
    accent_color: str  = "#00BCD4",
    series_id:    str  = "S1",
    episode:      int  = 1,
    channel:      str  = "Data & AI with Varath",
    filename:     str  = "youtube_metadata.md",
) -> Path:
    """
    Generate a YouTube upload metadata file and write it to output_dir.

    Parameters
    ----------
    video_title  : Short's full title (used as Title A)
    narrations   : NARRATIONS list from the build script
    output_dir   : same directory as the output .mp4
    accent_color : the Short's identity hex colour
    series_id    : e.g. "S1"
    episode      : episode number within the series
    channel      : YouTube channel name
    filename     : output filename (default: youtube_metadata.md)

    Returns
    -------
    Path -- the written metadata file
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / filename

    key_terms   = _extract_key_terms(narrations)
    topic_tags  = _pick_topic_tags(narrations, key_terms)
    hook        = _extract_hook(narrations[0])
    title_a, title_b, title_c = _make_titles(video_title, hook, key_terms)
    description = _make_description(video_title, narrations, channel, key_terms)
    tags        = _make_tags(topic_tags, key_terms)
    thumb_notes = _make_thumbnail_notes(video_title, key_terms, accent_color)
    pinned      = _make_pinned_comment(narrations, key_terms)
    generated   = datetime.now().strftime("%Y-%m-%d %H:%M")

    md = """# YouTube Upload Metadata
# {title}

Generated: {generated}
Series: {series} Episode {episode} | Channel: {channel}

---

## Title Options (A/B Test)

### Option A -- Recommended
```
{title_a}
```

### Option B -- Hook-first
```
{title_b}
```

### Option C -- SEO keyword-first
```
{title_c}
```

> Use Option A on upload. If CTR < 4% after 48h, switch to B.

---

## Description

```
{description}
```

---

## Tags

```
{tags}
```

---

## Thumbnail Notes

{thumb_notes}

---

## Category & Settings

| Setting | Value |
|---|---|
| Category | Science & Technology |
| Language | English |
| Made for kids | No |
| Age restriction | No |
| Visibility | Public |
| Notify subscribers | Yes |
| Allow comments | Yes |
| Allow embedding | Yes |

---

## Pinned Comment (post immediately after upload)

```
{pinned}
```

---

## Upload Checklist

- [ ] Title set (Option A)
- [ ] Description pasted
- [ ] Tags added
- [ ] Thumbnail uploaded
- [ ] Category: Science & Technology
- [ ] End screen / cards added (link to related long-form)
- [ ] Pinned comment posted
- [ ] Shared on LinkedIn + Twitter within 1h of upload

---

## A/B Test Schedule

| Window | Action |
|---|---|
| 0-48h | Option A title. Monitor CTR in YouTube Studio |
| 48h | If CTR < 4%, switch to Option B |
| 7 days | Check watch-through rate. If < 70%, review hook slide |

---

## Cross-Promotion

- **LinkedIn**: "{hook}" + video link + "Full breakdown in comments"
- **Twitter/X**: Core insight as thread opener + video link
- **Community post**: Question to drive comments (e.g. "Which do you use at work?")
""".format(
        title=video_title,
        generated=generated,
        series=series_id,
        episode=episode,
        channel=channel,
        title_a=title_a,
        title_b=title_b,
        title_c=title_c,
        description=description,
        tags=tags,
        thumb_notes=thumb_notes,
        pinned=pinned,
        hook=hook,
    )

    out_path.write_text(md, encoding="utf-8")
    return out_path
