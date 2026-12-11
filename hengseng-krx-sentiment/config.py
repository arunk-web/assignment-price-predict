import os
from dotenv import load_dotenv

load_dotenv()

EXCHANGE = "KRX"

# 5 assets listed on the Korea Exchange. Keys are yfinance symbols (.KS = KOSPI).
TICKERS = {
    "005930.KS": "Samsung Electronics",
    "000660.KS": "SK Hynix",
    "035420.KS": "NAVER",
    "035720.KS": "Kakao",
    "005380.KS": "Hyundai Motor",
}

APIFY_TOKEN = os.getenv("APIFY_TOKEN", "")
EXA_API_KEY = os.getenv("EXA_API_KEY", "")

# Two social sources for KRX: Naver Finance discussion boards and Telegram.
APIFY_ACTORS = {
    "naver_finance": os.getenv("APIFY_ACTOR_NAVER_FINANCE", ""),
    "telegram": os.getenv("APIFY_ACTOR_TELEGRAM", ""),
}
