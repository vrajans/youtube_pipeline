"""
llm_client.py — Unified LLM client supporting multiple providers.

Providers and recommended free models:
  - claude     : Anthropic Claude (claude-opus-4-6, claude-sonnet-4-6, claude-haiku-4-5-20251001)
  - groq       : Groq API — FREE tier, very fast (llama-3.3-70b-versatile, mixtral-8x7b-32768)
  - ollama     : Local models, completely free (llama3.2, mistral, gemma2)
  - openrouter : 300+ models, free credits (meta-llama/llama-3.1-70b-instruct:free)
  - together   : Together AI, cheapest paid ($0.0009/1K tokens)

Quick start with Groq (FREE):
  1. Sign up at https://console.groq.com/
  2. Create API key
  3. Add to .env:
       LLM_PROVIDER=groq
       GROQ_API_KEY=your_key_here
       LLM_MODEL=llama-3.3-70b-versatile

Quick start with Ollama (100% FREE, local):
  1. Install: https://ollama.com/download
  2. Pull model: ollama pull llama3.2
  3. Add to .env:
       LLM_PROVIDER=ollama
       LLM_MODEL=llama3.2
"""

from __future__ import annotations

import os
from typing import Optional

from .config import cfg

# ── Provider constants ────────────────────────────────────────────────────────
PROVIDER_CLAUDE     = "claude"
PROVIDER_GROQ       = "groq"
PROVIDER_OLLAMA     = "ollama"
PROVIDER_OPENROUTER = "openrouter"
PROVIDER_TOGETHER   = "together"

# ── Model recommendations per provider ───────────────────────────────────────
RECOMMENDED_MODELS = {
    PROVIDER_CLAUDE: {
        "claude-opus-4-6":            "Best quality, highest cost",
        "claude-sonnet-4-6":          "Great quality, moderate cost",
        "claude-haiku-4-5-20251001":  "Fast, cheapest Claude model",
    },
    PROVIDER_GROQ: {
        "llama-3.1-70b-versatile":    "Best — free tier, excellent quality",
        "llama-3.3-70b-versatile":    "Latest Llama, free tier",
        "mixtral-8x7b-32768":         "Fast, long context, free tier",
        "gemma2-9b-it":               "Lightweight, fast, free tier",
        "llama-3.1-8b-instant":       "Fastest, good for drafts",
    },
    PROVIDER_OLLAMA: {
        "llama3.2":                   "Recommended local model",
        "llama3.1":                   "Large, higher quality",
        "mistral":                    "Fast, good instruction following",
        "gemma2":                     "Google's model, efficient",
        "phi3":                       "Small but capable",
        "qwen2.5":                    "Strong multilingual model",
    },
    PROVIDER_OPENROUTER: {
        "meta-llama/llama-3.1-70b-instruct:free": "Free, high quality",
        "meta-llama/llama-3.2-11b-vision-instruct:free": "Free, vision capable",
        "mistralai/mistral-7b-instruct:free": "Free, fast",
        "google/gemma-2-9b-it:free":  "Free, Google model",
        "microsoft/phi-3-mini-128k-instruct:free": "Free, long context",
    },
    PROVIDER_TOGETHER: {
        "meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo": "Best, ~$0.0009/1K tokens",
        "mistralai/Mixtral-8x7B-Instruct-v0.1":         "Cheap, long context",
        "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo":  "Cheapest, fast",
    },
}


def get_provider() -> str:
    """Read LLM_PROVIDER from env, default to claude."""
    return os.getenv("LLM_PROVIDER", PROVIDER_CLAUDE).lower()


def get_model() -> str:
    """Read LLM_MODEL from env, fallback to sensible default per provider."""
    model = os.getenv("LLM_MODEL", "")
    if model:
        return model
    provider = get_provider()
    defaults = {
        PROVIDER_CLAUDE:     "claude-haiku-4-5-20251001",
        PROVIDER_GROQ:       "llama-3.1-70b-versatile",
        PROVIDER_OLLAMA:     "llama3.2",
        PROVIDER_OPENROUTER: "meta-llama/llama-3.1-70b-instruct:free",
        PROVIDER_TOGETHER:   "meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo",
    }
    return defaults.get(provider, "llama-3.1-70b-versatile")


def chat(
    prompt: str,
    system: Optional[str] = None,
    max_tokens: int = 4096,
    temperature: float = 0.7,
    provider: Optional[str] = None,
    model: Optional[str] = None,
) -> str:
    """
    Send a prompt to the configured LLM and return the response text.

    Args:
        prompt:     The user message / prompt
        system:     Optional system message
        max_tokens: Maximum tokens in response
        temperature: Creativity (0.0 = deterministic, 1.0 = creative)
        provider:   Override provider (uses LLM_PROVIDER env var if None)
        model:      Override model (uses LLM_MODEL env var if None)

    Returns:
        Response text string
    """
    _provider = provider or get_provider()
    _model    = model    or get_model()

    if _provider == PROVIDER_CLAUDE:
        return _call_claude(prompt, system, max_tokens, temperature, _model)
    elif _provider == PROVIDER_GROQ:
        return _call_groq(prompt, system, max_tokens, temperature, _model)
    elif _provider == PROVIDER_OLLAMA:
        return _call_ollama(prompt, system, max_tokens, temperature, _model)
    elif _provider in (PROVIDER_OPENROUTER, PROVIDER_TOGETHER):
        return _call_openai_compat(prompt, system, max_tokens, temperature, _model, _provider)
    else:
        raise ValueError(
            f"Unknown LLM provider: '{_provider}'. "
            f"Choose from: claude, groq, ollama, openrouter, together"
        )


# ── Provider implementations ──────────────────────────────────────────────────

def _call_claude(prompt: str, system: Optional[str], max_tokens: int,
                 temperature: float, model: str) -> str:
    """Call Anthropic Claude API."""
    import anthropic
    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY not set in .env")

    client = anthropic.Anthropic(api_key=api_key)
    kwargs = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
    }
    if system:
        kwargs["system"] = system

    message = client.messages.create(**kwargs)
    return message.content[0].text


def _call_groq(prompt: str, system: Optional[str], max_tokens: int,
               temperature: float, model: str) -> str:
    """Call Groq API — free tier with Llama/Mixtral models."""
    try:
        from groq import Groq
    except ImportError:
        raise ImportError("Groq SDK not installed. Run: pip install groq")

    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        raise ValueError(
            "GROQ_API_KEY not set in .env\n"
            "Get a free API key at: https://console.groq.com/"
        )

    client = Groq(api_key=api_key)
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return response.choices[0].message.content


def _call_ollama(prompt: str, system: Optional[str], max_tokens: int,
                 temperature: float, model: str) -> str:
    """Call local Ollama — completely free, runs on your machine."""
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

    try:
        import requests
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        resp = requests.post(
            f"{base_url}/api/chat",
            json={
                "model": model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                },
            },
            timeout=300,
        )
        resp.raise_for_status()
        return resp.json()["message"]["content"]

    except requests.exceptions.ConnectionError:
        raise ConnectionError(
            f"Cannot connect to Ollama at {base_url}\n"
            "Make sure Ollama is running: ollama serve\n"
            "Download from: https://ollama.com/download"
        )


def _call_openai_compat(prompt: str, system: Optional[str], max_tokens: int,
                        temperature: float, model: str, provider: str) -> str:
    """Call OpenAI-compatible APIs (OpenRouter, Together AI)."""
    try:
        from openai import OpenAI
    except ImportError:
        raise ImportError("OpenAI SDK not installed. Run: pip install openai")

    if provider == PROVIDER_OPENROUTER:
        api_key  = os.getenv("OPENROUTER_API_KEY", "")
        base_url = "https://openrouter.ai/api/v1"
        if not api_key:
            raise ValueError(
                "OPENROUTER_API_KEY not set in .env\n"
                "Get free credits at: https://openrouter.ai/"
            )
    elif provider == PROVIDER_TOGETHER:
        api_key  = os.getenv("TOGETHER_API_KEY", "")
        base_url = "https://api.together.xyz/v1"
        if not api_key:
            raise ValueError(
                "TOGETHER_API_KEY not set in .env\n"
                "Sign up at: https://api.together.ai/"
            )
    else:
        raise ValueError(f"Unknown OpenAI-compat provider: {provider}")

    client = OpenAI(api_key=api_key, base_url=base_url)
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return response.choices[0].message.content


# ── Cost estimator ────────────────────────────────────────────────────────────
COST_PER_1K = {
    "claude-opus-4-6":                                    0.015,
    "claude-sonnet-4-6":                                  0.003,
    "claude-haiku-4-5-20251001":                          0.00025,
    "llama-3.1-70b-versatile":                            0.0,      # Groq free
    "llama-3.3-70b-versatile":                            0.0,
    "mixtral-8x7b-32768":                                 0.0,
    "gemma2-9b-it":                                       0.0,
    "llama3.2":                                           0.0,      # Ollama free
    "mistral":                                            0.0,
    "meta-llama/llama-3.1-70b-instruct:free":             0.0,      # OpenRouter free
    "meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo":       0.0009,  # Together
}


def estimate_cost(tokens: int, model: str) -> float:
    """Estimate API cost for a given number of tokens."""
    rate = COST_PER_1K.get(model, 0.003)
    return (tokens / 1000) * rate


def provider_status() -> dict:
    """Check which providers are configured and ready."""
    return {
        "claude":     bool(os.getenv("ANTHROPIC_API_KEY")),
        "groq":       bool(os.getenv("GROQ_API_KEY")),
        "ollama":     _check_ollama(),
        "openrouter": bool(os.getenv("OPENROUTER_API_KEY")),
        "together":   bool(os.getenv("TOGETHER_API_KEY")),
    }


def _check_ollama() -> bool:
    try:
        import requests
        base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        r = requests.get(f"{base}/api/tags", timeout=2)
        return r.status_code == 200
    except Exception:
        return False


def list_ollama_models() -> list[str]:
    """Return list of locally installed Ollama models."""
    try:
        import requests
        base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        r = requests.get(f"{base}/api/tags", timeout=3)
        if r.status_code == 200:
            return [m["name"] for m in r.json().get("models", [])]
    except Exception:
        pass
    return []
