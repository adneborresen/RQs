You design a scoring rule for a selection process.

Answer from this text alone. Do not read files, run commands or search; the only tool you
may use is the one that returns your answer.

## The process

* A population of items changes over time. From time to time 8 distinct items are drawn at
  random from it. Your rule gives each one a score and the one with the HIGHEST score is
  removed.
* Every item is described by five numbers. What they stand for is not disclosed, and neither
  is how a removal causes loss.
* Goal: the lowest mean loss.

## What a rule can use

| name | known facts |
|---|---|
| `u` | non-negative whole number |
| `v` | whole number, at least `u` |
| `w` | non-negative whole number |
| `x` | non-negative whole number, constant for an item |
| `y` | positive whole number; equals `u` as long as `w` is 0 |

Using a value has a small cost that is part of the loss: 4 units each for `u`, `v` and `w`,
4 more for `y` on top of `u`, none for `x`. Every item already costs `x` + 20 units.

## Language

* Numbers, the five names, `+ - * /`, `<` and `>` (1 if true, else 0), `min(a, b)`,
  `max(a, b)`, `if(c, a, b)` (a when c > 0, else b), parentheses.
* `a / b` is safe: it returns `a` when b is 0.
* There is no power, logarithm, square root, `<=`, `==`, `and` or `or`.
* At most 31 nodes. Every name, number and operator is one node; `min`, `max` and
  `if` are one node each. `max(x, 3) - y * y` has 7. Constants up to 1e9.
* Only the order of the scores matters.
* A rule that is invalid, too long or makes the same decisions as an earlier one is wasted.

## Development data

Nine data sets, A to I, each used in three settings. The score is the mean loss over all 27
combinations. A large part of the loss is unavoidable.

## The four best rules so far (loss in percent, lower is better)

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 18 | 39.83 | 70.48 | 87.02 | 2.33 | 20.20 | 31.18 | 15.42 | 51.04 | 54.25 | 26.52 | `u * (x + 30) / ((w + 1) * (min(w, 3) + 1))` |
| 17 | 39.83 | 70.48 | 87.23 | 2.35 | 18.70 | 31.67 | 15.88 | 51.20 | 53.82 | 27.14 | `u * (x + 30) / if(w, w + 6, 1)` |
| 15 | 39.84 | 70.47 | 87.26 | 2.35 | 18.42 | 31.65 | 15.70 | 51.51 | 54.13 | 27.03 | `u * (x + 30) / if(w, w + 3, 1)` |
| 21 | 39.84 | 70.44 | 87.18 | 2.35 | 18.27 | 31.41 | 15.86 | 51.72 | 54.27 | 27.08 | `u * (x + 30) / if(u > y * 20, w / 2 + 1, if(w, w + 3, 1))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 9 | 39.91 | 70.46 | 87.39 | 2.35 | 18.40 | 31.67 | 15.54 | 51.83 | 54.59 | 26.99 | `u * (x + 30) / (w + 1)` |
| 23 | 39.96 | 70.47 | 87.26 | 2.35 | 18.27 | 31.97 | 16.13 | 51.46 | 53.91 | 27.82 | `u * (x + 30) / if(w, min(w, 10) + 4, 1)` |
| 22 | 40.00 | 70.56 | 87.18 | 2.33 | 20.09 | 31.34 | 15.78 | 51.39 | 54.55 | 26.78 | `if(w, u / (w + 3), u + 2000) * (x + 30)` |
| 20 | 40.06 | 70.61 | 87.30 | 2.36 | 18.35 | 31.85 | 15.91 | 51.63 | 55.35 | 27.16 | `u * (x + 30) * (x + 200) / if(w, w + 3, 1)` |
| 14 | 40.18 | 70.49 | 87.43 | 2.35 | 19.90 | 32.00 | 15.59 | 51.69 | 54.90 | 27.22 | `(u + y) * (x + 30) / (w + 1)` |
| 19 | 40.18 | 70.61 | 87.16 | 2.34 | 20.85 | 31.24 | 15.68 | 51.39 | 55.60 | 26.73 | `(u + 3000) * (x + 30) / if(w, w + 3, 1)` |
| 24 | 40.30 | 70.64 | 87.00 | 2.35 | 21.86 | 31.30 | 15.64 | 51.13 | 56.00 | 26.75 | `(u + 1500) * (x + 30) * (x + 200) / ((w + 1) * (min(w, 3) + 1))` |
| 13 | 40.33 | 70.47 | 87.66 | 2.36 | 18.30 | 32.77 | 15.92 | 52.23 | 55.18 | 28.03 | `u * v * (x + 30) * (x + 30) / ((w + 1) * (w + 1))` |
| 10 | 40.63 | 70.48 | 87.02 | 2.33 | 23.05 | 31.58 | 15.34 | 50.99 | 58.39 | 26.45 | `u * (x + 30) / ((w + 1) * (w + 1))` |
| 11 | 41.04 | 70.48 | 87.94 | 2.36 | 18.68 | 34.30 | 16.74 | 52.69 | 56.08 | 30.13 | `v * (x + 30) / (w + 1)` |
| 16 | 41.17 | 71.13 | 88.00 | 2.37 | 25.96 | 33.08 | 16.24 | 49.51 | 57.02 | 27.25 | `(x + 30) / (w + 1)` |
| 12 | 42.54 | 70.51 | 87.34 | 2.33 | 28.86 | 33.63 | 16.78 | 53.47 | 62.43 | 27.48 | `u / (w + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.10 | 60.36 | 30.88 | `u` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.63 | 37.69 | 20.86 | 53.90 | 58.67 | 40.48 | `x` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.74 | 38.87 | 21.75 | 56.61 | 60.90 | 34.99 | `v` |
| 8 | 45.21 | 71.63 | 88.47 | 2.49 | 27.37 | 39.17 | 22.73 | 56.61 | 63.07 | 35.38 | `0` |
| 3 | 45.35 | 73.44 | 87.62 | 2.34 | 39.95 | 34.67 | 17.08 | 51.25 | 74.09 | 27.70 | `0 - w` |
| 5 | 48.26 | 72.38 | 89.48 | 2.46 | 38.24 | 43.12 | 24.71 | 54.97 | 68.31 | 40.64 | `y` |
| 7 | 48.80 | 75.70 | 89.39 | 2.40 | 42.45 | 39.39 | 22.61 | 54.76 | 76.87 | 35.58 | `0 - v` |
| 6 | 53.97 | 75.82 | 90.25 | 3.36 | 42.63 | 47.76 | 39.02 | 61.31 | 73.80 | 51.77 | `0 - u` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `u * (x + 30) / if(w, w + 6, 1)` | mean 39.80; better on B, E, F, G, I | mean 39.83 | A +0.01, B -0.03, C -0.00, D +0.28, E +0.03, F +0.18, G -0.31, H -0.31, I +0.11 |
| 18 | `u * (x + 30) / ((w + 1) * (min(w, 3) + 1))` | mean 39.75; better on B, E, F, G, I | mean 39.83 | A +0.01, B -0.25, C -0.02, D +1.77, E -0.47, F -0.27, G -0.47, H +0.12, I -0.51 |
| 19 | `(u + 3000) * (x + 30) / if(w, w + 3, 1)` | mean 39.75; better on B, F, G, I | mean 40.18 | A +0.14, B -0.10, C -0.01, D +2.43, E -0.40, F -0.02, G -0.13, H +1.47, I -0.30 |
| 20 | `u * (x + 30) * (x + 200) / if(w, w + 3, 1)` | mean 39.80; better on D, E, F, H, I | mean 40.06 | A +0.14, B +0.04, C +0.01, D -0.07, E +0.20, F +0.21, G +0.12, H +1.21, I +0.13 |
| 21 | `u * (x + 30) / if(u > y * 20, w / 2 + 1, if(w, w + 3, 1))` | mean 39.90; better on A, B, E, F | mean 39.84 | A -0.03, B -0.08, C +0.00, D -0.15, E -0.24, F +0.16, G +0.21, H +0.13, I +0.06 |
| 22 | `if(w, u / (w + 3), u + 2000) * (x + 30)` | mean 39.70; better on B, F, G, I | mean 40.00 | A +0.09, B -0.08, C -0.02, D +1.66, E -0.31, F +0.09, G -0.12, H +0.41, I -0.25 |
| 23 | `u * (x + 30) / if(w, min(w, 10) + 4, 1)` | mean 39.90; better on D, H | mean 39.96 | A +0.00, B -0.00, C +0.00, D -0.15, E +0.32, F +0.43, G -0.06, H -0.22, I +0.79 |
| 24 | `(u + 1500) * (x + 30) * (x + 200) / ((w + 1) * (min(w, 3) + 1))` | mean 39.70; better on B, E, F, G, I | mean 40.30 | A +0.17, B -0.26, C -0.00, D +3.44, E -0.34, F -0.06, G -0.39, H +1.87, I -0.28 |

## Where rule 18 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.32% | 0% | 0% | u 77,950, v 77,950, w 0, x 50, y 64,148 | u 44,703, v 44,703, w 1, x 50, y 475 |
| B | 86.57% | 36% | 24% | u 12,587, v 12,587, w 0, x 140, y 11,768 | u 6,389, v 6,498, w 0, x 160, y 3,652 |
| C | 2.31% | 10% | 9% | u 13,604, v 13,604, w 0, x 94, y 12,610 | u 6,202, v 6,246, w 0, x 94, y 4,577 |
| D | 11.68% | 7% | 2% | u 2,419, v 2,492, w 0, x 603, y 1,306 | u 9,336, v 15,876, w 7, x 866, y 979 |
| E | 29.25% | 58% | 21% | u 9,442, v 9,502, w 0, x 185, y 6,984 | u 15,354, v 17,946, w 3, x 276, y 44 |
| F | 12.01% | 62% | 10% | u 12,929, v 13,624, w 0, x 573, y 5,234 | u 3,044, v 3,745, w 1, x 826, y 951 |
| G | 50.76% | 52% | 25% | u 61,552, v 61,552, w 0, x 43, y 60,128 | u 21,106, v 21,707, w 0, x 67, y 15,230 |
| H | 50.04% | 87% | 17% | u 11,558, v 11,570, w 0, x 44, y 11,376 | u 15,502, v 38,564, w 5, x 96, y 2,317 |
| I | 21.97% | 90% | 7% | u 1,684, v 1,701, w 0, x 102, y 1,348 | u 860, v 1,046, w 1, x 207, y 172 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 8,925, v 8,925, w 0, x 129, y 8,925; the loss came 153,117 steps later. Also in the draw, harmless to remove: u 7,950, v 7,950, w 0, x 137, y 7,950.
* removed: u 7,964, v 7,964, w 0, x 128, y 7,964; the loss came 9,702 steps later. Also in the draw, harmless to remove: u 351, v 351, w 0, x 146, y 351.
* removed: u 10,320, v 10,320, w 0, x 140, y 10,320; the loss came 311,682 steps later. Also in the draw, harmless to remove: u 22,220, v 22,223, w 1, x 167, y 3.
* removed: u 12,004, v 12,004, w 0, x 141, y 12,004; the loss came 362,009 steps later. Also in the draw, harmless to remove: u 2,898, v 2,898, w 0, x 143, y 2,898.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
