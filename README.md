# EDGE AI MVP

Browser dashboard for stock technical indicators and sports bookmaker odds. Recommendations only; no real-money execution.

## Run
1. Install Python 3.10 or newer.
2. In this folder run `pip install -r requirements.txt`.
3. Run `streamlit run app.py`.
4. Open the local URL printed by Streamlit (usually http://localhost:8501).

## Live sports odds
Create an API key with The Odds API and set `ODDS_API_KEY` before launching:
- Windows PowerShell: `$env:ODDS_API_KEY="your_key"`
- Windows CMD: `set ODDS_API_KEY=your_key`
- macOS/Linux: `export ODDS_API_KEY="your_key"`

Then restart Streamlit. Provider coverage and usage limits depend on your plan.

## Limitations
- Stock history comes from yfinance and may be delayed, incomplete or revised.
- Stock score is a simple heuristic, not a validated forecast.
- Sports odds are displayed but this version does not predict outcomes.
- Browser refresh is not 24/7 monitoring; keep the browser open.
- Paper log is session-only; export CSV to preserve it.
- No brokerage or sportsbook integration, no automated trades/bets, and no profit guarantee.
