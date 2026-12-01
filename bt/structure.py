"""Market structure: swing points, break of structure (BOS) and change of character (CHoCH).

Definitions follow the trading skill:
- swing high/low: a turning point with lower highs (higher lows) on both sides (N bars each side)
- BOS: a candle BODY CLOSE beyond the last swing in the trend direction
- CHoCH: the first body close against the trend beyond the last protected swing
- pure trend: BOS after BOS (>= 2) with no CHoCH since

No lookahead: a swing at bar i is only known after bar i+N has closed.
"""
import numpy as np
import pandas as pd


def atr(df, n=14):
    h, l, c = df["high"], df["low"], df["close"]
    pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n, min_periods=n).mean().to_numpy()


def pivots(high, low, n):
    """Boolean arrays: pivot high / pivot low at index i (confirmed at i+n)."""
    size = len(high)
    ph = np.zeros(size, bool)
    pl = np.zeros(size, bool)
    for i in range(n, size - n):
        wh = high[i - n:i + n + 1]
        wl = low[i - n:i + n + 1]
        if high[i] == wh.max() and (wh[:n] < high[i]).all():
            ph[i] = True
        if low[i] == wl.min() and (wl[:n] > low[i]).all():
            pl[i] = True
    return ph, pl


def structure(df, n=3):
    """Walk the bars in order. Returns dict of per-bar arrays and a list of events.

    trend[t]   : 1 up, -1 down, 0 unknown, as known at the CLOSE of bar t
    bos[t]     : number of BOS in the current trend since the last CHoCH
    events     : dicts {i, dir, kind ('BOS'|'CHOCH'), level, leg_start, leg_start_i}
    """
    o, h, l, c = (df[k].to_numpy() for k in ("open", "high", "low", "close"))
    ph, pl = pivots(h, l, n)
    size = len(c)
    trend = np.zeros(size, int)
    bos = np.zeros(size, int)
    events = []
    t_dir, t_bos = 0, 0
    sh = sl = None          # [price, index, broken]
    for t in range(size):
        p = t - n
        if p >= 0:
            if ph[p]:
                sh = [h[p], p, False]
            if pl[p]:
                sl = [l[p], p, False]
        # break above the swing high
        if sh is not None and not sh[2] and c[t] > sh[0]:
            sh[2] = True
            seg = l[sh[1]:t + 1]
            k = int(np.argmin(seg)) + sh[1]
            if t_dir == 1:
                t_bos += 1; kind = "BOS"
            elif t_dir == -1:
                t_dir, t_bos, kind = 1, 0, "CHOCH"
            else:
                t_dir, t_bos, kind = 1, 1, "BOS"
            events.append(dict(i=t, dir=1, kind=kind, level=sh[0], leg_start=l[k], leg_start_i=k))
            # the low the leg launched from becomes the protected low
            if sl is None or k >= sl[1] or sl[2]:
                sl = [l[k], k, False]
        # break below the swing low
        elif sl is not None and not sl[2] and c[t] < sl[0]:
            sl[2] = True
            seg = h[sl[1]:t + 1]
            k = int(np.argmax(seg)) + sl[1]
            if t_dir == -1:
                t_bos += 1; kind = "BOS"
            elif t_dir == 1:
                t_dir, t_bos, kind = -1, 0, "CHOCH"
            else:
                t_dir, t_bos, kind = -1, 1, "BOS"
            events.append(dict(i=t, dir=-1, kind=kind, level=sl[0], leg_start=h[k], leg_start_i=k))
            if sh is None or k >= sh[1] or sh[2]:
                sh = [h[k], k, False]
        trend[t] = t_dir
        bos[t] = t_bos
    return dict(trend=trend, bos=bos, events=events, ph=ph, pl=pl)
