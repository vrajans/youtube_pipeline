"""
pipeline/youtube_metadata.py -- YouTube upload metadata & SEO file generator.

Generates a ready-to-paste metadata file for each video:
  - Optimised title (hook-first, keyword-rich, <= 100 chars)
  - Description (hook paragraph, timestamps, hashtags, CTA, links)
  - Tags (30 SEO-optimised tags, comma-separated)
  - Pinned comment text
  - Thumbnail copy suggestions

Output: output/<Series>_E<N>/youtube_metadata.json
         output/<Series>_E<N>/youtube_upload.txt   (copy-paste ready)
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from rich.console import Console

console = Console()


# -- Series hashtag packs -----------------------------------------------------
_SERIES_HASHTAGS = {
    "PowerBI":    ["#PowerBI", "#DataAnalytics", "#BusinessIntelligence", "#MicrosoftFabric", "#DataVisualization"],
    "SQL":        ["#SQL", "#DataEngineering", "#Database", "#DataAnalytics", "#SQLServer"],
    "Python":     ["#Python", "#PythonProgramming", "#DataScience", "#Coding", "#DataEngineering"],
    "Fabric":     ["#MicrosoftFabric", "#PowerBI", "#DataEngineering", "#Azure", "#Analytics"],
    "Azure":      ["#Azure", "#MicrosoftAzure", "#CloudComputing", "#DataEngineering", "#AzureDataFactory"],
    "Databricks": ["#Databricks", "#ApacheSpark", "#DataEngineering", "#LakeHouse", "#BigData"],
    "Snowflake":  ["#Snowflake", "#DataWarehouse", "#DataEngineering", "#CloudData", "#Analytics"],
    "dbt":        ["#dbt", "#DataEngineering", "#Analytics", "#DataTransformation", "#ModernDataStack"],
    "PySpark":    ["#PySpark", "#ApacheSpark", "#Python", "#BigData", "#DataEngineering"],
    "LLM":        ["#LLM", "#GenerativeAI", "#AI", "#MachineLearning", "#DataScience"],
    "LangChain":  ["#LangChain", "#LLM", "#GenerativeAI", "#AI", "#Python"],
    "LangGraph":  ["#LangGraph", "#LangChain", "#AIAgents", "#LLM", "#GenerativeAI"],
    "LangSmith":  ["#LangSmith", "#LangChain", "#LLM", "#AIDevTools", "#GenerativeAI"],
    "S2":         ["#AI", "#DataScience", "#MachineLearning", "#DataEngineering", "#Tech"],
    "MLOps":      ["#MLOps", "#MachineLearning", "#DataScience", "#DevOps", "#AI"],
    "DataEng":    ["#DataEngineering", "#ETL", "#DataPipeline", "#BigData", "#Analytics"],
    "default":    ["#DataScience", "#AI", "#DataEngineering", "#Tech", "#Learning"],
}

_GLOBAL_HASHTAGS = ["#Shorts", "#LearnWithMe", "#TechShorts", "#DataAI"]


def _get_hashtags(series: str) -> list[str]:
    pack = _SERIES_HASHTAGS.get(series, _SERIES_HASHTAGS["default"])
    return pack + _GLOBAL_HASHTAGS


# -- SEO tag packs per series --------------------------------------------------
_SERIES_TAGS = {
    "PowerBI": [
        "power bi tutorial", "power bi for beginners", "power bi dashboard",
        "microsoft power bi", "data analytics tutorial", "business intelligence",
        "data visualization", "power bi tips", "learn power bi", "power bi shorts",
    ],
    "SQL": [
        "sql tutorial", "sql for beginners", "sql query", "learn sql",
        "database tutorial", "sql tips and tricks", "sql shorts", "data engineering",
        "sql interview questions", "sql window functions",
    ],
    "Python": [
        "python tutorial", "python for beginners", "learn python", "python tips",
        "python programming", "python shorts", "python data science", "coding tutorial",
        "python tricks", "programming tutorial",
    ],
    "Fabric": [
        "microsoft fabric", "fabric tutorial", "microsoft fabric for beginners",
        "fabric data engineering", "microsoft fabric shorts", "fabric lakehouse",
        "fabric pipeline", "fabric data factory", "azure data factory", "data engineering",
    ],
    "Azure": [
        "azure tutorial", "microsoft azure", "azure for beginners", "azure data",
        "azure data factory", "azure synapse", "cloud data engineering", "azure shorts",
        "azure tips", "cloud computing tutorial",
    ],
    "Databricks": [
        "databricks tutorial", "databricks for beginners", "apache spark",
        "databricks unity catalog", "databricks lakehouse", "spark tutorial",
        "data engineering databricks", "databricks shorts", "databricks tips",
        "big data tutorial",
    ],
    "Snowflake": [
        "snowflake tutorial", "snowflake for beginners", "snowflake data warehouse",
        "snowflake tips", "cloud data warehouse", "snowflake sql", "data warehouse tutorial",
        "snowflake shorts", "modern data stack", "analytics engineering",
    ],
    "dbt": [
        "dbt tutorial", "dbt for beginners", "dbt core", "analytics engineering",
        "dbt cloud", "data transformation", "modern data stack", "dbt tips",
        "dbt shorts", "sql data modeling",
    ],
    "PySpark": [
        "pyspark tutorial", "pyspark for beginners", "apache spark python",
        "pyspark dataframe", "big data python", "spark tutorial", "pyspark tips",
        "data engineering python", "pyspark shorts", "distributed computing",
    ],
    "LLM": [
        "llm tutorial", "large language model", "generative ai tutorial",
        "llm for beginners", "ai tutorial", "chatgpt alternative", "llm tips",
        "ai shorts", "machine learning tutorial", "natural language processing",
    ],
    "LangChain": [
        "langchain tutorial", "langchain for beginners", "langchain python",
        "llm application", "generative ai python", "langchain tips", "rag tutorial",
        "langchain shorts", "ai agent tutorial", "openai langchain",
    ],
    "LangGraph": [
        "langgraph tutorial", "langgraph for beginners", "ai agents tutorial",
        "langgraph python", "multi agent ai", "langchain agents", "langgraph tips",
        "agentic ai", "langgraph shorts", "llm agents",
    ],
    "LangSmith": [
        "langsmith tutorial", "llm observability", "langsmith for beginners",
        "llm debugging", "langsmith tips", "ai devops", "langsmith shorts",
        "llm monitoring", "langchain observability", "ai engineering",
    ],
    "default": [
        "data science tutorial", "ai tutorial", "data engineering tutorial",
        "machine learning tutorial", "tech shorts", "learn data science",
        "data analytics tutorial", "programming tutorial", "tech tips", "data tips",
    ],
}

_GLOBAL_TAGS = [
    "data and ai with varath", "varath", "data shorts",
    "60 second tutorial", "learn in 60 seconds", "tech explained",
    "data tips", "ai tips", "youtube shorts tutorial",
]


def _get_tags(series: str, topic: str) -> list[str]:
    series_tags = _SERIES_TAGS.get(series, _SERIES_TAGS["default"])
    # Add 2-3 topic-specific tags from the topic string
    topic_words = [w.lower() for w in topic.replace("-", " ").split() if len(w) > 3]
    topic_tags  = [f"{w} tutorial" for w in topic_words[:2]]
    all_tags = list(dict.fromkeys(series_tags + topic_tags + _GLOBAL_TAGS))
    return all_tags[:30]   # YouTube max is ~30 meaningful tags


# -- Main generator -----------------------------------------------------------

class YouTubeMetadataGenerator:
    """
    Generates YouTube upload metadata from pipeline outputs.
    Called after render completes (or after QA if --dry-run).
    """

    def __init__(self, series: str = "default", episode: int = 1,
                 channel: str = "Data & AI with Varath"):
        self.series  = series
        self.episode = episode
        self.channel = channel

    def generate(self, topic: str, narrations: list[str], out_dir: Path) -> Path:
        """
        Write youtube_metadata.json and youtube_upload.txt to out_dir.
        Returns path to the .txt file (copy-paste ready).
        """
        from .llm_client import chat

        console.print("  [cyan]Generating YouTube metadata & SEO...[/cyan]")

        title       = self._generate_title(topic, narrations, chat)
        description = self._generate_description(topic, narrations, chat)
        tags        = _get_tags(self.series, topic)
        hashtags    = _get_hashtags(self.series)
        pinned      = self._generate_pinned_comment(topic, narrations)

        metadata = {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "topic":        topic,
            "series":       self.series,
            "episode":      self.episode,
            "title":        title,
            "description":  description,
            "tags":         tags,
            "hashtags":     hashtags,
            "pinned_comment": pinned,
            "thumbnail_copy": self._thumbnail_copy(topic, narrations),
        }

        out_dir.mkdir(parents=True, exist_ok=True)
        json_path = out_dir / "youtube_metadata.json"
        json_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

        txt_path = out_dir / "youtube_upload.txt"
        txt_path.write_text(self._format_upload_text(metadata), encoding="utf-8")

        console.print(f"  [green]YouTube metadata saved:[/green] {txt_path}")
        return txt_path

    # -- LLM helpers -----------------------------------------------------------

    def _generate_title(self, topic: str, narrations: list[str], chat) -> str:
        hook = narrations[0] if narrations else topic
        prompt = (
            f"Write ONE YouTube Shorts title for this video.\n\n"
            f"Topic: {topic}\n"
            f"Hook narration: {hook}\n\n"
            f"Rules:\n"
            f"- Max 80 characters\n"
            f"- Start with a number OR a strong verb OR the topic name\n"
            f"- Include the series keyword: {self.series if self.series != 'default' else ''}\n"
            f"- High curiosity / SEO value. No clickbait.\n"
            f"- No hashtags, no emojis\n"
            f"- Return ONLY the title text, nothing else"
        )
        try:
            title = chat(prompt, temperature=0.5, max_tokens=80).strip().strip('"')
            return title[:100]
        except Exception:
            return f"{topic} | {self.series} E{self.episode}"

    def _generate_description(self, topic: str, narrations: list[str],
                               chat) -> str:
        narration_block = "\n".join(f"{i+1}. {n}" for i, n in enumerate(narrations))
        hashtag_str     = " ".join(_get_hashtags(self.series))
        prompt = (
            f"Write a YouTube Shorts description for this video.\n\n"
            f"Topic: {topic}\n"
            f"Channel: {self.channel}\n"
            f"Series: {self.series}  Episode: {self.episode}\n\n"
            f"Narrations:\n{narration_block}\n\n"
            f"Rules:\n"
            f"- Line 1: one punchy sentence summarising the video (max 120 chars)\n"
            f"- Line 2: blank\n"
            f"- Lines 3-6: 3-4 bullet points (use •) of what viewers will learn\n"
            f"- Line 7: blank\n"
            f"- Line 8: 'Follow for daily {self.series} tips in 60 seconds.'\n"
            f"- Line 9: blank\n"
            f"- Line 10: '{hashtag_str}'\n"
            f"- No emojis. Plain text only.\n"
            f"Return ONLY the description, no extra commentary."
        )
        try:
            return chat(prompt, temperature=0.4, max_tokens=400).strip()
        except Exception:
            bullets = "\n".join(f"• {n[:80]}" for n in narrations[:4])
            return (
                f"{topic}\n\n"
                f"{bullets}\n\n"
                f"Follow for daily {self.series} tips in 60 seconds.\n\n"
                f"{hashtag_str}"
            )

    def _generate_pinned_comment(self, topic: str, narrations: list[str]) -> str:
        cta = narrations[-1] if narrations else "Follow for more."
        return (
            f"What part of {topic} do you want to learn next? Drop it below!\n"
            f"Full playlist coming soon. Follow to not miss it."
        )

    def _thumbnail_copy(self, topic: str, narrations: list[str]) -> dict:
        """Suggest text for the video thumbnail (3 lines max)."""
        words = topic.upper().split()
        line1 = " ".join(words[:3])
        line2 = " ".join(words[3:6]) if len(words) > 3 else ""
        return {
            "line1": line1,
            "line2": line2,
            "badge": f"E{self.episode}",
            "note":  "Use brand accent colour for line1, white for line2.",
        }

    # -- Plain text formatter --------------------------------------------------

    def _format_upload_text(self, m: dict) -> str:
        tags_str     = ", ".join(m["tags"])
        hashtags_str = " ".join(m["hashtags"])
        thumb        = m["thumbnail_copy"]
        return (
            f"=== YOUTUBE UPLOAD SHEET ===\n"
            f"Generated: {m['generated_at']}\n"
            f"Series: {m['series']}  Episode: {m['episode']}\n\n"
            f"--- TITLE ---\n{m['title']}\n\n"
            f"--- DESCRIPTION ---\n{m['description']}\n\n"
            f"--- TAGS (paste into YouTube tags field) ---\n{tags_str}\n\n"
            f"--- HASHTAGS ---\n{hashtags_str}\n\n"
            f"--- PINNED COMMENT ---\n{m['pinned_comment']}\n\n"
            f"--- THUMBNAIL COPY ---\n"
            f"Line 1 (big):   {thumb['line1']}\n"
            f"Line 2 (small): {thumb['line2']}\n"
            f"Badge:          {thumb['badge']}\n"
            f"Note:           {thumb['note']}\n"
        )
