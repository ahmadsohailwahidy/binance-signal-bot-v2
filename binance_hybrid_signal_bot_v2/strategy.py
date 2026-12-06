from datetime import datetime, timezone
from indicators import add_indicators, snapshot
from config import (ATR_STOP_MULTIPLIER, RISK_REWARD, MIN_RR, MAX_STOP_PCT,
                    MIN_ATR_PCT, MAX_ATR_PCT, MAX_SPREAD_BPS)

def build_candidate(symbol, df1h, df15m, df5m, book):
    if min(len(df1h), len(df15m), len(df5m)) < 60:
        return None, "not enough candle history"

    a, b, c = (add_indicators(x) for x in (df1h, df15m, df5m))
    r1, r15, r5 = a.iloc[-1], b.iloc[-1], c.iloc[-1]
    required = ["ema20", "ema50", "rsi14", "atr14", "vwap48", "vol_sma20"]
    if any(not all(__import__("math").isfinite(float(row[k])) for k in required)
           for row in (r1, r15, r5)):
        return None, "indicator warm-up/incomplete values"

    try:
        bid, ask = float(book["bidPrice"]), float(book["askPrice"])
        mid = (bid + ask) / 2
        spread_bps = ((ask - bid) / mid) * 10000 if mid else 99999
    except (KeyError, ValueError, TypeError, ZeroDivisionError):
        return None, "order-book quote unavailable"
    if spread_bps > MAX_SPREAD_BPS:
        return None, f"spread too wide ({spread_bps:.1f} bps)"

    price = float(r5["close"])
    atr = float(r5["atr14"])
    atr_pct = atr / price * 100
    if not MIN_ATR_PCT <= atr_pct <= MAX_ATR_PCT:
        return None, f"ATR volatility outside limits ({atr_pct:.2f}%)"

    long_trend = r1["ema20"] > r1["ema50"] and r15["ema20"] > r15["ema50"]
    short_trend = r1["ema20"] < r1["ema50"] and r15["ema20"] < r15["ema50"]
    volume_ok = r5["volume"] >= r5["vol_sma20"] * 1.05

    side = None
    reasons = []
    if long_trend and r5["close"] > r5["vwap48"] and 52 <= r5["rsi14"] <= 68 and volume_ok:
        side = "LONG"
        reasons = ["1H and 15M EMA trend aligned bullish", "5M close above rolling VWAP",
                   "5M RSI in bullish momentum band", "5M volume above 20-bar average"]
    elif short_trend and r5["close"] < r5["vwap48"] and 32 <= r5["rsi14"] <= 48 and volume_ok:
        side = "SHORT"
        reasons = ["1H and 15M EMA trend aligned bearish", "5M close below rolling VWAP",
                   "5M RSI in bearish momentum band", "5M volume above 20-bar average"]
    else:
        return None, "multi-timeframe setup conditions not met"

    stop_distance = atr * ATR_STOP_MULTIPLIER
    if side == "LONG":
        entry = price
        stop = entry - stop_distance
        target = entry + stop_distance * RISK_REWARD
    else:
        entry = price
        stop = entry + stop_distance
        target = entry - stop_distance * RISK_REWARD

    stop_pct = abs(entry - stop) / entry * 100
    rr = abs(target - entry) / abs(entry - stop)
    if stop <= 0 or stop_pct > MAX_STOP_PCT or rr < MIN_RR:
        return None, "risk/reward or stop-distance validation failed"

    return {
        "symbol": symbol, "side": side, "entry": entry, "stop": stop, "target": target,
        "rr": rr, "stop_pct": stop_pct, "atr_pct": atr_pct, "spread_bps": spread_bps,
        "reasons": reasons, "created_at": datetime.now(timezone.utc).isoformat(),
        "timeframes": {"1h": snapshot(r1), "15m": snapshot(r15), "5m": snapshot(r5)}
    }, "candidate created"
