"""Settings loaded from environment variables (or a local .env file)."""
import os

from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
BRAND_NAME = os.getenv("BRAND_NAME", "AniM | Cloud & Java Architect")
BRAND_HANDLE = os.getenv("BRAND_HANDLE", "@archwithanim")
OUTPUT_DIR = os.getenv("OUTPUT_DIR", "output")
API_KEY = os.getenv("API_KEY", "")  # secret the API requires in the X-API-Key header

# --- LLM provider switch: "anthropic" (paid, Claude) or "gemini" (free tier, good for testing) ---
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "anthropic")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
