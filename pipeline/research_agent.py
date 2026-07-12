"""
research_agent.py — Agent 1: Research & Viral Topic Selection

Pulls REAL-TIME signals from four sources before touching the LLM:
  1. Reddit hot posts  — r/datascience, r/MachineLearning, r/dataengineering,
                         r/LocalLLaMA, r/learnmachinelearning  (public JSON, no key)
  2. HackerNews top   — top 50 stories filtered for AI/data keywords  (no key)
  3. DuckDuckGo web   — timelimited to last 7 days, YouTube-targeted queries
  4. Topic memory     — reads past research_output.json to avoid repeating topics

Usage
-----
    python -m pipeline.research_agent          # CLI
    from pipeline.research_agent import ResearchAgent
    result = ResearchAgent().run()
    print(result.top_topic())

Output: output/research/research_output.json
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()

# ── Channel config ─────────────────────────────────────────────────────────────
DEFAULT_NICHE = (
    "Data Engineering, Data Science, Machine Learning, Generative AI, "
    "LLMs, AI Agents, Python, SQL, MLOps, LLMOps, Data Analytics, "
    "Power BI, Cloud Data Platforms, Vector Databases, RAG, Fine-Tuning, "
    "Prompt Engineering, Agentic AI, AI Tools"
)
DEFAULT_AUDIENCE = (
    "working professionals in India and US — data engineers, data scientists, "
    "analysts, ML engineers, and developers who want to upskill quickly in AI and data"
)
DEFAULT_CHANNEL = "Data & AI with Varath"

# ── Subreddits to scrape for hot posts ────────────────────────────────────────
SUBREDDITS = [
    "datascience",
    "MachineLearning",
    "dataengineering",
    "LocalLLaMA",
    "learnmachinelearning",
    "artificial",
    "mlops",
]

# ── HackerNews keywords (case-insensitive) ────────────────────────────────────
HN_KEYWORDS = [
    "ai", "llm", "gpt", "claude", "llama", "gemini",
    "data", "ml", "machine learning", "neural", "model",
    "agent", "rag", "fine-tun", "embed", "vector",
    "python", "sql", "pipeline", "analytics",
]

# ── DuckDuckGo search queries (timelimited to last 7 days) ───────────────────
SEARCH_QUERIES = [
    # YouTube-targeted: find what is ACTUALLY trending on the platform
    "site:youtube.com AI agents tutorial viral 2026",
    "site:youtube.com RAG pipeline tutorial trending",
    "site:youtube.com data engineering beginner 2026",
    "site:youtube.com LLM fine-tuning explained viral",
    "site:youtube.com python AI tools data scientist 2026",

    # Broad trending signals
    "viral AI data engineering tutorial YouTube shorts 2026",
    "most watched LLM tutorial beginners July 2026",
    "trending AI tools engineers must know 2026",
    "context engineering vs prompt engineering 2026",
    "AI agents production mistakes engineers 2026",
    "best open source LLM 2026 comparison",
    "Claude vs GPT-4o vs Gemini 2026 which is better",
    "vector database tutorial beginners 2026",
    "data lakehouse vs warehouse 2026 explained simply",
    "MLOps best practices production 2026",
    "dbt airflow spark tutorial beginners shorts 2026",
    "real-time streaming data Kafka Flink 2026",
    "AI replace data scientists debate 2026",
    "most in-demand data AI skills 2026",
    "AI coding assistant data engineer 2026",
]


# ── Data models ────────────────────────────────────────────────────────────────
@dataclass
class TopicScore:
    virality:  int = 0
    gap:       int = 0
    relevance: int = 0
    hook:      int = 0

    @property
    def total(self) -> int:
        return self.virality + self.gap + self.relevance + self.hook


@dataclass
class TopicIdea:
    rank:        int
    title:       str
    hook_angle:  str
    format:      str
    scores:      TopicScore = field(default_factory=TopicScore)
    evidence:    list[str]  = field(default_factory=list)
    keywords:    list[str]  = field(default_factory=list)
    series_fit:  str = ""

    def to_dict(self) -> dict:
        d = asdict(self)
        d["scores"]["total"] = self.scores.total
        return d


@dataclass
class ResearchResult:
    run_at:               str
    niche:                str
    topics:               list[TopicIdea]
    search_queries_used:  list[str]
    raw_search_count:     int
    status:               str = "success"
    error:                str = ""

    def top_topic(self) -> Optional[TopicIdea]:
        return self.topics[0] if self.topics else None

    def to_dict(self) -> dict:
        return {
            "run_at":              self.run_at,
            "niche":               self.niche,
            "status":              self.status,
            "error":               self.error,
            "topics":              [t.to_dict() for t in self.topics],
            "search_queries_used": self.search_queries_used,
            "raw_search_count":    self.raw_search_count,
        }

    def save(self, path: Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Archive previous run before overwriting
        if path.exists():
            history_path = path.parent / "research_history.json"
            prev = json.loads(path.read_text())
            history = []
            if history_path.exists():
                try:
                    history = json.loads(history_path.read_text())
                except Exception:
                    history = []
            history.append(prev)
            history_path.write_text(json.dumps(history[-20:], indent=2))  # keep last 20
        path.write_text(json.dumps(self.to_dict(), indent=2))
        return path


# ── Agent ──────────────────────────────────────────────────────────────────────
class ResearchAgent:
    """
    Agent 1: Research & Viral Topic Selection.

    Collects real-time signals from Reddit, HackerNews, and DuckDuckGo,
    then uses the configured LLM to synthesise and rank topic ideas.
    Remembers past topics to avoid repeating recommendations.
    """

    def __init__(
        self,
        niche:    str = DEFAULT_NICHE,
        audience: str = DEFAULT_AUDIENCE,
        channel:  str = DEFAULT_CHANNEL,
        n_topics: int = 5,
        output_dir: Path = Path("output/research"),
        max_results_per_query: int = 5,
    ):
        self.niche     = niche
        self.audience  = audience
        self.channel   = channel
        self.n_topics  = n_topics
        self.output_dir = Path(output_dir)
        self.max_results_per_query = max_results_per_query
        self._headers  = {"User-Agent": "research-bot/2.0 (youtube content pipeline)"}

    # ── Public API ─────────────────────────────────────────────────────────────
    def run(self) -> ResearchResult:
        today = datetime.now().strftime("%Y-%m-%d")
        console.print(Panel(
            f"[bold]Agent 1 — Research & Topic Selection[/bold]\n"
            f"[dim]Date: {today} | Channel: {self.channel}[/dim]\n"
            f"[dim]Sources: Reddit hot · HackerNews · DuckDuckGo (last 7d)[/dim]",
            border_style="bright_yellow",
        ))

        try:
            all_snippets: list[dict] = []
            queries_used: list[str] = []

            # Step 1a: Reddit hot posts
            console.print("\n[bold yellow]Step 1a  Reddit hot posts[/bold yellow]")
            reddit = self._fetch_reddit_hot()
            all_snippets.extend(reddit)
            console.print(f"  [green]OK[/green] {len(reddit)} posts from {len(SUBREDDITS)} subreddits")

            # Step 1b: HackerNews top stories
            console.print("\n[bold yellow]Step 1b  HackerNews top stories[/bold yellow]")
            hn = self._fetch_hackernews()
            all_snippets.extend(hn)
            console.print(f"  [green]OK[/green] {len(hn)} relevant HN stories")

            # Step 1c: DuckDuckGo web search (last 7 days)
            console.print("\n[bold yellow]Step 1c  DuckDuckGo web search (last 7 days)[/bold yellow]")
            web, queries_used = self._search_web()
            all_snippets.extend(web)
            console.print(f"  [green]OK[/green] {len(web)} snippets from {len(queries_used)} queries")

            # Step 2: Load topic memory
            console.print("\n[bold yellow]Step 2  Loading topic memory[/bold yellow]")
            past_topics = self._load_past_topics()
            console.print(f"  [green]OK[/green] {len(past_topics)} previously recommended topics loaded")

            # Step 3: LLM synthesis
            console.print("\n[bold yellow]Step 3  LLM synthesis & scoring[/bold yellow]")
            topics = self._synthesise_topics(all_snippets, past_topics, today)
            console.print(f"  [green]OK[/green] {len(topics)} new topics ranked")

            result = ResearchResult(
                run_at              = datetime.now().isoformat(timespec="seconds"),
                niche               = self.niche,
                topics              = topics,
                search_queries_used = queries_used,
                raw_search_count    = len(all_snippets),
            )

            out_path = self.output_dir / "research_output.json"
            result.save(out_path)
            self._print_results(result)
            console.print(f"\n[green]Saved → {out_path}[/green]")
            return result

        except Exception as e:
            import traceback
            console.print(f"  [red]Research Agent failed: {e}[/red]")
            console.print(traceback.format_exc())
            return ResearchResult(
                run_at=datetime.now().isoformat(timespec="seconds"),
                niche=self.niche, topics=[],
                search_queries_used=[], raw_search_count=0,
                status="error", error=str(e),
            )

    # ── Source 1: Reddit ───────────────────────────────────────────────────────
    def _fetch_reddit_hot(self) -> list[dict]:
        """Fetch hot posts from relevant subreddits using public JSON API."""
        snippets = []
        for sub in SUBREDDITS:
            try:
                url  = f"https://www.reddit.com/r/{sub}/hot.json?limit=20"
                resp = requests.get(url, headers=self._headers, timeout=10)
                if resp.status_code != 200:
                    console.print(f"  [yellow]r/{sub}: HTTP {resp.status_code}[/yellow]")
                    continue
                data = resp.json()
                for post in data.get("data", {}).get("children", []):
                    p = post.get("data", {})
                    score = p.get("score", 0)
                    if score < 50:
                        continue
                    body = p.get("selftext", "")[:400] or p.get("url", "")
                    snippets.append({
                        "source":   f"reddit.com/r/{sub}",
                        "query":    f"reddit r/{sub} hot",
                        "title":    p.get("title", ""),
                        "body":     f"Score:{score} Comments:{p.get('num_comments',0)} | {body}",
                        "href":     f"https://reddit.com{p.get('permalink','')}",
                    })
                console.print(f"  [dim]r/{sub}: {len([p for p in data.get('data',{}).get('children',[]) if p.get('data',{}).get('score',0)>=50])} posts[/dim]")
                time.sleep(0.5)
            except Exception as e:
                console.print(f"  [yellow]r/{sub} failed: {e}[/yellow]")
        return snippets

    # ── Source 2: HackerNews ───────────────────────────────────────────────────
    def _fetch_hackernews(self) -> list[dict]:
        """Fetch HackerNews top stories filtered for AI/data relevance."""
        snippets = []
        try:
            ids = requests.get(
                "https://hacker-news.firebaseio.com/v0/topstories.json",
                timeout=10,
            ).json()[:60]

            for story_id in ids:
                try:
                    s = requests.get(
                        f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json",
                        timeout=5,
                    ).json()
                    title = (s.get("title") or "").lower()
                    if not any(k in title for k in HN_KEYWORDS):
                        continue
                    snippets.append({
                        "source": "news.ycombinator.com",
                        "query":  "HackerNews top AI/data",
                        "title":  s.get("title", ""),
                        "body":   f"Score:{s.get('score',0)} Comments:{s.get('descendants',0)} | {s.get('url','')}",
                        "href":   s.get("url", ""),
                    })
                    time.sleep(0.05)
                except Exception:
                    pass
        except Exception as e:
            console.print(f"  [yellow]HackerNews failed: {e}[/yellow]")
        return snippets

    # ── Source 3: DuckDuckGo ───────────────────────────────────────────────────
    def _search_web(self) -> tuple[list[dict], list[str]]:
        """DuckDuckGo searches timelimited to last 7 days."""
        try:
            from duckduckgo_search import DDGS
        except ImportError:
            console.print("  [yellow]duckduckgo_search not installed — skipping web search[/yellow]")
            return [], []

        snippets: list[dict] = []
        queries_used: list[str] = []

        with DDGS() as ddgs:
            for query in SEARCH_QUERIES:
                console.print(f"  [dim]→ {query[:65]}[/dim]")
                try:
                    # timelimit="w" = past week — this is the key change for freshness
                    results = list(ddgs.text(query, max_results=self.max_results_per_query, timelimit="w"))
                    if not results:
                        # fallback to month if no results in past week
                        results = list(ddgs.text(query, max_results=self.max_results_per_query, timelimit="m"))
                    for r in results:
                        snippets.append({
                            "source": "web",
                            "query":  query,
                            "title":  r.get("title", ""),
                            "body":   r.get("body", ""),
                            "href":   r.get("href", ""),
                        })
                    queries_used.append(query)
                    time.sleep(0.4)
                except Exception as e:
                    console.print(f"  [yellow]Query failed: {e}[/yellow]")

        return snippets, queries_used

    # ── Topic memory ───────────────────────────────────────────────────────────
    def _load_past_topics(self) -> list[str]:
        """Load titles of previously recommended topics to avoid repeating."""
        covered: list[str] = []

        # From history file (all past runs)
        history_path = self.output_dir / "research_history.json"
        if history_path.exists():
            try:
                for run in json.loads(history_path.read_text()):
                    covered.extend(t.get("title", "") for t in run.get("topics", []))
            except Exception:
                pass

        # From last run output
        last_run = self.output_dir / "research_output.json"
        if last_run.exists():
            try:
                data = json.loads(last_run.read_text())
                covered.extend(t.get("title", "") for t in data.get("topics", []))
            except Exception:
                pass

        return [t for t in covered if t]

    # ── LLM synthesis ──────────────────────────────────────────────────────────
    def _synthesise_topics(
        self,
        snippets: list[dict],
        past_topics: list[str],
        today: str,
    ) -> list[TopicIdea]:
        """Analyse signals from all sources and generate ranked topic ideas."""
        from .llm_client import chat

        # Build context — prioritise Reddit and HN (real-time) over web
        reddit_snips = [s for s in snippets if "reddit" in s.get("source", "")]
        hn_snips     = [s for s in snippets if "ycombinator" in s.get("source", "")]
        web_snips    = [s for s in snippets if s.get("source") == "web"]

        # Weight real-time sources more heavily: 20 Reddit + 10 HN + 20 web
        selected = (
            reddit_snips[:20] +
            hn_snips[:10] +
            web_snips[:20]
        )

        def fmt(s: dict) -> str:
            return f"[{s['source']}] {s['title']}\n{s['body'][:250]}"

        context = "\n\n".join(fmt(s) for s in selected)

        past_block = ""
        if past_topics:
            past_block = (
                "\n\nALREADY COVERED TOPICS (do NOT recommend these again — find genuinely new angles):\n"
                + "\n".join(f"  - {t}" for t in past_topics)
            )

        system = (
            "You are a viral YouTube Shorts strategist specialising in Data Engineering and AI content. "
            "You analyse REAL-TIME signals from Reddit, HackerNews, and web search to find topics "
            "that are trending RIGHT NOW among data professionals. "
            "You prioritise novelty — you never recommend topics already covered. "
            "Your output must be valid JSON only — no markdown, no explanation outside the JSON."
        )

        prompt = f"""
Today's date: {today}
Channel: {self.channel}
Niche: {self.niche}
Target audience: {self.audience}
Goal: 60-second YouTube Shorts that go viral among working data professionals.

Below are REAL-TIME signals collected TODAY from Reddit hot posts, HackerNews top stories,
and web searches timelimited to the past 7 days. These represent what data professionals
are talking about, upvoting, and searching for RIGHT NOW.

REAL-TIME SIGNALS:
{context}
{past_block}

TASK:
Analyse the real-time evidence and generate exactly {self.n_topics} YouTube Shorts topic ideas
that are TRENDING RIGHT NOW and NOT already covered.

Scoring criteria:
- virality: how strong is the real-time engagement signal? (high upvotes, comments, shares)
- gap: how few good short-form videos exist on this exact angle?
- relevance: fit for a data/AI upskilling audience?
- hook: how punchy and provocative is the opening hook?

For each topic output a JSON object with these exact keys:
- "title": specific, punchy topic title (max 10 words)
- "hook_angle": the opening 1-sentence hook (stat or provocative claim, max 15 words)
- "format": one of ["problem-solution", "myth-bust", "how-to", "list", "comparison"]
- "scores": {{"virality": 1-10, "gap": 1-10, "relevance": 1-10, "hook": 1-10}}
- "evidence": list of 2-3 short strings from the signals showing WHY this is trending now
- "keywords": list of 4-6 searchable keywords/hashtags
- "series_fit": which series this fits (e.g. "S2 LLM series", "new series")

Return ONLY a JSON array of {self.n_topics} objects, sorted by total score descending.
"""
        raw = chat(prompt, system=system, max_tokens=3000, temperature=0.6)
        raw = raw.strip()
        raw = re.sub(r"^```json\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

        data = json.loads(raw)
        topics: list[TopicIdea] = []
        for rank, item in enumerate(data, start=1):
            s = item.get("scores", {})
            topics.append(TopicIdea(
                rank        = rank,
                title       = item.get("title", ""),
                hook_angle  = item.get("hook_angle", ""),
                format      = item.get("format", "problem-solution"),
                scores      = TopicScore(
                    virality  = s.get("virality", 0),
                    gap       = s.get("gap", 0),
                    relevance = s.get("relevance", 0),
                    hook      = s.get("hook", 0),
                ),
                evidence    = item.get("evidence", []),
                keywords    = item.get("keywords", []),
                series_fit  = item.get("series_fit", ""),
            ))
        return topics

    # ── Print ──────────────────────────────────────────────────────────────────
    def _print_results(self, result: ResearchResult) -> None:
        table = Table(title=f"Top {len(result.topics)} Topics  ({result.run_at[:10]})", show_lines=True)
        table.add_column("#",       style="bold", width=3)
        table.add_column("Title",   style="bold white", width=34)
        table.add_column("Format",  style="cyan", width=14)
        table.add_column("Score",   style="bold yellow", width=6)
        table.add_column("Hook",    style="dim white", width=36)
        for t in result.topics:
            table.add_row(str(t.rank), t.title, t.format, str(t.scores.total), t.hook_angle)
        console.print(table)


# ── Convenience wrappers ───────────────────────────────────────────────────────
def run_research(
    niche:      str = DEFAULT_NICHE,
    audience:   str = DEFAULT_AUDIENCE,
    channel:    str = DEFAULT_CHANNEL,
    n_topics:   int = 5,
    output_dir: str = "output/research",
) -> ResearchResult:
    return ResearchAgent(
        niche=niche, audience=audience, channel=channel,
        n_topics=n_topics, output_dir=Path(output_dir),
    ).run()


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Agent 1 — Research & Topic Selection")
    p.add_argument("--niche",    default=DEFAULT_NICHE)
    p.add_argument("--audience", default=DEFAULT_AUDIENCE)
    p.add_argument("--topics",   type=int, default=5)
    p.add_argument("--out",      default="output/research")
    args = p.parse_args()
    result = run_research(
        niche=args.niche, audience=args.audience,
        n_topics=args.topics, output_dir=args.out,
    )
    if result.top_topic():
        console.print(f"\n[bold green]Top pick:[/bold green] {result.top_topic().title}")
