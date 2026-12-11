"""Next-day (n+1) prediction with walk-forward out-of-sample validation."""
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.model_selection import TimeSeriesSplit

PRICE_FEATS = ["ret1", "ret3", "ret5", "vol5", "hl"]
SENT_FEATS = PRICE_FEATS + ["sent_mean", "mentions_log"]


def build_frame(px, daily=None):
    df = px.copy()
    df["ret1"] = df.Close.pct_change()
    df["ret3"] = df.Close.pct_change(3)
    df["ret5"] = df.Close.pct_change(5)
    df["vol5"] = df.ret1.rolling(5).std()
    df["hl"] = (df.High - df.Low) / df.Close
    # Target: tomorrow's return (n+1 close relative to today's close)
    df["target"] = df.Close.shift(-1) / df.Close - 1
    if daily is not None and len(daily):
        df = df.join(daily[["sent_mean", "mentions"]], how="left")
    for c in ["sent_mean", "mentions"]:
        if c not in df:
            df[c] = 0.0
        df[c] = df[c].fillna(0.0)
    df["mentions_log"] = np.log1p(df["mentions"])
    return df.dropna(subset=PRICE_FEATS)


def walk_forward(df, feats, n_splits=5):
    """Each test fold only uses data from before it, so there is no lookahead."""
    train = df.dropna(subset=["target"])
    X, y, close = train[feats].values, train["target"].values, train["Close"].values
    preds, actual, closes = [], [], []
    for tr, te in TimeSeriesSplit(n_splits=n_splits).split(X):
        model = Ridge(alpha=1.0).fit(X[tr], y[tr])
        preds.append(model.predict(X[te]))
        actual.append(y[te])
        closes.append(close[te])
    preds, actual, closes = map(np.concatenate, (preds, actual, closes))
    pred_px = closes * (1 + preds)
    act_px = closes * (1 + actual)  # actual next-day close
    return {
        "n_test": int(len(actual)),
        "mae_model": float(np.mean(np.abs(pred_px - act_px))),
        "mae_naive": float(np.mean(np.abs(closes - act_px))),  # "tomorrow = today"
        "dir_acc": float(np.mean(np.sign(preds) == np.sign(actual))),
    }


def forecast_next(df, feats):
    train = df.dropna(subset=["target"])
    model = Ridge(alpha=1.0).fit(train[feats].values, train["target"].values)
    last = df.iloc[[-1]]
    r = float(model.predict(last[feats].values)[0])
    return float(last.Close.iloc[0] * (1 + r)), r
