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
| 19 | 39.75 | 70.45 | 87.06 | 2.33 | 19.66 | 31.36 | 15.64 | 50.96 | 53.63 | 26.68 | `u * (x + 100) * if(w, 1, 3) / (w + 1)` |
| 13 | 39.83 | 70.52 | 87.07 | 2.33 | 20.03 | 31.26 | 15.61 | 50.81 | 54.23 | 26.62 | `u * x * if(w, 1, 5) / (w + 1)` |
| 18 | 39.84 | 70.41 | 87.04 | 2.33 | 20.16 | 31.52 | 15.71 | 51.06 | 53.58 | 26.75 | `u * (x + 300) / (w + 0.3)` |
| 12 | 39.84 | 70.38 | 87.35 | 2.34 | 18.58 | 31.93 | 15.72 | 51.68 | 53.48 | 27.13 | `u * (x + 300) / (w + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 17 | 39.86 | 70.45 | 87.05 | 2.33 | 20.57 | 31.53 | 15.90 | 50.68 | 53.44 | 26.82 | `u * (x + 300) * if(w, 1, 5) / (w + 1)` |
| 9 | 39.99 | 70.48 | 87.40 | 2.35 | 18.39 | 31.68 | 15.62 | 51.99 | 55.00 | 27.01 | `u * x / (w + 1)` |
| 24 | 40.07 | 70.56 | 87.21 | 2.33 | 21.71 | 31.57 | 16.10 | 50.33 | 53.95 | 26.84 | `u * (x + 300) * if(w, 1, 15) / (w + 1)` |
| 21 | 40.07 | 70.38 | 87.02 | 2.35 | 19.46 | 32.29 | 16.60 | 51.64 | 52.79 | 28.12 | `u * (x + 300) / (min(w, 30 * y / u) + 0.3)` |
| 22 | 40.19 | 70.48 | 87.28 | 2.33 | 21.47 | 32.08 | 16.01 | 50.88 | 54.00 | 27.17 | `(u + y) * (x + 300) * if(w, 1, 3) / (w + 1)` |
| 15 | 40.21 | 70.48 | 87.46 | 2.36 | 17.68 | 32.27 | 16.25 | 52.21 | 54.93 | 28.29 | `u * x / (min(w, 6) + 1)` |
| 14 | 40.26 | 70.52 | 87.46 | 2.35 | 19.95 | 32.02 | 15.64 | 51.83 | 55.30 | 27.28 | `(u + y) * x / (w + 1)` |
| 20 | 40.32 | 70.37 | 86.99 | 2.35 | 20.17 | 32.45 | 16.79 | 51.71 | 53.63 | 28.42 | `u * (x + 300) / (if(u > 20 * y, 0, w) + 0.3)` |
| 16 | 40.52 | 70.36 | 87.63 | 2.35 | 19.75 | 33.10 | 16.13 | 52.28 | 55.09 | 28.01 | `u * v * x / ((w + 1) * (w + 1))` |
| 23 | 40.80 | 70.55 | 87.01 | 2.33 | 24.16 | 31.57 | 15.44 | 50.52 | 59.15 | 26.48 | `u * x * if(w, 1, 5) / (w * w + 1)` |
| 10 | 41.20 | 70.51 | 87.95 | 2.37 | 18.88 | 34.33 | 17.05 | 52.91 | 56.50 | 30.33 | `v * x / (w + 1)` |
| 11 | 42.54 | 70.51 | 87.35 | 2.33 | 28.86 | 33.61 | 16.81 | 53.48 | 62.43 | 27.49 | `u / (w + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.10 | 60.37 | 30.89 | `u` |
| 4 | 44.41 | 71.01 | 89.53 | 2.86 | 24.61 | 37.71 | 20.91 | 53.88 | 58.67 | 40.48 | `x` |
| 1 | 44.83 | 70.63 | 88.41 | 2.49 | 28.79 | 38.87 | 21.75 | 56.62 | 60.88 | 35.00 | `v` |
| 8 | 45.22 | 71.62 | 88.47 | 2.49 | 27.37 | 39.22 | 22.75 | 56.61 | 63.04 | 35.38 | `0` |
| 3 | 45.40 | 73.45 | 87.63 | 2.34 | 40.17 | 34.70 | 17.08 | 51.30 | 74.22 | 27.75 | `0 - w` |
| 5 | 48.25 | 72.38 | 89.47 | 2.46 | 38.06 | 43.13 | 24.77 | 54.97 | 68.34 | 40.64 | `y` |
| 7 | 48.73 | 75.60 | 89.41 | 2.40 | 42.14 | 39.27 | 22.77 | 54.59 | 76.76 | 35.64 | `0 - v` |
| 6 | 54.02 | 75.78 | 90.25 | 3.36 | 43.09 | 47.79 | 39.15 | 61.28 | 73.67 | 51.83 | `0 - u` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `u * (x + 300) * if(w, 1, 5) / (w + 1)` | mean 39.65; better on D, H | mean 39.86 | A -0.06, B -0.02, C -0.01, D +0.53, E +0.28, F +0.29, G -0.13, H -0.79, I +0.20 |
| 18 | `u * (x + 300) / (w + 0.3)` | mean 39.68; better on B, E, G, H | mean 39.84 | A +0.03, B -0.31, C -0.01, D +1.57, E -0.41, F -0.01, G -0.62, H +0.10, I -0.38 |
| 19 | `u * (x + 100) * if(w, 1, 3) / (w + 1)` | mean 39.63; better on D, H | mean 39.75 | A -0.07, B -0.01, C -0.00, D -0.37, E +0.11, F +0.04, G +0.14, H -0.60, I +0.06 |
| 20 | `u * (x + 300) / (if(u > 20 * y, 0, w) + 0.3)` | mean 39.60; better on A, E, G, H | mean 40.32 | A -0.01, B -0.37, C +0.02, D +1.59, E +0.52, F +1.08, G +0.03, H +0.15, I +1.29 |
| 21 | `u * (x + 300) / (min(w, 30 * y / u) + 0.3)` | mean 39.60; better on A, D, E, H | mean 40.07 | A -0.00, B -0.34, C +0.01, D +0.88, E +0.36, F +0.88, G -0.04, H -0.70, I +0.99 |
| 22 | `(u + y) * (x + 300) * if(w, 1, 3) / (w + 1)` | mean 39.85; better on B, E, G, H | mean 40.19 | A -0.04, B -0.18, C -0.02, D +1.52, E +0.06, F +0.37, G -0.96, H -1.30, I -0.10 |
| 23 | `u * x * if(w, 1, 5) / (w * w + 1)` | mean 40.00; better on E, F, I | mean 40.80 | A +0.03, B -0.06, C -0.01, D +4.13, E +0.31, F -0.17, G -0.29, H +4.92, I -0.14 |
| 24 | `u * (x + 300) * if(w, 1, 15) / (w + 1)` | mean 39.80; better on B, E, G, I | mean 40.07 | A +0.04, B +0.14, C -0.01, D +1.68, E +0.31, F +0.50, G -0.48, H -0.28, I +0.22 |

## Where rule 19 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.31% | 0% | 0% | u 65,772, v 65,772, w 0, x 50, y 53,526 | u 53,800, v 55,031, w 1, x 68, y 548 |
| B | 86.62% | 36% | 25% | u 11,968, v 11,968, w 0, x 140, y 11,311 | u 6,792, v 6,936, w 0, x 160, y 3,090 |
| C | 2.31% | 10% | 9% | u 12,773, v 12,773, w 0, x 94, y 11,792 | u 5,755, v 5,828, w 0, x 94, y 4,107 |
| D | 11.49% | 5% | 1% | u 3,336, v 3,393, w 0, x 693, y 2,196 | u 9,574, v 16,412, w 7, x 903, y 986 |
| E | 29.44% | 58% | 22% | u 9,026, v 9,062, w 0, x 184, y 6,696 | u 13,023, v 14,842, w 2, x 285, y 44 |
| F | 12.20% | 62% | 12% | u 13,008, v 13,505, w 0, x 568, y 4,682 | u 3,835, v 4,511, w 1, x 821, y 866 |
| G | 50.68% | 52% | 27% | u 51,916, v 51,916, w 0, x 43, y 50,881 | u 22,350, v 23,000, w 0, x 116, y 13,510 |
| H | 49.29% | 87% | 17% | u 9,306, v 9,316, w 0, x 44, y 9,039 | u 12,536, v 28,559, w 5, x 119, y 2,170 |
| I | 22.15% | 90% | 7% | u 1,538, v 1,545, w 0, x 102, y 1,210 | u 878, v 1,044, w 1, x 239, y 180 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 8,085, v 8,085, w 0, x 140, y 8,085; the loss came 237,551 steps later. Also in the draw, harmless to remove: u 39,142, v 39,149, w 1, x 170, y 7.
* removed: u 17,672, v 17,672, w 0, x 142, y 17,672; the loss came 381,183 steps later. Also in the draw, harmless to remove: u 66,043, v 84,991, w 3, x 177, y 5,072.
* removed: u 10,352, v 10,352, w 0, x 134, y 10,352; the loss came 148,583 steps later. Also in the draw, harmless to remove: u 4,252, v 4,252, w 0, x 145, y 4,252.
* removed: u 10,873, v 10,873, w 0, x 144, y 10,873; the loss came 237,799 steps later. Also in the draw, harmless to remove: u 7,880, v 7,880, w 0, x 160, y 7,880.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
