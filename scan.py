"""Scheduled, recommendations-only EDGE AI market scanner."""
import os, json, hashlib
from datetime import datetime, timezone
from pathlib import Path
import requests
import pandas as pd
import yfinance as yf

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)
WATCHLIST = [x.strip().upper() for x in os.getenv("STOCK_TICKERS", "NVDA,AMZN,GOOGL,MSFT,XEQT.TO,SPY,QQQ").split(",") if x.strip()]
SPORTS = [x.strip() for x in os.getenv("SPORT_KEYS", "basketball_nba,basketball_wnba,americanfootball_nfl,baseball_mlb,icehockey_nhl,soccer_epl,soccer_uefa_champs_league,tennis_atp,tennis_wta").split(",") if x.strip()]


def stock_scan():
    out=[]
    for symbol in WATCHLIST:
        try:
            hist=yf.Ticker(symbol).history(period="6mo", interval="1d", auto_adjust=True)
            close=hist["Close"].dropna()
            if len(close)<50: raise ValueError("Not enough daily history")
            last=float(close.iloc[-1]); prev=float(close.iloc[-2])
            sma20=float(close.tail(20).mean()); sma50=float(close.tail(50).mean())
            delta=close.diff(); gains=delta.clip(lower=0).rolling(14).mean().iloc[-1]
            losses=(-delta.clip(upper=0)).rolling(14).mean().iloc[-1]
            rsi=100.0 if losses==0 else float(100-(100/(1+(gains/losses))))
            momentum=(last/float(close.iloc[-6])-1)*100
            score=50 + (12 if last>sma20 else -8) + (12 if sma20>sma50 else -10)
            score += 8 if 45<=rsi<=65 else (-8 if rsi>=75 or rsi<=25 else 0)
            score += 8 if momentum>0 else -5
            score=max(0,min(100,round(score,1)))
            signal="Watch" if score<70 else "Research candidate"
            if score>=80: signal="Strong technical setup"
            out.append({"ticker":symbol,"price":round(last,4),"day_change_pct":round((last/prev-1)*100,2),"rsi14":round(rsi,1),"sma20":round(sma20,4),"sma50":round(sma50,4),"momentum_5d_pct":round(momentum,2),"score":score,"signal":signal})
        except Exception as e: out.append({"ticker":symbol,"error":str(e)[:180]})
    return out


def fetch_sports(key):
    out=[]; errors=[]
    if not key: return out,["ODDS_API_KEY is not configured"]
    for sport in SPORTS:
        try:
            url=f"https://api.the-odds-api.com/v4/sports/{sport}/odds"
            res=requests.get(url,params={"apiKey":key,"regions":"us,us2,uk,eu,au","markets":"h2h","oddsFormat":"decimal"},timeout=25)
            if res.status_code==404: continue
            res.raise_for_status()
            for event in res.json():
                event_name=f"{event.get('away_team','Away')} @ {event.get('home_team','Home')}"
                by_outcome={}
                for book in event.get("bookmakers",[]):
                    market=next((m for m in book.get("markets",[]) if m.get("key")=="h2h"),None)
                    if not market: continue
                    prices={o.get("name"):float(o["price"]) for o in market.get("outcomes",[]) if float(o.get("price",0))>1}
                    if len(prices)<2: continue
                    raw={n:1/p for n,p in prices.items()}
                    total=sum(raw.values())
                    for name,price in prices.items():
                        by_outcome.setdefault(name,[]).append({"book":book.get("title","Book"),"price":price,"fair_prob":raw[name]/total})
                for selection,quotes in by_outcome.items():
                    if len(quotes)<2: continue
                    fair=sum(q["fair_prob"] for q in quotes)/len(quotes)
                    best=max(quotes,key=lambda q:q["price"])
                    edge=(fair*best["price"]-1)*100
                    out.append({"sport":sport,"event":event_name,"start_utc":event.get("commence_time"),"selection":selection,"best_bookmaker":best["book"],"best_decimal_odds":round(best["price"],3),"market_fair_probability_pct":round(fair*100,1),"estimated_market_edge_pct":round(edge,2),"books_compared":len(quotes),"signal":"Price discrepancy to review" if edge>=2 else "No clear discrepancy"})
        except Exception as e: errors.append(f"{sport}: {str(e)[:130]}")
    out.sort(key=lambda x:x["estimated_market_edge_pct"],reverse=True)
    return out,errors


def send_telegram(messages):
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat = os.getenv("TELEGRAM_CHAT_ID")

    if not token or not chat or not messages:
        return "Telegram not configured or no new alerts"

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    try:
        for msg in messages:
            response = requests.post(
                url,
                json={
                    "chat_id": chat,
                    "text": msg,
                    "disable_web_page_preview": True
                },
                timeout=20
            )
            response.raise_for_status()

        return f"Sent {len(messages)} alert(s)"

    except requests.RequestException as e:
        return f"Telegram temporarily unavailable: {type(e).__name__}"

def main():
    now=datetime.now(timezone.utc).isoformat(timespec="seconds")
    stocks=stock_scan(); sports,errors=fetch_sports(os.getenv("ODDS_API_KEY",""))
    report={"scanned_at_utc":now,"stocks":stocks,"sports":sports,"errors":errors,"disclaimer":"Research signals only. Scores and market-edge estimates are not validated forecasts or guaranteed profitable opportunities."}
    (REPORTS/"latest.json").write_text(json.dumps(report,indent=2))
    pd.DataFrame(stocks).to_csv(REPORTS/"stocks.csv",index=False)
    pd.DataFrame(sports).to_csv(REPORTS/"sports.csv",index=False)
    history=REPORTS/"history.csv"
    rows=[]
    for s in stocks:
        if "score" in s: rows.append({"time_utc":now,"market":"stock", "item":s["ticker"],"score_or_edge":s["score"],"signal":s["signal"]})
    for s in sports:
        rows.append({"time_utc":now,"market":"sports","item":s["event"]+" - "+s["selection"],"score_or_edge":s["estimated_market_edge_pct"],"signal":s["signal"]})
    new=pd.DataFrame(rows)
    if not new.empty: new.to_csv(history,index=False,mode="a",header=not history.exists())
    state_path=REPORTS/"alert_state.json"
    state=json.loads(state_path.read_text()) if state_path.exists() else {"sent":[]}
    seen=set(state.get("sent",[])); alerts=[]; new_ids=[]
    for s in stocks:
        if s.get("score",0)>=75:
            key="stock:"+s["ticker"]+":"+str(s["score"])
            if key not in seen: alerts.append(f"EDGE AI STOCK WATCH\n{s['ticker']} score {s['score']}/100; price {s['price']}; RSI {s['rsi14']}. Review the setup; not a buy instruction."); new_ids.append(key)
    for s in sports:
        if s.get("estimated_market_edge_pct",0)>=2:
            key="sports:"+hashlib.sha1((s["event"]+s["selection"]+str(s["best_decimal_odds"])).encode()).hexdigest()
            if key not in seen: alerts.append(f"EDGE AI SPORTS PRICE ALERT\n{s['event']} — {s['selection']}\nBest odds {s['best_decimal_odds']} at {s['best_bookmaker']}\nMarket-based estimated edge {s['estimated_market_edge_pct']}%. Compare lines and verify event details; not a betting instruction."); new_ids.append(key)
    status=send_telegram(alerts)
    state["sent"]=(list(seen)+new_ids)[-1000:]
    state_path.write_text(json.dumps(state,indent=2))
    print(f"Scan complete: {len(stocks)} stock rows, {len(sports)} sports prices; Telegram: {status}; errors: {len(errors)}")

if __name__=="__main__": main()
