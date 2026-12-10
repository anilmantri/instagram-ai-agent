import httpx
from app import config

base = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/"
me = httpx.get(base + "getMe").json()
print("Bot id:", me["result"]["id"], "| username:", me["result"]["username"])
print("Chat id the app uses:", repr(config.TELEGRAM_CHAT_ID))
for u in httpx.get(base + "getUpdates").json().get("result", []):
    m = u.get("message") or {}
    print("chat id:", m.get("chat", {}).get("id"), "| sender is_bot:", m.get("from", {}).get("is_bot"))