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
| 30 | 39.76 | 70.51 | 86.94 | 2.34 | 19.42 | 31.25 | 15.55 | 50.85 | 54.35 | 26.65 | `u * (x + 30) / ((u + 60000) * (w + 1) * if(u > y * 8, 1, min(w, 3) + 1))` |
| 26 | 39.77 | 70.45 | 87.07 | 2.34 | 19.18 | 31.05 | 15.61 | 51.45 | 54.09 | 26.71 | `u * (x + 30) / ((w + 1) * if(u > y * 8, 1, min(w, 3) + 1))` |
| 31 | 39.80 | 70.48 | 87.05 | 2.33 | 19.71 | 31.25 | 15.45 | 51.14 | 54.17 | 26.60 | `u * (x + 30) / ((w + 1) * (min(w, 2) + 1))` |
| 28 | 39.81 | 70.47 | 87.15 | 2.34 | 19.13 | 31.42 | 15.52 | 51.32 | 54.18 | 26.73 | `u * (x + 30) / if(w, w + w + 2, 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 18 | 39.83 | 70.48 | 87.02 | 2.33 | 20.20 | 31.18 | 15.42 | 51.04 | 54.25 | 26.52 | `u * (x + 30) / ((w + 1) * (min(w, 3) + 1))` |
| 17 | 39.83 | 70.48 | 87.23 | 2.35 | 18.70 | 31.67 | 15.88 | 51.20 | 53.82 | 27.14 | `u * (x + 30) / if(w, w + 6, 1)` |
| 15 | 39.84 | 70.47 | 87.26 | 2.35 | 18.42 | 31.65 | 15.70 | 51.51 | 54.13 | 27.03 | `u * (x + 30) / if(w, w + 3, 1)` |
| 21 | 39.84 | 70.44 | 87.18 | 2.35 | 18.27 | 31.41 | 15.86 | 51.72 | 54.27 | 27.08 | `u * (x + 30) / if(u > y * 20, w / 2 + 1, if(w, w + 3, 1))` |
| 25 | 39.87 | 70.55 | 87.29 | 2.35 | 19.02 | 32.06 | 15.78 | 50.43 | 54.28 | 27.02 | `u * (x + 30) / ((u + 50000) * if(w, w + 6, 1))` |
| 27 | 39.91 | 70.55 | 87.18 | 2.33 | 20.59 | 31.97 | 15.38 | 49.91 | 54.72 | 26.52 | `min(u, 40000) * (x + 30) / ((w + 1) * (min(w, 3) + 1))` |
| 29 | 39.91 | 70.45 | 87.41 | 2.36 | 17.82 | 31.74 | 15.82 | 51.95 | 54.36 | 27.30 | `u * u * (x + 30) / ((u + y) * if(w, w + 3, 1))` |
| 9 | 39.91 | 70.46 | 87.39 | 2.35 | 18.40 | 31.67 | 15.54 | 51.83 | 54.59 | 26.99 | `u * (x + 30) / (w + 1)` |
| 23 | 39.96 | 70.47 | 87.26 | 2.35 | 18.27 | 31.97 | 16.13 | 51.46 | 53.91 | 27.82 | `u * (x + 30) / if(w, min(w, 10) + 4, 1)` |
| 22 | 40.00 | 70.56 | 87.18 | 2.33 | 20.09 | 31.34 | 15.78 | 51.39 | 54.55 | 26.78 | `if(w, u / (w + 3), u + 2000) * (x + 30)` |
| 32 | 40.05 | 70.61 | 87.35 | 2.35 | 20.04 | 32.33 | 15.60 | 50.03 | 55.25 | 26.89 | `u * (x + 30) / ((u + 12000) * if(w, w + 3, 1))` |
| 20 | 40.06 | 70.61 | 87.30 | 2.36 | 18.35 | 31.85 | 15.91 | 51.63 | 55.35 | 27.16 | `u * (x + 30) * (x + 200) / if(w, w + 3, 1)` |
| 14 | 40.18 | 70.49 | 87.43 | 2.35 | 19.90 | 32.00 | 15.59 | 51.69 | 54.90 | 27.22 | `(u + y) * (x + 30) / (w + 1)` |
| 19 | 40.18 | 70.61 | 87.16 | 2.34 | 20.85 | 31.24 | 15.68 | 51.39 | 55.60 | 26.73 | `(u + 3000) * (x + 30) / if(w, w + 3, 1)` |
| 24 | 40.30 | 70.64 | 87.00 | 2.35 | 21.86 | 31.30 | 15.64 | 51.13 | 56.00 | 26.75 | `(u + 1500) * (x + 30) * (x + 200) / ((w + 1) * (min(w, 3) + 1))` |
| 13 | 40.33 | 70.47 | 87.66 | 2.36 | 18.30 | 32.77 | 15.92 | 52.23 | 55.18 | 28.03 | `u * v * (x + 30) * (x + 30) / ((w + 1) * (w + 1))` |
| 10 | 40.63 | 70.48 | 87.02 | 2.33 | 23.05 | 31.58 | 15.34 | 50.99 | 58.39 | 26.45 | `u * (x + 30) / ((w + 1) * (w + 1))` |
| 11 | 41.04 | 70.48 | 87.94 | 2.36 | 18.68 | 34.30 | 16.74 | 52.69 | 56.08 | 30.13 | `v * (x + 30) / (w + 1)` |
| 16 | 41.17 | 71.13 | 88.00 | 2.37 | 25.96 | 33.08 | 16.24 | 49.51 | 57.02 | 27.25 | `(x + 30) / (w + 1)` |
| 12 | 42.54 | 70.51 | 87.34 | 2.33 | 28.86 | 33.63 | 16.78 | 53.47 | 62.43 | 27.48 | `u / (w + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.10 | 60.36 | 30.88 | `u` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.63 | 37.69 | 20.86 | 53.90 | 58.67 | 40.48 | `x` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.74 | 38.87 | 21.75 | 56.61 | 60.90 | 34.99 | `v` |
| 8 | 45.21 | 71.63 | 88.47 | 2.49 | 27.37 | 39.17 | 22.73 | 56.61 | 63.07 | 35.38 | `0` |
| 3 | 45.35 | 73.44 | 87.62 | 2.34 | 39.95 | 34.67 | 17.08 | 51.25 | 74.09 | 27.70 | `0 - w` |
| 5 | 48.26 | 72.38 | 89.48 | 2.46 | 38.24 | 43.12 | 24.71 | 54.97 | 68.31 | 40.64 | `y` |
| 7 | 48.80 | 75.70 | 89.39 | 2.40 | 42.45 | 39.39 | 22.61 | 54.76 | 76.87 | 35.58 | `0 - v` |
| 6 | 53.97 | 75.82 | 90.25 | 3.36 | 42.63 | 47.76 | 39.02 | 61.31 | 73.80 | 51.77 | `0 - u` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `u * (x + 30) / ((u + 50000) * if(w, w + 6, 1))` | mean 39.75; better on B, G | mean 39.87 | A +0.07, B +0.06, C -0.00, D +0.32, E +0.38, F -0.09, G -0.77, H +0.46, I -0.12 |
| 26 | `u * (x + 30) / ((w + 1) * if(u > y * 8, 1, min(w, 3) + 1))` | mean 39.77; better on D, H | mean 39.77 | A -0.03, B +0.05, C +0.01, D -1.01, E -0.13, F +0.19, G +0.41, H -0.17, I +0.19 |
| 27 | `min(u, 40000) * (x + 30) / ((w + 1) * (min(w, 3) + 1))` | mean 39.78; better on G, B | mean 39.91 | A +0.07, B +0.16, C -0.00, D +0.39, E +0.80, F -0.04, G -1.13, H +0.46, I +0.01 |
| 28 | `u * (x + 30) / if(w, w + w + 2, 1)` | mean 39.80; better on E, F, I | mean 39.81 | A -0.00, B -0.12, C -0.01, D +0.71, E -0.23, F -0.17, G -0.19, H +0.05, I -0.30 |
| 29 | `u * u * (x + 30) / ((u + y) * if(w, w + 3, 1))` | mean 39.82; better on D, E, H | mean 39.91 | A -0.02, B +0.14, C +0.01, D -0.61, E +0.09, F +0.12, G +0.44, H +0.23, I +0.27 |
| 30 | `u * (x + 30) / ((u + 60000) * (w + 1) * if(u > y * 8, 1, min(w, 3) + 1))` | mean 39.73; better on D, G, B | mean 39.76 | A +0.03, B -0.08, C +0.01, D -0.78, E +0.08, F +0.13, G -0.19, H +0.09, I +0.13 |
| 31 | `u * (x + 30) / ((w + 1) * (min(w, 2) + 1))` | mean 39.79; better on D, H | mean 39.80 | A +0.00, B +0.04, C +0.00, D -0.49, E +0.07, F +0.03, G +0.09, H -0.09, I +0.09 |
| 32 | `u * (x + 30) / ((u + 12000) * if(w, w + 3, 1))` | mean 39.83; better on B, G, E | mean 40.05 | A +0.14, B +0.09, C -0.00, D +1.62, E +0.68, F -0.10, G -1.48, H +1.12, I -0.13 |

## Where rule 30 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.36% | 0% | 0% | u 62,299, v 62,299, w 0, x 50, y 52,279 | u 75,954, v 79,776, w 1, x 50, y 513 |
| B | 86.44% | 36% | 24% | u 12,420, v 12,424, w 0, x 139, y 11,580 | u 6,070, v 6,143, w 0, x 160, y 4,546 |
| C | 2.31% | 10% | 9% | u 13,632, v 13,632, w 0, x 94, y 12,597 | u 6,161, v 6,234, w 0, x 94, y 5,072 |
| D | 11.45% | 5% | 1% | u 4,231, v 4,357, w 0, x 695, y 2,325 | u 7,331, v 14,685, w 7, x 904, y 1,006 |
| E | 29.36% | 58% | 20% | u 10,708, v 10,760, w 0, x 186, y 8,040 | u 19,081, v 24,287, w 27, x 267, y 63 |
| F | 12.12% | 62% | 9% | u 13,398, v 14,376, w 0, x 598, y 4,510 | u 2,874, v 3,391, w 0, x 839, y 1,185 |
| G | 50.61% | 52% | 22% | u 61,338, v 61,352, w 0, x 43, y 60,204 | u 19,136, v 19,628, w 0, x 45, y 15,250 |
| H | 50.44% | 88% | 16% | u 13,601, v 13,620, w 0, x 44, y 13,309 | u 18,028, v 46,576, w 7, x 92, y 3,237 |
| I | 22.10% | 90% | 6% | u 1,934, v 1,955, w 0, x 102, y 1,498 | u 640, v 754, w 0, x 239, y 268 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 7,895, v 7,895, w 0, x 131, y 7,895; the loss came 153,709 steps later. Also in the draw, harmless to remove: u 5,080, v 5,100, w 1, x 152, y 20.
* removed: u 11,760, v 11,760, w 0, x 136, y 11,760; the loss came 142,442 steps later. Also in the draw, harmless to remove: u 1,694, v 1,694, w 0, x 165, y 1,694.
* removed: u 13,089, v 13,089, w 0, x 123, y 13,089; the loss came 750,177 steps later. Also in the draw, harmless to remove: u 4,194, v 4,194, w 0, x 148, y 4,194.
* removed: u 13,159, v 13,159, w 0, x 138, y 13,159; the loss came 315,584 steps later. Also in the draw, harmless to remove: u 10,228, v 10,228, w 0, x 176, y 10,228.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
