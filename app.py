import os, math
from datetime import datetime, timezone
import pandas as pd
import streamlit as st
import yfinance as yf
import requests

st.set_page_config(page_title="EDGE AI", page_icon="📈", layout="wide")
st.title("EDGE AI")
st.caption("Dual-market research dashboard • Recommendations only • C$100 hypothetical capital")

if "paper_log" not in st.session_state:
    st.session_state.paper_log = []

with st.sidebar:
    st.header("Settings")
    refresh = st.selectbox("Browser refresh", ["Off", "1 minute", "5 minutes", "15 minutes"], index=2)
    tickers_text = st.text_area("Stock tickers", "NVDA, AMZN, GOOGL, MSFT, XEQT.TO")
    if st.button("Apply watchlist"):
        st.session_state.tickers = [x.strip().upper() for x in tickers_text.split(",") if x.strip()]
    st.session_state.setdefault("tickers", ["NVDA", "AMZN", "GOOGL", "MSFT", "XEQT.TO"])
    st.caption("Sports odds require ODDS_API_KEY from The Odds API.")
if refresh != "Off":
    seconds = {"1 minute":60, "5 minutes":300, "15 minutes":900}[refresh]
    st.markdown(f'<meta http-equiv="refresh" content="{seconds}">', unsafe_allow_html=True)

overview, stocks, sports, tracker, notes = st.tabs(["Overview", "Stocks", "Sports", "Paper tracker", "Method"])

with overview:
    a,b,c = st.columns(3)
    a.metric("Hypothetical capital", "C$100")
    b.metric("Paper entries", len(st.session_state.paper_log))
    c.metric("Execution", "Manual approval")
    st.info("Research only. EDGE AI does not place trades or bets and cannot guarantee profit.")
    st.write("Use the scanners to review data, investigate candidates, then record hypothetical entries in the paper tracker.")

def stock_scan(tickers):
    rows=[]
    for ticker in tickers:
        try:
            h=yf.Ticker(ticker).history(period="3mo", interval="1d", auto_adjust=True)
            if h.empty or len(h)<20:
                rows.append({"Ticker":ticker,"Status":"Insufficient data"}); continue
            close=h.Close.dropna()
            last=float(close.iloc[-1]); prev=float(close.iloc[-2])
            sma20=float(close.tail(20).mean())
            sma50=float(close.tail(50).mean()) if len(close)>=50 else None
            diff=close.diff()
            gain=diff.clip(lower=0).rolling(14).mean().iloc[-1]
            loss=(-diff.clip(upper=0)).rolling(14).mean().iloc[-1]
            rsi=100-(100/(1+(gain/loss))) if loss and not pd.isna(loss) else 100.0
            score=50+(12 if last>sma20 else -8)
            if sma50 is not None: score += 10 if sma20>sma50 else -8
            score += 8 if 45<=rsi<=65 else (-5 if rsi>75 or rsi<25 else 0)
            score += 5 if last>prev else -3
            rows.append({"Ticker":ticker,"Last":last,"1D %":(last/prev-1)*100,"RSI14":rsi,
                         "SMA20":sma20,"SMA50":sma50,"Heuristic score":max(0,min(100,score))})
        except Exception as e:
            rows.append({"Ticker":ticker,"Status":str(e)[:90]})
    return pd.DataFrame(rows)

with stocks:
    st.subheader("Stock scanner")
    st.caption("Daily history via yfinance; may be delayed, incomplete or revised.")
    if st.button("Scan stock watchlist", type="primary"):
        with st.spinner("Fetching available market history..."):
            st.session_state.stock_data=stock_scan(st.session_state.tickers)
    if "stock_data" in st.session_state:
        st.dataframe(st.session_state.stock_data, use_container_width=True, hide_index=True)
        st.caption("The score is a simple technical heuristic, not a validated forecast or investment recommendation.")
    else: st.info("Press Scan stock watchlist to retrieve data.")

def fetch_odds(key, sport):
    url=f"https://api.the-odds-api.com/v4/sports/{sport}/odds"
    r=requests.get(url,params={"apiKey":key,"regions":"us,us2,uk,eu,au","markets":"h2h","oddsFormat":"decimal"},timeout=20)
    r.raise_for_status()
    return r.json(), r.headers

with sports:
    st.subheader("Sports odds")
    st.caption("Odds provider: The Odds API. Coverage and request limits depend on your subscription.")
    key=os.getenv("ODDS_API_KEY","")
    choices={"All upcoming (provider default)":"upcoming","NBA":"basketball_nba","WNBA":"basketball_wnba",
             "NHL":"icehockey_nhl","NFL":"americanfootball_nfl","MLB":"baseball_mlb",
             "English Premier League":"soccer_epl","UEFA Champions League":"soccer_uefa_champs_league",
             "ATP tennis":"tennis_atp","WTA tennis":"tennis_wta"}
    league=st.selectbox("League",list(choices))
    if not key: st.warning("Set the ODDS_API_KEY environment variable to enable live odds.")
    if st.button("Fetch bookmaker odds",type="primary",disabled=not bool(key)):
        try:
            events,headers=fetch_odds(key,choices[league]); rows=[]
            for event in events:
                for book in event.get("bookmakers",[]):
                    for market in book.get("markets",[]):
                        if market.get("key")=="h2h":
                            for outcome in market.get("outcomes",[]):
                                odds=float(outcome["price"])
                                rows.append({"Event":f'{event.get("away_team")} @ {event.get("home_team")}',
                                    "Start UTC":event.get("commence_time"),"Bookmaker":book.get("title"),
                                    "Selection":outcome.get("name"),"Decimal odds":odds,
                                    "Break-even %":100/odds})
            st.session_state.odds_data=pd.DataFrame(rows)
            st.session_state.odds_remaining=headers.get("x-requests-remaining","Unknown")
        except Exception as e: st.error(f"Odds request failed: {e}")
    if "odds_data" in st.session_state:
        st.caption("API requests remaining: "+str(st.session_state.odds_remaining))
        st.dataframe(st.session_state.odds_data,use_container_width=True,hide_index=True)
    st.markdown("#### Value calculator")
    x,y=st.columns(2)
    with x: odds=st.number_input("Decimal odds",min_value=1.01,value=2.10,step=.01)
    with y: prob=st.number_input("Your estimated win probability (%)",min_value=.1,max_value=99.9,value=52.0,step=.5)
    edge=prob/100-1/odds
    ev=(prob/100)*(odds-1)-(1-prob/100)
    st.metric("Probability edge",f"{edge*100:+.2f} percentage points")
    st.metric("Expected return per C$1",f"C${ev:+.3f}")
    st.caption("Only meaningful if your probability estimate is well-calibrated; positive estimated value is not guaranteed profit.")

with tracker:
    st.subheader("Paper tracker")
    with st.form("entry"):
        market=st.selectbox("Market",["Stock","Sports"])
        selection=st.text_input("Ticker / event / selection")
        price=st.number_input("Entry price or decimal odds",min_value=.0001,value=2.0,format="%.4f")
        stake=st.number_input("Hypothetical stake (CAD)",min_value=1.0,max_value=100.0,value=10.0)
        reason=st.text_input("Reason")
        if st.form_submit_button("Log hypothetical entry"):
            st.session_state.paper_log.append({"Logged UTC":datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
                "Market":market,"Selection":selection,"Entry":price,"Stake CAD":stake,"Reason":reason,"Status":"Open"})
    if st.session_state.paper_log:
        df=pd.DataFrame(st.session_state.paper_log)
        st.dataframe(df,use_container_width=True,hide_index=True)
        st.download_button("Download CSV",df.to_csv(index=False).encode(), "edge_ai_paper_log.csv","text/csv")
        if st.button("Clear paper log"):
            st.session_state.paper_log=[]; st.rerun()
    else: st.info("No paper entries yet. This first version keeps entries for the current browser session; download the CSV to save them.")

with notes:
    st.subheader("Method and limitations")
    st.markdown("""
**Stocks:** RSI(14), 20-day and 50-day moving averages, and one-day price movement feed a transparent heuristic score. It is not a trained or backtested model.

**Sports:** Displays bookmaker head-to-head odds and break-even probabilities. This first version does not predict game outcomes; you enter your own probability in the value calculator.

**Continuous monitoring:** Browser refresh works only while the page is open. Reliable 24/7 monitoring needs a hosted scheduled backend and persistent database.

**Safety:** No brokerage or sportsbook connection, no automated execution, no guaranteed profit. Validate any strategy out of sample and account for spreads, fees, bookmaker margin and taxes.
""")
