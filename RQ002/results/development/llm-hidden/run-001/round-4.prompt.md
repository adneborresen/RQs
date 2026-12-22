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
| 31 | 39.74 | 70.44 | 87.10 | 2.33 | 18.95 | 32.07 | 15.89 | 50.60 | 53.17 | 27.13 | `u / (u + 100000) * (x + 300) / (w + 3 * min(w, 1) + 1)` |
| 25 | 39.78 | 70.40 | 87.22 | 2.33 | 18.84 | 31.89 | 15.98 | 51.26 | 52.92 | 27.16 | `u * (x + 300) / (w + 3 * min(w, 1) + 1)` |
| 29 | 39.79 | 70.44 | 87.07 | 2.33 | 19.72 | 31.35 | 15.54 | 51.11 | 53.89 | 26.65 | `u * (x + 100) / (3 * w + 1)` |
| 32 | 39.80 | 70.40 | 86.90 | 2.33 | 20.03 | 30.98 | 15.75 | 51.24 | 53.73 | 26.79 | `u * (x + 300) / (3 * min(w, (v - u) / 200) + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 23 | 39.83 | 70.41 | 87.06 | 2.33 | 20.00 | 31.55 | 15.69 | 51.10 | 53.57 | 26.80 | `u * (x + 300) / (3 * w + 1)` |
| 12 | 39.84 | 70.38 | 87.36 | 2.34 | 18.55 | 31.93 | 15.72 | 51.68 | 53.49 | 27.14 | `u * (x + 300) / (w + 1)` |
| 21 | 39.85 | 70.37 | 87.41 | 2.34 | 18.74 | 31.38 | 15.66 | 51.84 | 53.87 | 27.04 | `u * (x + 300) / (2 * w * (v - u) / v + 1)` |
| 28 | 39.86 | 70.36 | 87.19 | 2.34 | 19.62 | 31.08 | 15.64 | 51.59 | 54.09 | 26.82 | `u * (x + 300) / (4 * w * (v - u) / v + 1)` |
| 27 | 39.87 | 70.45 | 87.02 | 2.33 | 20.34 | 31.83 | 15.63 | 50.51 | 53.95 | 26.79 | `u / (u + 100000) * (x + 300) / (3 * w + 1)` |
| 30 | 39.91 | 70.38 | 87.42 | 2.34 | 19.55 | 31.82 | 15.91 | 51.86 | 53.06 | 26.87 | `u * (x + 300) / (3 * w * 20000 / (u + 20000) + 1)` |
| 26 | 39.92 | 70.40 | 87.22 | 2.34 | 18.61 | 32.35 | 16.34 | 51.37 | 52.61 | 28.02 | `u * (x + 300) / (3 * min(w, 3) + 1)` |
| 24 | 39.94 | 70.39 | 87.36 | 2.35 | 18.28 | 32.23 | 15.91 | 51.68 | 54.04 | 27.23 | `u * (x + 300) / (w * min(1, 300 / x) + 1)` |
| 20 | 39.97 | 70.48 | 87.12 | 2.33 | 19.87 | 32.27 | 15.45 | 50.48 | 54.71 | 27.05 | `u / (u + 20000) * (x + 300) / (w + 1)` |
| 9 | 39.99 | 70.48 | 87.40 | 2.35 | 18.39 | 31.68 | 15.62 | 51.99 | 55.03 | 27.00 | `u * x / (w + 1)` |
| 19 | 40.03 | 70.40 | 87.12 | 2.33 | 21.09 | 31.45 | 15.54 | 51.29 | 54.32 | 26.75 | `u * (x + 300) / (w * min(w, 4) + 1)` |
| 17 | 40.10 | 70.36 | 87.45 | 2.36 | 17.99 | 32.81 | 16.30 | 52.15 | 53.42 | 28.07 | `u * (x + 300) / (w * min(1, 4 * y / u) + 1)` |
| 22 | 40.14 | 70.41 | 87.39 | 2.33 | 20.26 | 32.24 | 15.81 | 51.53 | 53.95 | 27.34 | `(u + y) * (x + 300) / (w + 1)` |
| 18 | 40.17 | 70.36 | 87.31 | 2.35 | 19.73 | 32.05 | 15.79 | 51.92 | 54.99 | 27.06 | `u * (x + 300) / (w * w * min(1, 2 * y / u) + 1)` |
| 15 | 40.22 | 70.50 | 87.52 | 2.36 | 18.97 | 32.00 | 15.73 | 52.16 | 55.44 | 27.34 | `max(u, y) * x / (w + 1)` |
| 14 | 40.53 | 70.36 | 87.64 | 2.35 | 19.77 | 33.10 | 16.14 | 52.29 | 55.11 | 28.01 | `u * v * x / ((w + 1) * (w + 1))` |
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
| 25 | `u * (x + 300) / (w + 3 * min(w, 1) + 1)` | mean 39.72; better on D, H | mean 39.78 | A -0.00, B +0.15, C +0.00, D -1.16, E +0.35, F +0.29, G +0.16, H -0.65, I +0.35 |
| 26 | `u * (x + 300) / (3 * min(w, 3) + 1)` | mean 39.80; better on D, H | mean 39.92 | A -0.00, B +0.15, C +0.01, D -1.39, E +0.81, F +0.65, G +0.27, H -0.96, I +1.22 |
| 27 | `u / (u + 100000) * (x + 300) / (3 * w + 1)` | mean 39.76; better on G, B | mean 39.87 | A +0.04, B -0.04, C -0.00, D +0.35, E +0.28, F -0.06, G -0.59, H +0.38, I -0.01 |
| 28 | `u * (x + 300) / (4 * w * (v - u) / v + 1)` | mean 39.75; better on D, E, H | mean 39.86 | A -0.04, B +0.13, C +0.01, D -0.37, E -0.47, F -0.05, G +0.49, H +0.52, I +0.02 |
| 29 | `u * (x + 100) / (3 * w + 1)` | mean 39.84; better on D, E, G | mean 39.79 | A +0.03, B +0.00, C +0.00, D -0.28, E -0.20, F -0.16, G +0.01, H +0.31, I -0.15 |
| 30 | `u * (x + 300) / (3 * w * 20000 / (u + 20000) + 1)` | mean 39.78; better on D, H | mean 39.91 | A -0.03, B +0.36, C +0.01, D -0.45, E +0.27, F +0.21, G +0.76, H -0.51, I +0.07 |
| 31 | `u / (u + 100000) * (x + 300) / (w + 3 * min(w, 1) + 1)` | mean 39.70; better on G, D, B | mean 39.74 | A +0.03, B +0.04, C +0.00, D -1.05, E +0.52, F +0.20, G -0.50, H -0.40, I +0.33 |
| 32 | `u * (x + 300) / (3 * min(w, (v - u) / 200) + 1)` | mean 39.85; better on B, E, H | mean 39.80 | A -0.00, B -0.16, C +0.00, D +0.03, E -0.57, F +0.06, G +0.14, H +0.16, I -0.02 |

## Where rule 31 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.32% | 0% | 0% | u 34,481, v 34,481, w 0, x 50, y 30,182 | u 119,847, v 120,244, w 1, x 50, y 416 |
| B | 86.68% | 36% | 25% | u 11,356, v 11,356, w 0, x 140, y 10,782 | u 6,938, v 7,036, w 0, x 161, y 2,759 |
| C | 2.31% | 10% | 9% | u 12,221, v 12,221, w 0, x 94, y 11,355 | u 5,823, v 5,906, w 0, x 94, y 3,908 |
| D | 11.37% | 4% | 1% | u 4,875, v 5,059, w 0, x 692, y 3,284 | u 9,391, v 15,863, w 7, x 879, y 982 |
| E | 30.20% | 59% | 25% | u 8,448, v 8,462, w 0, x 188, y 6,334 | u 15,926, v 18,104, w 3, x 291, y 38 |
| F | 12.45% | 63% | 14% | u 11,820, v 12,214, w 0, x 567, y 4,462 | u 3,659, v 4,342, w 1, x 835, y 858 |
| G | 50.17% | 51% | 28% | u 39,432, v 39,432, w 0, x 43, y 38,596 | u 26,322, v 27,736, w 0, x 122, y 8,198 |
| H | 48.71% | 87% | 17% | u 8,160, v 8,176, w 0, x 44, y 7,880 | u 14,640, v 33,296, w 6, x 134, y 1,942 |
| I | 22.53% | 90% | 8% | u 1,464, v 1,468, w 0, x 102, y 1,212 | u 754, v 887, w 1, x 274, y 210 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 10,393, v 10,393, w 0, x 169, y 10,393; the loss came 164,392 steps later. Also in the draw, harmless to remove: u 1,167, v 1,167, w 0, x 171, y 1,167.
* removed: u 9,360, v 9,360, w 0, x 143, y 9,360; the loss came 444,162 steps later. Also in the draw, harmless to remove: u 3,732, v 3,732, w 0, x 169, y 3,732.
* removed: u 7,296, v 7,296, w 0, x 94, y 7,296; the loss came 451,785 steps later. Also in the draw, harmless to remove: u 22,312, v 22,330, w 1, x 142, y 18.
* removed: u 8,037, v 8,037, w 0, x 118, y 8,037; the loss came 193,224 steps later. Also in the draw, harmless to remove: u 567, v 567, w 0, x 122, y 567.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
