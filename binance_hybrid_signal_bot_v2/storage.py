import sqlite3
import json
from datetime import datetime, timezone, timedelta
from config import DB_PATH, MAX_OPEN_SIGNALS, MAX_SIGNALS_PER_DAY, SIGNAL_COOLDOWN_MINUTES, MAX_HOLDING_CANDLES

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS signals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL, side TEXT NOT NULL, entry REAL NOT NULL,
            stop REAL NOT NULL, target REAL NOT NULL, rr REAL NOT NULL,
            created_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'OPEN',
            exit_price REAL, exit_at TEXT, pnl_pct REAL, result TEXT,
            ai_confidence INTEGER, ai_reason TEXT, payload TEXT NOT NULL
        )""")
        c.execute("CREATE INDEX IF NOT EXISTS idx_signals_status ON signals(status)")
        c.commit()

def can_create(symbol):
    now = datetime.now(timezone.utc)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    with connect() as c:
        opened = c.execute("SELECT COUNT(*) n FROM signals WHERE status='OPEN'").fetchone()["n"]
        today = c.execute("SELECT COUNT(*) n FROM signals WHERE created_at>=?", (day_start,)).fetchone()["n"]
        recent = c.execute(
            "SELECT created_at FROM signals WHERE symbol=? ORDER BY id DESC LIMIT 1", (symbol,)
        ).fetchone()
    if opened >= MAX_OPEN_SIGNALS:
        return False, "maximum concurrent open signals reached"
    if today >= MAX_SIGNALS_PER_DAY:
        return False, "daily signal limit reached"
    if recent:
        last = datetime.fromisoformat(recent["created_at"])
        if now - last < timedelta(minutes=SIGNAL_COOLDOWN_MINUTES):
            return False, "symbol cooldown active"
    return True, "risk controls passed"

def add_signal(candidate, ai):
    with connect() as c:
        cur = c.execute(
            """INSERT INTO signals
            (symbol,side,entry,stop,target,rr,created_at,ai_confidence,ai_reason,payload)
            VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (candidate["symbol"], candidate["side"], candidate["entry"], candidate["stop"],
             candidate["target"], candidate["rr"], candidate["created_at"],
             ai["confidence"], ai["reason"], json.dumps(candidate))
        )
        c.commit()
        return cur.lastrowid

def open_signals():
    with connect() as c:
        return c.execute("SELECT * FROM signals WHERE status='OPEN' ORDER BY id").fetchall()

def update_open_signals(fetch_5m):
    """Conservative candle resolution: if SL and TP touch in one candle, count SL first."""
    now = datetime.now(timezone.utc).isoformat()
    for sig in open_signals():
        try:
            df = fetch_5m(sig["symbol"])
            if df.empty:
                continue
            created = datetime.fromisoformat(sig["created_at"])
            bars = df[df["close_time"] > created]
            for _, bar in bars.iterrows():
                high, low = float(bar["high"]), float(bar["low"])
                side = sig["side"]
                hit_stop = low <= sig["stop"] if side == "LONG" else high >= sig["stop"]
                hit_target = high >= sig["target"] if side == "LONG" else low <= sig["target"]
                exit_price, result = None, None
                if hit_stop:
                    exit_price, result = sig["stop"], "STOP"
                elif hit_target:
                    exit_price, result = sig["target"], "TARGET"
                elif (datetime.now(timezone.utc) - created).total_seconds() > MAX_HOLDING_CANDLES * 300:
                    exit_price, result = float(bar["close"]), "TIME_EXIT"
                if result:
                    pnl = ((exit_price - sig["entry"]) / sig["entry"] * 100)
                    if side == "SHORT":
                        pnl = -pnl
                    with connect() as c:
                        c.execute(
                            "UPDATE signals SET status='CLOSED',exit_price=?,exit_at=?,pnl_pct=?,result=? WHERE id=? AND status='OPEN'",
                            (exit_price, now, pnl, result, sig["id"])
                        )
                        c.commit()
                    break
        except Exception:
            # Leave the signal open if market data is temporarily unavailable.
            continue

def performance():
    with connect() as c:
        total = c.execute("SELECT COUNT(*) n FROM signals WHERE status='CLOSED'").fetchone()["n"]
        wins = c.execute("SELECT COUNT(*) n FROM signals WHERE status='CLOSED' AND pnl_pct>0").fetchone()["n"]
        pnl = c.execute("SELECT COALESCE(SUM(pnl_pct),0) v FROM signals WHERE status='CLOSED'").fetchone()["v"]
        avg = c.execute("SELECT COALESCE(AVG(pnl_pct),0) v FROM signals WHERE status='CLOSED'").fetchone()["v"]
        opened = c.execute("SELECT COUNT(*) n FROM signals WHERE status='OPEN'").fetchone()["n"]
        latest = c.execute("SELECT symbol,side,result,pnl_pct,exit_at FROM signals WHERE status='CLOSED' ORDER BY id DESC LIMIT 5").fetchall()
    return {"closed": total, "wins": wins, "win_rate": (wins / total * 100 if total else 0),
            "net_sum_pct": pnl, "avg_pct": avg, "open": opened, "latest": latest}

def recent_signals(limit=10):
    with connect() as c:
        return c.execute("SELECT * FROM signals ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
