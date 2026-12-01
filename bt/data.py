"""Price history: download 15-minute candles from Twelve Data once, keep them in data/,
and build 30m, 1H, 4H and 1D candles from them."""
import json, os, time, urllib.parse, urllib.request
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(HERE, "data")
SYMBOLS = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "AUDUSD", "USDCAD", "XAUUSD"]


def _get(params, key):
    params = dict(params, apikey=key)
    url = "https://api.twelvedata.com/time_series?" + urllib.parse.urlencode(params)
    for attempt in range(6):
        try:
            js = json.loads(urllib.request.urlopen(url, timeout=60).read())
        except Exception as e:
            print("  network error", e); time.sleep(20); continue
        if js.get("status") == "ok":
            return js["values"]
        code = js.get("code")
        print("  twelve data:", code, js.get("message", "")[:120])
        if code == 429:
            time.sleep(65); continue           # per-minute limit (shared with the watcher)
        if code == 400 and "No data" in js.get("message", ""):
            return []
        time.sleep(15)
    raise RuntimeError("Twelve Data request failed: %s" % params.get("symbol"))


def fetch(symbol, key, days=365, interval="15min"):
    os.makedirs(DATA_DIR, exist_ok=True)
    path = os.path.join(DATA_DIR, "%s_%s.csv" % (symbol, interval))
    if os.path.exists(path):
        old = pd.read_csv(path, index_col=0, parse_dates=True)
        if len(old) and (pd.Timestamp.utcnow().tz_localize(None) - old.index[-1]) < pd.Timedelta(days=3) \
                and (old.index[-1] - old.index[0]) >= pd.Timedelta(days=days - 5):
            print(symbol, "cached", len(old), "candles")
            return old
    sym = symbol[:3] + "/" + symbol[3:]
    since = pd.Timestamp.utcnow().tz_localize(None) - pd.Timedelta(days=days)
    frames, end = [], None
    while True:
        p = dict(symbol=sym, interval=interval, outputsize=5000, timezone="UTC", order="desc")
        if end is not None:
            p["end_date"] = end.strftime("%Y-%m-%d %H:%M:%S")
        vals = _get(p, key)
        time.sleep(9)                          # stay under 8 requests a minute
        if not vals:
            break
        df = pd.DataFrame(vals)
        df["datetime"] = pd.to_datetime(df["datetime"])
        frames.append(df)
        first = df["datetime"].min()
        print("  %s back to %s" % (symbol, first))
        if first <= since or len(vals) < 100:
            break
        end = first - pd.Timedelta(seconds=1)
    df = pd.concat(frames).drop_duplicates("datetime").set_index("datetime").sort_index()
    df = df[["open", "high", "low", "close"]].astype(float)
    df = df[df.index >= since]
    df.to_csv(path)
    print(symbol, "downloaded", len(df), "candles")
    return df


def load(symbol, interval="15min"):
    return pd.read_csv(os.path.join(DATA_DIR, "%s_%s.csv" % (symbol, interval)), index_col=0, parse_dates=True)


def resample(df, rule):
    """Candles labelled by their start time (UTC). 4H and 1D are aligned to 22:00 UTC, close to
    OANDA's 17:00 New York day boundary."""
    shift = pd.Timedelta(hours=2) if rule in ("4h", "1D") else pd.Timedelta(0)
    x = df.copy()
    x.index = x.index + shift              # 22:00 UTC -> 00:00, so bins start at 22:00 UTC
    out = x.resample(rule, label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    out.index = out.index - shift
    return out
