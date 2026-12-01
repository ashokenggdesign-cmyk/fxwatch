# Backtest: strategies A, B, C

Data: Twelve Data 15m candles, 30m/1H/4H/1D built from them. Spread charged on every trade. If a candle touches stop and target, it counts as a loss. Max hold 5 days. Research only, not advice. No news filter (calendar not checked).

Period: EURUSD 2025-12-01 to 2026-12-01; GBPUSD 2025-12-01 to 2026-12-01; USDJPY 2025-12-01 to 2026-12-01; USDCHF 2025-12-01 to 2026-12-01; AUDUSD 2025-12-01 to 2026-12-01; USDCAD 2025-12-01 to 2026-12-01; XAUUSD 2025-12-01 to 2026-12-01

## By strategy

| strategy | trades | win_rate | avg_r | total_r | profit_factor | max_drawdown_r | avg_hours |
|---|---|---|---|---|---|---|---|
| A | 730 | 29.2 | -0.352 | -256.9 | 0.6 | 257.8 | 5.5 |
| B | 6 | 50.0 | 0.576 | 3.5 | 2.08 | 2.1 | 10.8 |
| C | 734 | 12.0 | -0.307 | -225.5 | 0.72 | 287.4 | 13.6 |

Signals skipped for ratio under 1:2: {'A': 0, 'B': 16, 'C': 288}

## By strategy and timeframe

| strategy | tf | trades | win_rate | avg_r | total_r | profit_factor | max_drawdown_r | avg_hours |
|---|---|---|---|---|---|---|---|---|
| A | 1h | 730 | 29.2 | -0.352 | -256.9 | 0.6 | 257.8 | 5.5 |
| B | 1h | 5 | 60.0 | 0.893 | 4.5 | 3.05 | 1.1 | 9.0 |
| B | 4h | 1 | 0.0 | -1.012 | -1.0 | 0.0 | 1.0 | 20.0 |
| C | 1h | 734 | 12.0 | -0.307 | -225.5 | 0.72 | 287.4 | 13.6 |

## By strategy and instrument

| strategy | symbol | trades | win_rate | avg_r | total_r | profit_factor | max_drawdown_r | avg_hours |
|---|---|---|---|---|---|---|---|---|
| A | AUDUSD | 86 | 25.6 | -0.497 | -42.8 | 0.48 | 42.8 | 4.5 |
| A | EURUSD | 102 | 31.4 | -0.274 | -28.0 | 0.68 | 49.2 | 7.4 |
| A | GBPUSD | 82 | 31.7 | -0.343 | -28.1 | 0.62 | 41.7 | 5.9 |
| A | USDCAD | 138 | 29.7 | -0.397 | -54.8 | 0.56 | 54.8 | 4.5 |
| A | USDCHF | 117 | 30.8 | -0.38 | -44.5 | 0.59 | 50.9 | 5.5 |
| A | USDJPY | 124 | 21.8 | -0.502 | -62.2 | 0.45 | 64.1 | 5.7 |
| A | XAUUSD | 81 | 35.8 | 0.044 | 3.5 | 1.07 | 7.8 | 5.2 |
| B | AUDUSD | 1 | 100.0 | 2.115 | 2.1 |  | 0.0 | 5.0 |
| B | GBPUSD | 1 | 100.0 | 2.346 | 2.3 |  | 0.0 | 21.2 |
| B | USDCHF | 1 | 0.0 | -1.08 | -1.1 | 0.0 | 1.1 | 4.0 |
| B | USDJPY | 1 | 0.0 | -1.103 | -1.1 | 0.0 | 1.1 | 1.5 |
| B | XAUUSD | 2 | 50.0 | 0.588 | 1.2 | 2.16 | 1.0 | 16.6 |
| C | AUDUSD | 135 | 6.7 | -0.829 | -111.9 | 0.33 | 111.9 | 9.1 |
| C | EURUSD | 102 | 9.8 | -0.204 | -20.8 | 0.82 | 72.5 | 12.3 |
| C | GBPUSD | 118 | 15.3 | -0.145 | -17.1 | 0.87 | 31.4 | 17.6 |
| C | USDCAD | 87 | 11.5 | -0.309 | -26.9 | 0.75 | 64.2 | 13.1 |
| C | USDCHF | 74 | 20.3 | 0.164 | 12.1 | 1.14 | 27.1 | 17.7 |
| C | USDJPY | 110 | 10.9 | -0.561 | -61.7 | 0.46 | 61.7 | 13.9 |
| C | XAUUSD | 108 | 13.0 | 0.007 | 0.8 | 1.01 | 34.4 | 13.5 |

## By strategy and session (Paris time: London 08:00-14:30, New York 14:30-22:00, Asia other)

| strategy | session | trades | win_rate | avg_r | total_r | profit_factor | max_drawdown_r | avg_hours |
|---|---|---|---|---|---|---|---|---|
| A | Asia | 274 | 36.1 | -0.118 | -32.5 | 0.85 | 50.1 | 5.5 |
| A | London | 211 | 26.5 | -0.434 | -91.5 | 0.52 | 92.2 | 3.5 |
| A | New York | 245 | 23.7 | -0.543 | -132.9 | 0.45 | 132.9 | 7.3 |
| B | Asia | 5 | 40.0 | 0.268 | 1.3 | 1.42 | 2.1 | 12.0 |
| B | London | 1 | 100.0 | 2.115 | 2.1 |  | 0.0 | 5.0 |
| C | Asia | 332 | 9.9 | -0.462 | -153.5 | 0.6 | 168.1 | 10.9 |
| C | London | 180 | 12.8 | -0.09 | -16.2 | 0.92 | 68.6 | 12.1 |
| C | New York | 222 | 14.4 | -0.252 | -55.9 | 0.76 | 64.7 | 18.9 |

## First half vs second half of the period

| strategy | half | trades | win_rate | avg_r | total_r | profit_factor | max_drawdown_r | avg_hours |
|---|---|---|---|---|---|---|---|---|
| A | 1st half | 360 | 28.1 | -0.379 | -136.5 | 0.57 | 137.9 | 5.4 |
| A | 2nd half | 370 | 30.3 | -0.325 | -120.4 | 0.63 | 122.3 | 5.6 |
| B | 1st half | 3 | 66.7 | 1.151 | 3.5 | 4.2 | 1.1 | 12.8 |
| B | 2nd half | 3 | 33.3 | 0.0 | 0.0 | 1.0 | 2.1 | 8.8 |
| C | 1st half | 250 | 11.6 | -0.087 | -21.9 | 0.92 | 83.8 | 16.1 |
| C | 2nd half | 484 | 12.2 | -0.421 | -203.7 | 0.63 | 235.5 | 12.3 |
