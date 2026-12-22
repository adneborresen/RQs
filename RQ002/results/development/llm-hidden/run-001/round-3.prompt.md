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
| 23 | 39.83 | 70.41 | 87.06 | 2.33 | 20.00 | 31.55 | 15.69 | 51.10 | 53.57 | 26.80 | `u * (x + 300) / (3 * w + 1)` |
| 12 | 39.84 | 70.38 | 87.36 | 2.34 | 18.55 | 31.93 | 15.72 | 51.68 | 53.49 | 27.14 | `u * (x + 300) / (w + 1)` |
| 21 | 39.85 | 70.37 | 87.41 | 2.34 | 18.74 | 31.38 | 15.66 | 51.84 | 53.87 | 27.04 | `u * (x + 300) / (2 * w * (v - u) / v + 1)` |
| 24 | 39.94 | 70.39 | 87.36 | 2.35 | 18.28 | 32.23 | 15.91 | 51.68 | 54.04 | 27.23 | `u * (x + 300) / (w * min(1, 300 / x) + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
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
| 17 | `u * (x + 300) / (w * min(1, 4 * y / u) + 1)` | mean 39.60; better on D, H, E | mean 40.10 | A -0.02, B +0.10, C +0.02, D -0.56, E +0.88, F +0.58, G +0.46, H -0.07, I +0.93 |
| 18 | `u * (x + 300) / (w * w * min(1, 2 * y / u) + 1)` | mean 39.60; better on G, F, I, B | mean 40.17 | A -0.02, B -0.04, C +0.01, D +1.18, E +0.13, F +0.08, G +0.23, H +1.50, I -0.08 |
| 19 | `u * (x + 300) / (w * min(w, 4) + 1)` | mean 39.80; better on F, I, G, E | mean 40.03 | A +0.02, B -0.24, C -0.00, D +2.54, E -0.48, F -0.18, G -0.39, H +0.83, I -0.39 |
| 20 | `u / (u + 20000) * (x + 300) / (w + 1)` | mean 39.80; better on G, H, E, B | mean 39.97 | A +0.09, B -0.24, C -0.00, D +1.32, E +0.35, F -0.27, G -1.21, H +1.22, I -0.10 |
| 21 | `u * (x + 300) / (2 * w * (v - u) / v + 1)` | mean 39.70; better on D, H, E | mean 39.85 | A -0.02, B +0.06, C +0.01, D +0.19, E -0.55, F -0.06, G +0.15, H +0.38, I -0.10 |
| 22 | `(u + y) * (x + 300) / (w + 1)` | mean 39.80; better on G, F, I | mean 40.14 | A +0.03, B +0.04, C -0.00, D +1.71, E +0.31, F +0.10, G -0.16, H +0.46, I +0.20 |
| 23 | `u * (x + 300) / (3 * w + 1)` | mean 39.90; better on I, F, G, B | mean 39.83 | A +0.03, B -0.29, C -0.01, D +1.45, E -0.38, F -0.02, G -0.58, H +0.08, I -0.34 |
| 24 | `u * (x + 300) / (w * min(1, 300 / x) + 1)` | mean 39.70; better on D, H | mean 39.94 | A +0.00, B +0.00, C +0.01, D -0.27, E +0.30, F +0.20, G -0.00, H +0.55, I +0.08 |

## Where rule 23 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | u 68,430, v 68,430, w 0, x 50, y 52,202 | u 42,508, v 42,801, w 1, x 50, y 1,078 |
| B | 86.57% | 36% | 25% | u 12,684, v 12,684, w 0, x 140, y 12,086 | u 6,732, v 6,886, w 0, x 161, y 3,940 |
| C | 2.31% | 10% | 9% | u 13,282, v 13,282, w 0, x 94, y 12,396 | u 6,042, v 6,102, w 0, x 94, y 4,815 |
| D | 11.45% | 5% | 1% | u 3,645, v 3,725, w 0, x 689, y 2,497 | u 10,232, v 17,502, w 7, x 905, y 975 |
| E | 29.58% | 58% | 24% | u 8,171, v 8,210, w 0, x 191, y 6,212 | u 10,530, v 12,424, w 2, x 306, y 54 |
| F | 12.25% | 62% | 13% | u 10,666, v 10,986, w 0, x 560, y 4,892 | u 2,906, v 3,462, w 1, x 846, y 868 |
| G | 50.74% | 52% | 28% | u 50,282, v 50,282, w 0, x 43, y 49,179 | u 22,738, v 23,318, w 0, x 119, y 15,457 |
| H | 48.97% | 87% | 17% | u 6,776, v 6,814, w 0, x 44, y 6,536 | u 10,960, v 30,448, w 7, x 169, y 1,536 |
| I | 22.25% | 90% | 8% | u 1,409, v 1,418, w 0, x 136, y 1,152 | u 709, v 846, w 1, x 275, y 208 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 9,272, v 9,272, w 0, x 163, y 9,272; the loss came 303,285 steps later. Also in the draw, harmless to remove: u 7,406, v 7,406, w 0, x 176, y 7,406.
* removed: u 12,498, v 12,498, w 0, x 134, y 12,498; the loss came 172,295 steps later. Also in the draw, harmless to remove: u 936, v 936, w 0, x 144, y 936.
* removed: u 31,980, v 31,994, w 1, x 140, y 14; the loss came 834,377 steps later. Also in the draw, harmless to remove: u 3,602, v 3,602, w 0, x 140, y 3,602.
* removed: u 14,288, v 14,288, w 0, x 159, y 14,288; the loss came 564,255 steps later. Also in the draw, harmless to remove: u 6,748, v 6,765, w 1, x 189, y 17.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
