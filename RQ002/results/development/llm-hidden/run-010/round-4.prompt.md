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
| 31 | 39.72 | 70.44 | 87.08 | 2.34 | 19.22 | 31.34 | 15.65 | 51.17 | 53.34 | 26.95 | `u * (x + 100) * (if(w, 1 / w, 4) + 0.06)` |
| 28 | 39.74 | 70.41 | 87.11 | 2.34 | 18.88 | 31.20 | 15.64 | 51.53 | 53.76 | 26.80 | `u * (x + 100) / (w + 0.4) * (1 + min(u / y, 40) / 20)` |
| 21 | 39.76 | 70.42 | 87.07 | 2.34 | 19.19 | 31.18 | 15.62 | 51.42 | 53.78 | 26.80 | `u * (x + 100) / (w + 0.4) * (1 + (u > 20 * y))` |
| 29 | 39.77 | 70.39 | 87.12 | 2.33 | 19.18 | 31.76 | 15.64 | 51.26 | 53.31 | 26.98 | `u * (x + 100) / (w + min(0.3 + x / 1000, 1))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 22 | 39.78 | 70.41 | 87.03 | 2.33 | 19.74 | 31.55 | 15.88 | 51.09 | 52.77 | 27.20 | `u * (x + 300) * if(w, 1 / min(w, 8), 4)` |
| 18 | 39.78 | 70.44 | 87.05 | 2.33 | 19.79 | 31.32 | 15.54 | 51.07 | 53.86 | 26.65 | `u * (x + 100) / (w + 0.3)` |
| 30 | 39.79 | 70.57 | 86.99 | 2.34 | 19.51 | 31.12 | 15.53 | 50.88 | 54.41 | 26.74 | `u * (x + 300) * (x + 300) * if(w, 1 / min(w, 16), 5)` |
| 23 | 39.80 | 70.56 | 87.00 | 2.33 | 19.78 | 31.17 | 15.38 | 50.87 | 54.55 | 26.52 | `u * (x + 300) * (x + 300) * if(w, 1 / w, 5)` |
| 26 | 39.80 | 70.41 | 87.10 | 2.35 | 18.78 | 31.28 | 15.87 | 51.56 | 53.64 | 27.20 | `u * (x + 100) / (min(w, 20) + 0.4) * (1 + 2 * (u > 10 * y))` |
| 19 | 39.81 | 70.40 | 87.35 | 2.35 | 18.75 | 31.05 | 15.50 | 51.80 | 54.24 | 26.86 | `u * (x + 100) / (w * (v - u) / v + 0.4)` |
| 25 | 39.81 | 70.42 | 87.10 | 2.35 | 18.70 | 31.44 | 15.95 | 51.49 | 53.43 | 27.43 | `u * (x + 100) / (min(w, 8) + 0.4) * (1 + (u > 20 * y))` |
| 20 | 39.83 | 70.43 | 87.01 | 2.33 | 19.66 | 31.31 | 15.58 | 51.36 | 54.00 | 26.78 | `u * (x + 100) / (max(w - (y < 100), 0) + 0.4)` |
| 16 | 39.83 | 70.49 | 87.01 | 2.33 | 20.20 | 31.20 | 15.45 | 50.98 | 54.30 | 26.53 | `u * (x + 28) * if(w, 1 / w, 5)` |
| 10 | 39.85 | 70.38 | 87.36 | 2.34 | 18.64 | 31.89 | 15.72 | 51.69 | 53.48 | 27.11 | `u * (x + 300) / (w + 1)` |
| 17 | 39.88 | 70.40 | 87.08 | 2.33 | 20.14 | 31.53 | 15.63 | 51.22 | 53.77 | 26.79 | `u * (x + 300) * if(w, 1 / w, 3)` |
| 24 | 39.89 | 70.46 | 87.08 | 2.33 | 20.51 | 31.34 | 15.61 | 51.16 | 54.01 | 26.54 | `(u + 500) * (x + 300) / (w + 0.4)` |
| 27 | 39.91 | 70.42 | 87.14 | 2.35 | 19.02 | 31.59 | 15.97 | 51.56 | 53.67 | 27.47 | `u * (x + 100) * (if(w, 1 / w, 3) + (u > 20 * y) / 2)` |
| 9 | 39.92 | 70.46 | 87.38 | 2.35 | 18.39 | 31.66 | 15.55 | 51.83 | 54.61 | 27.01 | `u * (x + 28) / (w + 1)` |
| 32 | 39.93 | 70.43 | 87.07 | 2.35 | 19.07 | 31.68 | 16.14 | 51.45 | 53.54 | 27.62 | `u * (x + 100) / (if(u > 20 * y, min(w, 2) / 2, w) + 0.3)` |
| 15 | 40.17 | 70.49 | 87.42 | 2.35 | 19.89 | 32.01 | 15.58 | 51.69 | 54.86 | 27.26 | `(u + y) * (x + 32) / (w + 1)` |
| 11 | 40.61 | 70.49 | 87.02 | 2.33 | 22.93 | 31.58 | 15.34 | 51.01 | 58.34 | 26.45 | `u * (x + 28) / ((w + 1) * (w + 1))` |
| 14 | 41.04 | 70.35 | 87.99 | 2.36 | 18.61 | 34.47 | 17.23 | 52.97 | 54.99 | 30.40 | `u * v * (x + 32) / (w + 1)` |
| 13 | 41.07 | 70.49 | 87.94 | 2.36 | 18.70 | 34.31 | 16.79 | 52.74 | 56.13 | 30.15 | `v * (x + 24) / (w + 1)` |
| 12 | 42.55 | 70.51 | 87.34 | 2.33 | 28.93 | 33.60 | 16.79 | 53.49 | 62.47 | 27.48 | `u / (w + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.10 | 60.36 | 30.89 | `u` |
| 4 | 44.41 | 71.01 | 89.52 | 2.86 | 24.68 | 37.71 | 20.88 | 53.87 | 58.68 | 40.52 | `x` |
| 1 | 44.83 | 70.64 | 88.41 | 2.49 | 28.78 | 38.87 | 21.75 | 56.63 | 60.90 | 34.99 | `v` |
| 8 | 45.21 | 71.62 | 88.47 | 2.49 | 27.38 | 39.20 | 22.74 | 56.60 | 63.07 | 35.35 | `0` |
| 3 | 45.36 | 73.42 | 87.63 | 2.34 | 39.87 | 34.69 | 17.06 | 51.25 | 74.27 | 27.72 | `0 - w` |
| 5 | 48.26 | 72.37 | 89.49 | 2.45 | 38.21 | 43.09 | 24.78 | 54.96 | 68.31 | 40.66 | `y` |
| 7 | 48.80 | 75.66 | 89.38 | 2.42 | 42.41 | 39.36 | 22.64 | 54.59 | 76.89 | 35.81 | `0 - v` |
| 6 | 53.99 | 75.74 | 90.25 | 3.35 | 43.06 | 47.69 | 39.08 | 61.41 | 73.84 | 51.45 | `0 - u` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `u * (x + 100) / (min(w, 8) + 0.4) * (1 + (u > 20 * y))` | mean 39.68; better on H, D | mean 39.81 | A -0.00, B +0.03, C +0.01, D -0.49, E +0.26, F +0.33, G +0.08, H -0.36, I +0.64 |
| 26 | `u * (x + 100) / (min(w, 20) + 0.4) * (1 + 2 * (u > 10 * y))` | mean 39.70; better on H, D, G | mean 39.80 | A -0.01, B +0.02, C +0.01, D -0.41, E +0.10, F +0.25, G +0.14, H -0.14, I +0.40 |
| 27 | `u * (x + 100) * (if(w, 1 / w, 3) + (u > 20 * y) / 2)` | mean 39.70; better on H, D | mean 39.91 | A -0.00, B +0.07, C +0.01, D -0.18, E +0.41, F +0.35, G +0.15, H -0.11, I +0.68 |
| 28 | `u * (x + 100) / (w + 0.4) * (1 + min(u / y, 40) / 20)` | mean 39.72; better on D, H, B | mean 39.74 | A -0.01, B +0.04, C +0.01, D -0.32, E +0.02, F +0.02, G +0.12, H -0.03, I +0.00 |
| 29 | `u * (x + 100) / (w + min(0.3 + x / 1000, 1))` | mean 39.72; better on D | mean 39.77 | A -0.06, B +0.07, C -0.00, D -0.62, E +0.43, F +0.10, G +0.19, H -0.55, I +0.32 |
| 30 | `u * (x + 300) * (x + 300) * if(w, 1 / min(w, 16), 5)` | mean 39.72; better on H, D | mean 39.79 | A +0.00, B -0.01, C +0.01, D -0.27, E -0.05, F +0.14, G +0.01, H -0.14, I +0.21 |
| 31 | `u * (x + 100) * (if(w, 1 / w, 4) + 0.06)` | mean 39.72; better on I, F, E | mean 39.72 | A +0.03, B +0.04, C +0.00, D -0.52, E -0.21, F -0.24, G +0.07, H +0.56, I -0.24 |
| 32 | `u * (x + 100) / (if(u > 20 * y, min(w, 2) / 2, w) + 0.3)` | mean 39.71; better on D, H, B | mean 39.93 | A +0.01, B -0.00, C +0.01, D -0.12, E +0.50, F +0.52, G +0.03, H -0.24, I +0.82 |

## Where rule 31 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.31% | 0% | 0% | u 78,328, v 78,328, w 0, x 50, y 65,460 | u 39,364, v 39,364, w 1, x 50, y 1,294 |
| B | 86.60% | 36% | 25% | u 13,255, v 13,255, w 0, x 140, y 12,476 | u 6,558, v 6,692, w 0, x 160, y 3,972 |
| C | 2.31% | 10% | 9% | u 13,578, v 13,578, w 0, x 94, y 12,732 | u 5,966, v 6,054, w 0, x 94, y 4,601 |
| D | 11.43% | 5% | 1% | u 4,552, v 4,628, w 0, x 695, y 3,048 | u 8,459, v 15,158, w 6, x 905, y 991 |
| E | 29.29% | 58% | 20% | u 10,496, v 10,514, w 0, x 187, y 7,908 | u 7,040, v 7,850, w 2, x 290, y 71 |
| F | 12.22% | 62% | 12% | u 13,811, v 14,533, w 0, x 578, y 5,071 | u 3,126, v 3,812, w 1, x 826, y 932 |
| G | 50.84% | 52% | 26% | u 55,046, v 55,046, w 0, x 43, y 53,744 | u 21,712, v 22,130, w 0, x 112, y 15,327 |
| H | 49.04% | 87% | 16% | u 11,530, v 11,537, w 0, x 44, y 11,228 | u 9,802, v 17,220, w 3, x 110, y 2,500 |
| I | 22.36% | 90% | 8% | u 1,714, v 1,722, w 0, x 102, y 1,358 | u 866, v 1,037, w 1, x 239, y 195 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 16,960, v 16,960, w 0, x 76, y 16,960; the loss came 225,876 steps later. Also in the draw, harmless to remove: u 1,355, v 1,355, w 0, x 138, y 1,355.
* removed: u 39,284, v 39,285, w 1, x 129, y 1; the loss came 302,880 steps later. Also in the draw, harmless to remove: u 14,855, v 14,867, w 1, x 178, y 12.
* removed: u 8,411, v 8,411, w 0, x 136, y 8,411; the loss came 867,200 steps later. Also in the draw, harmless to remove: u 407, v 407, w 0, x 142, y 407.
* removed: u 18,787, v 18,787, w 0, x 145, y 18,787; the loss came 317,739 steps later. Also in the draw, harmless to remove: u 13,030, v 13,030, w 0, x 158, y 13,030.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
