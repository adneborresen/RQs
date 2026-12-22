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
| 17 | 39.81 | 70.42 | 87.04 | 2.33 | 20.01 | 31.44 | 15.63 | 51.06 | 53.66 | 26.74 | `u * (x + 200) / (w + 0.3)` |
| 12 | 39.83 | 70.40 | 87.36 | 2.34 | 18.51 | 31.83 | 15.65 | 51.67 | 53.66 | 27.10 | `u * (x + 200) / (w + 1)` |
| 18 | 39.86 | 70.41 | 87.16 | 2.34 | 19.65 | 31.58 | 15.71 | 51.39 | 53.21 | 27.30 | `u * (x + 200) / (min(w * w, 20) + 1)` |
| 24 | 39.89 | 70.40 | 87.40 | 2.34 | 19.52 | 31.69 | 15.82 | 51.84 | 53.21 | 26.82 | `u * (x + 200) / (w * 20000 / (u + 20000) + 0.3)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 20 | 39.89 | 70.38 | 87.61 | 2.36 | 17.93 | 31.72 | 15.69 | 52.05 | 53.97 | 27.34 | `u * (x + 200) / (w * (v - u) / v + 1)` |
| 23 | 39.92 | 70.36 | 87.35 | 2.34 | 18.99 | 32.16 | 15.88 | 51.71 | 53.29 | 27.23 | `u * (x + 600) / (w + 1)` |
| 19 | 39.95 | 70.39 | 87.66 | 2.35 | 18.13 | 32.22 | 15.90 | 52.21 | 53.46 | 27.24 | `u * (x + 200) / (w * 20000 / (u + 20000) + 1)` |
| 10 | 39.99 | 70.48 | 87.40 | 2.36 | 18.39 | 31.65 | 15.64 | 51.98 | 55.01 | 27.01 | `u * x / (w + 1)` |
| 21 | 40.10 | 70.38 | 87.46 | 2.36 | 17.90 | 32.69 | 16.22 | 52.18 | 53.67 | 28.03 | `u * (x + 200) / (w * min(4 * y / u, 1) + 1)` |
| 15 | 40.21 | 70.50 | 87.52 | 2.36 | 18.89 | 31.99 | 15.72 | 52.14 | 55.44 | 27.35 | `max(u, y) * x / (w + 1)` |
| 14 | 40.38 | 70.48 | 87.54 | 2.36 | 17.32 | 32.73 | 16.54 | 52.40 | 55.05 | 28.96 | `u * x / (min(w, 3) + 1)` |
| 22 | 40.41 | 70.35 | 87.35 | 2.33 | 20.65 | 32.40 | 16.09 | 51.95 | 55.37 | 27.24 | `u * u * (x + 200) / ((w + 1) * (w + 1))` |
| 13 | 40.77 | 70.50 | 87.16 | 2.33 | 23.25 | 31.61 | 15.23 | 51.46 | 58.93 | 26.48 | `u * x / (w * w + 1)` |
| 9 | 41.03 | 70.48 | 87.94 | 2.40 | 16.48 | 34.08 | 17.38 | 53.18 | 56.30 | 31.03 | `u * x` |
| 16 | 41.06 | 70.50 | 88.04 | 2.39 | 16.76 | 33.98 | 17.30 | 53.29 | 56.37 | 30.94 | `(u + v / (w + 1)) * x` |
| 11 | 41.20 | 70.52 | 87.95 | 2.37 | 18.78 | 34.33 | 17.05 | 52.93 | 56.54 | 30.33 | `v * x / (w + 1)` |
| 2 | 43.61 | 70.49 | 87.92 | 2.35 | 29.95 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `u` |
| 4 | 44.40 | 71.00 | 89.53 | 2.86 | 24.63 | 37.68 | 20.87 | 53.86 | 58.70 | 40.48 | `x` |
| 1 | 44.82 | 70.63 | 88.40 | 2.49 | 28.78 | 38.86 | 21.74 | 56.62 | 60.90 | 34.98 | `v` |
| 8 | 45.21 | 71.62 | 88.46 | 2.49 | 27.31 | 39.20 | 22.75 | 56.65 | 63.04 | 35.35 | `0` |
| 3 | 45.33 | 73.42 | 87.64 | 2.34 | 39.59 | 34.69 | 17.08 | 51.25 | 74.25 | 27.67 | `0 - w` |
| 5 | 48.30 | 72.39 | 89.48 | 2.45 | 38.60 | 43.15 | 24.75 | 54.97 | 68.29 | 40.61 | `y` |
| 7 | 48.67 | 75.65 | 89.38 | 2.40 | 42.20 | 39.20 | 22.55 | 54.58 | 76.72 | 35.36 | `0 - v` |
| 6 | 54.06 | 75.77 | 90.25 | 3.36 | 43.03 | 47.82 | 39.12 | 61.37 | 73.80 | 52.05 | `0 - u` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `u * (x + 200) / (w + 0.3)` | mean 39.70; better on G, F, I, B, E | mean 39.81 | A +0.03, B -0.32, C -0.01, D +1.50, E -0.39, F -0.03, G -0.61, H +0.01, I -0.36 |
| 18 | `u * (x + 200) / (min(w * w, 20) + 1)` | mean 39.80; better on G, F, I, E, B | mean 39.86 | A +0.01, B -0.21, C -0.00, D +1.14, E -0.24, F +0.06, G -0.28, H -0.45, I +0.20 |
| 19 | `u * (x + 200) / (w * 20000 / (u + 20000) + 1)` | mean 39.70; better on D, H | mean 39.95 | A -0.01, B +0.30, C +0.00, D -0.38, E +0.40, F +0.25, G +0.54, H -0.20, I +0.14 |
| 20 | `u * (x + 200) / (w * (v - u) / v + 1)` | mean 39.80; better on D, H, E | mean 39.89 | A -0.01, B +0.25, C +0.01, D -0.58, E -0.11, F +0.03, G +0.39, H +0.31, I +0.25 |
| 21 | `u * (x + 200) / (w * min(4 * y / u, 1) + 1)` | mean 39.90; better on D, E, H | mean 40.10 | A -0.02, B +0.10, C +0.02, D -0.61, E +0.87, F +0.57, G +0.51, H +0.02, I +0.93 |
| 22 | `u * u * (x + 200) / ((w + 1) * (w + 1))` | mean 39.90; better on H, G | mean 40.41 | A -0.05, B -0.01, C -0.01, D +2.14, E +0.57, F +0.43, G +0.29, H +1.71, I +0.14 |
| 23 | `u * (x + 600) / (w + 1)` | mean 39.90; better on H, G | mean 39.92 | A -0.03, B -0.01, C -0.01, D +0.48, E +0.33, F +0.23, G +0.04, H -0.37, I +0.14 |
| 24 | `u * (x + 200) / (w * 20000 / (u + 20000) + 0.3)` | mean 39.50; better on D, G, F, I, H | mean 39.89 | A +0.00, B +0.04, C -0.01, D +1.01, E -0.14, F +0.17, G +0.17, H -0.45, I -0.28 |

## Where rule 17 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 66,456, v 66,456, w 0, x 50, y 55,989 | u 45,774, v 45,928, w 1, x 86, y 837 |
| B | 86.54% | 36% | 25% | u 12,698, v 12,700, w 0, x 139, y 12,034 | u 6,530, v 6,700, w 0, x 160, y 3,594 |
| C | 2.31% | 10% | 9% | u 13,372, v 13,372, w 0, x 94, y 12,463 | u 6,021, v 6,082, w 0, x 94, y 4,427 |
| D | 11.51% | 5% | 1% | u 3,419, v 3,501, w 0, x 678, y 2,253 | u 10,386, v 17,979, w 7, x 874, y 975 |
| E | 29.50% | 58% | 23% | u 8,490, v 8,510, w 0, x 192, y 6,271 | u 10,493, v 11,928, w 2, x 301, y 54 |
| F | 12.19% | 62% | 12% | u 11,554, v 12,020, w 0, x 565, y 4,736 | u 3,068, v 3,669, w 1, x 838, y 911 |
| G | 50.72% | 52% | 27% | u 50,961, v 50,961, w 0, x 43, y 49,953 | u 22,574, v 22,908, w 0, x 117, y 14,490 |
| H | 49.16% | 87% | 17% | u 7,845, v 7,862, w 0, x 44, y 7,604 | u 12,792, v 31,194, w 6, x 152, y 1,812 |
| I | 22.17% | 90% | 8% | u 1,460, v 1,466, w 0, x 102, y 1,200 | u 776, v 912, w 1, x 241, y 189 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 13,979, v 13,979, w 0, x 157, y 13,979; the loss came 79,231 steps later. Also in the draw, harmless to remove: u 8,250, v 8,250, w 0, x 171, y 8,250.
* removed: u 9,116, v 9,116, w 0, x 171, y 9,116; the loss came 318,884 steps later. Also in the draw, harmless to remove: u 2,064, v 2,123, w 1, x 172, y 59.
* removed: u 44,702, v 44,729, w 1, x 149, y 27; the loss came 960,786 steps later. Also in the draw, harmless to remove: u 6,116, v 6,116, w 0, x 155, y 6,116.
* removed: u 13,886, v 13,886, w 0, x 108, y 13,886; the loss came 212,974 steps later. Also in the draw, harmless to remove: u 672, v 672, w 0, x 152, y 672.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
