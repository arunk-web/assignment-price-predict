"""Lexicon-based sentiment (Korean + English) with engagement weights."""
import math
import numpy as np
import pandas as pd

POS = ["beat", "surge", "rally", "upgrade", "buy", "bullish", "record", "growth", "profit",
       "strong", "rebound", "상승", "급등", "매수", "호재", "신고가", "상향", "흑자", "반등", "추천"]
NEG = ["miss", "plunge", "sell", "downgrade", "bearish", "loss", "weak", "drop", "lawsuit",
       "하락", "급락", "매도", "악재", "적자", "하향", "손절", "폭락", "우려", "공매도", "반락"]


def score_text(text):
    t = str(text).lower()
    pos = sum(1 for w in POS if w in t)
    neg = sum(1 for w in NEG if w in t)
    if pos + neg == 0:
        return 0.0
    return (pos - neg) / (pos + neg)  # range -1 to +1


def add_scores(posts):
    if posts is None or posts.empty:
        return posts
    p = posts.copy()
    p["sentiment"] = p["text"].map(score_text)
    # Engagement and follower reach make a post count more
    p["weight"] = 1 + np.log1p(p.likes + p.shares + p.views / 100) + 0.1 * np.log1p(p.followers)
    return p


def to_trading_date(ts, dates):
    """KRX closes 15:30 KST. Posts after that count for the next trading day."""
    kst = ts.tz_convert("Asia/Seoul")
    d = pd.Timestamp(kst.date())
    if kst.hour * 60 + kst.minute >= 15 * 60 + 30:
        d += pd.Timedelta(days=1)
    i = dates.searchsorted(d)
    return dates[i] if i < len(dates) else pd.NaT


def daily_sentiment(posts, dates):
    """Per-trading-day sentiment for one ticker. Returns DataFrame indexed by date or None."""
    if posts is None or posts.empty:
        return None
    p = posts.copy()
    p["date"] = p.timestamp_utc.apply(lambda t: to_trading_date(t, dates))
    p = p.dropna(subset=["date"])
    if p.empty:
        return None
    rows = []
    for d, g in p.groupby("date"):
        rows.append({
            "date": d,
            "sent_mean": float(np.average(g.sentiment, weights=g.weight)),
            "mentions": int((g.source != "exa_news").sum()),
        })
    return pd.DataFrame(rows).set_index("date")


def current_summary(posts, days=3):
    """Recent sentiment per ticker, used for the report."""
    out = {}
    if posts is None or posts.empty:
        return out
    cutoff = pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=days)
    recent = posts[posts.timestamp_utc >= cutoff]
    for sym, g in recent.groupby("symbol"):
        out[sym] = {
            "sent": float(np.average(g.sentiment, weights=g.weight)),
            "mentions": int((g.source != "exa_news").sum()),
            "news": int((g.source == "exa_news").sum()),
        }
    return out
