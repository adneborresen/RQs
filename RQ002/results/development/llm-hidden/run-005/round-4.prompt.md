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
| 32 | 39.75 | 70.43 | 87.12 | 2.33 | 19.33 | 31.60 | 15.82 | 51.02 | 53.22 | 26.89 | `u * (x + 200) / (w + if(w, 2, 0.5))` |
| 30 | 39.76 | 70.39 | 87.17 | 2.34 | 19.01 | 31.42 | 15.66 | 51.49 | 53.47 | 26.91 | `u * (x + 200) * (min(u / y, 8) + 4) / (w + 0.3)` |
| 26 | 39.80 | 70.41 | 87.09 | 2.34 | 19.28 | 31.82 | 16.03 | 51.15 | 52.63 | 27.45 | `u * (x + 300) / (min(w, 6) + 0.3)` |
| 17 | 39.82 | 70.42 | 87.04 | 2.33 | 20.02 | 31.44 | 15.63 | 51.06 | 53.70 | 26.72 | `u * (x + 200) / (w + 0.3)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 20 | 39.82 | 70.38 | 87.35 | 2.34 | 18.92 | 31.15 | 15.57 | 51.77 | 54.00 | 26.91 | `u * (x + 200) / (w * (v - u) / v + 0.4)` |
| 23 | 39.83 | 70.40 | 87.37 | 2.34 | 18.42 | 31.77 | 15.60 | 51.71 | 53.81 | 27.04 | `u * (x + 150) / (w + 1)` |
| 31 | 39.83 | 70.39 | 87.15 | 2.33 | 19.53 | 31.65 | 15.68 | 51.32 | 53.53 | 26.88 | `u * (x + 300) / (w + 0.5)` |
| 18 | 39.84 | 70.43 | 86.98 | 2.33 | 20.49 | 31.33 | 15.60 | 50.99 | 53.77 | 26.68 | `u * (x + 200) / ((w + 1) * min(w + 1, 4))` |
| 29 | 39.85 | 70.47 | 87.03 | 2.33 | 20.25 | 31.74 | 15.57 | 50.45 | 54.06 | 26.72 | `u / (u + 100000) * (x + 200) / (w + 0.3)` |
| 21 | 39.89 | 70.41 | 87.02 | 2.33 | 20.37 | 30.93 | 15.59 | 51.16 | 54.54 | 26.62 | `u * u * (x + 200) / (v * (w + 0.5))` |
| 27 | 39.89 | 70.36 | 87.25 | 2.34 | 19.55 | 31.24 | 15.68 | 51.66 | 54.01 | 26.91 | `u * (x + 400) / (w * (v - u) / v + 0.3)` |
| 12 | 39.89 | 70.37 | 87.36 | 2.33 | 18.83 | 32.08 | 15.83 | 51.68 | 53.34 | 27.20 | `u * (x + 500) / (w + 1)` |
| 25 | 39.89 | 70.40 | 87.40 | 2.34 | 19.52 | 31.70 | 15.83 | 51.84 | 53.23 | 26.78 | `u * (x + 200) / (w / (u / 20000 + 1) + 0.3)` |
| 22 | 39.89 | 70.38 | 87.49 | 2.36 | 18.00 | 31.92 | 15.87 | 52.01 | 53.68 | 27.34 | `u * (x + 200) * (min(u / y, 8) + 1) / (w + 0.5)` |
| 28 | 39.90 | 70.37 | 87.37 | 2.33 | 19.35 | 31.95 | 15.95 | 51.84 | 53.05 | 26.89 | `u * (u + 10000) * (x + 200) / (w + 0.3)` |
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
| 25 | `u * (x + 200) / (w / (u / 20000 + 1) + 0.3)` | mean 39.72; better on D, H | mean 39.89 | A -0.02, B +0.36, C +0.01, D -0.49, E +0.25, F +0.20, G +0.79, H -0.48, I +0.06 |
| 26 | `u * (x + 300) / (min(w, 6) + 0.3)` | mean 39.77; better on D, H | mean 39.80 | A -0.01, B +0.04, C +0.01, D -0.74, E +0.37, F +0.40, G +0.09, H -1.07, I +0.73 |
| 27 | `u * (x + 400) / (w * (v - u) / v + 0.3)` | mean 39.78; better on H, G, B | mean 39.89 | A -0.02, B -0.10, C -0.01, D +0.64, E +0.09, F +0.12, G -0.12, H +0.02, I +0.00 |
| 28 | `u * (u + 10000) * (x + 200) / (w + 0.3)` | mean 39.85; better on D, H | mean 39.90 | A -0.05, B +0.33, C +0.00, D -0.67, E +0.51, F +0.32, G +0.78, H -0.65, I +0.17 |
| 29 | `u / (u + 100000) * (x + 200) / (w + 0.3)` | mean 39.86; better on G, B | mean 39.85 | A +0.04, B -0.02, C -0.00, D +0.24, E +0.29, F -0.06, G -0.61, H +0.35, I +0.01 |
| 30 | `u * (x + 200) * (min(u / y, 8) + 4) / (w + 0.3)` | mean 39.83; better on D, H | mean 39.76 | A -0.03, B +0.13, C +0.01, D -1.01, E -0.02, F +0.03, G +0.43, H -0.24, I +0.19 |
| 31 | `u * (x + 300) / (w + 0.5)` | mean 39.79; better on E, G, I, H | mean 39.83 | A -0.01, B -0.21, C -0.01, D +1.10, E -0.12, F +0.08, G -0.39, H -0.28, I -0.16 |
| 32 | `u * (x + 200) / (w + if(w, 2, 0.5))` | mean 39.73; better on E, I, B, G | mean 39.75 | A +0.03, B -0.25, C -0.01, D +0.91, E -0.18, F +0.21, G -0.69, H -0.59, I -0.15 |

## Where rule 32 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 59,890, v 59,890, w 0, x 50, y 52,849 | u 45,233, v 45,233, w 1, x 86, y 550 |
| B | 86.68% | 36% | 25% | u 12,222, v 12,222, w 0, x 140, y 11,442 | u 6,882, v 7,027, w 0, x 160, y 3,222 |
| C | 2.31% | 10% | 9% | u 12,912, v 12,912, w 0, x 94, y 11,908 | u 6,142, v 6,246, w 0, x 94, y 4,243 |
| D | 11.38% | 4% | 1% | u 4,614, v 4,696, w 0, x 695, y 2,871 | u 9,411, v 16,266, w 6, x 900, y 987 |
| E | 29.61% | 58% | 23% | u 8,596, v 8,624, w 0, x 183, y 6,429 | u 9,828, v 11,140, w 2, x 303, y 61 |
| F | 12.39% | 63% | 13% | u 11,546, v 11,955, w 0, x 563, y 4,763 | u 3,851, v 4,624, w 1, x 826, y 821 |
| G | 50.71% | 52% | 28% | u 49,223, v 49,223, w 0, x 43, y 48,170 | u 23,423, v 24,008, w 0, x 119, y 12,734 |
| H | 48.71% | 87% | 17% | u 8,254, v 8,284, w 0, x 44, y 8,018 | u 9,384, v 22,678, w 4, x 131, y 1,885 |
| I | 22.30% | 90% | 8% | u 1,447, v 1,448, w 0, x 102, y 1,168 | u 811, v 976, w 1, x 241, y 188 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 7,992, v 7,992, w 0, x 137, y 7,992; the loss came 230,760 steps later. Also in the draw, harmless to remove: u 20,586, v 20,589, w 1, x 154, y 3.
* removed: u 13,524, v 13,524, w 0, x 120, y 13,524; the loss came 148,921 steps later. Also in the draw, harmless to remove: u 22,231, v 22,234, w 2, x 172, y 2.
* removed: u 9,244, v 9,244, w 0, x 152, y 9,244; the loss came 909,604 steps later. Also in the draw, harmless to remove: u 20,787, v 20,798, w 1, x 166, y 11.
* removed: u 19,894, v 19,894, w 0, x 132, y 19,894; the loss came 521,869 steps later. Also in the draw, harmless to remove: u 2,663, v 2,663, w 0, x 175, y 2,663.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
