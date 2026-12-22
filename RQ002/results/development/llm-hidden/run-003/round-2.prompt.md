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
| 13 | 39.83 | 70.52 | 87.07 | 2.33 | 20.03 | 31.26 | 15.61 | 50.81 | 54.23 | 26.62 | `u * x * if(w, 1, 5) / (w + 1)` |
| 12 | 39.84 | 70.38 | 87.35 | 2.34 | 18.58 | 31.93 | 15.72 | 51.68 | 53.48 | 27.13 | `u * (x + 300) / (w + 1)` |
| 9 | 39.99 | 70.48 | 87.40 | 2.35 | 18.39 | 31.68 | 15.62 | 51.99 | 55.00 | 27.01 | `u * x / (w + 1)` |
| 15 | 40.21 | 70.48 | 87.46 | 2.36 | 17.68 | 32.27 | 16.25 | 52.21 | 54.93 | 28.29 | `u * x / (min(w, 6) + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 14 | 40.26 | 70.52 | 87.46 | 2.35 | 19.95 | 32.02 | 15.64 | 51.83 | 55.30 | 27.28 | `(u + y) * x / (w + 1)` |
| 16 | 40.52 | 70.36 | 87.63 | 2.35 | 19.75 | 33.10 | 16.13 | 52.28 | 55.09 | 28.01 | `u * v * x / ((w + 1) * (w + 1))` |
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
| 9 | `u * x / (w + 1)` | mean 40.60; better on D, E, F, G, H | mean 39.99 | A -0.01, B -0.51, C +0.00, D -11.56, E -4.91, F -3.26, G -3.11, H -5.37, I -3.88 |
| 10 | `v * x / (w + 1)` | mean 41.00; better on E, F, G, H, I | mean 41.20 | A -0.12, B -0.46, C -0.12, D -9.91, E -4.55, F -4.70, G -3.70, H -4.38, I -4.67 |
| 11 | `u / (w + 1)` | mean 42.50; better on B, E, F, G, I | mean 42.54 | A +0.02, B -0.56, C -0.02, D -1.09, E -2.98, F -2.08, G -1.62, H +2.06, I -3.40 |
| 12 | `u * (x + 300) / (w + 1)` | mean 41.00; better on E, F, H, I | mean 39.84 | A -0.11, B -0.56, C -0.02, D -11.36, E -4.66, F -3.17, G -3.42, H -6.88, I -3.76 |
| 13 | `u * x * if(w, 1, 5) / (w + 1)` | mean 40.70; better on B, E, F, G, I | mean 39.83 | A +0.03, B -0.84, C -0.02, D -9.92, E -5.33, F -3.28, G -4.28, H -6.14, I -4.27 |
| 14 | `(u + y) * x / (w + 1)` | mean 40.80; better on D, E, F, H | mean 40.26 | A +0.03, B -0.45, C -0.00, D -10.00, E -4.57, F -3.24, G -3.26, H -5.07, I -3.61 |
| 15 | `u * x / (min(w, 6) + 1)` | mean 40.70; better on D, E, F, H | mean 40.21 | A -0.01, B -0.45, C +0.00, D -12.26, E -4.32, F -2.64, G -2.88, H -5.44, I -2.60 |
| 16 | `u * v * x / ((w + 1) * (w + 1))` | mean 40.80; better on B, E, F, G, I | mean 40.52 | A -0.13, B -0.28, C -0.00, D -10.20, E -3.49, F -2.75, G -2.82, H -5.27, I -2.87 |

## Where rule 13 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.35% | 0% | 0% | u 51,919, v 51,919, w 0, x 50, y 44,418 | u 70,633, v 71,601, w 1, x 86, y 413 |
| B | 86.73% | 36% | 24% | u 10,266, v 10,266, w 0, x 139, y 9,588 | u 6,479, v 6,704, w 0, x 159, y 1,706 |
| C | 2.31% | 10% | 9% | u 11,426, v 11,426, w 0, x 94, y 10,586 | u 5,691, v 5,770, w 0, x 94, y 3,195 |
| D | 11.72% | 7% | 2% | u 1,205, v 1,212, w 0, x 463, y 1,032 | u 9,149, v 16,040, w 7, x 828, y 991 |
| E | 29.34% | 58% | 20% | u 8,864, v 8,894, w 0, x 182, y 6,247 | u 15,456, v 17,636, w 2, x 271, y 39 |
| F | 12.19% | 62% | 9% | u 13,648, v 14,464, w 0, x 589, y 4,230 | u 4,174, v 4,886, w 1, x 819, y 854 |
| G | 50.51% | 52% | 24% | u 58,549, v 58,549, w 0, x 43, y 57,236 | u 24,252, v 24,999, w 0, x 62, y 11,249 |
| H | 50.20% | 88% | 16% | u 11,796, v 11,803, w 0, x 44, y 11,556 | u 15,750, v 35,224, w 4, x 95, y 2,387 |
| I | 22.04% | 90% | 7% | u 1,585, v 1,595, w 0, x 102, y 1,238 | u 1,196, v 1,470, w 1, x 206, y 146 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 4,782, v 4,782, w 0, x 130, y 4,782; the loss came 7,647 steps later. Also in the draw, harmless to remove: u 3,499, v 4,767, w 1, x 138, y 1,268.
* removed: u 9,879, v 9,879, w 0, x 132, y 9,879; the loss came 328,175 steps later. Also in the draw, harmless to remove: u 4,494, v 4,494, w 0, x 147, y 4,494.
* removed: u 8,859, v 8,859, w 0, x 125, y 8,859; the loss came 350,386 steps later. Also in the draw, harmless to remove: u 14,121, v 21,807, w 1, x 158, y 7,686.
* removed: u 6,824, v 6,824, w 0, x 168, y 6,824; the loss came 38,160 steps later. Also in the draw, harmless to remove: u 1,615, v 1,615, w 0, x 176, y 1,615.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
