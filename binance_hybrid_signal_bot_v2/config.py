import os
from dotenv import load_dotenv

load_dotenv()

def env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    return default if value is None else value.strip().lower() in {"1", "true", "yes", "on"}

def env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default

def env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        return default

BINANCE_BASE_URL = os.getenv("BINANCE_BASE_URL", "https://fapi.binance.com").rstrip("/")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini").strip()
AI_REQUIRED = env_bool("AI_REQUIRED", True)
AI_MIN_CONFIDENCE = env_int("AI_MIN_CONFIDENCE", 65)

SCAN_INTERVAL_SECONDS = env_int("SCAN_INTERVAL_SECONDS", 90)
TOP_N_SYMBOLS = env_int("TOP_N_SYMBOLS", 10)
MIN_24H_QUOTE_VOLUME = env_float("MIN_24H_QUOTE_VOLUME", 20_000_000)
MAX_SPREAD_BPS = env_float("MAX_SPREAD_BPS", 12)
MIN_ATR_PCT = env_float("MIN_ATR_PCT", 0.12)
MAX_ATR_PCT = env_float("MAX_ATR_PCT", 2.0)
MIN_RR = env_float("MIN_RR", 2.0)
ATR_STOP_MULTIPLIER = env_float("ATR_STOP_MULTIPLIER", 1.5)
RISK_REWARD = env_float("RISK_REWARD", 2.0)
MAX_STOP_PCT = env_float("MAX_STOP_PCT", 1.5)
MAX_OPEN_SIGNALS = env_int("MAX_OPEN_SIGNALS", 5)
MAX_SIGNALS_PER_DAY = env_int("MAX_SIGNALS_PER_DAY", 12)
SIGNAL_COOLDOWN_MINUTES = env_int("SIGNAL_COOLDOWN_MINUTES", 60)
MAX_HOLDING_CANDLES = env_int("MAX_HOLDING_CANDLES", 48)
DB_PATH = os.getenv("DB_PATH", "signals.db")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
