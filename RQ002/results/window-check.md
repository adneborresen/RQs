# Shortened traces in the searches

Written by `python scripts/window_check.py`.

Draws rules at random from all attempts of the main study, and programs from those of the extension, and scores them on the
search clusters twice: on the shortened traces that the searches used, and on the full ones. Budgets and warm-up are the same.

| policies | drawn | rank correlation (Spearman) | place of the best short-trace policy on the full traces | its additional misses against the best there, % | miss ratios on the shortened traces, % |
|---|---:|---:|---:|---:|---:|
| main study, rules | 48 | 0.998 | 1 of 48 | 0.00 | 39.79 to 65.40 |
| extension, programs | 24 | 0.994 | 2 of 24 | 0.02 | 38.10 to 44.71 |
