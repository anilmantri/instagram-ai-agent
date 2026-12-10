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

## Choose the AI provider (test free, run paid later)
Set `LLM_PROVIDER` in `.env`:

| Value | Use | Key needed |
|---|---|---|
| `gemini` | Testing on Google's free tier (`GEMINI_MODEL`, default `gemini-3.1-flash-lite`) | `GEMINI_API_KEY` from aistudio.google.com |
| `anthropic` (default) | Production with paid Claude (`CLAUDE_MODEL`) | `ANTHROPIC_API_KEY` |

Moving to production is one line: change `LLM_PROVIDER=gemini` to `anthropic`. For a single run use
`python -m app.main --provider gemini --no-telegram`, or the `provider` option on `POST /generate`.
Every post records which model made it ("Generated with: ..." in the Telegram message) so you can
compare the two on the same topic. Free-tier limits, models and data terms change, so check Google's
pricing page; on the free tier Google may use your prompts to improve its products.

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

## Run as an API with Swagger (press a button each day)
```bash
export API_KEY=<long random secret>        # or set it in .env
uvicorn app.api:app --reload               # then open http://localhost:8000/docs
```
In Swagger click **Authorize**, paste the key, open **POST /generate** and press **Execute**.
It returns `202 started` immediately; the slides arrive in Telegram about a minute later.
`GET /status` shows idle / running / done / failed. `GET /health` is open for health checks.
Only one job runs at a time (a second press returns 409). With no `API_KEY` set the server
refuses all requests.

## Deploy on Render (free web service)
`render.yaml` defines a free web service that runs the API. Push to GitHub, create a Blueprint,
set `ANTHROPIC_API_KEY`, `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`, and read the generated
`API_KEY` from the service's Environment tab. Your Swagger page is `https://<service>.onrender.com/docs`.
Free services sleep after inactivity, so the first request can take up to a minute to wake it.
Check Render's current docs for free-plan limits and the `generateValue` field.
A free external scheduler (e.g. cron-job.org) can later call `POST /generate` daily with the
`X-API-Key` header.

## Alternative: Render cron job (paid, about $1/month)
Replace the service in `render.yaml` with a `type: cron` entry (see Render docs) and set the
Docker command to `python -m app.main`.

## Next phases
Auto-publish via the Instagram Graph API (needs public image URLs, e.g. Cloudflare R2),
analytics agent, then video.
