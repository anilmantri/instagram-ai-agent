"""CLI: generate today's carousel, render slides, and send them to Telegram.

Examples:
  python -m app.main --sample --no-telegram      # test rendering, no API keys needed
  python -m app.main --no-telegram               # real content, save to ./output only
  python -m app.main                             # real content, send to Telegram
  python -m app.main --topic "Bulkhead pattern"  # choose your own topic
"""
import argparse
import json
import re
from datetime import date
from pathlib import Path

from . import config
from .renderer import render_post
from .sample import SAMPLE_POST
from .schema import validate_post


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50]


def build_message(post: dict) -> str:
    parts = [post["title"], "", "CAPTION:", post["caption"], "", " ".join(post["hashtags"])]
    notes = post.get("review_notes") or []
    if notes:
        parts += ["", "REVIEWER NOTES:"] + [f"- {n}" for n in notes]
    return "\n".join(parts)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--topic", help="override the topic for today")
    ap.add_argument("--sample", action="store_true", help="use the built-in sample post (no API calls)")
    ap.add_argument("--no-review", action="store_true", help="skip the reviewer pass")
    ap.add_argument("--no-telegram", action="store_true", help="only save files, do not send")
    args = ap.parse_args(argv)

    if args.sample:
        post = validate_post(dict(SAMPLE_POST))
    else:
        from .reviewer import review_post
        from .strategist import pick_topic
        from .writer import write_post

        pick = {"topic": args.topic, "pillar": ""} if args.topic else pick_topic()
        print(f"Topic: {pick['topic']}")
        post = write_post(pick["topic"], pick.get("pillar", ""))
        if not args.no_review:
            post = review_post(post)

    out_dir = Path(config.OUTPUT_DIR) / f"{date.today().isoformat()}-{_slug(post['title'])}"
    images = render_post(post, out_dir, config.BRAND_NAME, config.BRAND_HANDLE)
    message = build_message(post)
    (out_dir / "post.json").write_text(json.dumps(post, indent=2))
    (out_dir / "caption.txt").write_text(message)
    print(f"Saved {len(images)} slides to {out_dir}")

    if not args.no_telegram:
        from .telegram_client import send_post

        send_post(config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID, images, message)
        print("Sent to Telegram.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
