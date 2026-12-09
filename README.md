# Instagram Content Agent (Phase 1)

Generates a daily Instagram carousel for an architecture-focused profile and sends the slides
and caption to your Telegram. You upload to Instagram manually.

Flow: topic (strategist) -> carousel JSON (writer, Claude) -> accuracy check (reviewer, Claude)
-> 1080x1350 slides with diagrams (Pillow) -> Telegram album + caption message.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # fill in the keys below
pytest                          # 6 tests, no keys needed
python -m app.main --sample --no-telegram   # render the built-in sample into ./output
```

## Keys you need
- `ANTHROPIC_API_KEY`: from console.anthropic.com
- `TELEGRAM_BOT_TOKEN`: create a bot with @BotFather in Telegram
- `TELEGRAM_CHAT_ID`: message your bot once, then open
  `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy `message.chat.id`

## Everyday use
```bash
python -m app.main                              # today's topic -> Telegram
python -m app.main --topic "Bulkhead pattern"   # pick your own topic
python -m app.main --no-telegram                # save to ./output only
python -m app.main --no-review                  # skip the reviewer pass (cheaper, less safe)
```
Topics live in `data/topics.json`; the strategist rotates through them by date.
Always read the slides and the REVIEWER NOTES message before posting: accuracy is your credibility.

## Customise
- Brand name/handle: `.env` (`BRAND_NAME`, `BRAND_HANDLE`)
- Colors: `THEME` in `app/renderer.py`
- Voice and rules: `SYSTEM` prompt in `app/writer.py`

## Deploy on Render (optional)
`render.yaml` defines a daily cron job (runs 03:30 UTC = 09:00 IST). Push to GitHub, create a
Blueprint in Render from the repo, and set the secret env vars in the dashboard. Check Render's
current docs for the `render.yaml` fields and plan prices before deploying.

## Next phases
Auto-publish via the Instagram Graph API (needs public image URLs, e.g. Cloudflare R2),
analytics agent, then video.
