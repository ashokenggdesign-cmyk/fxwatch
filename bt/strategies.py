"""The three strategies from the trading skill, turned into fixed rules a computer can test.

Each function returns a list of candidate trades:
  dict(strategy, tf, side, time (entry = close of the signal candle, UTC), entry, stop, target, note)
They are kept fully separate, as the skill requires. Nothing here places trades.
"""
import numpy as np
import pandas as pd
from .structure import structure, atr, pivots

TF_DELTA = {"15min": pd.Timedelta(minutes=15), "30min": pd.Timedelta(minutes=30),
            "1h": pd.Timedelta(hours=1), "4h": pd.Timedelta(hours=4), "1D": pd.Timedelta(days=1)}
SWING_N = 3          # bars each side for a swing on the setup timeframes
CONF_N = 2           # bars each side for the small swings on the confirmation timeframe
BUF_ATR = 0.10       # "just beyond" = 0.1 x ATR of the setup timeframe
MIN_RR = 2.0


class TF:
    """One timeframe of one instrument, with structure precomputed."""
    def __init__(self, df, tf, n=SWING_N):
        self.df, self.tf = df, tf
        self.o = df["open"].to_numpy(); self.h = df["high"].to_numpy()
        self.l = df["low"].to_numpy(); self.c = df["close"].to_numpy()
        self.start = df.index.to_numpy()
        self.close_time = (df.index + TF_DELTA[tf]).to_numpy()
        self.atr = atr(df)
        self.s = structure(df, n)

    def idx_at(self, T):
        """Index of the last bar CLOSED at or before time T (-1 if none)."""
        return int(np.searchsorted(self.close_time, np.datetime64(T), "right")) - 1

    def first_from(self, T):
        """Index of the first bar that STARTS at or after time T."""
        return int(np.searchsorted(self.start, np.datetime64(T), "left"))


def _trade(strategy, tf, side, time, entry, stop, target, note):
    return dict(strategy=strategy, tf=tf, side=side, time=pd.Timestamp(time), entry=float(entry),
                stop=float(stop), target=float(target), note=note)


# ---------------------------------------------------------------- Strategy A
def strategy_a(tfs):
    """Trend pullback. 30m, 1H and 4H trend the same way; after a 1H BOS, wait for price to pull
    back to the broken level; enter on a 30m close back beyond it; stop just past the zone; 1:2."""
    m30, h1, h4 = tfs["30min"], tfs["1h"], tfs["4h"]
    out, skipped = [], 0
    ev = h1.s["events"]
    for e_k, e in enumerate(ev):
        t, d = e["i"], e["dir"]
        a = h1.atr[t]
        if np.isnan(a):
            continue
        L = e["level"]
        zone_far = L - d * 0.5 * a                 # far edge of the zone
        stop = zone_far - d * BUF_ATR * a
        T0 = h1.close_time[t]
        T_end = h1.close_time[ev[e_k + 1]["i"]] if e_k + 1 < len(ev) else T0 + np.timedelta64(48, "h")
        T_end = min(T_end, T0 + np.timedelta64(48, "h"))
        j = m30.first_from(T0)
        touched = None
        while j < len(m30.c) and m30.start[j] < T_end:
            T = m30.close_time[j]
            i4, i1 = h4.idx_at(T), h1.idx_at(T)
            if i4 < 0 or m30.s["trend"][j] != d or h1.s["trend"][i1] != d or h4.s["trend"][i4] != d:
                break                               # timeframes no longer agree
            hi, lo, cl = m30.h[j], m30.l[j], m30.c[j]
            if touched is None:
                # avoid 1: ran toward the target without a pullback
                if (d == 1 and hi >= L + 2 * (L - stop)) or (d == -1 and lo <= L - 2 * (stop - L)):
                    break
                if (d == 1 and lo <= L) or (d == -1 and hi >= L):
                    touched = T
            if touched is not None:
                if (d == 1 and cl < stop) or (d == -1 and cl > stop):
                    break                           # avoid 2: through the zone
                if (T - touched) > np.timedelta64(4, "h"):
                    break                           # avoid 3: sideways 4h+
                if (d == 1 and cl > L) or (d == -1 and cl < L):
                    risk = abs(cl - stop)
                    out.append(_trade("A", "1h", "buy" if d == 1 else "sell", T, cl, stop,
                                      cl + d * MIN_RR * risk, "pullback to %.5f" % L))
                    break
            j += 1
    return out, skipped


# ---------------------------------------------------------------- Strategy B
def strategy_b(tfs, setup_tf, conf_tf):
    """Fibonacci 60-70% retracement of the latest BOS leg, pure trend only, entry on a CHoCH back in
    the trend direction on the lower timeframe, stop beyond 0.786, target the 0 level, min 1:2."""
    S, C = tfs[setup_tf], tfs[conf_tf]
    cph, cpl = C.s["ph"], C.s["pl"]
    sideways = np.timedelta64(2 if setup_tf == "30min" else 4, "h")
    out, skipped = [], 0
    ev = S.s["events"]
    for e_k, e in enumerate(ev):
        t, d = e["i"], e["dir"]
        if e["kind"] != "BOS" or S.s["bos"][t] < 2:
            continue                                # not a pure trend
        a = S.atr[t]
        if np.isnan(a):
            continue
        start = e["leg_start"]
        T0 = S.close_time[t]
        T_end = S.close_time[ev[e_k + 1]["i"]] if e_k + 1 < len(ev) else T0 + np.timedelta64(30, "D")
        j = C.first_from(S.start[e["leg_start_i"]])
        # leg end so far: extreme from the leg start up to the BOS close
        end, end_j = None, None
        while j < len(C.c) and C.start[j] < T0:
            x = C.h[j] if d == 1 else C.l[j]
            if end is None or (d == 1 and x >= end) or (d == -1 and x <= end):
                end, end_j = x, j
            j += 1
        if end is None:
            continue
        touch = None
        z60 = z70 = z786 = None
        while j < len(C.c) and C.start[j] < T_end:
            hi, lo, cl = C.h[j], C.l[j], C.c[j]
            T = C.close_time[j]
            if touch is None:
                if (d == 1 and hi > end) or (d == -1 and lo < end):
                    end, end_j = (hi if d == 1 else lo), j      # leg still extending
                    j += 1; continue
                rng = end - start
                z60 = end - 0.60 * rng
                if (d == 1 and lo <= z60) or (d == -1 and hi >= z60):
                    touch, touch_j = T, j
                    z70 = end - 0.70 * rng
                    z786 = end - 0.786 * rng
                    stop = z786 - d * BUF_ATR * a
            if touch is not None:
                if (d == 1 and cl < z786) or (d == -1 and cl > z786):
                    break                           # closed through 0.786
                half = z60 + 0.5 * (end - z60)
                if (d == 1 and hi >= half) or (d == -1 and lo <= half):
                    break                           # ran halfway to target without entry: missed
                if T - touch > sideways:
                    break                           # sideways in the zone, no CHoCH
                # latest small swing of the pullback, formed inside the zone and confirmed by now
                last = None
                piv = cph if d == 1 else cpl
                z50 = end - 0.50 * (end - start)
                for p in range(j - CONF_N, touch_j - 1, -1):
                    if piv[p]:
                        x = C.h[p] if d == 1 else C.l[p]
                        if min(z50, z786) <= x <= max(z50, z786):   # the small swing sits in/at the zone
                            last = x
                            break
                if last is not None and ((d == 1 and cl > last) or (d == -1 and cl < last)):
                    risk, reward = abs(cl - stop), abs(end - cl)
                    if reward >= MIN_RR * risk:
                        out.append(_trade("B", setup_tf, "buy" if d == 1 else "sell", T, cl, stop, end,
                                          "fib leg %.5f-%.5f, zone %.5f-%.5f" % (start, end, z60, z70)))
                    else:
                        skipped += 1
                    break
            j += 1
    return out, skipped


# ---------------------------------------------------------------- Strategy C
def daily_levels(D, upto, lookback=250):
    """Horizontal levels from the 1D chart using only days closed before index `upto`:
    clusters of swing points where price turned at least twice."""
    lo_i = max(0, upto - lookback)
    a = D.atr[upto - 1] if upto - 1 >= 0 else np.nan
    if np.isnan(a):
        return []
    pts = []
    last_confirmed = upto - 1 - 3
    for p in range(lo_i, last_confirmed + 1):
        if D.s["ph"][p]: pts.append(D.h[p])
        if D.s["pl"][p]: pts.append(D.l[p])
    pts.sort()
    tol = 0.30 * a
    levels, group = [], []
    for x in pts:
        if group and x - group[-1] > tol:
            if len(group) >= 2: levels.append(float(np.mean(group)))
            group = []
        group.append(x)
    if len(group) >= 2: levels.append(float(np.mean(group)))
    return levels


def strategy_c(tfs):
    """Support/resistance from the 1D; entry on a 1H rejection candle (probe through, close back);
    stop past the probing wick; target the next 1D level; skip if under 1:2."""
    D, H = tfs["1D"], tfs["1h"]
    out, skipped = [], 0
    cache = {}
    last_used = {}
    for j in range(1, len(H.c)):
        T = H.close_time[j]
        k = D.idx_at(H.start[j])  # last daily bar closed before this hour started
        if k < 20:
            continue
        if k not in cache:
            cache[k] = daily_levels(D, k + 1)
        levels = cache[k]
        if not levels:
            continue
        a = H.atr[j]
        if np.isnan(a):
            continue
        pc, hi, lo, cl = H.c[j - 1], H.h[j], H.l[j], H.c[j]
        for lv in levels:
            key = (round(lv, 5), k)
            if last_used.get(key):
                continue
            if pc > lv and lo < lv < cl:          # probe of support, close back above
                d = 1
            elif pc < lv and hi > lv > cl:        # probe of resistance, close back below
                d = -1
            else:
                continue
            last_used[key] = True
            stop = (lo - BUF_ATR * a) if d == 1 else (hi + BUF_ATR * a)
            nxt = [x for x in levels if (x > cl if d == 1 else x < cl)]
            if not nxt:
                skipped += 1; continue
            target = min(nxt) if d == 1 else max(nxt)
            risk, reward = abs(cl - stop), abs(target - cl)
            if reward < MIN_RR * risk:
                skipped += 1; continue
            out.append(_trade("C", "1h", "buy" if d == 1 else "sell", T, cl, stop, target,
                              "1D %s %.5f" % ("support" if d == 1 else "resistance", lv)))
            break
    return out, skipped
