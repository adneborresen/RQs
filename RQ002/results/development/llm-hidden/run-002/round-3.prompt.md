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
| 18 | 39.81 | 70.43 | 87.34 | 2.33 | 19.09 | 31.58 | 15.53 | 51.64 | 53.79 | 26.53 | `(u + 500) * (x + 300) / (w + 1)` |
| 19 | 39.83 | 70.38 | 87.22 | 2.33 | 19.36 | 31.36 | 15.67 | 51.52 | 53.70 | 26.91 | `u * (x + 300) * (u / v + 0.3) / (w + 1)` |
| 12 | 39.84 | 70.38 | 87.36 | 2.34 | 18.59 | 31.91 | 15.71 | 51.67 | 53.49 | 27.11 | `u * (x + 300) / (w + 1)` |
| 23 | 39.85 | 70.41 | 87.36 | 2.34 | 18.48 | 31.74 | 15.59 | 51.71 | 53.94 | 27.04 | `u * (x + 120) / (w + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 17 | 39.85 | 70.41 | 87.03 | 2.33 | 20.18 | 31.53 | 15.71 | 51.06 | 53.60 | 26.79 | `u * (x + 300) / (w + 0.3)` |
| 22 | 39.88 | 70.40 | 87.20 | 2.34 | 18.61 | 32.21 | 16.22 | 51.39 | 52.63 | 27.87 | `u * (x + 300) / (min(w, 4) + 0.4)` |
| 9 | 40.00 | 70.49 | 87.40 | 2.35 | 18.42 | 31.66 | 15.63 | 51.98 | 55.02 | 27.02 | `u * x / (w + 1)` |
| 21 | 40.02 | 70.39 | 87.32 | 2.34 | 19.83 | 31.95 | 15.72 | 51.55 | 53.87 | 27.19 | `(u + v / (w + 1)) * (x + 300) / (w + 1)` |
| 24 | 40.02 | 70.37 | 87.40 | 2.36 | 18.19 | 32.58 | 16.12 | 52.05 | 53.37 | 27.76 | `u * (x + 300) / (w * min(1, 9 * y / u) + 1)` |
| 14 | 40.17 | 70.49 | 87.42 | 2.35 | 19.94 | 32.00 | 15.59 | 51.67 | 54.83 | 27.25 | `(u + y) * (x + 36) / (w + 1)` |
| 13 | 40.26 | 70.46 | 87.45 | 2.36 | 17.61 | 32.79 | 16.70 | 51.83 | 54.21 | 28.94 | `u * (x + 32) * if(w, 1, 5)` |
| 16 | 40.29 | 70.61 | 87.28 | 2.35 | 21.40 | 31.24 | 15.47 | 51.75 | 55.89 | 26.60 | `(u + 3000) * (x + 32) / (w + 1)` |
| 11 | 40.63 | 70.49 | 87.01 | 2.33 | 23.04 | 31.58 | 15.37 | 50.98 | 58.38 | 26.48 | `(x + 32) * u / ((w + 1) * (w + 1))` |
| 20 | 40.64 | 70.38 | 87.10 | 2.33 | 22.25 | 31.23 | 15.61 | 51.35 | 58.73 | 26.76 | `u * (x + 300) / ((w + 1) * (w * (v - u) / v + 1))` |
| 10 | 41.06 | 70.49 | 87.93 | 2.36 | 18.71 | 34.31 | 16.76 | 52.71 | 56.10 | 30.14 | `v * (x + 28) / (w + 1)` |
| 15 | 42.54 | 70.51 | 87.35 | 2.33 | 28.89 | 33.62 | 16.78 | 53.49 | 62.46 | 27.48 | `u / (w + 1)` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.11 | 60.36 | 30.89 | `u` |
| 4 | 44.40 | 71.00 | 89.52 | 2.86 | 24.59 | 37.69 | 20.86 | 53.95 | 58.63 | 40.47 | `x` |
| 1 | 44.82 | 70.63 | 88.41 | 2.49 | 28.72 | 38.86 | 21.74 | 56.62 | 60.89 | 35.00 | `v` |
| 8 | 45.20 | 71.62 | 88.47 | 2.49 | 27.30 | 39.21 | 22.73 | 56.61 | 63.03 | 35.37 | `0` |
| 3 | 45.36 | 73.44 | 87.62 | 2.34 | 39.81 | 34.71 | 17.07 | 51.22 | 74.29 | 27.71 | `0 - w` |
| 5 | 48.25 | 72.38 | 89.48 | 2.45 | 38.12 | 43.11 | 24.74 | 54.98 | 68.30 | 40.67 | `y` |
| 7 | 48.71 | 75.64 | 89.39 | 2.40 | 42.27 | 39.24 | 22.58 | 54.67 | 76.70 | 35.53 | `0 - v` |
| 6 | 53.99 | 75.79 | 90.25 | 3.36 | 42.64 | 47.72 | 39.16 | 61.63 | 73.70 | 51.68 | `0 - u` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `u * (x + 300) / (w + 0.3)` | mean 39.75; better on G, B, I, F | mean 39.85 | A +0.03, B -0.33, C -0.01, D +1.59, E -0.38, F +0.01, G -0.62, H +0.11, I -0.32 |
| 18 | `(u + 500) * (x + 300) / (w + 1)` | mean 39.80; better on E, I, F, B | mean 39.81 | A +0.05, B -0.02, C -0.01, D +0.50, E -0.33, F -0.18, G -0.04, H +0.30, I -0.58 |
| 19 | `u * (x + 300) * (u / v + 0.3) / (w + 1)` | mean 39.70; better on G, E, I, F | mean 39.83 | A -0.00, B -0.14, C -0.01, D +0.78, E -0.55, F -0.04, G -0.16, H +0.22, I -0.20 |
| 20 | `u * (x + 300) / ((w + 1) * (w * (v - u) / v + 1))` | mean 39.90; better on G, B, I, F | mean 40.64 | A +0.00, B -0.26, C -0.01, D +3.66, E -0.68, F -0.09, G -0.32, H +5.24, I -0.35 |
| 21 | `(u + v / (w + 1)) * (x + 300) / (w + 1)` | mean 39.95; better on H, D, E | mean 40.02 | A +0.01, B -0.04, C -0.01, D +1.25, E +0.03, F +0.02, G -0.13, H +0.38, I +0.08 |
| 22 | `u * (x + 300) / (min(w, 4) + 0.4)` | mean 39.80; better on D, H, G | mean 39.88 | A +0.02, B -0.16, C -0.00, D +0.03, E +0.30, F +0.52, G -0.28, H -0.86, I +0.76 |
| 23 | `u * (x + 120) / (w + 1)` | mean 39.82; better on D, E, F | mean 39.85 | A +0.03, B -0.00, C +0.00, D -0.10, E -0.17, F -0.11, G +0.03, H +0.45, I -0.07 |
| 24 | `u * (x + 300) / (w * min(1, 9 * y / u) + 1)` | mean 39.70; better on D, E, H | mean 40.02 | A -0.01, B +0.04, C +0.02, D -0.40, E +0.67, F +0.42, G +0.38, H -0.11, I +0.65 |

## Where rule 18 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | u 102,272, v 102,272, w 0, x 50, y 79,782 | u 45,748, v 45,930, w 0, x 50, y 6,643 |
| B | 86.88% | 36% | 26% | u 14,994, v 15,004, w 0, x 140, y 14,266 | u 7,004, v 7,076, w 0, x 160, y 5,216 |
| C | 2.32% | 10% | 9% | u 15,219, v 15,220, w 0, x 94, y 14,146 | u 6,336, v 6,419, w 0, x 94, y 5,560 |
| D | 11.38% | 4% | 1% | u 7,113, v 7,383, w 0, x 701, y 4,364 | u 10,073, v 16,418, w 7, x 1,017, y 981 |
| E | 29.75% | 58% | 24% | u 11,112, v 11,206, w 0, x 184, y 8,691 | u 6,966, v 7,828, w 2, x 308, y 98 |
| F | 12.29% | 62% | 14% | u 12,934, v 13,682, w 0, x 584, y 5,914 | u 3,068, v 3,500, w 0, x 847, y 1,093 |
| G | 51.18% | 52% | 27% | u 54,020, v 54,024, w 0, x 43, y 52,926 | u 21,300, v 21,859, w 0, x 116, y 17,398 |
| H | 49.21% | 87% | 16% | u 13,588, v 13,628, w 0, x 44, y 13,260 | u 10,046, v 15,306, w 3, x 110, y 2,808 |
| I | 22.06% | 90% | 7% | u 1,803, v 1,822, w 0, x 102, y 1,433 | u 720, v 840, w 1, x 239, y 221 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 14,067, v 14,067, w 0, x 129, y 14,067; the loss came 131,895 steps later. Also in the draw, harmless to remove: u 8,638, v 8,638, w 0, x 150, y 8,638.
* removed: u 7,666, v 7,666, w 0, x 160, y 7,666; the loss came 488,667 steps later. Also in the draw, harmless to remove: u 5,531, v 5,531, w 0, x 161, y 5,531.
* removed: u 13,944, v 13,944, w 0, x 160, y 13,944; the loss came 80,520 steps later. Also in the draw, harmless to remove: u 5,285, v 5,285, w 0, x 165, y 5,285.
* removed: u 7,424, v 7,424, w 0, x 167, y 7,424; the loss came 440,659 steps later. Also in the draw, harmless to remove: u 10,656, v 10,683, w 1, x 174, y 27.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
