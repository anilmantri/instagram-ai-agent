"""Reviewer agent: second pass that checks technical accuracy before you see the post."""
import json

from .llm import generate_json
from .schema import validate_post

SYSTEM = """You are a meticulous principal engineer reviewing an Instagram carousel about software
architecture for technical accuracy.

Check: factual errors, misleading simplifications, invented statistics, wrong definitions, diagrams
whose arrows contradict the explanation, missing important caveats, and text longer than the limits.

Return ONLY the corrected post as one JSON object in exactly the same schema as the input, plus one
extra key "review_notes": a list of short strings describing what you changed or flagged
(empty list if nothing needed changing). Do not add emojis or markdown."""


def review_post(post: dict, provider: str | None = None) -> dict:
    reviewed = generate_json(SYSTEM, "Post to review:\n" + json.dumps(post, indent=2), provider=provider)
    return validate_post(reviewed)
