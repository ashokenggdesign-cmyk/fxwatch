"""Walk each candidate trade forward on 15-minute candles until stop, target or time-out.
Conservative: if one candle touches both stop and target, it counts as a loss.
Costs: the full spread is charged on every trade (in R)."""
import numpy as np
import pandas as pd

SPREAD = {"EURUSD": 0.00014, "GBPUSD": 0.00020, "USDJPY": 0.016, "USDCHF": 0.00018,
          "AUDUSD": 0.00016, "USDCAD": 0.00022, "XAUUSD": 0.40}
MAX_HOLD = pd.Timedelta(days=5)
PARIS = "Europe/Paris"


def session(ts):
    t = ts.tz_localize("UTC").tz_convert(PARIS) if ts.tzinfo is None else ts.tz_convert(PARIS)
    m = t.hour * 60 + t.minute
    if 8 * 60 <= m < 14 * 60 + 30: return "London"
    if 14 * 60 + 30 <= m < 22 * 60: return "New York"
    return "Asia"


def simulate(symbol, trades, m15):
    """Return a DataFrame with one row per taken trade. One open trade per strategy+timeframe."""
    st = m15.index.to_numpy()
    h, l, c = m15["high"].to_numpy(), m15["low"].to_numpy(), m15["close"].to_numpy()
    spread = SPREAD.get(symbol, 0.0)
    busy_until = {}
    rows = []
    for tr in sorted(trades, key=lambda x: x["time"]):
        key = (tr["strategy"], tr["tf"])
        if key in busy_until and tr["time"] < busy_until[key]:
            continue
        d = 1 if tr["side"] == "buy" else -1
        entry, stop, target = tr["entry"], tr["stop"], tr["target"]
        risk = abs(entry - stop)
        if risk <= 0:
            continue
        j = int(np.searchsorted(st, np.datetime64(tr["time"]), "left"))
        limit = tr["time"] + MAX_HOLD
        exit_p = exit_t = None; result = "timeout"; mfe = mae = 0.0
        while j < len(st):
            t = pd.Timestamp(st[j])
            if t >= limit:
                break
            fav = (h[j] - entry) if d == 1 else (entry - l[j])
            adv = (entry - l[j]) if d == 1 else (h[j] - entry)
            mfe, mae = max(mfe, fav / risk), max(mae, adv / risk)
            hit_stop = (l[j] <= stop) if d == 1 else (h[j] >= stop)
            hit_tgt = (h[j] >= target) if d == 1 else (l[j] <= target)
            if hit_stop:
                exit_p, result = stop, "loss"
            elif hit_tgt:
                exit_p, result = target, "win"
            if exit_p is not None:
                exit_t = t + pd.Timedelta(minutes=15); break
            j += 1
        if exit_p is None:
            if j == 0:
                continue
            jj = min(j, len(st)) - 1
            exit_p, exit_t = c[jj], pd.Timestamp(st[jj]) + pd.Timedelta(minutes=15)
            if exit_t <= tr["time"]:
                continue                     # no data after the signal
            if j >= len(st) and exit_t < limit:
                result = "open"
        r = (d * (exit_p - entry) - spread) / risk
        busy_until[key] = exit_t
        rows.append(dict(symbol=symbol, strategy=tr["strategy"], tf=tr["tf"], side=tr["side"],
                         entry_time=tr["time"], session=session(tr["time"]), entry=entry, stop=stop,
                         target=target, planned_rr=round(abs(target - entry) / risk, 2),
                         exit_time=exit_t, exit=exit_p, result=result, r=round(r, 3),
                         mfe_r=round(mfe, 2), mae_r=round(mae, 2),
                         hours=round((exit_t - tr["time"]).total_seconds() / 3600, 1), note=tr["note"]))
    return pd.DataFrame(rows)
