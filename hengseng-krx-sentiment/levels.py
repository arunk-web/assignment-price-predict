"""Support/resistance levels, pivot points and a simple rule-based signal."""


def pivot_levels(px):
    """Classic daily pivots from the previous completed bar."""
    prev = px.iloc[-2]
    p = (prev.High + prev.Low + prev.Close) / 3
    rng = prev.High - prev.Low
    return {
        "pivot": float(p),
        "R1": float(2 * p - prev.Low),
        "S1": float(2 * p - prev.High),
        "R2": float(p + rng),
        "S2": float(p - rng),
    }


def swing_levels(px, window=20):
    """Support = lowest low and resistance = highest high over the last `window` bars."""
    recent = px.tail(window)
    return {"resistance": float(recent.High.max()), "support": float(recent.Low.min())}


def signal(close, sentiment, pivots, threshold=0.15):
    """Only a simple rule for the report. This is not financial advice."""
    if sentiment > threshold and close > pivots["pivot"]:
        return "LONG"
    if sentiment < -threshold and close < pivots["pivot"]:
        return "SHORT"
    return "FLAT"
