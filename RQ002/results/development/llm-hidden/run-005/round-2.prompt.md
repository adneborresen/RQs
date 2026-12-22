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
| 12 | 39.89 | 70.37 | 87.36 | 2.33 | 18.83 | 32.08 | 15.83 | 51.68 | 53.34 | 27.20 | `u * (x + 500) / (w + 1)` |
| 9 | 39.91 | 70.46 | 87.38 | 2.35 | 18.41 | 31.66 | 15.55 | 51.85 | 54.57 | 26.98 | `u * (x + 30) / (w + 1)` |
| 15 | 40.06 | 70.47 | 87.36 | 2.35 | 19.54 | 31.71 | 15.49 | 51.71 | 54.81 | 27.08 | `(u + v / (w + 1)) * (x + 30) / (w + 1)` |
| 14 | 40.18 | 70.49 | 87.43 | 2.35 | 19.94 | 31.99 | 15.59 | 51.69 | 54.87 | 27.26 | `(u + y) * (x + 30) / (w + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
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
| 9 | `u * (x + 30) / (w + 1)` | mean 40.60; better on H, E, I, F, D | mean 39.91 | A -0.03, B -0.53, C -0.00, D -11.55, E -4.93, F -3.33, G -3.26, H -5.78, I -3.90 |
| 10 | `v * (x + 30) / (w + 1)` | mean 40.80; better on H, E, F, I, G | mean 41.05 | A -0.15, B -0.47, C -0.13, D -10.01, E -4.55, F -5.01, G -3.91, H -4.80, I -4.86 |
| 11 | `u * (x + 30) / ((w + 1) * (w + 1))` | mean 40.60; better on F, I, E, G, B | mean 40.62 | A -0.01, B -0.90, C -0.03, D -6.94, E -5.01, F -3.53, G -4.10, H -2.01, I -4.41 |
| 12 | `u * (x + 500) / (w + 1)` | mean 40.90; better on H, E, F, I | mean 39.89 | A -0.13, B -0.56, C -0.02, D -11.13, E -4.51, F -3.05, G -3.42, H -7.02, I -3.68 |
| 13 | `u / (w + 1)` | mean 42.20; better on E, F, I, G | mean 42.54 | A +0.02, B -0.57, C -0.02, D -1.13, E -2.98, F -2.09, G -1.62, H +2.10, I -3.40 |
| 14 | `(u + y) * (x + 30) / (w + 1)` | mean 40.70; better on H, E, F, I, D | mean 40.18 | A -0.00, B -0.48, C -0.00, D -10.02, E -4.60, F -3.29, G -3.41, H -5.49, I -3.62 |
| 15 | `(u + v / (w + 1)) * (x + 30) / (w + 1)` | mean 40.50; better on H, E, I, F, G | mean 40.06 | A -0.02, B -0.55, C -0.01, D -10.43, E -4.88, F -3.39, G -3.39, H -5.55, I -3.80 |
| 16 | `(x + 30) / (w + 1)` | mean 42.30; better on I, E, F, G, B | mean 41.18 | A +0.12, B -1.53, C -0.49, D +1.28, E -4.64, F -4.60, G -4.40, H -1.64, I -13.10 |

## Where rule 12 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.28% | 0% | 0% | u 90,836, v 90,836, w 0, x 50, y 66,852 | u 38,646, v 38,646, w 0, x 86, y 13,723 |
| B | 86.90% | 36% | 26% | u 15,088, v 15,095, w 0, x 140, y 14,250 | u 6,845, v 6,950, w 0, x 160, y 5,340 |
| C | 2.31% | 10% | 9% | u 15,037, v 15,042, w 0, x 94, y 13,942 | u 6,410, v 6,506, w 0, x 94, y 5,778 |
| D | 11.24% | 3% | 1% | u 8,212, v 8,614, w 0, x 700, y 4,824 | u 9,758, v 16,256, w 6, x 1,029, y 994 |
| E | 30.11% | 59% | 25% | u 10,172, v 10,277, w 0, x 191, y 7,890 | u 5,638, v 5,978, w 1, x 324, y 149 |
| F | 12.49% | 63% | 16% | u 11,746, v 12,220, w 0, x 585, y 5,726 | u 2,682, v 3,063, w 0, x 906, y 1,153 |
| G | 51.18% | 52% | 28% | u 51,968, v 51,968, w 0, x 43, y 51,052 | u 21,192, v 21,640, w 0, x 117, y 17,988 |
| H | 48.59% | 87% | 16% | u 8,866, v 8,888, w 0, x 44, y 8,572 | u 6,335, v 11,882, w 3, x 147, y 2,110 |
| I | 22.61% | 90% | 8% | u 1,736, v 1,756, w 0, x 136, y 1,413 | u 671, v 750, w 0, x 277, y 294 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 25,467, v 25,467, w 0, x 93, y 25,467; the loss came 280,200 steps later. Also in the draw, harmless to remove: u 10,162, v 10,162, w 0, x 120, y 10,162.
* removed: u 14,293, v 14,293, w 0, x 104, y 14,293; the loss came 332,332 steps later. Also in the draw, harmless to remove: u 1,127, v 1,127, w 0, x 142, y 1,127.
* removed: u 8,654, v 8,654, w 0, x 137, y 8,654; the loss came 503,313 steps later. Also in the draw, harmless to remove: u 4,118, v 4,118, w 0, x 193, y 4,118.
* removed: u 13,327, v 13,327, w 0, x 134, y 13,327; the loss came 130,570 steps later. Also in the draw, harmless to remove: u 12,980, v 27,391, w 1, x 166, y 14,411.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
