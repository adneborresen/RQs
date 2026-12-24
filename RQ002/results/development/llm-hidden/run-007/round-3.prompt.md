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
| 24 | 39.83 | 70.40 | 87.10 | 2.33 | 19.81 | 31.59 | 15.69 | 51.22 | 53.54 | 26.84 | `u * (x + 300) / (w + 0.4)` |
| 23 | 39.85 | 70.42 | 87.37 | 2.35 | 18.40 | 31.73 | 15.58 | 51.73 | 54.05 | 27.04 | `u * (x + 100) / (w + 1)` |
| 14 | 39.85 | 70.38 | 87.35 | 2.34 | 18.65 | 31.93 | 15.71 | 51.67 | 53.47 | 27.16 | `u * (x + 300) / (w + 1)` |
| 20 | 39.89 | 70.40 | 87.12 | 2.33 | 20.29 | 31.49 | 15.69 | 51.33 | 53.19 | 27.17 | `u * (x + 300) / (min(w * w, 30) + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 17 | 39.91 | 70.37 | 87.60 | 2.35 | 18.03 | 31.84 | 15.76 | 52.05 | 53.78 | 27.39 | `u * (x + 300) / (w * (v - u) / v + 1)` |
| 10 | 39.99 | 70.49 | 87.40 | 2.35 | 18.40 | 31.66 | 15.62 | 51.96 | 55.00 | 27.02 | `u * x / (w + 1)` |
| 15 | 40.04 | 70.48 | 87.38 | 2.36 | 17.92 | 31.15 | 15.68 | 52.09 | 55.36 | 27.91 | `u * x / (min(w, (v - u) / 1000) + 1)` |
| 16 | 40.21 | 70.50 | 87.51 | 2.36 | 18.91 | 31.96 | 15.72 | 52.17 | 55.43 | 27.35 | `max(u, y) * x / (w + 1)` |
| 22 | 40.26 | 70.36 | 87.35 | 2.34 | 20.03 | 32.12 | 15.82 | 51.94 | 55.32 | 27.09 | `u * u * x / ((w + 1) * (w + 1))` |
| 21 | 40.30 | 70.37 | 87.43 | 2.36 | 18.19 | 33.11 | 16.81 | 52.17 | 53.25 | 29.03 | `u * (x + 300) / (min(w * w, 16 * y / u) + 1)` |
| 19 | 40.40 | 70.37 | 87.56 | 2.36 | 17.49 | 33.45 | 16.99 | 52.36 | 53.50 | 29.48 | `u * (x + 300) / (min(w, 8 * y / u) + 1)` |
| 13 | 40.78 | 70.50 | 87.18 | 2.33 | 23.22 | 31.62 | 15.25 | 51.49 | 58.98 | 26.46 | `u * x / (w * w + 1)` |
| 18 | 40.88 | 70.37 | 87.35 | 2.34 | 22.58 | 31.42 | 15.55 | 51.70 | 59.72 | 26.88 | `u * (x + 300) / (w * w * (v - u) / v + 1)` |
| 9 | 41.03 | 70.48 | 87.94 | 2.40 | 16.49 | 34.08 | 17.38 | 53.20 | 56.28 | 31.02 | `u * x` |
| 11 | 41.20 | 70.52 | 87.95 | 2.37 | 18.81 | 34.33 | 17.05 | 52.93 | 56.50 | 30.33 | `v * x / (w + 1)` |
| 12 | 42.55 | 70.51 | 87.34 | 2.33 | 28.93 | 33.62 | 16.79 | 53.48 | 62.46 | 27.48 | `u / (w + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `u` |
| 4 | 44.41 | 71.00 | 89.53 | 2.86 | 24.64 | 37.69 | 20.88 | 53.89 | 58.68 | 40.51 | `x` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.73 | 38.87 | 21.74 | 56.62 | 60.89 | 34.99 | `v` |
| 8 | 45.21 | 71.62 | 88.47 | 2.50 | 27.33 | 39.18 | 22.75 | 56.60 | 63.08 | 35.37 | `0` |
| 3 | 45.36 | 73.44 | 87.64 | 2.34 | 39.91 | 34.65 | 17.08 | 51.22 | 74.19 | 27.73 | `0 - w` |
| 5 | 48.23 | 72.38 | 89.48 | 2.45 | 37.98 | 43.11 | 24.74 | 54.96 | 68.31 | 40.68 | `y` |
| 7 | 48.69 | 75.68 | 89.36 | 2.40 | 42.16 | 39.22 | 22.60 | 54.61 | 76.70 | 35.44 | `0 - v` |
| 6 | 54.13 | 75.82 | 90.25 | 3.35 | 43.28 | 47.78 | 39.48 | 61.39 | 73.82 | 51.97 | `0 - u` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `u * (x + 300) / (w * (v - u) / v + 1)` | mean 39.70; better on D, E, H | mean 39.91 | A -0.01, B +0.25, C +0.01, D -0.62, E -0.09, F +0.05, G +0.38, H +0.31, I +0.23 |
| 18 | `u * (x + 300) / (w * w * (v - u) / v + 1)` | mean 39.80; better on B, E, F, G, I | mean 40.88 | A -0.01, B +0.00, C -0.00, D +3.93, E -0.51, F -0.16, G +0.03, H +6.25, I -0.28 |
| 19 | `u * (x + 300) / (min(w, 8 * y / u) + 1)` | mean 39.75; better on D, E, H | mean 40.40 | A -0.01, B +0.21, C +0.02, D -1.16, E +1.52, F +1.28, G +0.68, H +0.03, I +2.32 |
| 20 | `u * (x + 300) / (min(w * w, 30) + 1)` | mean 39.75; better on B, E, F, G, I | mean 39.89 | A +0.02, B -0.23, C -0.01, D +1.64, E -0.44, F -0.02, G -0.34, H -0.28, I +0.01 |
| 21 | `u * (x + 300) / (min(w * w, 16 * y / u) + 1)` | mean 39.80; better on B, E, F, G, I | mean 40.30 | A -0.01, B +0.08, C +0.02, D -0.46, E +1.18, F +1.10, G +0.49, H -0.22, I +1.87 |
| 22 | `u * u * x / ((w + 1) * (w + 1))` | mean 40.00; better on A, G, H | mean 40.26 | A -0.13, B -0.05, C -0.01, D +1.63, E +0.46, F +0.20, G -0.03, H +0.33, I +0.06 |
| 23 | `u * (x + 100) / (w + 1)` | mean 39.83; better on D, E, I | mean 39.85 | A +0.04, B +0.02, C +0.01, D -0.25, E -0.20, F -0.13, G +0.06, H +0.57, I -0.12 |
| 24 | `u * (x + 300) / (w + 0.4)` | mean 39.90; better on B, F, G, I | mean 39.83 | A +0.02, B -0.25, C -0.01, D +1.16, E -0.34, F -0.02, G -0.46, H +0.07, I -0.32 |

## Where rule 24 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | u 71,640, v 71,640, w 0, x 50, y 60,483 | u 43,934, v 45,545, w 1, x 86, y 675 |
| B | 86.62% | 36% | 25% | u 13,287, v 13,287, w 0, x 140, y 12,562 | u 6,690, v 6,825, w 0, x 161, y 4,249 |
| C | 2.31% | 10% | 9% | u 13,732, v 13,732, w 0, x 94, y 12,757 | u 6,107, v 6,203, w 0, x 94, y 4,824 |
| D | 11.41% | 5% | 1% | u 4,419, v 4,556, w 0, x 692, y 2,970 | u 10,048, v 17,362, w 7, x 934, y 981 |
| E | 29.64% | 58% | 24% | u 8,658, v 8,706, w 0, x 187, y 6,607 | u 9,601, v 10,838, w 2, x 301, y 63 |
| F | 12.27% | 62% | 13% | u 11,138, v 11,554, w 0, x 569, y 5,106 | u 2,835, v 3,384, w 1, x 844, y 930 |
| G | 50.86% | 52% | 28% | u 49,926, v 49,926, w 0, x 43, y 48,878 | u 22,416, v 23,160, w 0, x 118, y 15,668 |
| H | 48.91% | 87% | 17% | u 7,530, v 7,551, w 0, x 44, y 7,248 | u 11,201, v 31,105, w 7, x 172, y 1,696 |
| I | 22.26% | 90% | 8% | u 1,510, v 1,526, w 0, x 102, y 1,213 | u 716, v 834, w 1, x 275, y 215 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 8,408, v 8,408, w 0, x 171, y 8,408; the loss came 53,643 steps later. Also in the draw, harmless to remove: u 27,522, v 27,526, w 1, x 172, y 4.
* removed: u 13,062, v 13,062, w 0, x 137, y 13,062; the loss came 385,029 steps later. Also in the draw, harmless to remove: u 12,277, v 12,306, w 1, x 140, y 29.
* removed: u 12,459, v 12,459, w 0, x 142, y 12,459; the loss came 225,949 steps later. Also in the draw, harmless to remove: u 27,687, v 27,733, w 1, x 142, y 46.
* removed: u 12,419, v 12,419, w 0, x 127, y 12,419; the loss came 47,370 steps later. Also in the draw, harmless to remove: u 3,698, v 3,698, w 0, x 163, y 3,698.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
