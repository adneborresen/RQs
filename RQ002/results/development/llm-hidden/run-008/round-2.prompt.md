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
| 16 | 39.83 | 70.39 | 87.36 | 2.34 | 18.49 | 31.81 | 15.65 | 51.68 | 53.65 | 27.12 | `u * (x + 200) / (w + 1)` |
| 14 | 39.85 | 70.51 | 87.01 | 2.33 | 20.11 | 31.21 | 15.46 | 50.99 | 54.48 | 26.55 | `u * x / (w + 0.2)` |
| 9 | 39.98 | 70.48 | 87.39 | 2.35 | 18.39 | 31.65 | 15.63 | 51.98 | 55.00 | 26.97 | `u * x / (w + 1)` |
| 15 | 40.26 | 70.52 | 87.45 | 2.35 | 19.95 | 32.03 | 15.64 | 51.83 | 55.30 | 27.29 | `(u + y) * x / (w + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 13 | 40.54 | 70.63 | 87.26 | 2.36 | 22.17 | 31.35 | 15.80 | 51.92 | 56.48 | 26.90 | `(u + 5000) * x / (w + 1)` |
| 10 | 40.59 | 70.51 | 87.02 | 2.33 | 22.90 | 31.55 | 15.29 | 51.08 | 58.21 | 26.39 | `u * x / ((w + 1) * (w + 1))` |
| 12 | 41.20 | 70.51 | 87.95 | 2.37 | 18.82 | 34.33 | 17.04 | 52.93 | 56.50 | 30.34 | `v * x / (w + 1)` |
| 11 | 42.54 | 70.51 | 87.34 | 2.33 | 28.86 | 33.65 | 16.78 | 53.48 | 62.43 | 27.47 | `u / (w + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `u` |
| 4 | 44.39 | 71.01 | 89.53 | 2.86 | 24.56 | 37.71 | 20.87 | 53.86 | 58.63 | 40.48 | `x` |
| 1 | 44.83 | 70.64 | 88.40 | 2.49 | 28.80 | 38.87 | 21.74 | 56.62 | 60.89 | 34.99 | `v` |
| 8 | 45.20 | 71.63 | 88.46 | 2.49 | 27.32 | 39.17 | 22.74 | 56.60 | 63.04 | 35.37 | `0` |
| 3 | 45.48 | 73.46 | 87.63 | 2.34 | 40.78 | 34.71 | 17.07 | 51.27 | 74.33 | 27.77 | `0 - w` |
| 5 | 48.25 | 72.37 | 89.48 | 2.45 | 38.24 | 43.11 | 24.70 | 54.96 | 68.29 | 40.65 | `y` |
| 7 | 48.74 | 75.57 | 89.37 | 2.40 | 42.33 | 39.47 | 22.64 | 54.62 | 76.56 | 35.74 | `0 - v` |
| 6 | 54.09 | 75.83 | 90.25 | 3.36 | 43.69 | 47.71 | 39.04 | 61.60 | 73.62 | 51.69 | `0 - u` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `u * x / (w + 1)` | mean 40.60; better on D, G, H, F | mean 39.98 | A -0.01, B -0.52, C +0.00, D -11.55, E -4.95, F -3.25, G -3.11, H -5.36, I -3.91 |
| 10 | `u * x / ((w + 1) * (w + 1))` | mean 40.40; better on E, F, G, I | mean 40.59 | A +0.02, B -0.89, C -0.02, D -7.04, E -5.05, F -3.59, G -4.02, H -2.15, I -4.49 |
| 11 | `u / (w + 1)` | mean 42.30; better on E, F, G, I | mean 42.54 | A +0.02, B -0.57, C -0.02, D -1.08, E -2.95, F -2.10, G -1.62, H +2.07, I -3.41 |
| 12 | `v * x / (w + 1)` | mean 41.00; better on D, E, G, H | mean 41.20 | A -0.12, B -0.45, C -0.12, D -9.98, E -4.54, F -4.70, G -3.69, H -4.39, I -4.65 |
| 13 | `(u + 5000) * x / (w + 1)` | mean 40.70; better on B, E, G, H | mean 40.54 | A +0.14, B -0.65, C +0.00, D -7.78, E -5.25, F -3.08, G -3.18, H -3.88, I -3.98 |
| 14 | `u * x / (w + 0.2)` | mean 40.30; better on E, F, G, I | mean 39.85 | A +0.02, B -0.90, C -0.02, D -9.83, E -5.39, F -3.42, G -4.11, H -5.89, I -4.33 |
| 15 | `(u + y) * x / (w + 1)` | mean 40.80; better on D, F, G, H | mean 40.26 | A +0.03, B -0.46, C -0.00, D -9.99, E -4.57, F -3.24, G -3.27, H -5.06, I -3.59 |
| 16 | `u * (x + 200) / (w + 1)` | mean 40.80; better on D, F, H, I | mean 39.83 | A -0.10, B -0.55, C -0.01, D -11.45, E -4.79, F -3.23, G -3.42, H -6.71, I -3.76 |

## Where rule 16 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | u 109,221, v 109,221, w 0, x 50, y 81,372 | u 51,694, v 53,388, w 0, x 50, y 5,229 |
| B | 86.91% | 36% | 25% | u 15,422, v 15,425, w 0, x 139, y 14,426 | u 6,655, v 6,752, w 0, x 159, y 5,089 |
| C | 2.32% | 10% | 9% | u 15,146, v 15,164, w 0, x 94, y 14,033 | u 6,344, v 6,404, w 0, x 94, y 5,558 |
| D | 11.30% | 4% | 1% | u 8,129, v 8,635, w 0, x 700, y 4,888 | u 9,180, v 16,194, w 7, x 992, y 984 |
| E | 29.85% | 59% | 23% | u 11,760, v 11,897, w 0, x 190, y 9,264 | u 6,427, v 6,964, w 1, x 310, y 136 |
| F | 12.35% | 63% | 14% | u 13,678, v 14,678, w 0, x 578, y 5,944 | u 2,906, v 3,331, w 0, x 862, y 1,196 |
| G | 51.20% | 52% | 27% | u 55,862, v 55,924, w 0, x 43, y 54,888 | u 21,616, v 21,931, w 0, x 111, y 18,076 |
| H | 49.16% | 87% | 16% | u 12,680, v 12,696, w 0, x 44, y 12,346 | u 7,846, v 10,736, w 2, x 95, y 2,852 |
| I | 22.51% | 90% | 8% | u 1,934, v 1,954, w 0, x 102, y 1,619 | u 694, v 785, w 0, x 241, y 284 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 17,834, v 17,834, w 0, x 92, y 17,834; the loss came 314,949 steps later. Also in the draw, harmless to remove: u 3,948, v 3,948, w 0, x 133, y 3,948.
* removed: u 14,143, v 14,143, w 0, x 155, y 14,143; the loss came 597,913 steps later. Also in the draw, harmless to remove: u 1,938, v 1,938, w 0, x 159, y 1,938.
* removed: u 27,023, v 36,144, w 1, x 131, y 9,121; the loss came 9,469 steps later. Also in the draw, harmless to remove: u 1,734, v 1,734, w 0, x 141, y 1,734.
* removed: u 15,069, v 15,069, w 0, x 80, y 15,069; the loss came 318,883 steps later. Also in the draw, harmless to remove: u 848, v 858, w 1, x 135, y 10.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
