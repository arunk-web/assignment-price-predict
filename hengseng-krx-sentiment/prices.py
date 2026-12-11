import pandas as pd
import yfinance as yf
from config import TICKERS


def fetch_prices(period="1y"):
    """Daily OHLCV bars for each ticker. Returns {symbol: DataFrame indexed by date}."""
    frames = {}
    for sym in TICKERS:
        df = yf.download(sym, period=period, interval="1d", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df[["Open", "High", "Low", "Close", "Volume"]].dropna()
        df.index = pd.to_datetime(df.index).tz_localize(None)
        frames[sym] = df
    return frames
