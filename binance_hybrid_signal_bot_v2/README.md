# Binance Futures Hybrid AI Signal Bot — Version 2

**Signal-only. No order placement. No Binance API key is used or required.**

This is a research/paper-tracking project, not a profitable strategy guarantee or financial advice. Futures are high risk. Confirm that Binance Futures is available and permitted for your jurisdiction and account before using the service.

## Architecture

1. **Market data:** Binance public USDⓈ-M Futures endpoints. The bot ranks eligible USDT perpetual contracts by 24-hour quote volume and scans the top 10.
2. **Deterministic technical engine:** closed 1H, 15M and 5M candles; EMA20/EMA50, RSI14, ATR14, rolling 5M VWAP and relative volume.
3. **Hard validation:** multi-timeframe trend alignment, momentum band, volume confirmation, spread ceiling, ATR volatility band, stop-distance cap and minimum risk/reward.
4. **AI review:** an OpenAI model reviews a compact, already-calculated candidate snapshot and returns strict JSON `APPROVE`/`REJECT`, confidence and reason. It cannot set or change entry/stop/target. AI errors fail closed when `AI_REQUIRED=true`.
5. **Telegram:** alerts and commands.
6. **Performance tracking:** SQLite paper ledger. Subsequent 5M candles resolve stop/target/time exits. If stop and target are both touched in one candle, the engine conservatively records the stop first.

## Setup (phone-friendly with Replit)

1. Create a private Python Replit project, or use another always-on Python host.
2. Upload the ZIP contents or import the files into the project.
3. In Shell/Console run: `pip install -r requirements.txt`
4. In Telegram, open the verified **@BotFather** account and send `/newbot`. Follow its instructions and copy the bot token.
5. In your host's Secrets/Environment Variables, add:
   - `TELEGRAM_BOT_TOKEN` — BotFather token
   - `OPENAI_API_KEY` — API key from your AI provider account
   - `OPENAI_MODEL` — default `gpt-4.1-mini`
   - `AI_REQUIRED` — `true`
6. Open your newly created bot in Telegram, press **Start**, and send `/start`.
7. Temporarily set `TELEGRAM_BOT_TOKEN` in the project environment, run `python get_chat_id.py`, and copy the chat ID it prints into `TELEGRAM_CHAT_ID`. Remove any temporary local token file; use Secrets for all credentials.
8. Run `python main.py`. Keep the host running continuously for ongoing alerts.

Do not send your Telegram token or AI API key to ChatGPT, anyone else, or commit them to GitHub. Use the host's Secrets feature, not a public source file. The Telegram bot token and AI API key are separate credentials.

## Telegram commands

- `/start` or `/help`
- `/status`
- `/pairs`
- `/signals`
- `/performance`
- `/pause`
- `/resume`
- `/scan`

## Important configuration

The initial values are **experimental starting filters**, not optimized parameters. Change them only after a documented backtest and paper-trading period. The strategy can produce no signals for long periods; that is preferable to relaxing validation blindly.

- `MAX_OPEN_SIGNALS`, `MAX_SIGNALS_PER_DAY`, `SIGNAL_COOLDOWN_MINUTES`: exposure to signal count, not account-level risk limits.
- `ATR_STOP_MULTIPLIER`, `RISK_REWARD`, `MAX_STOP_PCT`: signal geometry.
- `MAX_SPREAD_BPS`, `MIN_ATR_PCT`, `MAX_ATR_PCT`: market-quality filters.
- `AI_MIN_CONFIDENCE`: minimum AI confidence required for approval.

The performance report is **not** a compounded account equity curve. It sums percentage returns per trade and excludes fees, slippage, funding, liquidation effects and execution differences. Signals use candle-close prices and cannot guarantee a fill at the displayed entry. Treat all results as preliminary.

## Current limitations / next engineering steps

- No historical backtest module yet; the current SQLite results are forward paper-tracking.
- No exchange order execution, position sizing, leverage selection or account connection.
- No news, order-flow, liquidation heatmap or on-chain inputs.
- No dashboard. SQLite database is the persistent record.
- A single running bot instance is expected. Use an always-on host; a sleeping free deployment will miss scans.
- The bot has not been connected to your Telegram or host account by this package. You must add credentials in your own account.

## Safety

Never add Binance trading permissions. This application only uses public market-data endpoints. Do not enable futures order permissions or withdrawals for this project. Use test/paper observations first and account for fees, slippage and funding when evaluating any strategy.
