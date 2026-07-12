"""
config.py — loads environment variables and exposes typed settings.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the project root
load_dotenv(Path(__file__).parent.parent / ".env")


class Config:
    # API keys
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    YOUTUBE_API_KEY: str   = os.getenv("YOUTUBE_API_KEY", "")
    PEXELS_API_KEY: str    = os.getenv("PEXELS_API_KEY", "")   # free at pexels.com/api

    # Channel identity
    CHANNEL_NAME: str = os.getenv("CHANNEL_NAME", "Data & AI with Varath")
    CHANNEL_HANDLE: str = os.getenv("CHANNEL_HANDLE", "@DataAndAIwithVarath")
    CHANNEL_NICHE: str = os.getenv(
        "CHANNEL_NICHE",
        "Data Engineering, AI, Python, SQL, Power BI, LLM, Agentic AI",
    )
    TARGET_AUDIENCE: str = os.getenv(
        "TARGET_AUDIENCE",
        "working professionals in India and the US who want to upskill quickly",
    )

    # Generation settings
    CLAUDE_MODEL: str = os.getenv("CLAUDE_MODEL", "claude-opus-4-6")
    DEFAULT_VIDEO_LENGTH: int = int(os.getenv("DEFAULT_VIDEO_LENGTH", "12"))

    # LLM provider settings (used by llm_client.py)
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "claude")   # claude | groq | ollama | openrouter | together
    LLM_MODEL: str    = os.getenv("LLM_MODEL", "")            # blank = auto-select best per provider

    # Provider API keys
    GROQ_API_KEY: str       = os.getenv("GROQ_API_KEY", "")
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    TOGETHER_API_KEY: str   = os.getenv("TOGETHER_API_KEY", "")
    OLLAMA_BASE_URL: str    = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

    # Output
    OUTPUT_DIR: Path = Path(os.getenv("OUTPUT_DIR", "./output"))

    @classmethod
    def validate(cls) -> None:
        provider = cls.LLM_PROVIDER.lower()
        if provider == "claude" and not cls.ANTHROPIC_API_KEY:
            raise ValueError(
                "LLM_PROVIDER=claude but ANTHROPIC_API_KEY is not set.\n"
                "Either add your Anthropic key, or switch to a free provider:\n"
                "  LLM_PROVIDER=groq  and  GROQ_API_KEY=your_key   (free at console.groq.com)\n"
                "  LLM_PROVIDER=ollama                               (free, runs locally)"
            )
        if provider == "groq" and not cls.GROQ_API_KEY:
            raise ValueError(
                "LLM_PROVIDER=groq but GROQ_API_KEY is not set.\n"
                "Get a free key at: https://console.groq.com/"
            )
        cls.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


cfg = Config()
