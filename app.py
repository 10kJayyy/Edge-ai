import json
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="EDGE AI",page_icon="📡",layout="wide")
ROOT=Path(__file__).resolve().parent
REPORT=ROOT/"reports"/"latest.json"
st.title("EDGE AI")
st.caption("Autonomous market research • Stocks + sports • Recommendations only")
if not REPORT.exists():
    st.warning("No automated scan has run yet. The GitHub Actions worker creates the first report after setup or a manual run.")
    st.stop()
data=json.loads(REPORT.read_text())
st.caption("Last completed scan (UTC): "+data.get("scanned_at_utc","unknown"))
stock_rows=data.get("stocks",[]); sport_rows=data.get("sports",[])
valid_stocks=[x for x in stock_rows if "score" in x]
valid_sports=[x for x in sport_rows if "estimated_market_edge_pct" in x]
strong=[x for x in valid_stocks if x["score"]>=75]
price_alerts=[x for x in valid_sports if x["estimated_market_edge_pct"]>=2]
a,b,c,d=st.columns(4)
a.metric("Stocks scanned",len(stock_rows)); b.metric("Stock watch signals",len(strong)); c.metric("Sports prices compared",len(sport_rows)); d.metric("Sports discrepancies",len(price_alerts))
st.info("EDGE AI does not place trades or bets. A high score or market-price discrepancy is a research lead, not a validated prediction or guaranteed edge.")
tabs=st.tabs(["Overview","Stocks","Sports","Scan health","How it works"])
with tabs[0]:
    st.subheader("Highest-ranked stock research leads")
    if strong: st.dataframe(pd.DataFrame(sorted(strong,key=lambda x:x['score'],reverse=True)),use_container_width=True,hide_index=True)
    else: st.write("No stock signals crossed the current watch threshold.")
    st.subheader("Sports price discrepancies to review")
    if price_alerts: st.dataframe(pd.DataFrame(sorted(price_alerts,key=lambda x:x['estimated_market_edge_pct'],reverse=True)),use_container_width=True,hide_index=True)
    else: st.write("No sports prices crossed the current comparison threshold.")
with tabs[1]:
    st.subheader("Stock technical scanner")
    st.caption("Transparent trend, momentum and RSI scoring. Daily price data may be delayed or revised.")
    st.dataframe(pd.DataFrame(stock_rows),use_container_width=True,hide_index=True)
with tabs[2]:
    st.subheader("Sports bookmaker comparison")
    st.caption("Compares available head-to-head prices across books and estimates a no-vig market consensus per book. This is not an independent game prediction model.")
    st.dataframe(pd.DataFrame(sport_rows),use_container_width=True,hide_index=True)
with tabs[3]:
    st.subheader("Data and scan health")
    if data.get("errors"): st.warning("Some sources did not return data:")
    else: st.success("No source errors reported in the latest run.")
    for e in data.get("errors",[]): st.write("• "+e)
    st.write("The scheduled scanner runs in GitHub Actions every 15 minutes. Actual start times can be delayed by GitHub.")
    for name in ["stocks.csv","sports.csv","history.csv"]:
        p=ROOT/"reports"/name
        if p.exists(): st.download_button("Download "+name,p.read_bytes(),file_name=name,mime="text/csv")
with tabs[4]:
    st.markdown("""### What the current engine does
- **Stocks:** calculates RSI(14), 20/50-day moving averages and five-day momentum, then produces a transparent 0–100 technical score.
- **Sports:** compares head-to-head prices from multiple bookmakers and flags unusually favourable prices versus the average no-vig market estimate.
- **Alerts:** Telegram notifications are sent for stock scores of 75+ and sports market discrepancies of 2%+.
- **History:** scan snapshots are committed to the repository by the scheduled worker.

### Limitations
These are quantitative screening rules, not a trained predictive model. Market consensus can be wrong; book coverage and odds availability vary. Stock data from yfinance can be delayed or incomplete. Never treat a signal as a guaranteed profit or an instruction to bet or invest.""")
