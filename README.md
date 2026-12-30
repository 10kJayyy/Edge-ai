# EDGE AI — Autonomous Research Upgrade

A recommendations-only dashboard plus a scheduled GitHub Actions worker. It never places trades or bets.

## What runs automatically
- Stock screening: RSI(14), 20/50-day moving averages and five-day momentum.
- Sports screening: compares head-to-head prices from available bookmakers and estimates a no-vig market consensus. This is a price-comparison signal, not an independent match prediction.
- Telegram alerts: stock technical scores >=75 and sports price discrepancies >=2%.
- Reports: latest JSON/CSV plus an append-only scan history are committed to `reports/`.
- GitHub Actions schedules scans every 15 minutes. GitHub may delay scheduled jobs; this is not hard real-time monitoring.

## Install/update
1. Replace the files in your existing `Edge-ai` GitHub repository with the files in this folder, preserving `.github/workflows/scan.yml` and `reports/`.
2. Keep the Streamlit Community Cloud app connected to that repository. Its main file remains `app.py`.
3. In GitHub, open **Settings → Secrets and variables → Actions → New repository secret** and add:
   - `ODDS_API_KEY` — required for sports odds (The Odds API key).
   - `TELEGRAM_BOT_TOKEN` — optional, from a Telegram bot you create with BotFather.
   - `TELEGRAM_CHAT_ID` — optional, your Telegram chat ID after starting the bot.
4. In GitHub, open **Actions → EDGE AI scheduled scan → Run workflow** to test immediately. The workflow then runs every 15 minutes.
5. If the workflow cannot push reports, check repository Actions permissions under **Settings → Actions → General → Workflow permissions** and enable read/write access.

## Telegram setup
1. In Telegram, message `@BotFather`, create a bot, and copy its token.
2. Open the new bot and press Start/send it a message.
3. Obtain your chat ID using a trusted Telegram bot/chat-ID utility, then save it as `TELEGRAM_CHAT_ID` in GitHub Actions secrets. Never publish the token or put it in source code.

## Run locally
`pip install -r requirements.txt` then `python scan.py` and `streamlit run app.py`.

## Important limitations
- This is a rules-based quantitative screener, not a trained AI prediction model. It does not claim to forecast winners or returns.
- yfinance data may be delayed, incomplete or revised. Sports coverage and request costs depend on The Odds API plan.
- GitHub scheduled workflows are best-effort, not guaranteed to start exactly every 15 minutes.
- Reports are stored in the Git repository. Do not put secrets, personal information or private account data in reports.
- No broker or sportsbook connection; no execution; no guarantee of profit. Verify all data and decisions independently.
