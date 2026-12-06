import numpy as np
import pandas as pd

def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    close = out["close"]
    out["ema20"] = close.ewm(span=20, adjust=False).mean()
    out["ema50"] = close.ewm(span=50, adjust=False).mean()

    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    avg_loss = loss.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    rsi = rsi.mask((avg_loss == 0) & (avg_gain > 0), 100)
    rsi = rsi.mask((avg_gain == 0) & (avg_loss > 0), 0)
    out["rsi14"] = rsi

    prev_close = close.shift(1)
    tr = pd.concat([
        out["high"] - out["low"],
        (out["high"] - prev_close).abs(),
        (out["low"] - prev_close).abs()
    ], axis=1).max(axis=1)
    out["atr14"] = tr.ewm(alpha=1/14, adjust=False, min_periods=14).mean()

    typical = (out["high"] + out["low"] + out["close"]) / 3
    pv = typical * out["volume"]
    # Rolling VWAP is used because this scanner evaluates short intraday windows.
    out["vwap48"] = pv.rolling(48).sum() / out["volume"].rolling(48).sum()
    out["vol_sma20"] = out["volume"].rolling(20).mean()
    return out

def snapshot(row) -> dict:
    return {
        "close": float(row["close"]),
        "ema20": float(row["ema20"]),
        "ema50": float(row["ema50"]),
        "rsi14": float(row["rsi14"]),
        "atr14": float(row["atr14"]),
        "vwap48": float(row["vwap48"]),
        "volume": float(row["volume"]),
        "vol_sma20": float(row["vol_sma20"]),
        "candle_time": row["close_time"].isoformat()
    }
