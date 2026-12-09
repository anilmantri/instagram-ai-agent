"""Picks today's topic from the backlog. Stateless: rotates by date, so it also works on
hosts with an ephemeral disk (e.g. a Render cron job)."""
import json
from datetime import date
from pathlib import Path

TOPICS_FILE = Path(__file__).resolve().parent.parent / "data" / "topics.json"
EPOCH = date(2026, 1, 1)


def pick_topic(today: date | None = None) -> dict:
    topics = json.loads(TOPICS_FILE.read_text())
    today = today or date.today()
    return topics[(today - EPOCH).days % len(topics)]
