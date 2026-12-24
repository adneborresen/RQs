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
| 30 | 39.65 | 70.40 | 87.18 | 2.33 | 19.11 | 30.80 | 15.53 | 51.45 | 53.33 | 26.70 | `u * u * (x + 150) / (v * min(w + 1, 12))` |
| 32 | 39.69 | 70.42 | 87.21 | 2.34 | 18.62 | 31.75 | 15.87 | 51.40 | 52.74 | 26.89 | `(u + 300) * (x + 300) / (1 + w * 20 / (w + 8))` |
| 28 | 39.77 | 70.42 | 87.23 | 2.34 | 18.63 | 31.69 | 15.70 | 51.46 | 53.46 | 27.00 | `u * (x + 150) / (w + min(w, 2) + 1)` |
| 26 | 39.78 | 70.45 | 87.35 | 2.34 | 18.62 | 31.55 | 15.45 | 51.67 | 54.02 | 26.53 | `(u + 300) * (x + 150) / (w + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 27 | 39.78 | 70.41 | 87.33 | 2.34 | 18.28 | 31.72 | 15.62 | 51.54 | 53.71 | 27.09 | `u * max(x, 200) / (w + 1)` |
| 25 | 39.80 | 70.41 | 87.23 | 2.35 | 18.27 | 31.88 | 15.94 | 51.47 | 53.15 | 27.53 | `u * (x + 150) / (1 + w * 20 / (w + 8))` |
| 21 | 39.84 | 70.41 | 87.37 | 2.34 | 18.47 | 31.76 | 15.61 | 51.71 | 53.81 | 27.06 | `u * (x + 150) / (w + 1)` |
| 31 | 39.88 | 70.56 | 87.37 | 2.35 | 18.07 | 31.68 | 15.45 | 51.61 | 54.85 | 27.01 | `u * (x * x / 300 + x + 300) / (w + 1)` |
| 13 | 39.89 | 70.37 | 87.35 | 2.33 | 18.88 | 32.06 | 15.83 | 51.69 | 53.30 | 27.20 | `u * (x + 500) / (w + 1)` |
| 9 | 39.91 | 70.46 | 87.38 | 2.35 | 18.36 | 31.67 | 15.53 | 51.83 | 54.58 | 27.00 | `u * (x + 30) / (w + 1)` |
| 20 | 39.92 | 70.36 | 87.38 | 2.34 | 18.36 | 32.35 | 16.09 | 51.75 | 52.79 | 27.83 | `u * (x + 500) / min(w + 1, 12)` |
| 22 | 39.92 | 70.38 | 87.15 | 2.33 | 19.97 | 31.85 | 15.90 | 51.41 | 52.84 | 27.45 | `u * (x + 500) / min(w * w + 1, 20)` |
| 29 | 39.93 | 70.40 | 87.62 | 2.35 | 18.15 | 32.06 | 15.81 | 52.15 | 53.65 | 27.14 | `u * (x + 150) / (1 + w * 30000 / (u + 30000))` |
| 24 | 39.94 | 70.37 | 87.16 | 2.33 | 20.05 | 31.32 | 15.73 | 51.45 | 54.17 | 26.85 | `u * u * (x + 500) / (v * (w + 1))` |
| 17 | 39.95 | 70.35 | 87.60 | 2.35 | 18.25 | 32.01 | 15.89 | 52.07 | 53.56 | 27.44 | `u * (x + 500) / (1 + w * (v - u) / v)` |
| 23 | 40.09 | 70.50 | 87.28 | 2.33 | 20.97 | 31.44 | 15.63 | 51.55 | 54.51 | 26.61 | `(u + 2000) * (x + 500) / (w + 1)` |
| 19 | 40.15 | 70.35 | 87.46 | 2.36 | 18.29 | 33.02 | 16.40 | 52.16 | 53.19 | 28.12 | `u * (x + 500) / (1 + w * min(1, y * 4 / u))` |
| 15 | 40.18 | 70.49 | 87.44 | 2.35 | 19.92 | 32.00 | 15.59 | 51.67 | 54.89 | 27.25 | `(u + y) * (x + 30) / (w + 1)` |
| 14 | 40.27 | 70.45 | 87.53 | 2.36 | 17.27 | 32.73 | 16.39 | 52.20 | 54.61 | 28.85 | `u * (x + 30) / min(w + 1, 4)` |
| 12 | 40.54 | 70.36 | 87.63 | 2.35 | 19.87 | 33.18 | 16.20 | 52.25 | 55.04 | 28.02 | `u * v * (x + 30) / ((w + 1) * (w + 1))` |
| 16 | 40.81 | 70.47 | 87.15 | 2.33 | 23.43 | 31.65 | 15.27 | 51.37 | 59.05 | 26.53 | `u * (x + 30) / (w * w + 1)` |
| 18 | 40.97 | 70.35 | 87.35 | 2.34 | 22.78 | 31.63 | 15.67 | 51.71 | 59.95 | 26.93 | `u * (x + 500) / (1 + w * w * (v - u) / v)` |
| 10 | 41.05 | 70.48 | 87.94 | 2.36 | 18.72 | 34.30 | 16.73 | 52.70 | 56.05 | 30.13 | `v * (x + 30) / (w + 1)` |
| 11 | 42.54 | 70.51 | 87.34 | 2.33 | 28.89 | 33.63 | 16.77 | 53.48 | 62.44 | 27.50 | `u / (w + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.59 | 18.88 | 55.10 | 60.34 | 30.88 | `u` |
| 4 | 44.40 | 71.01 | 89.52 | 2.86 | 24.63 | 37.68 | 20.89 | 53.90 | 58.70 | 40.46 | `x` |
| 1 | 44.82 | 70.63 | 88.40 | 2.49 | 28.70 | 38.88 | 21.75 | 56.62 | 60.89 | 35.00 | `v` |
| 8 | 45.20 | 71.63 | 88.46 | 2.49 | 27.28 | 39.21 | 22.73 | 56.61 | 63.06 | 35.35 | `0` |
| 3 | 45.34 | 73.44 | 87.62 | 2.34 | 39.74 | 34.69 | 17.09 | 51.27 | 74.15 | 27.70 | `0 - w` |
| 5 | 48.25 | 72.37 | 89.49 | 2.46 | 38.18 | 43.09 | 24.75 | 54.97 | 68.25 | 40.66 | `y` |
| 7 | 48.67 | 75.62 | 89.38 | 2.41 | 42.03 | 39.39 | 22.64 | 54.51 | 76.66 | 35.41 | `0 - v` |
| 6 | 54.07 | 75.71 | 90.25 | 3.35 | 43.05 | 47.64 | 39.40 | 61.46 | 74.04 | 51.72 | `0 - u` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `u * (x + 150) / (1 + w * 20 / (w + 8))` | mean 39.78; better on H, D, B, G | mean 39.80 | A +0.01, B -0.14, C +0.00, D -0.20, E +0.12, F +0.32, G -0.24, H -0.66, I +0.47 |
| 26 | `(u + 300) * (x + 150) / (w + 1)` | mean 39.82; better on E, I, G | mean 39.78 | A +0.04, B -0.02, C -0.00, D +0.15, E -0.21, F -0.16, G -0.04, H +0.21, I -0.53 |
| 27 | `u * max(x, 200) / (w + 1)` | mean 39.86; better on H, F, D | mean 39.78 | A +0.00, B -0.04, C -0.00, D -0.19, E -0.05, F +0.00, G -0.16, H -0.10, I +0.03 |
| 28 | `u * (x + 150) / (w + min(w, 2) + 1)` | mean 39.83; better on B, G, E | mean 39.77 | A +0.01, B -0.14, C -0.00, D +0.16, E -0.07, F +0.09, G -0.24, H -0.35, I -0.06 |
| 29 | `u * (x + 150) / (1 + w * 30000 / (u + 30000))` | mean 39.81; better on H, D | mean 39.93 | A -0.01, B +0.25, C +0.00, D -0.32, E +0.30, F +0.20, G +0.44, H -0.16, I +0.08 |
| 30 | `u * u * (x + 150) / (v * min(w + 1, 12))` | mean 39.87; better on E, B, G | mean 39.65 | A -0.01, B -0.19, C -0.01, D +0.64, E -0.96, F -0.08, G -0.25, H -0.48, I -0.36 |
| 31 | `u * (x * x / 300 + x + 300) / (w + 1)` | mean 39.95; better on F, E, H | mean 39.88 | A +0.15, B +0.00, C +0.01, D -0.40, E -0.08, F -0.16, G -0.09, H +1.04, I -0.05 |
| 32 | `(u + 300) * (x + 300) / (1 + w * 20 / (w + 8))` | mean 39.77; better on H, B, G, I | mean 39.69 | A +0.02, B -0.16, C -0.01, D +0.15, E -0.01, F +0.25, G -0.30, H -1.07, I -0.17 |

## Where rule 30 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | u 111,010, v 111,010, w 0, x 50, y 79,478 | u 50,136, v 50,136, w 0, x 86, y 6,978 |
| B | 86.68% | 36% | 25% | u 14,382, v 14,382, w 0, x 140, y 13,582 | u 6,304, v 6,396, w 0, x 160, y 4,702 |
| C | 2.31% | 10% | 9% | u 14,496, v 14,496, w 0, x 94, y 13,482 | u 6,340, v 6,408, w 0, x 94, y 5,310 |
| D | 11.23% | 3% | 1% | u 7,190, v 7,330, w 0, x 700, y 4,546 | u 8,576, v 14,692, w 6, x 1,051, y 1,014 |
| E | 28.77% | 57% | 19% | u 11,632, v 11,684, w 0, x 191, y 9,073 | u 3,980, v 4,304, w 1, x 323, y 406 |
| F | 12.11% | 62% | 12% | u 12,358, v 12,955, w 0, x 583, y 5,620 | u 2,763, v 3,222, w 0, x 850, y 1,128 |
| G | 51.06% | 52% | 26% | u 54,660, v 54,692, w 0, x 43, y 53,492 | u 21,002, v 21,498, w 0, x 110, y 17,456 |
| H | 48.91% | 87% | 16% | u 10,782, v 10,806, w 0, x 44, y 10,482 | u 6,822, v 9,604, w 2, x 96, y 2,810 |
| I | 22.15% | 90% | 7% | u 1,748, v 1,766, w 0, x 102, y 1,424 | u 617, v 709, w 0, x 241, y 266 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 23,044, v 23,044, w 0, x 169, y 23,044; the loss came 140,389 steps later. Also in the draw, harmless to remove: u 3,997, v 3,997, w 0, x 169, y 3,997.
* removed: u 18,277, v 18,277, w 0, x 95, y 18,277; the loss came 317,169 steps later. Also in the draw, harmless to remove: u 9,652, v 9,652, w 0, x 162, y 9,652.
* removed: u 12,607, v 12,607, w 0, x 139, y 12,607; the loss came 239,869 steps later. Also in the draw, harmless to remove: u 15,706, v 16,289, w 1, x 139, y 583.
* removed: u 13,950, v 13,950, w 0, x 171, y 13,950; the loss came 334,422 steps later. Also in the draw, harmless to remove: u 8, v 15, w 1, x 182, y 7.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
