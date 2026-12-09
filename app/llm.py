"""Thin wrapper around the Claude API that returns parsed JSON."""
import json
import re

from . import config


def _extract_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.MULTILINE).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object found in model response")
    return json.loads(text[start : end + 1])


def generate_json(system: str, user: str, max_tokens: int = 4000, retries: int = 1) -> dict:
    if not config.ANTHROPIC_API_KEY:
        raise RuntimeError("ANTHROPIC_API_KEY is not set (see .env.example)")
    import anthropic  # imported lazily so tests/--sample work without the SDK

    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    last_err: Exception | None = None
    for _ in range(retries + 1):
        msg = client.messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        try:
            return _extract_json(text)
        except (ValueError, json.JSONDecodeError) as err:
            last_err = err
    raise RuntimeError(f"Model did not return valid JSON: {last_err}")
