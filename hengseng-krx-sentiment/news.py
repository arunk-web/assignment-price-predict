"""Recent news per ticker using Exa search."""
from datetime import datetime, timedelta, timezone
import pandas as pd
from exa_py import Exa
from config import EXA_API_KEY, TICKERS


def fetch_news(days=10, per_ticker=5):
    if not EXA_API_KEY:
        raise RuntimeError("EXA_API_KEY is missing in .env")
    exa = Exa(EXA_API_KEY)
    start = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = []
    for sym, name in TICKERS.items():
        res = exa.search_and_contents(
            f"{name} stock Korea KRX news",
            num_results=per_ticker,
            start_published_date=start,
            text=True,
        )
        for r in res.results:
            body = (r.text or "")[:1000]
            rows.append({
                "symbol": sym,
                "source": "exa_news",
                "timestamp_utc": pd.to_datetime(r.published_date, utc=True, errors="coerce"),
                "text": f"{r.title}. {body}",
                "likes": 0.0, "shares": 0.0, "views": 0.0, "followers": 0.0,
                "url": r.url,
            })
    df = pd.DataFrame(rows)
    return df.dropna(subset=["timestamp_utc"]).reset_index(drop=True) if not df.empty else df
