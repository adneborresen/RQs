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
| 21 | 39.76 | 70.42 | 87.07 | 2.34 | 19.19 | 31.18 | 15.62 | 51.42 | 53.78 | 26.80 | `u * (x + 100) / (w + 0.4) * (1 + (u > 20 * y))` |
| 22 | 39.78 | 70.41 | 87.03 | 2.33 | 19.74 | 31.55 | 15.88 | 51.09 | 52.77 | 27.20 | `u * (x + 300) * if(w, 1 / min(w, 8), 4)` |
| 18 | 39.78 | 70.44 | 87.05 | 2.33 | 19.79 | 31.32 | 15.54 | 51.07 | 53.86 | 26.65 | `u * (x + 100) / (w + 0.3)` |
| 23 | 39.80 | 70.56 | 87.00 | 2.33 | 19.78 | 31.17 | 15.38 | 50.87 | 54.55 | 26.52 | `u * (x + 300) * (x + 300) * if(w, 1 / w, 5)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 19 | 39.81 | 70.40 | 87.35 | 2.35 | 18.75 | 31.05 | 15.50 | 51.80 | 54.24 | 26.86 | `u * (x + 100) / (w * (v - u) / v + 0.4)` |
| 20 | 39.83 | 70.43 | 87.01 | 2.33 | 19.66 | 31.31 | 15.58 | 51.36 | 54.00 | 26.78 | `u * (x + 100) / (max(w - (y < 100), 0) + 0.4)` |
| 16 | 39.83 | 70.49 | 87.01 | 2.33 | 20.20 | 31.20 | 15.45 | 50.98 | 54.30 | 26.53 | `u * (x + 28) * if(w, 1 / w, 5)` |
| 10 | 39.85 | 70.38 | 87.36 | 2.34 | 18.64 | 31.89 | 15.72 | 51.69 | 53.48 | 27.11 | `u * (x + 300) / (w + 1)` |
| 17 | 39.88 | 70.40 | 87.08 | 2.33 | 20.14 | 31.53 | 15.63 | 51.22 | 53.77 | 26.79 | `u * (x + 300) * if(w, 1 / w, 3)` |
| 24 | 39.89 | 70.46 | 87.08 | 2.33 | 20.51 | 31.34 | 15.61 | 51.16 | 54.01 | 26.54 | `(u + 500) * (x + 300) / (w + 0.4)` |
| 9 | 39.92 | 70.46 | 87.38 | 2.35 | 18.39 | 31.66 | 15.55 | 51.83 | 54.61 | 27.01 | `u * (x + 28) / (w + 1)` |
| 15 | 40.17 | 70.49 | 87.42 | 2.35 | 19.89 | 32.01 | 15.58 | 51.69 | 54.86 | 27.26 | `(u + y) * (x + 32) / (w + 1)` |
| 11 | 40.61 | 70.49 | 87.02 | 2.33 | 22.93 | 31.58 | 15.34 | 51.01 | 58.34 | 26.45 | `u * (x + 28) / ((w + 1) * (w + 1))` |
| 14 | 41.04 | 70.35 | 87.99 | 2.36 | 18.61 | 34.47 | 17.23 | 52.97 | 54.99 | 30.40 | `u * v * (x + 32) / (w + 1)` |
| 13 | 41.07 | 70.49 | 87.94 | 2.36 | 18.70 | 34.31 | 16.79 | 52.74 | 56.13 | 30.15 | `v * (x + 24) / (w + 1)` |
| 12 | 42.55 | 70.51 | 87.34 | 2.33 | 28.93 | 33.60 | 16.79 | 53.49 | 62.47 | 27.48 | `u / (w + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.10 | 60.36 | 30.89 | `u` |
| 4 | 44.41 | 71.01 | 89.52 | 2.86 | 24.68 | 37.71 | 20.88 | 53.87 | 58.68 | 40.52 | `x` |
| 1 | 44.83 | 70.64 | 88.41 | 2.49 | 28.78 | 38.87 | 21.75 | 56.63 | 60.90 | 34.99 | `v` |
| 8 | 45.21 | 71.62 | 88.47 | 2.49 | 27.38 | 39.20 | 22.74 | 56.60 | 63.07 | 35.35 | `0` |
| 3 | 45.36 | 73.42 | 87.63 | 2.34 | 39.87 | 34.69 | 17.06 | 51.25 | 74.27 | 27.72 | `0 - w` |
| 5 | 48.26 | 72.37 | 89.49 | 2.45 | 38.21 | 43.09 | 24.78 | 54.96 | 68.31 | 40.66 | `y` |
| 7 | 48.80 | 75.66 | 89.38 | 2.42 | 42.41 | 39.36 | 22.64 | 54.59 | 76.89 | 35.81 | `0 - v` |
| 6 | 53.99 | 75.74 | 90.25 | 3.35 | 43.06 | 47.69 | 39.08 | 61.41 | 73.84 | 51.45 | `0 - u` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `u * (x + 300) * if(w, 1 / w, 3)` | mean 39.65; better on D, H | mean 39.88 | A -0.09, B +0.07, C +0.00, D -0.06, E +0.33, F +0.18, G +0.24, H -0.53, I +0.26 |
| 18 | `u * (x + 100) / (w + 0.3)` | mean 39.70; better on B, E, G, H | mean 39.78 | A -0.01, B -0.33, C -0.02, D +1.40, E -0.34, F -0.01, G -0.76, H -0.76, I -0.36 |
| 19 | `u * (x + 100) / (w * (v - u) / v + 0.4)` | mean 39.60; better on E, F, G, I, H | mean 39.81 | A -0.05, B -0.03, C -0.01, D +0.36, E -0.61, F -0.05, G -0.03, H -0.37, I -0.15 |
| 20 | `u * (x + 100) / (max(w - (y < 100), 0) + 0.4)` | mean 39.70; better on B, E, G, I | mean 39.83 | A -0.02, B -0.37, C -0.02, D +1.27, E -0.35, F +0.04, G -0.47, H -0.61, I -0.23 |
| 21 | `u * (x + 100) / (w + 0.4) * (1 + (u > 20 * y))` | mean 39.65; better on E, G, I, B | mean 39.76 | A -0.04, B -0.31, C -0.02, D +0.80, E -0.48, F +0.08, G -0.41, H -0.83, I -0.22 |
| 22 | `u * (x + 300) * if(w, 1 / min(w, 8), 4)` | mean 39.80; better on H, E, G | mean 39.78 | A -0.08, B +0.02, C +0.00, D -0.47, E +0.35, F +0.43, G +0.11, H -1.52, I +0.67 |
| 23 | `u * (x + 300) * (x + 300) * if(w, 1 / w, 5)` | mean 39.85; better on D, H, F | mean 39.80 | A +0.08, B -0.01, C +0.00, D -0.42, E -0.02, F -0.07, G -0.11, H +0.25, I -0.01 |
| 24 | `(u + 500) * (x + 300) / (w + 0.4)` | mean 39.75; better on B, E, G, I | mean 39.89 | A +0.08, B -0.28, C -0.01, D +1.88, E -0.55, F -0.11, G -0.53, H +0.53, I -0.57 |

## Where rule 21 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 116,876, v 116,876, w 0, x 50, y 88,166 | u 56,664, v 56,664, w 0, x 50, y 10,426 |
| B | 86.54% | 36% | 25% | u 14,282, v 14,282, w 0, x 140, y 13,616 | u 6,452, v 6,530, w 0, x 160, y 4,908 |
| C | 2.31% | 10% | 9% | u 14,363, v 14,363, w 0, x 94, y 13,389 | u 5,894, v 5,948, w 0, x 94, y 5,192 |
| D | 11.33% | 4% | 1% | u 6,230, v 6,296, w 0, x 699, y 3,590 | u 9,098, v 15,574, w 6, x 984, y 1,003 |
| E | 29.20% | 58% | 21% | u 11,333, v 11,392, w 0, x 185, y 8,604 | u 6,808, v 7,414, w 2, x 291, y 130 |
| F | 12.23% | 62% | 12% | u 13,639, v 14,413, w 0, x 578, y 5,030 | u 3,030, v 3,512, w 0, x 844, y 1,102 |
| G | 51.05% | 52% | 25% | u 56,675, v 56,682, w 0, x 43, y 55,480 | u 20,170, v 20,703, w 0, x 107, y 17,197 |
| H | 49.47% | 87% | 16% | u 12,256, v 12,279, w 0, x 44, y 11,964 | u 8,620, v 12,417, w 2, x 95, y 3,171 |
| I | 22.24% | 90% | 7% | u 1,878, v 1,890, w 0, x 102, y 1,446 | u 672, v 776, w 0, x 241, y 257 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 11,436, v 11,436, w 0, x 134, y 11,436; the loss came 114,531 steps later. Also in the draw, harmless to remove: u 10,102, v 10,136, w 1, x 148, y 34.
* removed: u 11,271, v 11,271, w 0, x 146, y 11,271; the loss came 549,142 steps later. Also in the draw, harmless to remove: u 3,447, v 3,447, w 0, x 147, y 3,447.
* removed: u 39,777, v 51,698, w 1, x 125, y 11,921; the loss came 1,037,633 steps later. Also in the draw, harmless to remove: u 7,578, v 7,578, w 0, x 159, y 7,578.
* removed: u 14,502, v 14,502, w 0, x 128, y 14,502; the loss came 334,344 steps later. Also in the draw, harmless to remove: u 5,423, v 29,964, w 2, x 174, y 15,101.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
