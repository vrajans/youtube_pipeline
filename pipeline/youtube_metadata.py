"""
pipeline/youtube_metadata.py -- Multi-platform upload metadata & SEO generator.

Generates ready-to-paste copy for every platform the channel posts on:

  YouTube Shorts
    * Title        -- hook-first, keyword-rich, <= 100 chars, proven CTR formula
    * Description  -- first 100 chars = hook (shown in search), bullets, CTA, hashtags
    * Tags         -- 30 tags: 5 high-competition + 15 mid + 10 long-tail
    * Pinned comment -- engagement question + playlist plug
    * Thumbnail copy -- 3-line text overlay suggestion

  Instagram Reels
    * Caption      -- hook line (shown before "more"), 3 value bullets, CTA
    * Hashtags     -- 5 targeted (post-2023 strategy: quality > quantity)

  X (Twitter)
    * Tweet        -- hook + key insight + CTA + 2-3 hashtags (<= 280 chars)
    * Reply thread -- 3 key takeaways as follow-up replies

Output files:
    output/<Series>_E<N>/youtube_metadata.json
    output/<Series>_E<N>/upload_sheet.txt   (single copy-paste file for all platforms)
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from rich.console import Console

console = Console()

CHANNEL_HANDLE = "@DataAIWithVarath"
CHANNEL_NAME   = "Data & AI with Varath"


# -- Series hashtag packs (Instagram: 5 targeted) -----------------------------
_IG_HASHTAGS = {
    "PowerBI":    ["#PowerBI", "#PowerBITips", "#DataAnalytics", "#MicrosoftPowerBI", "#DataAIWithVarath"],
    "SQL":        ["#SQL", "#SQLTips", "#DataEngineering", "#DatabaseDesign", "#DataAIWithVarath"],
    "Python":     ["#Python", "#PythonTips", "#DataScience", "#PythonProgramming", "#DataAIWithVarath"],
    "Fabric":     ["#MicrosoftFabric", "#FabricTips", "#DataEngineering", "#MicrosoftData", "#DataAIWithVarath"],
    "Azure":      ["#Azure", "#AzureData", "#CloudData", "#DataEngineering", "#DataAIWithVarath"],
    "Databricks": ["#Databricks", "#ApacheSpark", "#DataEngineering", "#Lakehouse", "#DataAIWithVarath"],
    "Snowflake":  ["#Snowflake", "#DataWarehouse", "#CloudAnalytics", "#ModernDataStack", "#DataAIWithVarath"],
    "dbt":        ["#dbt", "#AnalyticsEngineering", "#DataTransformation", "#ModernDataStack", "#DataAIWithVarath"],
    "PySpark":    ["#PySpark", "#ApacheSpark", "#BigData", "#DataEngineering", "#DataAIWithVarath"],
    "LLM":        ["#LLM", "#GenerativeAI", "#AITips", "#MachineLearning", "#DataAIWithVarath"],
    "LangChain":  ["#LangChain", "#LLMApps", "#GenerativeAI", "#AIEngineering", "#DataAIWithVarath"],
    "LangGraph":  ["#LangGraph", "#AIAgents", "#LLM", "#AIProgramming", "#DataAIWithVarath"],
    "LangSmith":  ["#LangSmith", "#LLMOps", "#AIDevTools", "#GenerativeAI", "#DataAIWithVarath"],
    "MLOps":      ["#MLOps", "#MachineLearning", "#AIEngineering", "#DataScience", "#DataAIWithVarath"],
    "DataEng":    ["#DataEngineering", "#ETL", "#DataPipeline", "#DataArchitecture", "#DataAIWithVarath"],
    "S2":         ["#AI", "#DataScience", "#MachineLearning", "#DataEngineering", "#DataAIWithVarath"],
    "default":    ["#DataScience", "#AI", "#DataEngineering", "#TechTips", "#DataAIWithVarath"],
}

# X / Twitter: 2-3 hashtags max (more = algorithmic penalty)
_X_HASHTAGS = {
    "PowerBI":    ["#PowerBI", "#DataAnalytics"],
    "SQL":        ["#SQL", "#DataEngineering"],
    "Python":     ["#Python", "#DataScience"],
    "Fabric":     ["#MicrosoftFabric", "#DataEngineering"],
    "Azure":      ["#Azure", "#CloudData"],
    "Databricks": ["#Databricks", "#DataEngineering"],
    "Snowflake":  ["#Snowflake", "#DataWarehouse"],
    "dbt":        ["#dbt", "#AnalyticsEngineering"],
    "PySpark":    ["#PySpark", "#BigData"],
    "LLM":        ["#LLM", "#GenerativeAI"],
    "LangChain":  ["#LangChain", "#AIEngineering"],
    "LangGraph":  ["#LangGraph", "#AIAgents"],
    "LangSmith":  ["#LangSmith", "#LLMOps"],
    "MLOps":      ["#MLOps", "#MachineLearning"],
    "DataEng":    ["#DataEngineering", "#ETL"],
    "S2":         ["#AI", "#DataScience"],
    "default":    ["#DataScience", "#AI"],
}

# YouTube: global tags appended to every video
_YT_GLOBAL_TAGS = [
    "data and ai with varath", "data ai shorts", "learn data science in 60 seconds",
    "tech shorts", "data engineering shorts", "ai tutorial short",
]

# YouTube: per-series tag packs (high-competition -> mid -> long-tail)
_YT_SERIES_TAGS = {
    "PowerBI": [
        "power bi", "power bi tutorial", "microsoft power bi", "data analytics", "business intelligence",
        "power bi for beginners", "power bi tips", "power bi dashboard tutorial",
        "power bi dax tutorial", "power bi data model", "power bi report design",
        "learn power bi fast", "power bi shorts", "power bi 2024", "power bi 2025",
        "power bi tips and tricks for beginners", "how to build a power bi dashboard",
        "power bi data modeling best practices", "power bi performance optimization",
        "power bi vs tableau",
    ],
    "SQL": [
        "sql", "sql tutorial", "learn sql", "sql for beginners", "database tutorial",
        "sql tips and tricks", "sql query optimization", "sql window functions",
        "sql interview questions", "sql joins explained",
        "sql tips for data analysts", "sql shorts", "sql vs nosql",
        "how to write better sql queries", "sql performance tuning tips",
        "advanced sql techniques", "sql data engineering", "sql analytics",
        "sql server tutorial", "postgresql tutorial",
    ],
    "Python": [
        "python", "python tutorial", "python for beginners", "learn python", "python programming",
        "python tips and tricks", "python data science", "python shorts",
        "python coding tutorial", "python projects",
        "python tips for beginners", "python one liners", "python pandas tutorial",
        "how to learn python fast", "python vs r for data science",
        "python automation tutorial", "python data engineering",
        "python machine learning", "python for data analysts", "python productivity",
    ],
    "Fabric": [
        "microsoft fabric", "fabric tutorial", "microsoft fabric 2024",
        "fabric data engineering", "microsoft data",
        "microsoft fabric for beginners", "fabric lakehouse", "fabric pipeline",
        "fabric onelake", "fabric shortcuts",
        "microsoft fabric vs azure synapse", "microsoft fabric tips",
        "how to use microsoft fabric", "fabric data warehouse tutorial",
        "fabric real time analytics", "fabric data factory",
        "microsoft fabric shorts", "azure data engineering",
        "microsoft fabric certification", "fabric spark notebook",
    ],
    "LLM": [
        "llm tutorial", "large language model", "generative ai", "ai tutorial", "chatgpt alternative",
        "llm for beginners", "llm tips", "ai shorts", "how llms work", "llm fine tuning tutorial",
        "build with llms", "llm prompt engineering", "llm applications",
        "open source llm tutorial", "llm vs gpt",
        "llm data science", "llm engineering", "ai engineer tutorial",
        "llm python tutorial", "generative ai for beginners",
    ],
    "LangChain": [
        "langchain tutorial", "langchain python", "langchain for beginners", "rag tutorial", "generative ai python",
        "langchain tips", "langchain 2024", "langchain ai agent",
        "langchain openai tutorial", "langchain retrieval",
        "how to build rag with langchain", "langchain vector database",
        "langchain vs llamaindex", "langchain memory tutorial", "langchain custom tools",
        "langchain shorts", "llm application development",
        "langchain chroma tutorial", "langchain pinecone tutorial", "langchain production tips",
    ],
    "LangGraph": [
        "langgraph tutorial", "ai agents tutorial", "langgraph python", "multi agent ai", "agentic ai",
        "langgraph for beginners", "langgraph tips", "langgraph 2024",
        "how to build ai agents", "langgraph state machine",
        "langgraph vs crewai", "langgraph workflow tutorial",
        "build ai agents with python", "langgraph memory", "autonomous ai agents tutorial",
        "langgraph shorts", "langchain agents tutorial",
        "langgraph checkpointing", "ai agent orchestration", "langgraph streaming",
    ],
    "default": [
        "data science tutorial", "ai tutorial", "data engineering tutorial",
        "machine learning tutorial", "learn data science",
        "data science for beginners", "ai for beginners", "tech tutorial",
        "data science tips", "ai tips and tricks",
        "how to learn data science fast", "data science career tips",
        "data engineering best practices", "machine learning tips", "data science shorts",
        "data and ai tutorial", "data science 2024", "ai 2024",
        "data engineering 2024", "tech shorts",
    ],
}
# Fill missing series with default
for _k in ["Azure", "Databricks", "Snowflake", "dbt", "PySpark",
           "LangSmith", "MLOps", "DataEng", "S2"]:
    if _k not in _YT_SERIES_TAGS:
        _YT_SERIES_TAGS[_k] = list(_YT_SERIES_TAGS["default"])


def _yt_tags(series: str, topic: str) -> list:
    base = list(_YT_SERIES_TAGS.get(series, _YT_SERIES_TAGS["default"]))
    words = [w.lower().strip(".,!?") for w in topic.split() if len(w) > 3]
    topic_tags = []
    if len(words) >= 2:
        topic_tags.append(f"{words[0]} {words[1]}")
    if words:
        topic_tags += [f"learn {words[0]}", f"{words[0]} tutorial for beginners"]
    combined = base + topic_tags + _YT_GLOBAL_TAGS
    seen, out = set(), []
    for t in combined:
        key = t.lower()
        if key not in seen:
            seen.add(key)
            out.append(t)
    return out[:30]


# -- Main generator -----------------------------------------------------------

class YouTubeMetadataGenerator:
    """
    Generates upload metadata for YouTube, Instagram Reels, and X (Twitter).
    Called after render completes.
    """

    def __init__(self, series="default", episode=1, channel=CHANNEL_NAME):
        self.series  = series
        self.episode = episode
        self.channel = channel

    def generate(self, topic: str, narrations: list, out_dir: Path) -> Path:
        """Write youtube_metadata.json + upload_sheet.txt. Returns txt path."""
        from .llm_client import chat

        console.print("  [cyan]Generating multi-platform metadata & SEO...[/cyan]")

        yt = self._youtube(topic, narrations, chat)
        ig = self._instagram(topic, narrations, chat)
        x  = self._twitter(topic, narrations, chat)

        metadata = {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "topic":   topic,
            "series":  self.series,
            "episode": self.episode,
            "youtube": yt,
            "instagram": ig,
            "x": x,
        }

        out_dir.mkdir(parents=True, exist_ok=True)
        json_path = out_dir / "youtube_metadata.json"
        json_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

        txt_path = out_dir / "upload_sheet.txt"
        txt_path.write_text(self._format_upload_sheet(metadata), encoding="utf-8")

        console.print(f"  [green]Upload sheet saved:[/green] {txt_path}")
        return txt_path

    # -- YouTube --------------------------------------------------------------

    def _youtube(self, topic, narrations, chat):
        return {
            "title":          self._yt_title(topic, narrations, chat),
            "description":    self._yt_description(topic, narrations, chat),
            "tags":           _yt_tags(self.series, topic),
            "pinned_comment": self._yt_pinned(topic, narrations, chat),
            "thumbnail_copy": self._yt_thumbnail(topic, narrations, chat),
        }

    def _yt_title(self, topic, narrations, chat):
        hook = narrations[0] if narrations else topic
        kw   = self.series if self.series not in ("default", "S2") else topic.split()[0]
        prompt = (
            f"Write ONE YouTube Shorts title for this video.\n\n"
            f"Topic: {topic}\n"
            f"Hook: {hook}\n"
            f"Primary keyword: {kw}  Episode: E{self.episode}\n\n"
            f"Use exactly one of these proven CTR formulas:\n"
            f"  A) [Number] [Topic] [Outcome]   e.g. '5 Power BI Tricks That 10x Your Reports'\n"
            f"  B) Stop [Bad Habit] - Do This Instead\n"
            f"  C) The [Adjective] [Topic] Secret Nobody Talks About\n"
            f"  D) Why Your [Thing] [Bad Symptom]\n"
            f"  E) How [Experts] [Do X] in 60 Seconds\n\n"
            f"Rules: max 80 chars. Primary keyword in first 3 words. No hashtags. No emojis.\n"
            f"Return ONLY the title text."
        )
        try:
            return chat(prompt, temperature=0.6, max_tokens=100).strip().strip('"\'')[:100]
        except Exception:
            return f"{topic} | {self.series} E{self.episode}"

    def _yt_description(self, topic, narrations, chat):
        narr_block = "\n".join(f"{i+1}. {n}" for i, n in enumerate(narrations))
        yt_ht = " ".join(
            _IG_HASHTAGS.get(self.series, _IG_HASHTAGS["default"])[:4]
            + ["#Shorts", "#DataAIWithVarath"]
        )
        prompt = (
            f"Write a YouTube Shorts description.\n\n"
            f"Topic: {topic}  |  Channel: {CHANNEL_HANDLE}  |  Series: {self.series} E{self.episode}\n"
            f"Narrations:\n{narr_block}\n\n"
            f"STRUCTURE:\n"
            f"Line 1: Hook sentence <= 100 chars (this shows in YouTube search — make it punchy and specific).\n"
            f"[blank]\n"
            f"Lines 3-6: 'What you will learn:' then 3-4 bullets starting with -\n"
            f"[blank]\n"
            f"Line 8: 'New {self.series} tip every week. Follow {CHANNEL_HANDLE} to not miss it.'\n"
            f"[blank]\n"
            f"Line 10: {yt_ht}\n\n"
            f"No emojis. Plain text. First line <= 100 chars. Return ONLY the description."
        )
        try:
            return chat(prompt, temperature=0.4, max_tokens=500).strip()
        except Exception:
            bullets = "\n".join(f"- {n[:90]}" for n in narrations[:4])
            return (
                f"{topic} explained in 60 seconds.\n\nWhat you will learn:\n{bullets}\n\n"
                f"New {self.series} tip every week. Follow {CHANNEL_HANDLE} to not miss it.\n\n{yt_ht}"
            )

    def _yt_pinned(self, topic, narrations, chat):
        prompt = (
            f"Write a pinned YouTube comment for a Shorts video about: {topic}\n\n"
            f"Ask ONE specific question about the topic that reveals the viewer's experience level.\n"
            f"End with: 'Episode playlist dropping soon - subscribe to catch every one.'\n"
            f"Max 2 sentences. No emojis. Return ONLY the comment."
        )
        try:
            return chat(prompt, temperature=0.5, max_tokens=120).strip()
        except Exception:
            return (
                f"What part of {topic} trips you up the most? Drop it below.\n"
                f"Episode playlist dropping soon - subscribe to catch every one."
            )

    def _yt_thumbnail(self, topic, narrations, chat):
        hook = narrations[0] if narrations else topic
        prompt = (
            f"Suggest 3-line thumbnail text for a YouTube Short.\n"
            f"Topic: {topic}\nHook: {hook}\n\n"
            f"LINE1: 1-3 words ALL CAPS - the core problem or topic keyword\n"
            f"LINE2: 3-5 words Title Case - the outcome or benefit\n"
            f"LINE3: 1-3 words - episode badge like 'E{self.episode}' or 'IN 60 SEC'\n\n"
            f"Return ONLY: LINE1: ... / LINE2: ... / LINE3: ..."
        )
        try:
            raw  = chat(prompt, temperature=0.5, max_tokens=80).strip()
            parts = {}
            for part in raw.replace("\n", " / ").split("/"):
                if ":" in part:
                    k, _, v = part.partition(":")
                    parts[k.strip().upper()] = v.strip()
            return {
                "line1": parts.get("LINE1", topic.split()[0].upper()),
                "line2": parts.get("LINE2", " ".join(topic.split()[1:4]).title()),
                "line3": parts.get("LINE3", f"E{self.episode}"),
                "note":  "Accent colour for Line1, white for Line2, badge style for Line3.",
            }
        except Exception:
            words = topic.upper().split()
            return {
                "line1": " ".join(words[:2]),
                "line2": " ".join(words[2:5]),
                "line3": f"E{self.episode}",
                "note":  "Accent colour for Line1, white for Line2, badge style for Line3.",
            }

    # -- Instagram Reels ------------------------------------------------------

    def _instagram(self, topic, narrations, chat):
        return {
            "caption":  self._ig_caption(topic, narrations, chat),
            "hashtags": _IG_HASHTAGS.get(self.series, _IG_HASHTAGS["default"]),
        }

    def _ig_caption(self, topic, narrations, chat):
        hook     = narrations[0] if narrations else topic
        ht_str   = " ".join(_IG_HASHTAGS.get(self.series, _IG_HASHTAGS["default"]))
        prompt = (
            f"Write an Instagram Reels caption for a video about: {topic}\n"
            f"Hook narration: {hook}\n"
            f"Channel: {CHANNEL_HANDLE}\n\n"
            f"STRUCTURE:\n"
            f"Line 1: Hook (<= 90 chars, shown before the More button — must stop the scroll).\n"
            f"         Present tense, specific, creates tension. Do NOT start with 'I'.\n"
            f"[blank]\n"
            f"Lines 3-5: 3 key takeaways with arrow bullets (use > symbol)\n"
            f"           Each <= 70 chars, specific and actionable\n"
            f"[blank]\n"
            f"Line 7: 'Save this for your next {self.series} project. Follow {CHANNEL_HANDLE} for weekly tips.'\n"
            f"[blank]\n"
            f"Line 9: {ht_str}\n\n"
            f"No emojis. Plain text. Return ONLY the caption."
        )
        try:
            return chat(prompt, temperature=0.5, max_tokens=400).strip()
        except Exception:
            bullets = "\n".join(f"> {n[:70]}" for n in narrations[1:4])
            return (
                f"{hook}\n\n{bullets}\n\n"
                f"Save this for your next {self.series} project. Follow {CHANNEL_HANDLE} for weekly tips.\n\n"
                f"{ht_str}"
            )

    # -- X / Twitter ----------------------------------------------------------

    def _twitter(self, topic, narrations, chat):
        return {
            "tweet":  self._x_tweet(topic, narrations, chat),
            "thread": self._x_thread(topic, narrations, chat),
        }

    def _x_tweet(self, topic, narrations, chat):
        hook    = narrations[0] if narrations else topic
        ht_str  = " ".join(_X_HASHTAGS.get(self.series, _X_HASHTAGS["default"]))
        prompt = (
            f"Write ONE tweet to promote a 60-second video about: {topic}\n"
            f"Hook: {hook}\n"
            f"Use these hashtags: {ht_str}\n\n"
            f"FORMULA: Bold claim (1 sentence) -> Key insight (1 sentence) -> '60-second breakdown' -> hashtags\n"
            f"Rules: max 250 chars. No 'I' opener. Present tense. Active voice. 2-3 hashtags max.\n"
            f"Return ONLY the tweet text (no link)."
        )
        try:
            t = chat(prompt, temperature=0.6, max_tokens=120).strip()
            for ht in _X_HASHTAGS.get(self.series, _X_HASHTAGS["default"]):
                if ht not in t:
                    t = t.rstrip() + f" {ht}"
            return t[:280]
        except Exception:
            return f"{hook[:200]} {ht_str}"

    def _x_thread(self, topic, narrations, chat):
        body = "\n".join(f"{i+1}. {n}" for i, n in enumerate(narrations[1:6], 1))
        prompt = (
            f"Write a 3-tweet reply thread for a video about: {topic}\n\n"
            f"Video body narrations:\n{body}\n\n"
            f"Each tweet = one key insight. Plain text. No emojis. Max 240 chars each.\n"
            f"Format:\nTWEET1: ...\nTWEET2: ...\nTWEET3: ...\n\n"
            f"Last tweet must end with: 'Follow {CHANNEL_HANDLE} for a new tip every week.'"
        )
        try:
            raw    = chat(prompt, temperature=0.4, max_tokens=350).strip()
            tweets = []
            for line in raw.split("\n"):
                if line.upper().startswith("TWEET"):
                    _, _, text = line.partition(":")
                    text = text.strip()
                    if text:
                        tweets.append(text[:240])
            return tweets[:3] if tweets else [n[:200] for n in narrations[1:4]]
        except Exception:
            return [n[:200] for n in narrations[1:4]]

    # -- Upload sheet formatter -----------------------------------------------

    def _format_upload_sheet(self, m: dict) -> str:
        yt     = m["youtube"]
        ig     = m["instagram"]
        x      = m["x"]
        tags   = ", ".join(yt["tags"])
        thumb  = yt["thumbnail_copy"]
        ig_ht  = " ".join(ig["hashtags"])
        thread = "\n".join(
            f"  Reply {i+1}: {t}" for i, t in enumerate(x.get("thread", []))
        )
        return (
            f"╔══════════════════════════════════════════════════════════╗\n"
            f"  UPLOAD SHEET  --  {m['series']} E{m['episode']}: {m['topic']}\n"
            f"  Generated: {m['generated_at']}\n"
            f"╚══════════════════════════════════════════════════════════╝\n"
            f"\n"
            f"━━━━  YOUTUBE SHORTS  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"\n"
            f"[ TITLE ]\n{yt['title']}\n"
            f"\n"
            f"[ DESCRIPTION ]\n{yt['description']}\n"
            f"\n"
            f"[ TAGS -- paste into YouTube tags field ]\n{tags}\n"
            f"\n"
            f"[ PINNED COMMENT ]\n{yt['pinned_comment']}\n"
            f"\n"
            f"[ THUMBNAIL COPY ]\n"
            f"  Line 1 (BIG):    {thumb['line1']}\n"
            f"  Line 2 (medium): {thumb['line2']}\n"
            f"  Badge:           {thumb['line3']}\n"
            f"  Note:            {thumb['note']}\n"
            f"\n"
            f"━━━━  INSTAGRAM REELS  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"\n"
            f"[ CAPTION ]\n{ig['caption']}\n"
            f"\n"
            f"[ HASHTAGS (5 targeted) ]\n{ig_ht}\n"
            f"\n"
            f"━━━━  X (TWITTER)  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"\n"
            f"[ MAIN TWEET -- attach the video ]\n{x['tweet']}\n"
            f"\n"
            f"[ REPLY THREAD -- post as replies under main tweet ]\n"
            f"{thread}\n"
        )
