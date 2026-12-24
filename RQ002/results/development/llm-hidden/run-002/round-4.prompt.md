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
| 28 | 39.69 | 70.45 | 87.12 | 2.33 | 19.77 | 30.95 | 15.66 | 51.31 | 52.96 | 26.63 | `(u + 500) * (x + 300) * (u / v + 0.5) / (min(w, 8) + 0.6)` |
| 26 | 39.72 | 70.46 | 87.19 | 2.33 | 19.15 | 31.59 | 15.81 | 51.32 | 52.93 | 26.72 | `(u + 500) * (x + 300) / (min(w, 3) + 0.2 * w + 0.5)` |
| 31 | 39.75 | 70.43 | 87.20 | 2.33 | 19.25 | 31.46 | 15.50 | 51.40 | 53.72 | 26.47 | `(u + 200) * (x + 200) / (w + 0.6)` |
| 27 | 39.78 | 70.42 | 87.46 | 2.35 | 17.87 | 31.98 | 15.86 | 51.88 | 53.12 | 27.03 | `(u + 500) * (x + 300) / (min(w, 5) * (1.5 - u / v) + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 18 | 39.81 | 70.43 | 87.34 | 2.33 | 19.09 | 31.58 | 15.53 | 51.64 | 53.79 | 26.53 | `(u + 500) * (x + 300) / (w + 1)` |
| 25 | 39.82 | 70.43 | 87.21 | 2.33 | 19.83 | 31.05 | 15.54 | 51.46 | 54.06 | 26.50 | `(u + 500) * (x + 300) * (u / v + 0.3) / (w + 1)` |
| 19 | 39.83 | 70.38 | 87.22 | 2.33 | 19.36 | 31.36 | 15.67 | 51.52 | 53.70 | 26.91 | `u * (x + 300) * (u / v + 0.3) / (w + 1)` |
| 29 | 39.84 | 70.42 | 87.61 | 2.34 | 18.53 | 31.86 | 15.73 | 52.09 | 53.39 | 26.59 | `(u + 500) * (x + 300) / (w * 30000 / (u + 30000) + 1)` |
| 12 | 39.84 | 70.38 | 87.36 | 2.34 | 18.59 | 31.91 | 15.71 | 51.67 | 53.49 | 27.11 | `u * (x + 300) / (w + 1)` |
| 23 | 39.85 | 70.41 | 87.36 | 2.34 | 18.48 | 31.74 | 15.59 | 51.71 | 53.94 | 27.04 | `u * (x + 120) / (w + 1)` |
| 17 | 39.85 | 70.41 | 87.03 | 2.33 | 20.18 | 31.53 | 15.71 | 51.06 | 53.60 | 26.79 | `u * (x + 300) / (w + 0.3)` |
| 30 | 39.87 | 70.48 | 87.20 | 2.33 | 19.65 | 31.85 | 15.42 | 51.08 | 54.37 | 26.49 | `(u + 500) / (u + 100000) * (x + 300) / (w + 1)` |
| 22 | 39.88 | 70.40 | 87.20 | 2.34 | 18.61 | 32.21 | 16.22 | 51.39 | 52.63 | 27.87 | `u * (x + 300) / (min(w, 4) + 0.4)` |
| 32 | 39.88 | 70.40 | 87.36 | 2.35 | 17.91 | 31.96 | 15.64 | 51.66 | 53.73 | 27.91 | `(u / (w + 1) + 200) * (x + 300)` |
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
| 25 | `(u + 500) * (x + 300) * (u / v + 0.3) / (w + 1)` | mean 39.83; better on E, G, B | mean 39.82 | A +0.00, B -0.13, C -0.00, D +0.74, E -0.53, F +0.01, G -0.18, H +0.27, I -0.02 |
| 26 | `(u + 500) * (x + 300) / (min(w, 3) + 0.2 * w + 0.5)` | mean 39.76; better on H, G, B | mean 39.72 | A +0.03, B -0.15, C -0.00, D +0.06, E +0.01, F +0.29, G -0.32, H -0.86, I +0.19 |
| 27 | `(u + 500) * (x + 300) / (min(w, 5) * (1.5 - u / v) + 1)` | mean 39.80; better on H, D, G | mean 39.78 | A -0.01, B +0.12, C +0.02, D -1.21, E +0.40, F +0.33, G +0.24, H -0.67, I +0.51 |
| 28 | `(u + 500) * (x + 300) * (u / v + 0.5) / (min(w, 8) + 0.6)` | mean 39.77; better on H, G, B | mean 39.69 | A +0.07, B -0.11, C -0.00, D +0.41, E -0.42, F -0.01, G -0.21, H -0.74, I -0.28 |
| 29 | `(u + 500) * (x + 300) / (w * 30000 / (u + 30000) + 1)` | mean 39.82; better on D, H | mean 39.84 | A -0.01, B +0.26, C +0.01, D -0.56, E +0.28, F +0.20, G +0.45, H -0.40, I +0.06 |
| 30 | `(u + 500) / (u + 100000) * (x + 300) / (w + 1)` | mean 39.86; better on G, B, A | mean 39.87 | A +0.05, B -0.14, C -0.00, D +0.56, E +0.27, F -0.11, G -0.56, H +0.57, I -0.03 |
| 31 | `(u + 200) * (x + 200) / (w + 0.6)` | mean 39.80; better on G, B, D | mean 39.75 | A +0.00, B -0.15, C -0.00, D +0.17, E -0.12, F -0.02, G -0.24, H -0.08, I -0.06 |
| 32 | `(u / (w + 1) + 200) * (x + 300)` | mean 39.80; better on D, H | mean 39.88 | A -0.03, B +0.01, C +0.01, D -1.18, E +0.38, F +0.11, G +0.02, H -0.07, I +1.38 |

## Where rule 28 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | u 83,678, v 83,678, w 0, x 50, y 72,798 | u 52,314, v 52,314, w 1, x 86, y 698 |
| B | 86.62% | 36% | 25% | u 13,586, v 13,586, w 0, x 140, y 12,764 | u 6,518, v 6,630, w 0, x 161, y 4,670 |
| C | 2.31% | 10% | 9% | u 13,678, v 13,678, w 0, x 94, y 12,730 | u 5,958, v 6,054, w 0, x 94, y 4,876 |
| D | 11.39% | 4% | 1% | u 5,206, v 5,325, w 0, x 699, y 3,313 | u 8,766, v 15,267, w 6, x 1,014, y 998 |
| E | 29.05% | 58% | 20% | u 10,418, v 10,439, w 0, x 188, y 8,132 | u 4,878, v 5,288, w 1, x 324, y 177 |
| F | 12.25% | 62% | 12% | u 12,326, v 12,808, w 0, x 556, y 5,402 | u 3,024, v 3,569, w 1, x 833, y 992 |
| G | 50.92% | 52% | 27% | u 49,967, v 49,970, w 0, x 43, y 49,210 | u 21,260, v 21,908, w 0, x 117, y 16,236 |
| H | 48.31% | 87% | 16% | u 10,586, v 10,600, w 0, x 44, y 10,226 | u 8,060, v 14,196, w 3, x 120, y 2,591 |
| I | 22.10% | 90% | 7% | u 1,470, v 1,474, w 0, x 102, y 1,179 | u 802, v 942, w 1, x 241, y 189 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 26,289, v 26,289, w 0, x 101, y 26,289; the loss came 314,166 steps later. Also in the draw, harmless to remove: u 3,470, v 3,470, w 0, x 137, y 3,470.
* removed: u 14,281, v 14,281, w 0, x 160, y 14,281; the loss came 254,059 steps later. Also in the draw, harmless to remove: u 122,887, v 215,252, w 8, x 175, y 28,537.
* removed: u 12,664, v 12,664, w 0, x 130, y 12,664; the loss came 160,588 steps later. Also in the draw, harmless to remove: u 6,225, v 6,225, w 0, x 156, y 6,225.
* removed: u 10,415, v 10,415, w 0, x 142, y 10,415; the loss came 130,544 steps later. Also in the draw, harmless to remove: u 1,421, v 1,421, w 0, x 147, y 1,421.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
