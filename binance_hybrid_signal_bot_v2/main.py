import time
import logging
from datetime import datetime, timezone
from config import (TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, SCAN_INTERVAL_SECONDS,
                    LOG_LEVEL, AI_REQUIRED)
from exchange import get_top_symbols, get_klines, get_book_ticker
from strategy import build_candidate
from ai_review import review_candidate
from storage import init_db, can_create, add_signal, update_open_signals, performance, recent_signals
from telegram_bot import Telegram

logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO),
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("hybrid-bot")
tg = Telegram()
paused = False
last_pairs = []

def fetch_5m(symbol):
    return get_klines(symbol, "5m", 160)

def fmt_signal(candidate, ai, signal_id):
    return (
        f"🧠 AI-REVIEWED FUTURES SIGNAL #{signal_id}\\n"
        f"{candidate['symbol']}  |  {candidate['side']}\\n\\n"
        f"Entry: {candidate['entry']:.8g}\\n"
        f"Stop loss: {candidate['stop']:.8g}\\n"
        f"Take profit: {candidate['target']:.8g}\\n"
        f"Risk/reward: 1:{candidate['rr']:.2f}\\n"
        f"Stop distance: {candidate['stop_pct']:.2f}%\\n"
        f"AI confidence: {ai['confidence']}%\\n"
        f"AI review: {ai['reason']}\\n\\n"
        f"Technical checks: {'; '.join(candidate['reasons'])}\\n"
        f"Time: {candidate['created_at']}\\n\\n"
        f"Signal only — no order was placed. Paper-track before considering any trade."
    )

def handle_command(text):
    global paused, last_pairs
    command = text.split()[0].lower().split("@")[0]
    if command in ("/start", "/help"):
        tg.send("Hybrid Binance Futures Signal Bot v2\\n"
                "/status — bot and performance status\\n/pairs — current top-volume symbols\\n"
                "/signals — latest signals\\n/performance — paper-tracking results\\n"
                "/pause and /resume — pause/resume signal generation\\n/scan — request a scan\\n"
                "This bot is signal-only and does not place orders.")
    elif command == "/status":
        p = performance()
        tg.send(f"Status: {'PAUSED' if paused else 'RUNNING'}\\nOpen signals: {p['open']}\\n"
                f"Closed: {p['closed']} | Win rate: {p['win_rate']:.1f}%\\n"
                f"Net sum of trade returns: {p['net_sum_pct']:.2f}% (not compounded)")
    elif command == "/pairs":
        tg.send("Current ranked pairs:\\n" + (", ".join(last_pairs) if last_pairs else "Not scanned yet"))
    elif command == "/signals":
        rows = recent_signals(10)
        tg.send("\\n".join([f"#{r['id']} {r['symbol']} {r['side']} — {r['status']} "
                           f"{('('+str(round(r['pnl_pct'],2))+'%)') if r['pnl_pct'] is not None else ''}"
                           for r in rows]) or "No signals recorded.")
    elif command == "/performance":
        p = performance()
        tg.send(f"Paper performance\\nClosed trades: {p['closed']}\\nWins: {p['wins']}\\n"
                f"Win rate: {p['win_rate']:.1f}%\\nNet sum of returns: {p['net_sum_pct']:.2f}%\\n"
                f"Average return/trade: {p['avg_pct']:.3f}%\\nOpen: {p['open']}\\n"
                "Returns exclude fees, slippage and funding; this is not a live-account result.")
    elif command == "/pause":
        paused = True
        tg.send("Signal generation paused. Existing paper signals will still be monitored.")
    elif command == "/resume":
        paused = False
        tg.send("Signal generation resumed.")
    elif command == "/scan":
        tg.send("A scan will run on the next scan cycle.")
    else:
        tg.send("Unknown command. Send /help.")

def poll_commands():
    if not TELEGRAM_BOT_TOKEN:
        return
    try:
        for update in tg.poll():
            msg = update.get("message", {})
            chat_id = str(msg.get("chat", {}).get("id", ""))
            if TELEGRAM_CHAT_ID and chat_id != TELEGRAM_CHAT_ID:
                continue
            text = msg.get("text", "")
            if text.startswith("/"):
                handle_command(text)
    except Exception as exc:
        log.warning("Telegram polling error: %s", exc)

def scan_once():
    global last_pairs
    symbols = get_top_symbols()
    last_pairs = symbols
    log.info("Scanning %d symbols", len(symbols))
    update_open_signals(fetch_5m)

    for symbol in symbols:
        try:
            ok, reason = can_create(symbol)
            if not ok:
                continue
            d1 = get_klines(symbol, "1h", 160)
            d15 = get_klines(symbol, "15m", 160)
            d5 = get_klines(symbol, "5m", 160)
            book = get_book_ticker(symbol)
            candidate, why = build_candidate(symbol, d1, d15, d5, book)
            if not candidate:
                log.debug("%s skipped: %s", symbol, why)
                continue

            ai = review_candidate(candidate)
            if not ai["approved"]:
                log.info("%s candidate rejected by AI: %s", symbol, ai["reason"])
                continue

            # Re-check limits immediately before inserting.
            ok, reason = can_create(symbol)
            if not ok:
                continue
            signal_id = add_signal(candidate, ai)
            message = fmt_signal(candidate, ai, signal_id)
            tg.send(message)
            log.info("Signal #%s %s %s approved", signal_id, symbol, candidate["side"])
        except Exception as exc:
            log.exception("Scan failed for %s: %s", symbol, exc)

def main():
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env before running.")
    if AI_REQUIRED:
        from config import OPENAI_API_KEY
        if not OPENAI_API_KEY:
            raise SystemExit("AI_REQUIRED=true but OPENAI_API_KEY is missing. Set it in .env.")
    init_db()
    tg.send("Hybrid Binance Futures Signal Bot v2 started. Signal-only mode; no orders will be placed.")
    log.info("Bot started. AI required=%s", AI_REQUIRED)
    while True:
        poll_commands()
        if not paused:
            try:
                scan_once()
            except Exception as exc:
                log.exception("Scan cycle failed: %s", exc)
        time.sleep(SCAN_INTERVAL_SECONDS)

if __name__ == "__main__":
    main()
