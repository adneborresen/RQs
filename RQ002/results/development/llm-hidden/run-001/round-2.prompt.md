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
| 12 | 39.84 | 70.38 | 87.36 | 2.34 | 18.55 | 31.93 | 15.72 | 51.68 | 53.49 | 27.14 | `u * (x + 300) / (w + 1)` |
| 9 | 39.99 | 70.48 | 87.40 | 2.35 | 18.39 | 31.68 | 15.62 | 51.99 | 55.03 | 27.00 | `u * x / (w + 1)` |
| 15 | 40.22 | 70.50 | 87.52 | 2.36 | 18.97 | 32.00 | 15.73 | 52.16 | 55.44 | 27.34 | `max(u, y) * x / (w + 1)` |
| 14 | 40.53 | 70.36 | 87.64 | 2.35 | 19.77 | 33.10 | 16.14 | 52.29 | 55.11 | 28.01 | `u * v * x / ((w + 1) * (w + 1))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 | 40.78 | 70.50 | 87.17 | 2.33 | 23.27 | 31.62 | 15.23 | 51.47 | 59.00 | 26.46 | `u * x / (w * w + 1)` |
| 10 | 41.03 | 70.48 | 87.94 | 2.40 | 16.49 | 34.08 | 17.37 | 53.19 | 56.29 | 31.04 | `u * x` |
| 11 | 41.20 | 70.51 | 87.95 | 2.37 | 18.87 | 34.32 | 17.04 | 52.94 | 56.48 | 30.34 | `v * x / (w + 1)` |
| 13 | 42.54 | 70.51 | 87.35 | 2.33 | 28.89 | 33.62 | 16.77 | 53.48 | 62.46 | 27.48 | `u / (w + 1)` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.89 | 55.09 | 60.37 | 30.88 | `u` |
| 4 | 44.41 | 71.00 | 89.53 | 2.86 | 24.66 | 37.69 | 20.88 | 53.92 | 58.66 | 40.49 | `x` |
| 1 | 44.81 | 70.64 | 88.41 | 2.49 | 28.65 | 38.87 | 21.74 | 56.62 | 60.89 | 35.00 | `v` |
| 8 | 45.20 | 71.62 | 88.46 | 2.49 | 27.26 | 39.20 | 22.73 | 56.63 | 63.05 | 35.37 | `0` |
| 3 | 45.35 | 73.44 | 87.62 | 2.34 | 39.76 | 34.68 | 17.07 | 51.27 | 74.29 | 27.68 | `0 - w` |
| 5 | 48.29 | 72.39 | 89.48 | 2.46 | 38.51 | 43.10 | 24.80 | 54.98 | 68.27 | 40.63 | `y` |
| 7 | 48.75 | 75.62 | 89.38 | 2.40 | 42.43 | 39.16 | 22.63 | 54.73 | 76.75 | 35.64 | `0 - v` |
| 6 | 54.00 | 75.74 | 90.25 | 3.37 | 43.20 | 47.64 | 39.15 | 61.31 | 73.73 | 51.58 | `0 - u` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `u * x / (w + 1)` | mean 40.30; better on H, D, G, F | mean 39.99 | A -0.01, B -0.51, C +0.00, D -11.57, E -4.92, F -3.26, G -3.11, H -5.34, I -3.88 |
| 10 | `u * x` | mean 41.70; better on H, D, G | mean 41.03 | A -0.01, B +0.03, C +0.04, D -13.48, E -2.51, F -1.52, G -1.91, H -4.07, I +0.15 |
| 11 | `v * x / (w + 1)` | mean 40.80; better on H, G, I, E | mean 41.20 | A -0.12, B -0.45, C -0.12, D -9.78, E -4.54, F -4.70, G -3.67, H -4.41, I -4.65 |
| 12 | `u * (x + 300) / (w + 1)` | mean 40.70; better on H, F, I, E | mean 39.84 | A -0.11, B -0.55, C -0.02, D -11.41, E -4.67, F -3.17, G -3.41, H -6.88, I -3.74 |
| 13 | `u / (w + 1)` | mean 42.30; better on F, I, E, G | mean 42.54 | A +0.02, B -0.56, C -0.02, D -1.08, E -2.98, F -2.12, G -1.61, H +2.09, I -3.40 |
| 14 | `u * v * x / ((w + 1) * (w + 1))` | mean 40.60; better on G, H, F, I | mean 40.53 | A -0.13, B -0.27, C -0.00, D -10.19, E -3.49, F -2.75, G -2.80, H -5.26, I -2.87 |
| 15 | `max(u, y) * x / (w + 1)` | mean 41.00; better on H, D, G | mean 40.22 | A +0.01, B -0.39, C +0.00, D -10.99, E -4.60, F -3.15, G -2.93, H -4.92, I -3.55 |
| 16 | `u * x / (w * w + 1)` | mean 40.60; better on H, F, G, I | mean 40.78 | A +0.01, B -0.74, C -0.02, D -6.69, E -4.97, F -3.66, G -3.62, H -1.36, I -4.42 |

## Where rule 12 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.28% | 0% | 0% | u 100,017, v 100,017, w 0, x 50, y 74,691 | u 42,987, v 42,987, w 0, x 50, y 3,382 |
| B | 86.90% | 36% | 26% | u 15,180, v 15,181, w 0, x 140, y 14,296 | u 6,734, v 6,860, w 0, x 160, y 5,065 |
| C | 2.31% | 10% | 9% | u 15,116, v 15,136, w 0, x 94, y 14,100 | u 6,224, v 6,291, w 0, x 94, y 5,520 |
| D | 11.27% | 3% | 1% | u 7,682, v 8,042, w 0, x 700, y 4,675 | u 9,632, v 15,730, w 7, x 1,017, y 979 |
| E | 29.96% | 59% | 24% | u 10,830, v 10,906, w 0, x 190, y 8,680 | u 6,042, v 6,672, w 1, x 320, y 151 |
| F | 12.40% | 63% | 15% | u 12,861, v 13,570, w 0, x 598, y 5,831 | u 2,788, v 3,186, w 0, x 881, y 1,132 |
| G | 51.19% | 52% | 27% | u 54,268, v 54,269, w 0, x 43, y 53,108 | u 21,544, v 21,994, w 0, x 115, y 17,676 |
| H | 48.86% | 87% | 16% | u 10,872, v 10,888, w 0, x 44, y 10,634 | u 7,214, v 10,956, w 2, x 119, y 2,400 |
| I | 22.55% | 90% | 8% | u 1,830, v 1,863, w 0, x 102, y 1,504 | u 645, v 726, w 0, x 275, y 289 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 12,236, v 12,236, w 0, x 156, y 12,236; the loss came 284,731 steps later. Also in the draw, harmless to remove: u 9,778, v 9,778, w 0, x 157, y 9,778.
* removed: u 22,490, v 22,490, w 0, x 97, y 22,490; the loss came 382,718 steps later. Also in the draw, harmless to remove: u 8,198, v 8,198, w 0, x 177, y 8,198.
* removed: u 10,161, v 10,161, w 0, x 154, y 10,161; the loss came 188,982 steps later. Also in the draw, harmless to remove: u 3,830, v 3,830, w 0, x 167, y 3,830.
* removed: u 18,368, v 18,368, w 0, x 162, y 18,368; the loss came 324,448 steps later. Also in the draw, harmless to remove: u 2,323, v 2,323, w 0, x 167, y 2,323.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
