"""Builds reports/report.html and reports/summary.csv."""
import base64
import io
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def chart_b64(px, levels, sym, name):
    fig, ax = plt.subplots(figsize=(8, 3.5))
    tail = px.tail(60)
    ax.plot(tail.index, tail.Close, color="#1f4e79", label="Close")
    ax.axhline(levels["support"], color="green", ls="--", label="Support (20d low)")
    ax.axhline(levels["resistance"], color="red", ls="--", label="Resistance (20d high)")
    ax.axhline(levels["pivot"], color="gray", ls=":", label="Pivot")
    ax.set_title(f"{name} ({sym})")
    ax.legend(fontsize=7)
    ax.grid(alpha=0.3)
    fig.autofmt_xdate()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def sentiment_bar_b64(df):
    fig, ax = plt.subplots(figsize=(8, 3))
    colors = ["green" if s > 0.1 else "red" if s < -0.1 else "gray" for s in df.sent]
    ax.bar(df.name, df.sent, color=colors)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_ylabel("Sentiment (-1 to +1)")
    ax.set_title("Current sentiment by ticker (last 3 days)")
    plt.xticks(rotation=15, fontsize=8)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def build_report(rows, charts, out_dir="reports"):
    df = pd.DataFrame(rows).sort_values(["mentions", "sent"], ascending=False)
    df.to_csv(os.path.join(out_dir, "summary.csv"), index=False)
    table = df[["symbol", "name", "price", "sent", "direction", "mentions", "news",
                "signal", "support", "resistance", "pivot", "predicted_next",
                "pred_return_pct", "best_model", "dir_acc"]].to_html(
        index=False, float_format=lambda x: f"{x:,.2f}", border=0)
    bar = sentiment_bar_b64(df)
    chart_html = "".join(
        f'<h3>{r["name"]} ({r["symbol"]})</h3>'
        f'<img src="data:image/png;base64,{charts[r["symbol"]]}" style="max-width:100%">'
        for _, r in df.iterrows())
    html = f"""<!doctype html><html><head><meta charset="utf-8">
<title>KRX Sentiment Report</title>
<style>body{{font-family:Arial,sans-serif;max-width:1000px;margin:auto;padding:20px}}
table{{border-collapse:collapse;width:100%;font-size:13px}}
th,td{{border-bottom:1px solid #ddd;padding:6px;text-align:right}}
th{{background:#1f4e79;color:#fff}} td:nth-child(-n+2){{text-align:left}}</style></head>
<body><h1>KRX Social Sentiment Report</h1>
<p>Tickers are sorted by social mentions, then by sentiment. Signals are rule-based
and are not financial advice. Predictions are next-day (n+1) closes, checked with walk-forward validation.</p>
<img src="data:image/png;base64,{bar}" style="max-width:100%">
<h2>Summary</h2>{table}
<h2>Price charts with levels</h2>{chart_html}
</body></html>"""
    with open(os.path.join(out_dir, "report.html"), "w", encoding="utf-8") as f:
        f.write(html)
