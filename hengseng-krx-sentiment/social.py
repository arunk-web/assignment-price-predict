"""Social post scraping through Apify actors (Naver Finance board + Telegram)."""
import pandas as pd
from apify_client import ApifyClient
from config import APIFY_TOKEN, APIFY_ACTORS, TICKERS

# Field names differ between actors, so we look for the first key that exists.
TEXT_KEYS = ["text", "content", "body", "title", "message"]
TIME_KEYS = ["createdAt", "created_at", "date", "timestamp", "time", "publishedAt"]
LIKE_KEYS = ["likes", "likeCount", "like_count", "upvotes"]
SHARE_KEYS = ["reposts", "shares", "forwards", "retweetCount"]
VIEW_KEYS = ["views", "viewCount", "view_count"]
FOLLOW_KEYS = ["followers", "followersCount", "authorFollowers"]


def _first(d, keys, default=None):
    for k in keys:
        v = d.get(k)
        if v not in (None, ""):
            return v
    return default


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _normalize(item, symbol, source):
    text = _first(item, TEXT_KEYS, "")
    if not text:
        return None
    ts = pd.to_datetime(_first(item, TIME_KEYS), utc=True, errors="coerce")
    if pd.isna(ts):
        return None
    return {
        "symbol": symbol,
        "source": source,
        "timestamp_utc": ts,
        "text": str(text),
        "likes": _num(_first(item, LIKE_KEYS, 0)),
        "shares": _num(_first(item, SHARE_KEYS, 0)),
        "views": _num(_first(item, VIEW_KEYS, 0)),
        "followers": _num(_first(item, FOLLOW_KEYS, 0)),
        "url": item.get("url", ""),
    }


def _run_actor(client, actor_id, run_input):
    run = client.actor(actor_id).call(run_input=run_input)
    return client.dataset(run["defaultDatasetId"]).iterate_items()


def fetch_social(days=10):
    if not APIFY_TOKEN:
        raise RuntimeError("APIFY_TOKEN is missing in .env")
    client = ApifyClient(APIFY_TOKEN)
    rows = []

    for sym, name in TICKERS.items():
        code = sym.split(".")[0]
        jobs = {
            # Naver Finance: each KRX stock has its own discussion board (종목토론실)
            "naver_finance": (
                APIFY_ACTORS["naver_finance"],
                {"startUrls": [{"url": f"https://finance.naver.com/item/board.naver?code={code}"}],
                 "maxItems": 100},
            ),
            # Telegram: keyword search on the company name and ticker code
            "telegram": (
                APIFY_ACTORS["telegram"],
                {"searchQueries": [name, code], "maxItems": 100},
            ),
        }
        for source, (actor_id, run_input) in jobs.items():
            if not actor_id:
                print(f"[skip] {source}: set APIFY_ACTOR_{source.upper()} in .env")
                continue
            try:
                for item in _run_actor(client, actor_id, run_input):
                    row = _normalize(item, sym, source)
                    if row:
                        rows.append(row)
            except Exception as e:
                print(f"[warn] {source} failed for {sym}: {e}")

    df = pd.DataFrame(rows)
    if df.empty:
        return df
    cutoff = pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=days)
    return df[df.timestamp_utc >= cutoff].reset_index(drop=True)
