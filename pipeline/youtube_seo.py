"""
pipeline/youtube_seo.py — Auto-generate a complete YouTube SEO package per video.

Generates (inside the video's output folder):
  youtube_seo.txt   — Titles, description, tags, chapters, pinned comment, checklist
  thumbnail.png     — 1280×720 branded thumbnail (matplotlib, matches video palette)

Called automatically at the end of generate_video(). No LLM required — all content
is derived from the slide_content dict that's already pre-built per video.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Sequence

# ── Palette (mirrors video_generator.py) ──────────────────────────────────────
_BG   = "#0D1117"
_BG2  = "#060A14"
_ACC  = "#2196F3"
_ACCD = "#1565C0"
_ACCL = "#64B5F6"
_GRN  = "#2E7D32"
_GRND = "#4CAF50"
_WHT  = "#FFFFFF"
_G1   = "#E8EDF4"
_G2   = "#B0BEC5"
_G3   = "#607080"
_ORG  = "#FF9800"
_RED  = "#EF5350"

TH_W, TH_H = 1280, 720

# ── Per-topic config (keyword → thumbnail text + code) ────────────────────────
_TOPIC_MAP = [
    ("window function", ("SQL", "WINDOW", "FUNCTIONS"), 82, [
        "SELECT rep, region,",
        "  RANK() OVER (",
        "    PARTITION BY region",
        "    ORDER BY revenue DESC",
        "  ) AS rank,",
        "  SUM(revenue) OVER (",
        "    ORDER BY date",
        "    ROWS BETWEEN",
        "      6 PRECEDING",
        "      AND CURRENT ROW",
        "  ) AS rolling_avg",
        "FROM sales;",
    ]),
    ("dbt incremental", ("dbt", "INCREMENTAL", "MODELS"), 80, [
        "{{ config(",
        "  materialized=",
        "    'incremental',",
        "  unique_key='order_id'",
        ") }}",
        "",
        "{% if is_incremental() %}",
        "WHERE updated_at > (",
        "  SELECT max(updated_at)",
        "  FROM {{ this }}",
        ")",
        "{% endif %}",
        "-- 50K rows vs 50M rows",
    ]),
    ("airflow", ("APACHE", "AIRFLOW", "DAGs"), 80, [
        "from airflow.decorators",
        "  import dag, task",
        "",
        "@dag(schedule='@daily')",
        "def my_pipeline():",
        "  raw  = extract()",
        "  clean = transform(raw)",
        "  load(clean)",
        "",
        "my_pipeline()",
    ]),
    ("rag", ("RAG", "SYSTEMS", "FOR DE"), 84, [
        "def rag_query(question):",
        "  chunks = chunk(docs)",
        "  embeds = embed(chunks)",
        "  store.upsert(embeds)",
        "  results = store.search(",
        "    embed(question), k=5",
        "  )",
        "  return llm.generate(",
        "    context=results,",
        "    query=question",
        "  )",
    ]),
    ("kafka", ("KAFKA", "STREAMING", "PATTERNS"), 78, [
        "producer = KafkaProducer(",
        "  bootstrap_servers=brokers",
        ")",
        "producer.send(",
        "  'orders-topic',",
        "  value=serialize(event)",
        ")",
        "consumer.subscribe(",
        "  ['orders-topic']",
        ")",
        "for msg in consumer:",
        "  process(msg.value)",
    ]),
    ("ai agent", ("AI AGENTS", "FOR DATA", "ENGINEERS"), 76, [
        "agent = create_agent(",
        "  tools=[",
        "    sql_tool,",
        "    python_tool,",
        "    dbt_tool,",
        "  ],",
        "  model='claude-3-5'",
        ")",
        "result = agent.run(",
        "  'Fix the broken",
        "   pipeline'",
        ")",
    ]),
]

# ── Chapter label templates (10-slide structure) ───────────────────────────────
_CHAPTER_LABELS = [
    "Hook",
    "What we're covering",
    "Before vs After — the old way vs the right way",
    "Core mental model",
    "The step-by-step pattern",
    "Real code walkthrough",
    "3 production mistakes to avoid",
    "Career impact: interviews, speed, salary",
    "5 key takeaways",
    "Subscribe + next video",
]

# ── Keyword → topic-specific copy ─────────────────────────────────────────────
_TOPIC_COPY = {
    "window function": {
        "hook_line": "Your SQL queries are 10× longer than they need to be. Here's the skill that fixes that.",
        "hashtags":  "#SQL #DataEngineering #WindowFunctions #SQLTips #DataEngineer #SQLTutorial #Snowflake #BigQuery #TechInterview #DataAnalysis",
        "platforms": "PostgreSQL, Snowflake, BigQuery, Databricks, DuckDB, MySQL 8+, SQL Server",
        "tags": "sql window functions,window functions sql,sql tutorial,data engineering,sql for data engineers,rank function sql,lag function sql,partition by sql,sql over clause,running total sql,rolling average sql,ntile sql,row_number sql,dense_rank sql,sql tips,sql advanced,snowflake sql,bigquery sql,postgresql tutorial,databricks sql,data analyst sql,sql interview questions,data engineer interview,sql career 2026,sql window functions explained,sql window functions tutorial,data engineering 2026,sql aggregate functions,sql analytics",
        "t2": "Stop Writing Subqueries — SQL Window Functions in 14 Minutes",
        "t3": "SQL Window Functions: RANK, LAG, SUM OVER Explained with Real Code",
    },
    "dbt incremental": {
        "hook_line": "Your dbt job rebuilds 50 million rows every night. Here's how to cut that to 50 thousand — same data, 90% less cost.",
        "hashtags":  "#dbt #DataEngineering #DataEngineer #dbtCore #ModernDataStack #Snowflake #BigQuery #DataPipeline #TechInterview #Analytics",
        "platforms": "Snowflake, BigQuery, Databricks, Redshift, DuckDB",
        "tags": "dbt tutorial,dbt incremental models,dbt core,dbt snowflake,dbt bigquery,dbt databricks,data build tool,dbt interview questions,incremental models dbt,dbt materialization,dbt is_incremental,dbt unique_key,dbt for data engineers,modern data stack,data engineering 2026,data engineer,analytics engineering,dbt tips,dbt best practices,warehouse optimization,snowflake cost reduction,bigquery cost,etl vs elt",
        "t2": "Why Your dbt Job Runs for 3 Hours (And How to Fix It in 20 Minutes)",
        "t3": "dbt Incremental Models: append, merge, delete+insert — Complete Guide",
    },
    "airflow": {
        "hook_line": "Your data pipelines break in silence and you find out at 9am. Here's how Airflow changes that.",
        "hashtags":  "#Airflow #ApacheAirflow #DataEngineering #DataPipeline #Python #DataEngineer #Orchestration #ETL",
        "platforms": "Any cloud or on-prem Python environment",
        "tags": "apache airflow,airflow tutorial,airflow dag,airflow 3,airflow taskflow,airflow pipeline,workflow orchestration,airflow snowflake,airflow for beginners,airflow python operator,data pipeline orchestration,data engineering 2026,etl pipeline,data engineer,python data engineering,airflow best practices",
        "t2": "Your First Apache Airflow DAG in 14 Minutes (No Docker Nonsense)",
        "t3": "Apache Airflow for Data Engineers: Build a Real Pipeline from Scratch",
    },
    "rag": {
        "hook_line": "'Design a RAG pipeline' is the #1 opening question in AI engineering interviews right now. Here's how to nail it.",
        "hashtags":  "#RAG #AIEngineering #LLM #VectorDatabase #DataEngineering #MachineLearning #LangChain #OpenAI #Python",
        "platforms": "pgvector, Pinecone, ChromaDB, Weaviate, Qdrant",
        "tags": "rag tutorial,rag system,retrieval augmented generation,vector database,pgvector,pinecone,chromadb,llm application,ai engineering,llm data engineering,ai data pipeline,openai embeddings,langchain,data engineering 2026,ai engineer,rag pipeline,semantic search,vector search,embeddings tutorial",
        "t2": "RAG Systems Explained for Data Engineers (Your Next Job Will Ask This)",
        "t3": "Build a RAG Pipeline in 12 Minutes — pgvector vs Pinecone vs ChromaDB",
    },
    "kafka": {
        "hook_line": "Real-time data is now a baseline expectation in data engineering. Here are the 5 Kafka patterns in 90% of production systems.",
        "hashtags":  "#Kafka #ApacheKafka #Streaming #DataEngineering #RealTimeData #Python #DataEngineer #EventStreaming",
        "platforms": "Apache Kafka, Confluent Cloud, MSK (AWS), Event Hubs (Azure)",
        "tags": "apache kafka,kafka tutorial,kafka streaming,kafka python,kafka producer consumer,kafka partitions,stream processing,real time data,kafka spark,kafka data engineering,event streaming,data engineering 2026,kafka consumer group,kafka offset,exactly once semantics,kafka connect,stream processing tutorial",
        "t2": "Stop Being Afraid of Kafka — 5 Streaming Patterns in 13 Minutes",
        "t3": "Kafka for Data Engineers: Producer, Consumer, Partitions Explained",
    },
    "ai agent": {
        "hook_line": "AI agent job postings grew 280% last year. Here's how to build one for data pipelines in 14 minutes.",
        "hashtags":  "#AIAgents #LangGraph #LangChain #DataEngineering #LLM #Python #DataEngineer #AgenticAI",
        "platforms": "LangGraph, LangChain, Claude API, OpenAI API",
        "tags": "ai agents,langgraph,langchain agents,agentic ai,ai automation,llm agents,data pipeline ai,ai data engineering,claude api,openai api,data engineering 2026,ai engineer,llm tutorial,agent framework,tool use llm,function calling",
        "t2": "AI Agents in Data Pipelines: 3 Patterns Replacing Traditional ETL",
        "t3": "LangGraph for Data Engineers — Build Your First Data Agent in 14 Min",
    },
}

_DEFAULT_COPY = {
    "hook_line": "Here's the skill that separates junior and senior data engineers in 2026.",
    "hashtags":  "#DataEngineering #DataEngineer #Python #SQL #TechInterview #DataScience",
    "platforms": "Any modern cloud data warehouse",
    "tags": "data engineering,data engineer,sql tutorial,python tutorial,data engineering 2026,tech interview,data analyst,data pipeline",
    "t2": "The Data Engineering Skill Every Team Is Hiring For in 2026",
    "t3": "Real Examples, Real Code — No Theory",
}


# ══════════════════════════════════════════════════════════════════════════════
# Internal helpers
# ══════════════════════════════════════════════════════════════════════════════

def _topic_key(topic: str) -> str:
    tl = topic.lower()
    for kw, *_ in _TOPIC_MAP:
        if kw in tl:
            return kw
    return ""


def _copy(topic: str) -> dict:
    k = _topic_key(topic)
    return _TOPIC_COPY.get(k, _DEFAULT_COPY)


def _estimate_timestamps(narrations) -> list[tuple[str, str]]:
    """Estimate chapter start times from narration word counts (130 wpm × 1.22 speed)."""
    WPM = 130 * 1.22
    chapters: list[tuple[str, str]] = []
    elapsed = 0.0
    for i, n in enumerate(narrations):
        words = len(n.narration.split()) if hasattr(n, "narration") else len(str(n).split())
        m, s = divmod(int(elapsed), 60)
        label = _CHAPTER_LABELS[i] if i < len(_CHAPTER_LABELS) else f"Section {i+1}"
        chapters.append((f"{m}:{s:02d}", label))
        elapsed += (words / WPM) * 60
    return chapters


def _make_titles(topic: str, slide_content: dict) -> list[str]:
    cp = _copy(topic)
    t1 = (slide_content.get("title_option") or topic).strip()
    t2 = cp.get("t2") or f"{topic} — Complete Guide for Data Engineers"
    t3 = cp.get("t3") or f"{topic}: Real Code, No Theory"
    return [t1, t2, t3]


def _make_tags(topic: str, slide_content: dict) -> str:
    """Return comma-separated tags trimmed to YouTube's 500-char limit."""
    base = "data engineering,data engineer,data engineering 2026,data analyst,tech interview,data engineering career"
    specific = _copy(topic).get("tags", "")
    all_tags = (specific + "," + base).split(",")
    result, total = [], 0
    for tag in all_tags:
        tag = tag.strip()
        if not tag or tag in result:
            continue
        if total + len(tag) + 2 > 498:
            break
        result.append(tag)
        total += len(tag) + 2
    return ", ".join(result)


def _make_description(
    topic: str,
    slide_content: dict,
    narrations,
    video_length: int,
    titles: list[str],
    channel_handle: str,
) -> str:
    cp          = _copy(topic)
    hook_stat   = slide_content.get("hook_stat") or ""
    takeaways   = list(slide_content.get("key_takeaways") or [])
    impacts     = list(slide_content.get("impact_stats") or [])
    next_t      = (slide_content.get("next_topic") or "next week's skill").strip()
    chapters    = _estimate_timestamps(narrations)

    lines = []

    # ── Hook (shown before "Show more") ──────────────────────────────────────
    lines.append(cp["hook_line"])
    lines.append("")
    if hook_stat:
        lines.append(hook_stat + ".")
        lines.append("")
    lines.append(
        f"In this {video_length}-minute micro-skill video I walk through real production code, "
        "real business examples — no toy datasets, no theory slides."
    )
    lines.append("")

    # ── Chapters ──────────────────────────────────────────────────────────────
    lines.append("📌 CHAPTERS")
    for ts, label in chapters:
        lines.append(f"{ts} — {label}")
    lines.append("")

    # ── What you'll learn ─────────────────────────────────────────────────────
    if takeaways:
        lines.append("✅ WHAT YOU'LL LEARN")
        for t in takeaways[:5]:
            lines.append(f"→ {t}")
        lines.append("")

    # ── Business impact numbers ───────────────────────────────────────────────
    if impacts:
        lines.append("📊 REAL-WORLD IMPACT")
        for row in impacts[:3]:
            if isinstance(row, (list, tuple)) and len(row) >= 2:
                lines.append(f"• {row[0]} — {row[1]}")
        lines.append("")

    # ── Who it's for ─────────────────────────────────────────────────────────
    lines.append("💼 WHO THIS IS FOR")
    lines.append(
        "Data Engineers, Data Analysts, and SQL developers preparing for technical interviews "
        f"at tech companies, banks, or product startups. Runs on: {cp['platforms']}."
    )
    lines.append("")

    # ── CTA ───────────────────────────────────────────────────────────────────
    lines.append(
        "🔔 Subscribe for weekly micro-skills — SQL, dbt, Airflow, Spark, Python — "
        "one production pattern per video, no fluff."
    )
    lines.append(f"▶ Next week: {next_t.capitalize()}.")
    lines.append("")

    # ── Hashtags ──────────────────────────────────────────────────────────────
    lines.append(cp["hashtags"])

    return "\n".join(lines)


# ══════════════════════════════════════════════════════════════════════════════
# Thumbnail renderer
# ══════════════════════════════════════════════════════════════════════════════

def _render_thumbnail(topic: str, slide_content: dict, out_path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, FancyBboxPatch, Polygon

    title   = (slide_content.get("title_option") or topic).strip()
    impacts = list(slide_content.get("impact_stats") or [])
    key_stat = stat_label = ""
    if impacts:
        row = impacts[0]
        if isinstance(row, (list, tuple)) and len(row) >= 2:
            key_stat   = str(row[0])
            stat_label = str(row[1])[:35]

    # ── Pick keyword config ───────────────────────────────────────────────────
    tl = title.lower()
    l1, l2, l3 = "DATA &", "AI", "SKILLS"
    font_main  = 82
    code_lines: list[str] = []
    for kw, (a, b, c), fsz, code in _TOPIC_MAP:
        if kw in tl:
            l1, l2, l3 = a, b, c
            font_main  = fsz
            code_lines = code
            break

    # ── Figure ────────────────────────────────────────────────────────────────
    fig = plt.figure(figsize=(TH_W / 100, TH_H / 100), dpi=100)
    fig.patch.set_facecolor(_BG)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, TH_W)
    ax.set_ylim(TH_H, 0)
    ax.axis("off")
    ax.set_facecolor(_BG)

    MID = int(TH_W * 0.51)

    def rect(x, y, w, h, fc, ec=None, lw=0, alpha=1.0, z=4):
        ax.add_patch(Rectangle((x, y), w, h, facecolor=fc,
                                edgecolor=ec or fc, linewidth=lw,
                                alpha=alpha, zorder=z))

    def fbox(x, y, w, h, fc, ec=None, lw=2, r=8, z=5):
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h, boxstyle=f"round,pad={r}",
            facecolor=fc, edgecolor=ec or fc, linewidth=lw, zorder=z))

    # Backgrounds
    rect(0,   0, MID,         TH_H, _BG2, z=1)
    rect(MID, 0, TH_W - MID, TH_H, "#07091A", z=1)

    # Subtle diagonal separator
    ax.add_patch(Polygon(
        [(MID - 20, 0), (MID + 40, 0),
         (MID + 10, TH_H), (MID - 50, TH_H)],
        facecolor=_ACC, alpha=0.10, zorder=2))

    # Top accent bar
    rect(0, 0, TH_W, 10, _ACC, z=10)

    # Channel branding
    ax.text(44, 44, "Data & AI with Varath",
            fontsize=22, color=_ACCL, fontweight="bold",
            ha="left", va="center", zorder=10)
    ax.text(TH_W - 44, 44, "@DataAndAIwithVarath",
            fontsize=17, color=_G3, ha="right", va="center", zorder=10)

    # ── Left panel — main text ────────────────────────────────────────────────
    y0 = 118
    lh = font_main + 10
    for li, (txt, col) in enumerate(zip([l1, l2, l3], [_ACC, _WHT, _ACCL])):
        ax.text(52, y0 + li * lh, txt,
                fontsize=font_main, color=col, fontweight="bold",
                ha="left", va="top", zorder=10)

    ul_y = y0 + 3 * lh + 4
    rect(52, ul_y, 280, 6, _ACC, z=10)

    # Key stat badge (e.g. "9/11" or "68%")
    if key_stat:
        by = ul_y + 34
        # Badge background
        fbox(52, by, 270, 80, _ACCD, ec=_ACC, lw=3, r=8, z=9)
        ax.text(52 + 135, by + 40, key_stat,
                fontsize=44, color=_WHT, fontweight="bold",
                ha="center", va="center", zorder=10)

    # Tagline at bottom
    ax.text(52, TH_H - 68, "Every Data Engineer Must Know",
            fontsize=25, color=_G2, fontweight="bold",
            ha="left", va="center", zorder=10)

    # ── Right panel — syntax-highlighted code block ───────────────────────────
    rx = MID + 44
    rw = TH_W - rx - 24

    # Code bg
    rect(rx - 10, 60, rw + 10, TH_H - 80, "#080E1C",
         ec=_ACCD, lw=1.5, z=5)

    # Terminal dot controls
    for di, dc in enumerate(["#FF5F57", "#FEBC2E", "#28C840"]):
        fbox(rx + 8 + di * 28, 72, 20, 20, fc=dc, ec=dc, lw=0, r=10, z=7)

    lh_code = min(44, max(30, int((TH_H - 120) // max(len(code_lines), 1))))
    cy = 110
    _KW = {
        "SELECT": _ACCL, "FROM": _ACCL, "WHERE": _ACCL,
        "ORDER": _ACCL, "GROUP": _ACCL, "JOIN": _ACCL,
        "RANK": _ORG,    "SUM":  _ORG,  "AVG":  _ORG,
        "LAG":  _ORG,    "LEAD": _ORG,  "NTILE": _ORG,
        "OVER": _ACC,    "PARTITION": _GRND, "ROWS": _GRND,
        "config": _ACCL,  "if": _ACCL,  "endif": _ACCL,
        "materialized": _ORG, "unique_key": _ORG,
        "is_incremental": _GRND,
        "dag": _ACCL,   "def": _ACCL,  "return": _ACCL,
        "from": _ACCL,  "import": _ACCL,
        "agent": _ORG,  "producer": _ORG, "consumer": _ORG,
    }

    for li, line in enumerate(code_lines[:14]):
        if cy > TH_H - 44:
            break
        ax.text(rx + 5, cy, f"{li+1:2d}",
                fontsize=12, color=_G3, ha="left", va="top",
                fontfamily="monospace", zorder=6)
        color = _G2
        s = line.strip()
        for kw, col in _KW.items():
            if s.upper().startswith(kw.upper()):
                color = col
                break
        if s.startswith(("{%", "{{")):
            color = _ORG
        if s.startswith(("--", "#")):
            color = _G3
        if not s:
            cy += lh_code
            continue
        ax.text(rx + 36, cy, line,
                fontsize=max(14, lh_code - 10), color=color,
                ha="left", va="top", fontfamily="monospace", zorder=6)
        cy += lh_code

    plt.savefig(str(out_path), dpi=100, bbox_inches=None,
                pad_inches=0, facecolor=_BG)
    plt.close(fig)


# ══════════════════════════════════════════════════════════════════════════════
# Public API
# ══════════════════════════════════════════════════════════════════════════════

def generate_seo_package(
    topic: str,
    slide_content: dict,
    narrations: Sequence,
    out_dir: Path,
    video_length: int = 13,
    channel_name: str = "Data & AI with Varath",
    channel_handle: str = "@DataAndAIwithVarath",
) -> dict:
    """
    Generate the full YouTube SEO package.

    Parameters
    ----------
    topic          : video topic string
    slide_content  : the SLIDE_CONTENT dict from the video script
    narrations     : list of SlideNarration objects (or plain strings) — used for timestamps
    out_dir        : directory to write youtube_seo.txt and thumbnail.png
    video_length   : approximate runtime in minutes
    channel_name / channel_handle : branding strings

    Returns
    -------
    dict with keys: titles, description, tags, chapters, seo_path, thumb_path
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    titles      = _make_titles(topic, slide_content)
    description = _make_description(topic, slide_content, narrations,
                                    video_length, titles, channel_handle)
    tags        = _make_tags(topic, slide_content)
    chapters    = _estimate_timestamps(narrations)

    # ── Thumbnail ─────────────────────────────────────────────────────────────
    thumb_path = out_dir / "thumbnail.png"
    try:
        _render_thumbnail(topic, slide_content, thumb_path)
        thumb_ok = True
    except Exception as e:
        thumb_ok = False
        thumb_path = None
        _thumb_err = str(e)

    # ── SEO text file ─────────────────────────────────────────────────────────
    div = "─" * 64
    L   = []  # lines list

    def h(s=""):   L.append(s)
    def hr():      L.append(div)
    def eq():      L.append("=" * 64)

    eq()
    h(f"YOUTUBE SEO PACKAGE")
    h(f"Topic  : {topic}")
    h(f"Date   : {date.today()}   |   Channel: {channel_handle}")
    eq()
    h()

    # Titles
    hr()
    h("TITLE OPTIONS  —  A/B test, start with PRIMARY")
    hr()
    h()
    h("[PRIMARY — best keyword + curiosity gap]")
    h(titles[0])
    h()
    h("[SECONDARY — pain-point hook angle]")
    h(titles[1])
    h()
    h("[TERTIARY — specificity / tool angle]")
    h(titles[2])
    h()

    # Description
    hr()
    h("DESCRIPTION  —  copy everything between the === lines")
    hr()
    h("===")
    h(description)
    h("===")
    h()

    # Tags
    hr()
    h("TAGS  —  paste this entire line into the YouTube Tags field")
    hr()
    h(tags)
    h()

    # Chapters
    hr()
    h("CHAPTERS  —  verify timestamps after render, then add to description")
    hr()
    for ts, label in chapters:
        h(f"  {ts}  {label}")
    h()

    # Thumbnail
    hr()
    h("THUMBNAIL")
    hr()
    if thumb_ok:
        h(f"  File : {thumb_path}  (1280×720)")
    else:
        h(f"  [thumbnail generation failed: {_thumb_err}]")
    h()
    h("  A/B variants to test:")
    h("  • Variant A (current): Dark navy + syntax-highlighted code on right")
    h("  • Variant B: Bold split comparison — '11 lines' vs '4 lines'")
    h()

    # Pinned comment
    hr()
    h("PINNED COMMENT TEMPLATE  —  post immediately after upload")
    hr()
    h()
    h(f"📌 5 things from this video you can use tomorrow:")
    h()
    takeaways = list(slide_content.get("key_takeaways") or [])
    for i, t in enumerate(takeaways[:5], 1):
        h(f"  {i}. {t}")
    h()
    next_t = slide_content.get("next_topic") or "more next week"
    h(f"Next week: {next_t.capitalize()}")
    h(f"→ Subscribe so you don't miss it 🔔")
    h()

    # Upload checklist
    hr()
    h("UPLOAD CHECKLIST")
    hr()
    checklist = [
        "Title: paste PRIMARY option above",
        "Description: paste block between === lines",
        "Tags: paste all tags (already trimmed to 500 chars)",
        f"Thumbnail: upload {out_dir.name}/thumbnail.png",
        "Category: Education",
        "Language: English (enable auto-captions)",
        "Made for kids: No",
        "End screen: Subscribe card + next-video card at 10:00",
        "Cards: next-video card at 5:00 and 9:00",
        "Chapters: verify timestamps match actual rendered video",
        "Premiere vs publish: Premiere recommended for first 20 videos",
        "Community post: share hook stat + thumbnail day before publish",
    ]
    for item in checklist:
        h(f"  [ ] {item}")
    h()

    seo_path = out_dir / "youtube_seo.txt"
    seo_path.write_text("\n".join(L), encoding="utf-8")

    return {
        "titles":      titles,
        "description": description,
        "tags":        tags,
        "chapters":    chapters,
        "seo_path":    seo_path,
        "thumb_path":  thumb_path,
    }
