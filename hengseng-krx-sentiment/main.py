"""Runs the full KRX pipeline: prices, social, news, sentiment, prediction, report."""
import argparse
import os
import pandas as pd

from config import TICKERS
from prices import fetch_prices
from social import fetch_social
from news import fetch_news
from sentiment import add_scores, daily_sentiment, current_summary
from levels import pivot_levels, swing_levels, signal
from model import build_frame, walk_forward, forecast_next, PRICE_FEATS, SENT_FEATS
from report import chart_b64, build_report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-social", action="store_true")
    ap.add_argument("--skip-news", action="store_true")
    args = ap.parse_args()
    os.makedirs("data", exist_ok=True)
    os.makedirs("reports", exist_ok=True)

    print("1/5 Fetching prices (yfinance)...")
    px = fetch_prices("1y")

    print("2/5 Fetching social posts (Apify)...")
    frames = []
    if not args.skip_social:
        try:
            frames.append(fetch_social(10))
        except Exception as e:
            print(f"[warn] social skipped: {e}")

    print("3/5 Fetching news (Exa)...")
    if not args.skip_news:
        try:
            frames.append(fetch_news(10))
        except Exception as e:
            print(f"[warn] news skipped: {e}")

    frames = [f for f in frames if f is not None and not f.empty]
    posts = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if not posts.empty:
        posts.to_csv("data/posts.csv", index=False)
    scored = add_scores(posts)
    summ = current_summary(scored)

    print("4/5 Computing levels, sentiment and predictions...")
    rows, charts = [], {}
    for sym, name in TICKERS.items():
        bars = px[sym]
        sub = scored[scored.symbol == sym] if not scored.empty else scored
        daily = daily_sentiment(sub, bars.index)
        frame = build_frame(bars, daily)

        base = walk_forward(frame, PRICE_FEATS)
        withsent = walk_forward(frame, SENT_FEATS)
        best_name, feats, best = (
            ("sentiment", SENT_FEATS, withsent) if withsent["mae_model"] < base["mae_model"]
            else ("price-only", PRICE_FEATS, base))
        pred_px, pred_r = forecast_next(frame, feats)

        close = float(bars.Close.iloc[-1])
        piv = pivot_levels(bars)
        sw = swing_levels(bars)
        s = summ.get(sym, {"sent": 0.0, "mentions": 0, "news": 0})
        direction = "Bullish" if s["sent"] > 0.1 else "Bearish" if s["sent"] < -0.1 else "Neutral"

        rows.append({
            "symbol": sym, "name": name, "price": close,
            "sent": round(s["sent"], 3), "direction": direction,
            "mentions": s["mentions"], "news": s["news"],
            "signal": signal(close, s["sent"], piv),
            "support": sw["support"], "resistance": sw["resistance"], "pivot": piv["pivot"],
            "predicted_next": pred_px, "pred_return_pct": pred_r * 100,
            "best_model": best_name, "dir_acc": best["dir_acc"],
        })
        charts[sym] = chart_b64(bars, {**piv, **sw}, sym, name)
        print(f"   {name}: close={close:,.0f} pred={pred_px:,.0f} "
              f"model_mae={best['mae_model']:,.0f} naive_mae={best['mae_naive']:,.0f}")

    print("5/5 Writing report...")
    build_report(rows, charts)
    print("Done. Open reports/report.html")


if __name__ == "__main__":
    main()
