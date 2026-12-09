"""Send the finished carousel and caption to a Telegram chat."""
import json
from pathlib import Path

import httpx

API = "https://api.telegram.org/bot{token}/{method}"


def _call(token: str, method: str, **kwargs) -> dict:
    r = httpx.post(API.format(token=token, method=method), timeout=60, **kwargs)
    data = r.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram {method} failed: {data.get('description')}")
    return data


def send_post(token: str, chat_id: str, images: list[Path], text: str) -> None:
    if not token or not chat_id:
        raise RuntimeError("TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID are not set (see .env.example)")
    # Telegram albums hold 2-10 items.
    if len(images) == 1:
        with open(images[0], "rb") as f:
            _call(token, "sendPhoto", data={"chat_id": chat_id}, files={"photo": f})
    else:
        files, media = {}, []
        handles = []
        try:
            for i, p in enumerate(images[:10]):
                fh = open(p, "rb")
                handles.append(fh)
                files[f"p{i}"] = fh
                media.append({"type": "photo", "media": f"attach://p{i}"})
            _call(token, "sendMediaGroup",
                  data={"chat_id": chat_id, "media": json.dumps(media)}, files=files)
        finally:
            for fh in handles:
                fh.close()
    # Caption goes as a normal message so it is easy to long-press and copy (limit 4096 chars).
    _call(token, "sendMessage", data={"chat_id": chat_id, "text": text[:4000]})
