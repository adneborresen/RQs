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
| 13 | 39.89 | 70.37 | 87.35 | 2.33 | 18.88 | 32.06 | 15.83 | 51.69 | 53.30 | 27.20 | `u * (x + 500) / (w + 1)` |
| 9 | 39.91 | 70.46 | 87.38 | 2.35 | 18.36 | 31.67 | 15.53 | 51.83 | 54.58 | 27.00 | `u * (x + 30) / (w + 1)` |
| 15 | 40.18 | 70.49 | 87.44 | 2.35 | 19.92 | 32.00 | 15.59 | 51.67 | 54.89 | 27.25 | `(u + y) * (x + 30) / (w + 1)` |
| 14 | 40.27 | 70.45 | 87.53 | 2.36 | 17.27 | 32.73 | 16.39 | 52.20 | 54.61 | 28.85 | `u * (x + 30) / min(w + 1, 4)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 | 40.54 | 70.36 | 87.63 | 2.35 | 19.87 | 33.18 | 16.20 | 52.25 | 55.04 | 28.02 | `u * v * (x + 30) / ((w + 1) * (w + 1))` |
| 16 | 40.81 | 70.47 | 87.15 | 2.33 | 23.43 | 31.65 | 15.27 | 51.37 | 59.05 | 26.53 | `u * (x + 30) / (w * w + 1)` |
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
| 9 | `u * (x + 30) / (w + 1)` | mean 40.60; better on D, G, H, I | mean 39.91 | A -0.03, B -0.52, C -0.00, D -11.59, E -4.92, F -3.36, G -3.27, H -5.76, I -3.88 |
| 10 | `v * (x + 30) / (w + 1)` | mean 40.80; better on E, F, G, H | mean 41.05 | A -0.15, B -0.47, C -0.13, D -9.98, E -4.57, F -5.01, G -3.92, H -4.84, I -4.87 |
| 11 | `u / (w + 1)` | mean 42.10; better on E, F, G, I | mean 42.54 | A +0.02, B -0.57, C -0.02, D -1.05, E -2.96, F -2.11, G -1.62, H +2.10, I -3.38 |
| 12 | `u * v * (x + 30) / ((w + 1) * (w + 1))` | mean 40.30; better on E, F, G, I | mean 40.54 | A -0.13, B -0.28, C -0.00, D -10.08, E -3.41, F -2.68, G -2.85, H -5.30, I -2.86 |
| 13 | `u * (x + 500) / (w + 1)` | mean 41.00; better on E, F, H, I | mean 39.89 | A -0.12, B -0.56, C -0.02, D -11.07, E -4.53, F -3.05, G -3.42, H -7.04, I -3.68 |
| 14 | `u * (x + 30) / min(w + 1, 4)` | mean 41.00; better on D, G, H | mean 40.27 | A -0.04, B -0.38, C +0.01, D -12.67, E -3.86, F -2.49, G -2.90, H -5.73, I -2.02 |
| 15 | `(u + y) * (x + 30) / (w + 1)` | mean 40.70; better on F, G, H, I | mean 40.18 | A -0.00, B -0.47, C -0.00, D -10.02, E -4.59, F -3.29, G -3.43, H -5.45, I -3.62 |
| 16 | `u * (x + 30) / (w * w + 1)` | mean 40.70; better on E, F, G, I | mean 40.81 | A -0.02, B -0.76, C -0.02, D -6.51, E -4.94, F -3.61, G -3.74, H -1.29, I -4.35 |

## Where rule 13 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.28% | 0% | 0% | u 84,782, v 84,782, w 0, x 50, y 67,349 | u 40,893, v 41,060, w 0, x 86, y 3,696 |
| B | 86.90% | 36% | 26% | u 15,162, v 15,164, w 0, x 140, y 14,393 | u 6,936, v 7,022, w 0, x 160, y 5,458 |
| C | 2.31% | 10% | 9% | u 15,070, v 15,074, w 0, x 94, y 13,937 | u 6,398, v 6,498, w 0, x 94, y 5,732 |
| D | 11.25% | 3% | 1% | u 7,797, v 7,910, w 0, x 700, y 4,740 | u 10,380, v 17,359, w 7, x 995, y 992 |
| E | 30.08% | 59% | 25% | u 10,002, v 10,116, w 0, x 199, y 7,848 | u 5,902, v 6,479, w 1, x 324, y 136 |
| F | 12.49% | 63% | 16% | u 11,628, v 12,330, w 0, x 592, y 5,436 | u 2,648, v 3,012, w 0, x 917, y 1,143 |
| G | 51.20% | 52% | 27% | u 51,729, v 51,729, w 0, x 43, y 50,627 | u 21,552, v 21,968, w 0, x 117, y 18,163 |
| H | 48.50% | 87% | 16% | u 8,970, v 8,997, w 0, x 44, y 8,708 | u 6,184, v 9,794, w 2, x 132, y 2,023 |
| I | 22.62% | 90% | 8% | u 1,708, v 1,730, w 0, x 136, y 1,413 | u 671, v 756, w 0, x 277, y 276 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 27,361, v 35,003, w 1, x 171, y 7,642; the loss came 386 steps later. Also in the draw, harmless to remove: u 18,366, v 57,910, w 3, x 174, y 14,095.
* removed: u 10,452, v 10,452, w 0, x 177, y 10,452; the loss came 514,951 steps later. Also in the draw, harmless to remove: u 4,635, v 4,635, w 0, x 182, y 4,635.
* removed: u 17,555, v 17,555, w 0, x 131, y 17,555; the loss came 355,252 steps later. Also in the draw, harmless to remove: u 6,096, v 6,096, w 0, x 133, y 6,096.
* removed: u 23,483, v 23,483, w 0, x 122, y 23,483; the loss came 295,737 steps later. Also in the draw, harmless to remove: u 13,934, v 13,934, w 0, x 130, y 13,934.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
