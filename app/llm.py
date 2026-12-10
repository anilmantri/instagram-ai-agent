"""LLM access with a provider switch: "anthropic" (Claude) or "gemini" (Google).

Choose with LLM_PROVIDER in .env (default: anthropic). Everything else in the project asks for
JSON through generate_json() and doesn't care which provider answers.
"""
import json
import re
import time

import httpx

from . import config

PROVIDERS = ("anthropic", "gemini")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def resolve_provider(provider: str | None = None) -> str:
    p = (provider or config.LLM_PROVIDER or "anthropic").strip().lower()
    if p not in PROVIDERS:
        raise ValueError(f"Unknown LLM provider {p!r}; use one of {PROVIDERS}")
    return p


def describe(provider: str | None = None) -> str:
    """Short label such as 'gemini:gemini-3.1-flash-lite' for logs and the Telegram message."""
    p = resolve_provider(provider)
    return f"{p}:{config.GEMINI_MODEL if p == 'gemini' else config.CLAUDE_MODEL}"


def _extract_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.MULTILINE).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object found in model response")
    return json.loads(text[start : end + 1])


def _call_anthropic(system: str, user: str, max_tokens: int) -> str:
    if not config.ANTHROPIC_API_KEY:
        raise RuntimeError("ANTHROPIC_API_KEY is not set (see .env.example)")
    import anthropic  # imported lazily so tests/--sample work without the SDK

    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    msg = client.messages.create(
        model=config.CLAUDE_MODEL,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")


def _call_gemini(system: str, user: str, max_tokens: int) -> str:
    if not config.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not set (see .env.example)")
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        # thinking models count reasoning tokens against this limit, so keep it generous
        "generationConfig": {"maxOutputTokens": max(max_tokens, 8192),
                             "responseMimeType": "application/json"},
    }
    url = GEMINI_URL.format(model=config.GEMINI_MODEL)
    headers = {"x-goog-api-key": config.GEMINI_API_KEY, "Content-Type": "application/json"}
    for attempt in range(3):
        r = httpx.post(url, headers=headers, json=body, timeout=120)
        if r.status_code in (429, 500, 503) and attempt < 2:
            time.sleep(5 * (attempt + 1))
            continue
        break
    if r.status_code != 200:
        hint = " (free-tier rate limit; wait a minute or set LLM_PROVIDER=anthropic)" if r.status_code == 429 else ""
        raise RuntimeError(f"Gemini API error {r.status_code}: {r.text[:300]}{hint}")
    data = r.json()
    try:
        parts = data["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError):
        raise RuntimeError(f"Gemini returned no content: {str(data)[:300]}") from None
    return "".join(p.get("text", "") for p in parts if not p.get("thought"))


def generate_json(system: str, user: str, max_tokens: int = 4000, retries: int = 1,
                  provider: str | None = None) -> dict:
    call = _call_gemini if resolve_provider(provider) == "gemini" else _call_anthropic
    last_err: Exception | None = None
    for _ in range(retries + 1):
        text = call(system, user, max_tokens)
        try:
            return _extract_json(text)
        except (ValueError, json.JSONDecodeError) as err:
            last_err = err
    raise RuntimeError(f"Model did not return valid JSON: {last_err}")
