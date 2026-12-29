import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))
FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna")
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")

TRUST_PROXY_HEADERS = (
    os.getenv("TRUST_PROXY_HEADERS", "false").strip().lower() == "true"
)

CACHE_MAX_SYMBOLS = int(os.getenv("CACHE_MAX_SYMBOLS", "500"))
MAX_DAILY_AI_CALLS = int(os.getenv("MAX_DAILY_AI_CALLS", "100"))
if CACHE_MAX_SYMBOLS < 1 or MAX_DAILY_AI_CALLS < 0:
    raise ValueError(
        "CACHE_MAX_SYMBOLS must be positive and MAX_DAILY_AI_CALLS nonnegative."
    )
