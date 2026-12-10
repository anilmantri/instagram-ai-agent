"""CLI: generate today's carousel, render slides, and send them to Telegram.

Examples:
  python -m app.main --sample --no-telegram      # test rendering, no API keys needed
  python -m app.main --no-telegram               # real content, save to ./output only
  python -m app.main                             # real content, send to Telegram
  python -m app.main --provider gemini --no-telegram   # test with Gemini's free tier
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
    if post.get("generated_with"):
        parts += ["", f"Generated with: {post['generated_with']}"]
    return "\n".join(parts)


def run_pipeline(topic: str | None = None, sample: bool = False, review: bool = True,
                 telegram: bool = True, provider: str | None = None) -> dict:
    """Generate one post, render slides, optionally send to Telegram. Used by the CLI and the API."""
    if sample:
        post = validate_post(dict(SAMPLE_POST))
        post["generated_with"] = "built-in sample"
    else:
        from .llm import describe
        from .reviewer import review_post
        from .strategist import pick_topic
        from .writer import write_post

        pick = {"topic": topic, "pillar": ""} if topic else pick_topic()
        print(f"Topic: {pick['topic']}")
        post = write_post(pick["topic"], pick.get("pillar", ""), provider=provider)
        if review:
            post = review_post(post, provider=provider)
        post["generated_with"] = describe(provider)

    out_dir = Path(config.OUTPUT_DIR) / f"{date.today().isoformat()}-{_slug(post['title'])}"
    images = render_post(post, out_dir, config.BRAND_NAME, config.BRAND_HANDLE)
    message = build_message(post)
    (out_dir / "post.json").write_text(json.dumps(post, indent=2))
    (out_dir / "caption.txt").write_text(message)
    print(f"Saved {len(images)} slides to {out_dir}")

    if telegram:
        from .telegram_client import send_post

        send_post(config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID, images, message)
        print("Sent to Telegram.")
    return {"title": post["title"], "slides": len(images), "out_dir": str(out_dir),
            "sent_to_telegram": telegram, "review_notes": post.get("review_notes", []),
            "generated_with": post.get("generated_with")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--topic", help="override the topic for today")
    ap.add_argument("--sample", action="store_true", help="use the built-in sample post (no API calls)")
    ap.add_argument("--provider", choices=["anthropic", "gemini"], help="override LLM_PROVIDER for this run")
    ap.add_argument("--no-review", action="store_true", help="skip the reviewer pass")
    ap.add_argument("--no-telegram", action="store_true", help="only save files, do not send")
    args = ap.parse_args(argv)
    run_pipeline(topic=args.topic, sample=args.sample, review=not args.no_review,
                 telegram=not args.no_telegram, provider=args.provider)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
