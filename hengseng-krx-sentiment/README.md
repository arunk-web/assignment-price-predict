# KRX Social Sentiment Price Prediction

Python pipeline that predicts the next-day (n+1) close for 5 KOSPI stocks using
social sentiment (Naver Finance boards, Telegram) and news (Exa), with walk-forward out-of-sample validation.

## Tickers
Samsung Electronics (005930), SK Hynix (000660), NAVER (035420), Kakao (035720), Hyundai Motor (005380).

## Pipeline
1. **prices.py**: daily OHLCV from yfinance (1 year).
2. **social.py**: posts from Apify actors. Naver Finance is searched by ticker code, Telegram by company name and code. Timestamps are converted to UTC.
3. **news.py**: last 10 days of news per ticker from Exa.
4. **sentiment.py**: Korean and English lexicon scoring, weighted by likes, shares, views and followers. Posts after 15:30 KST map to the next trading day.
5. **levels.py**: pivot points, 20-day support and resistance, and a rule-based LONG/SHORT/FLAT signal.
6. **model.py**: Ridge regression on the next-day return. Compared against a naive "tomorrow = today" baseline using TimeSeriesSplit (walk-forward), so there is no lookahead.
7. **report.py**: `reports/report.html` (visual) and `reports/summary.csv`.

## Setup
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then fill in your keys and actor IDs
```

## Apify actor IDs
Search the Apify Store for "Naver" (Naver Finance / stock board) and "Telegram" (channel or keyword scraper).
Paste the actor IDs into `.env` as `APIFY_ACTOR_NAVER_FINANCE` and `APIFY_ACTOR_TELEGRAM`.
The input format for each actor is set in `social.py`. Check it against the actor's input schema on Apify,
and change it if needed. Field names are mapped in `_normalize()`.

## Run
```bash
python main.py                   # full run
python main.py --skip-social     # news and prices only
python main.py --skip-news       # social and prices only
```
Open `reports/report.html` in a browser.

## Limitations (please read)
- Social history from Apify covers only the last 10 days, so the sentiment features are zero for most of the 1-year training history. The price-only model is used unless the sentiment model does better on walk-forward folds.
- With about 250 daily rows per ticker, the model is a baseline. The honest check is the comparison with the naive baseline (`mae_naive`) and the directional accuracy.
- Sentiment is lexicon-based. Swapping in a Korean FinBERT model is a natural next step.
- Signals and levels are rule-based and are not financial advice.

## Reproducing
Keys go only in `.env`, which is git-ignored. The Apify and Exa tokens and the actor IDs are shared privately with the reviewer, not committed to the repo.
