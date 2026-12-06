import requests
import pandas as pd
from config import BINANCE_BASE_URL, TOP_N_SYMBOLS, MIN_24H_QUOTE_VOLUME

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "HybridSignalBot/2.0"})

def _get(path, params=None):
    response = SESSION.get(BINANCE_BASE_URL + path, params=params, timeout=15)
    response.raise_for_status()
    return response.json()

def get_server_time():
    return int(_get("/fapi/v1/time")["serverTime"])

def get_top_symbols():
    info = _get("/fapi/v1/exchangeInfo")
    tickers = _get("/fapi/v1/ticker/24hr")
    eligible = {
        item["symbol"] for item in info["symbols"]
        if item.get("status") == "TRADING"
        and item.get("contractType") == "PERPETUAL"
        and item.get("quoteAsset") == "USDT"
    }
    excluded_bases = {"USDC", "BUSD", "FDUSD", "TUSD", "USDP", "DAI"}
    ranked = []
    for item in tickers:
        symbol = item.get("symbol", "")
        if symbol not in eligible or not symbol.endswith("USDT"):
            continue
        base = symbol[:-4]
        if base in excluded_bases or any(tag in base for tag in ("UP", "DOWN", "BULL", "BEAR")):
            continue
        try:
            volume = float(item["quoteVolume"])
        except (KeyError, ValueError, TypeError):
            continue
        if volume >= MIN_24H_QUOTE_VOLUME:
            ranked.append((symbol, volume))
    ranked.sort(key=lambda x: x[1], reverse=True)
    return [symbol for symbol, _ in ranked[:TOP_N_SYMBOLS]]

def get_klines(symbol: str, interval: str, limit: int = 160):
    rows = _get("/fapi/v1/klines", {"symbol": symbol, "interval": interval, "limit": limit})
    cols = ["open_time", "open", "high", "low", "close", "volume", "close_time",
            "quote_volume", "trades", "taker_buy_base", "taker_buy_quote", "ignore"]
    df = pd.DataFrame(rows, columns=cols)
    for col in ("open", "high", "low", "close", "volume", "quote_volume"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    df["close_time"] = pd.to_datetime(df["close_time"], unit="ms", utc=True)
    # Binance includes the currently forming candle as the last row. Exclude it.
    if len(df) > 1:
        df = df.iloc[:-1].copy()
    return df.reset_index(drop=True)

def get_book_ticker(symbol: str):
    return _get("/fapi/v1/ticker/bookTicker", {"symbol": symbol})
