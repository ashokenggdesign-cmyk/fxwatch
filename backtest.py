#!/usr/bin/env python3
"""Backtest the three strategies (A trend pullback, B Fibonacci 60-70%, C 1D support/resistance)
on the 6 majors + gold. Research only: it never places trades.

  python backtest.py --fetch     download/refresh 15m history from Twelve Data (needs TWELVEDATA_KEY)
  python backtest.py             run on the data already in data/
Results go to results/: report.md, trades.csv, summary.json, equity.png
"""
import argparse, json, os, sys, urllib.parse, urllib.request
import numpy as np
import pandas as pd

from bt import data
from bt.strategies import TF, strategy_a, strategy_b, strategy_c
from bt.sim import simulate

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")


def build_tfs(m15):
    tfs = {"15min": TF(m15, "15min", n=2)}
    tfs["30min"] = TF(data.resample(m15, "30min"), "30min")
    tfs["30min_conf"] = TF(tfs["30min"].df, "30min", n=2)
    tfs["1h"] = TF(data.resample(m15, "1h"), "1h")
    tfs["4h"] = TF(data.resample(m15, "4h"), "4h")
    tfs["1D"] = TF(data.resample(m15, "1D"), "1D")
    return tfs


def run_symbol(sym, m15):
    tfs = build_tfs(m15)
    cands, skipped = [], {}
    a, s = strategy_a(tfs); cands += a; skipped["A"] = s
    sb = 0
    for setup, conf in (("30min", "15min"), ("1h", "15min"), ("4h", "30min_conf")):
        b, s = strategy_b(tfs, setup, conf); cands += b; sb += s
    skipped["B"] = sb
    c, s = strategy_c(tfs); cands += c; skipped["C"] = s
    trades = simulate(sym, cands, m15)
    return trades, skipped


def stats(df):
    closed = df[df.result != "open"]
    n = len(closed)
    if n == 0:
        return dict(trades=0)
    r = closed.r.to_numpy()
    eq = np.cumsum(r)
    dd = float((np.maximum.accumulate(np.concatenate([[0], eq]))[1:] - eq).max())
    gains, losses = r[r > 0].sum(), -r[r < 0].sum()
    return dict(trades=n, win_rate=round(float((r > 0).mean() * 100), 1), avg_r=round(float(r.mean()), 3),
                total_r=round(float(r.sum()), 1), profit_factor=round(float(gains / losses), 2) if losses else None,
                max_drawdown_r=round(dd, 1), avg_hours=round(float(closed.hours.mean()), 1))


def table(df, by):
    rows = []
    for k, g in df.groupby(by):
        s = stats(g)
        if s["trades"]:
            rows.append(dict(zip(by if isinstance(by, list) else [by], k if isinstance(k, tuple) else [k]), **s))
    return pd.DataFrame(rows)


def md(df):
    if df.empty:
        return "_no trades_\n"
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join("" if pd.isna(r[c]) else str(r[c]) for c in cols) + " |")
    return "\n".join(lines) + "\n"


def telegram(text):
    tok, chat = os.environ.get("TELEGRAM_TOKEN", "").strip(), os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not (tok and chat):
        return
    try:
        urllib.request.urlopen("https://api.telegram.org/bot%s/sendMessage" % tok,
                               urllib.parse.urlencode({"chat_id": chat, "text": text}).encode(), timeout=20)
    except Exception as e:
        print("telegram error", e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--days", type=int, default=365)
    ap.add_argument("--symbols", default=",".join(data.SYMBOLS))
    args = ap.parse_args()
    syms = args.symbols.split(",")
    if args.fetch:
        key = os.environ.get("TWELVEDATA_KEY", "").strip()
        if not key:
            sys.exit("TWELVEDATA_KEY missing")
        for s in syms:
            data.fetch(s, key, days=args.days)

    os.makedirs(OUT, exist_ok=True)
    all_trades, skipped, span = [], {}, {}
    for s in syms:
        m15 = data.load(s)
        span[s] = "%s to %s" % (m15.index[0].date(), m15.index[-1].date())
        t, sk = run_symbol(s, m15)
        print(s, len(t), "trades", sk)
        all_trades.append(t)
        for k, v in sk.items():
            skipped[k] = skipped.get(k, 0) + v
    trades = pd.concat(all_trades, ignore_index=True).sort_values("entry_time")
    trades.to_csv(os.path.join(OUT, "trades.csv"), index=False)

    # halves of the test period, to see if results hold up over time
    mid = trades.entry_time.min() + (trades.entry_time.max() - trades.entry_time.min()) / 2
    trades["half"] = np.where(trades.entry_time < mid, "1st half", "2nd half")

    by_strat = table(trades, "strategy")
    summary = dict(period=span, skipped_under_1to2=skipped,
                   by_strategy=by_strat.to_dict("records"),
                   by_strategy_symbol=table(trades, ["strategy", "symbol"]).to_dict("records"),
                   by_strategy_tf=table(trades, ["strategy", "tf"]).to_dict("records"),
                   by_strategy_session=table(trades, ["strategy", "session"]).to_dict("records"),
                   by_strategy_half=table(trades, ["strategy", "half"]).to_dict("records"))
    with open(os.path.join(OUT, "summary.json"), "w") as f:
        json.dump(summary, f, indent=1, default=str)

    rep = ["# Backtest: strategies A, B, C\n",
           "Data: Twelve Data 15m candles, 30m/1H/4H/1D built from them. Spread charged on every trade. "
           "If a candle touches stop and target, it counts as a loss. Max hold 5 days. "
           "Research only, not advice. No news filter (calendar not checked).\n",
           "Period: " + "; ".join("%s %s" % kv for kv in span.items()) + "\n",
           "## By strategy\n", md(by_strat),
           "Signals skipped for ratio under 1:2: %s\n" % skipped,
           "## By strategy and timeframe\n", md(table(trades, ["strategy", "tf"])),
           "## By strategy and instrument\n", md(table(trades, ["strategy", "symbol"])),
           "## By strategy and session (Paris time: London 08:00-14:30, New York 14:30-22:00, Asia other)\n",
           md(table(trades, ["strategy", "session"])),
           "## First half vs second half of the period\n", md(table(trades, ["strategy", "half"]))]
    with open(os.path.join(OUT, "report.md"), "w") as f:
        f.write("\n".join(rep))

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(10, 5))
        for s, g in trades[trades.result != "open"].groupby("strategy"):
            ax.plot(g.entry_time, g.r.cumsum(), label="Strategy " + s)
        ax.axhline(0, color="#999", lw=0.8)
        ax.set_ylabel("Cumulative R"); ax.legend(); ax.set_title("Equity curve in R (1R = risk per trade)")
        fig.tight_layout(); fig.savefig(os.path.join(OUT, "equity.png"), dpi=110)
    except Exception as e:
        print("chart skipped", e)

    lines = ["Backtest finished (%s)" % "; ".join(span.values())[:60]]
    for r in by_strat.to_dict("records"):
        lines.append("%s: %d trades, win %.0f%%, avg %+.2fR, total %+.1fR, max DD %.1fR" % (
            r["strategy"], r["trades"], r["win_rate"], r["avg_r"], r["total_r"], r["max_drawdown_r"]))
    print("\n".join(lines))
    telegram("\n".join(lines))


if __name__ == "__main__":
    main()
