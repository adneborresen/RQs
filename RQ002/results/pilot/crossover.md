# What the low share of crossover costs

Written by `python scripts/pilot_crossover.py`. Textbook GP on the pilot's development traffic, 32 attempts,
100 seeds. Best development OMR of a run in percent.

| crossover | share of the children | median run | mean run |
|---|---:|---:|---:|
| as in the study | 24% | 33.34 | 33.46 |
| half of the slots | 49% | 33.34 | 33.14 |

Half of the slots against the study's version: +0.96% fewer misses [+0.28, +1.63], Mann-Whitney p = 0.0016.
