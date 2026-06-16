"""Multi-provider AI engine for Rased.
Free tier:    Groq -> Cerebras -> OpenRouter -> Ollama
Premium tier: client-provided Claude or OpenAI key
"""
import json
import logging
import os
import re
import requests

logger = logging.getLogger(__name__)

_OLLAMA_BASE      = "http://localhost:11434"
_OLLAMA_PREFERRED = ["llama3.2", "llama3.1", "mistral", "phi3", "qwen2.5", "gemma2"]

# Maps provider name → OpenAI-compatible endpoint and preferred premium model
_PROVIDER_URLS = {
    "groq":       "https://api.groq.com/openai/v1/chat/completions",
    "cerebras":   "https://api.cerebras.ai/v1/chat/completions",
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
    "mistral":    "https://api.mistral.ai/v1/chat/completions",
    "openai":     "https://api.openai.com/v1/chat/completions",
}
_PROVIDER_MODELS = {
    "groq":       "llama-3.3-70b-versatile",
    "cerebras":   "qwen-3-235b-a22b-instruct-2507",
    "openrouter": "google/gemma-3-12b-it:free",
    "mistral":    "mistral-medium-latest",
    "openai":     "gpt-4o-mini",
}

_CLOUD_PROVIDERS = [
    {"name": "groq",       "key_env": "GROQ_API_KEY",
     "url": "https://api.groq.com/openai/v1/chat/completions",
     "model": "llama-3.1-8b-instant", "timeout": 30},
    {"name": "cerebras",   "key_env": "CEREBRAS_API_KEY",
     "url": "https://api.cerebras.ai/v1/chat/completions",
     "model": "llama3.1-8b", "timeout": 30},
    {"name": "openrouter", "key_env": "OPENROUTER_API_KEY",
     "url": "https://openrouter.ai/api/v1/chat/completions",
     "model": "google/gemma-3-12b-it:free", "timeout": 45,
     "extra_headers": {"HTTP-Referer": "https://rased-tool", "X-Title": "Rased"}},
    {"name": "mistral",    "key_env": "MISTRAL_API_KEY",
     "url": "https://api.mistral.ai/v1/chat/completions",
     "model": "mistral-small-latest", "timeout": 40},
]

_AI_AVAILABLE = False
_AI_PROVIDER  = None
_AI_MODEL     = None
_AI_KEY       = None
_AI_URL       = None
_AI_TIMEOUT   = 30
_AI_EXTRA_HDR: dict = {}

def _probe_ollama():
    try:
        r = requests.get(f"{_OLLAMA_BASE}/api/tags", timeout=3)
        if r.status_code != 200:
            return False, None
        installed = [m["name"] for m in r.json().get("models", [])]
        for pref in _OLLAMA_PREFERRED:
            match = next((m for m in installed if m.split(":")[0] == pref), None)
            if match:
                return True, match
        return bool(installed), installed[0] if installed else None
    except Exception:
        return False, None

for _p in _CLOUD_PROVIDERS:
    _k = os.environ.get(_p["key_env"], "")
    if _k:
        _AI_AVAILABLE = True
        _AI_PROVIDER  = _p["name"]
        _AI_MODEL     = _p["model"]
        _AI_KEY       = _k
        _AI_URL       = _p["url"]
        _AI_TIMEOUT   = _p.get("timeout", 30)
        _AI_EXTRA_HDR = _p.get("extra_headers", {})
        break

if not _AI_AVAILABLE:
    _ok, _model = _probe_ollama()
    if _ok:
        _AI_AVAILABLE = True
        _AI_PROVIDER  = "ollama"
        _AI_MODEL     = _model
        _AI_URL       = f"{_OLLAMA_BASE}/api/chat"
        _AI_TIMEOUT   = 120

def _call_free(messages: list, max_tokens: int = 1024) -> str:
    if not _AI_AVAILABLE:
        raise RuntimeError("No free AI provider configured.")
    if _AI_PROVIDER == "ollama":
        resp = requests.post(_AI_URL,
            json={"model": _AI_MODEL, "messages": messages, "stream": False},
            timeout=_AI_TIMEOUT)
        resp.raise_for_status()
        raw = resp.json()["message"]["content"].strip()
    else:
        headers = {"Authorization": f"Bearer {_AI_KEY}", "Content-Type": "application/json"}
        headers.update(_AI_EXTRA_HDR)
        resp = requests.post(_AI_URL, headers=headers,
            json={"model": _AI_MODEL, "messages": messages, "max_tokens": max_tokens},
            timeout=_AI_TIMEOUT)
        resp.raise_for_status()
        raw = resp.json()["choices"][0]["message"]["content"].strip()
    return _clean(raw)

def _call_premium(messages: list, api_key_row: dict, max_tokens: int = 2048) -> str:
    provider = api_key_row.get("provider", "openai")
    key      = api_key_row.get("key", "")
    if provider == "claude":
        resp = requests.post("https://api.anthropic.com/v1/messages",
            headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                     "content-type": "application/json"},
            json={"model": "claude-sonnet-4-6", "max_tokens": max_tokens, "messages": messages},
            timeout=60)
        resp.raise_for_status()
        return _clean(resp.json()["content"][0]["text"])
    else:  # openai-compatible (groq, cerebras, openrouter, openai, custom)
        url   = api_key_row.get("url") or _PROVIDER_URLS.get(provider, "")
        model = api_key_row.get("model") or _PROVIDER_MODELS.get(provider, "gpt-4o-mini")
        if not url:
            raise ValueError(f"No endpoint URL known for provider '{provider}'")
        resp = requests.post(url,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"model": model, "messages": messages, "max_tokens": max_tokens},
            timeout=60)
        resp.raise_for_status()
        return _clean(resp.json()["choices"][0]["message"]["content"])

_RE_THINK     = re.compile(r"<think>.*?</think>", re.DOTALL)
_RE_FENCE_OPEN = re.compile(r"^```[a-z]*\n?", re.MULTILINE)
_RE_FENCE_CLOSE = re.compile(r"\n?```$", re.MULTILINE)

def _clean(raw: str) -> str:
    raw = _RE_THINK.sub("", raw).strip()
    raw = _RE_FENCE_OPEN.sub("", raw)
    raw = _RE_FENCE_CLOSE.sub("", raw)
    return raw.strip()

_FREE_SYSTEM = """You are a social media analytics assistant. Given a post's data,
return a JSON object with these keys:
- visual_summary: one sentence describing the visual style
- why_it_worked: a JSON object with 2-4 key signals that explain the post's success

Return ONLY the JSON object, no prose, no code fences."""

_PREMIUM_SYSTEM = """You are a senior social media strategist. Given a post's full data,
analyze deeply and return a JSON object with:
- visual_summary: paragraph describing visual style, colors, composition, subject
- why_it_worked: JSON object with 4-6 key signals
- recommendations: list of 2-3 actionable suggestions for future posts

Return ONLY the JSON object."""

def analyze_post_with_ai(post: dict, api_key_row: dict | None, tier: str) -> dict | None:
    """Call AI to generate post analysis. Returns parsed dict or None on failure."""
    caption   = post.get("caption", "")
    media_url = post.get("media_url", "")
    posted_at = post.get("posted_at", "")

    user_msg = (
        f"Post data:\n"
        f"- Caption: {caption[:500]}\n"
        f"- Media URL: {media_url}\n"
        f"- Posted at: {posted_at}\n"
        f"- Metrics: likes={post.get('likes',0)}, comments={post.get('comments',0)}, "
        f"saves={post.get('saves',0)}, shares={post.get('shares',0)}, "
        f"reach={post.get('reach',0)}\n"
    )

    try:
        if tier == "premium" and api_key_row:
            raw = _call_premium(
                [{"role": "system", "content": _PREMIUM_SYSTEM},
                 {"role": "user",   "content": user_msg}],
                api_key_row,
            )
        elif _AI_AVAILABLE:
            raw = _call_free(
                [{"role": "system", "content": _FREE_SYSTEM},
                 {"role": "user",   "content": user_msg}],
            )
        else:
            return None
        result = json.loads(raw)
        return result if isinstance(result, dict) else None
    except Exception as exc:
        logger.warning("[AI] analyze_post_with_ai failed: %s", exc)
        return None
