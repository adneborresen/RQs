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
| 17 | 39.82 | 70.42 | 87.04 | 2.33 | 20.02 | 31.44 | 15.63 | 51.06 | 53.70 | 26.72 | `u * (x + 200) / (w + 0.3)` |
| 20 | 39.82 | 70.38 | 87.35 | 2.34 | 18.92 | 31.15 | 15.57 | 51.77 | 54.00 | 26.91 | `u * (x + 200) / (w * (v - u) / v + 0.4)` |
| 23 | 39.83 | 70.40 | 87.37 | 2.34 | 18.42 | 31.77 | 15.60 | 51.71 | 53.81 | 27.04 | `u * (x + 150) / (w + 1)` |
| 18 | 39.84 | 70.43 | 86.98 | 2.33 | 20.49 | 31.33 | 15.60 | 50.99 | 53.77 | 26.68 | `u * (x + 200) / ((w + 1) * min(w + 1, 4))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 21 | 39.89 | 70.41 | 87.02 | 2.33 | 20.37 | 30.93 | 15.59 | 51.16 | 54.54 | 26.62 | `u * u * (x + 200) / (v * (w + 0.5))` |
| 12 | 39.89 | 70.37 | 87.36 | 2.33 | 18.83 | 32.08 | 15.83 | 51.68 | 53.34 | 27.20 | `u * (x + 500) / (w + 1)` |
| 22 | 39.89 | 70.38 | 87.49 | 2.36 | 18.00 | 31.92 | 15.87 | 52.01 | 53.68 | 27.34 | `u * (x + 200) * (min(u / y, 8) + 1) / (w + 0.5)` |
| 9 | 39.91 | 70.46 | 87.38 | 2.35 | 18.41 | 31.66 | 15.55 | 51.85 | 54.57 | 26.98 | `u * (x + 30) / (w + 1)` |
| 15 | 40.06 | 70.47 | 87.36 | 2.35 | 19.54 | 31.71 | 15.49 | 51.71 | 54.81 | 27.08 | `(u + v / (w + 1)) * (x + 30) / (w + 1)` |
| 19 | 40.17 | 70.57 | 87.25 | 2.33 | 21.41 | 31.24 | 15.47 | 51.50 | 55.26 | 26.52 | `(u + 3000) * (x + 200) / (w + 1)` |
| 14 | 40.18 | 70.49 | 87.43 | 2.35 | 19.94 | 31.99 | 15.59 | 51.69 | 54.87 | 27.26 | `(u + y) * (x + 30) / (w + 1)` |
| 24 | 40.19 | 70.59 | 87.04 | 2.33 | 21.95 | 31.45 | 15.20 | 51.04 | 55.73 | 26.40 | `u * (x + 30) * (x + 500) / ((w + 1) * (w + 1))` |
| 11 | 40.62 | 70.49 | 87.01 | 2.33 | 23.03 | 31.59 | 15.35 | 51.00 | 58.35 | 26.47 | `u * (x + 30) / ((w + 1) * (w + 1))` |
| 10 | 41.05 | 70.48 | 87.94 | 2.36 | 18.70 | 34.31 | 16.74 | 52.72 | 56.08 | 30.13 | `v * (x + 30) / (w + 1)` |
| 16 | 41.18 | 71.13 | 88.00 | 2.36 | 25.86 | 33.07 | 16.27 | 49.50 | 57.04 | 27.39 | `(x + 30) / (w + 1)` |
| 13 | 42.54 | 70.51 | 87.35 | 2.33 | 28.83 | 33.61 | 16.79 | 53.49 | 62.45 | 27.48 | `u / (w + 1)` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.10 | 60.36 | 30.88 | `u` |
| 4 | 44.40 | 71.01 | 89.53 | 2.85 | 24.58 | 37.70 | 20.86 | 53.90 | 58.68 | 40.49 | `x` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.71 | 38.86 | 21.75 | 56.63 | 60.88 | 34.99 | `v` |
| 8 | 45.21 | 71.62 | 88.46 | 2.49 | 27.36 | 39.19 | 22.74 | 56.62 | 63.05 | 35.38 | `0` |
| 3 | 45.36 | 73.44 | 87.61 | 2.34 | 39.75 | 34.72 | 17.06 | 51.24 | 74.34 | 27.72 | `0 - w` |
| 5 | 48.27 | 72.37 | 89.48 | 2.46 | 38.31 | 43.10 | 24.75 | 54.97 | 68.31 | 40.65 | `y` |
| 7 | 48.75 | 75.66 | 89.38 | 2.39 | 42.43 | 39.26 | 22.61 | 54.62 | 76.70 | 35.66 | `0 - v` |
| 6 | 54.05 | 75.78 | 90.25 | 3.35 | 43.20 | 47.69 | 39.03 | 61.32 | 73.84 | 51.98 | `0 - u` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `u * (x + 200) / (w + 0.3)` | mean 39.70; better on E, F, I, G, B | mean 39.82 | A +0.06, B -0.31, C -0.00, D +1.19, E -0.64, F -0.20, G -0.63, H +0.36, I -0.48 |
| 18 | `u * (x + 200) / ((w + 1) * min(w + 1, 4))` | mean 39.80; better on G, I, E, F, B | mean 39.84 | A +0.07, B -0.37, C -0.01, D +1.66, E -0.76, F -0.24, G -0.69, H +0.43, I -0.52 |
| 19 | `(u + 3000) * (x + 200) / (w + 1)` | mean 39.90; better on G, B, I | mean 40.17 | A +0.20, B -0.10, C -0.00, D +2.58, E -0.84, F -0.37, G -0.18, H +1.92, I -0.68 |
| 20 | `u * (x + 200) / (w * (v - u) / v + 0.4)` | mean 39.80; better on H, E, F, I | mean 39.82 | A +0.01, B -0.01, C +0.01, D +0.09, E -0.93, F -0.27, G +0.09, H +0.66, I -0.29 |
| 21 | `u * u * (x + 200) / (v * (w + 0.5))` | mean 39.95; better on E, G, I, F | mean 39.89 | A +0.04, B -0.33, C -0.00, D +1.54, E -1.15, F -0.25, G -0.52, H +1.20, I -0.58 |
| 22 | `u * (x + 200) * (min(u / y, 8) + 1) / (w + 0.5)` | mean 39.95; better on H, D, E | mean 39.89 | A +0.01, B +0.13, C +0.02, D -0.83, E -0.16, F +0.03, G +0.33, H +0.34, I +0.15 |
| 23 | `u * (x + 150) / (w + 1)` | mean 39.80; better on D, E, F, I | mean 39.83 | A +0.04, B +0.01, C +0.01, D -0.41, E -0.31, F -0.23, G +0.03, H +0.47, I -0.16 |
| 24 | `u * (x + 30) * (x + 500) / ((w + 1) * (w + 1))` | mean 40.20; better on G, B, I, E | mean 40.19 | A +0.14, B -0.35, C -0.02, D +3.54, E -0.21, F -0.35, G -0.81, H +1.16, I -0.58 |

## Where rule 17 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 67,021, v 67,021, w 0, x 50, y 55,318 | u 46,319, v 48,059, w 1, x 50, y 810 |
| B | 86.55% | 36% | 25% | u 12,552, v 12,552, w 0, x 140, y 11,877 | u 6,837, v 6,996, w 0, x 160, y 3,688 |
| C | 2.31% | 10% | 9% | u 13,174, v 13,174, w 0, x 94, y 12,258 | u 5,894, v 5,934, w 0, x 94, y 4,286 |
| D | 11.50% | 5% | 1% | u 3,360, v 3,461, w 0, x 681, y 2,188 | u 10,025, v 16,846, w 7, x 887, y 979 |
| E | 29.48% | 58% | 23% | u 8,556, v 8,586, w 0, x 184, y 6,357 | u 12,593, v 14,281, w 2, x 290, y 49 |
| F | 12.20% | 62% | 12% | u 11,402, v 11,766, w 0, x 566, y 4,919 | u 3,224, v 3,859, w 1, x 826, y 872 |
| G | 50.73% | 52% | 27% | u 50,301, v 50,301, w 0, x 43, y 49,410 | u 22,810, v 23,498, w 0, x 118, y 15,215 |
| H | 49.17% | 87% | 17% | u 7,676, v 7,690, w 0, x 44, y 7,394 | u 12,012, v 30,160, w 6, x 152, y 1,788 |
| I | 22.19% | 90% | 8% | u 1,464, v 1,470, w 0, x 102, y 1,174 | u 766, v 906, w 1, x 242, y 189 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 11,183, v 11,183, w 0, x 146, y 11,183; the loss came 156,405 steps later. Also in the draw, harmless to remove: u 156, v 156, w 0, x 156, y 156.
* removed: u 12,874, v 12,874, w 0, x 152, y 12,874; the loss came 15,008 steps later. Also in the draw, harmless to remove: u 9,554, v 9,554, w 0, x 159, y 9,554.
* removed: u 12,273, v 12,273, w 0, x 134, y 12,273; the loss came 322,017 steps later. Also in the draw, harmless to remove: u 24,146, v 24,147, w 1, x 150, y 1.
* removed: u 39,847, v 39,904, w 1, x 96, y 57; the loss came 333,339 steps later. Also in the draw, harmless to remove: u 2,972, v 2,972, w 0, x 170, y 2,972.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
