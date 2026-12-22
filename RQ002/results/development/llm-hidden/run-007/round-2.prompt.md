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
| 14 | 39.85 | 70.38 | 87.35 | 2.34 | 18.65 | 31.93 | 15.71 | 51.67 | 53.47 | 27.16 | `u * (x + 300) / (w + 1)` |
| 10 | 39.99 | 70.49 | 87.40 | 2.35 | 18.40 | 31.66 | 15.62 | 51.96 | 55.00 | 27.02 | `u * x / (w + 1)` |
| 15 | 40.04 | 70.48 | 87.38 | 2.36 | 17.92 | 31.15 | 15.68 | 52.09 | 55.36 | 27.91 | `u * x / (min(w, (v - u) / 1000) + 1)` |
| 16 | 40.21 | 70.50 | 87.51 | 2.36 | 18.91 | 31.96 | 15.72 | 52.17 | 55.43 | 27.35 | `max(u, y) * x / (w + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 13 | 40.78 | 70.50 | 87.18 | 2.33 | 23.22 | 31.62 | 15.25 | 51.49 | 58.98 | 26.46 | `u * x / (w * w + 1)` |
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
| 9 | `u * x` | mean 41.60; better on D, G, H | mean 41.03 | A -0.01, B +0.03, C +0.04, D -13.45, E -2.52, F -1.50, G -1.89, H -4.08, I +0.15 |
| 10 | `u * x / (w + 1)` | mean 40.00; better on E, F, G, H, I | mean 39.99 | A -0.01, B -0.51, C +0.00, D -11.55, E -4.94, F -3.26, G -3.13, H -5.36, I -3.85 |
| 11 | `v * x / (w + 1)` | mean 40.50; better on E, F, G, I | mean 41.20 | A -0.12, B -0.46, C -0.12, D -9.92, E -4.54, F -4.70, G -3.69, H -4.39, I -4.66 |
| 12 | `u / (w + 1)` | mean 42.20; better on E, F, G, I | mean 42.55 | A +0.02, B -0.57, C -0.02, D -1.01, E -2.97, F -2.09, G -1.62, H +2.10, I -3.39 |
| 13 | `u * x / (w * w + 1)` | mean 40.10; better on E, F, G, I | mean 40.78 | A +0.01, B -0.73, C -0.02, D -6.73, E -4.98, F -3.64, G -3.61, H -1.38, I -4.41 |
| 14 | `u * (x + 300) / (w + 1)` | mean 40.30; better on E, F, G, H | mean 39.85 | A -0.11, B -0.56, C -0.02, D -11.30, E -4.67, F -3.17, G -3.42, H -6.89, I -3.72 |
| 15 | `u * x / (min(w, (v - u) / 1000) + 1)` | mean 40.20; better on B, G, H, E | mean 40.04 | A -0.01, B -0.53, C +0.01, D -12.02, E -5.45, F -3.20, G -3.01, H -5.00, I -2.96 |
| 16 | `max(u, y) * x / (w + 1)` | mean 40.70; better on E, G, H, I | mean 40.21 | A +0.01, B -0.39, C +0.00, D -11.03, E -4.63, F -3.17, G -2.92, H -4.93, I -3.53 |

## Where rule 14 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | u 96,720, v 96,720, w 0, x 50, y 70,956 | u 49,254, v 49,254, w 0, x 86, y 3,257 |
| B | 86.90% | 36% | 26% | u 15,078, v 15,078, w 0, x 139, y 14,350 | u 6,774, v 6,894, w 0, x 160, y 5,230 |
| C | 2.32% | 10% | 9% | u 15,178, v 15,184, w 0, x 94, y 14,076 | u 6,550, v 6,589, w 0, x 94, y 5,917 |
| D | 11.27% | 3% | 1% | u 8,128, v 8,421, w 0, x 700, y 4,947 | u 9,791, v 16,288, w 7, x 966, y 984 |
| E | 29.95% | 59% | 24% | u 10,925, v 11,024, w 0, x 191, y 8,539 | u 5,946, v 6,512, w 1, x 310, y 132 |
| F | 12.39% | 63% | 15% | u 12,657, v 13,290, w 0, x 593, y 5,950 | u 2,740, v 3,084, w 0, x 878, y 1,178 |
| G | 51.20% | 52% | 27% | u 54,309, v 54,330, w 0, x 43, y 52,734 | u 21,234, v 21,662, w 0, x 115, y 17,671 |
| H | 48.85% | 87% | 16% | u 11,006, v 11,015, w 0, x 44, y 10,700 | u 7,226, v 10,754, w 2, x 119, y 2,590 |
| I | 22.52% | 90% | 8% | u 1,820, v 1,850, w 0, x 102, y 1,480 | u 649, v 724, w 0, x 276, y 294 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 13,906, v 13,906, w 0, x 148, y 13,906; the loss came 318,985 steps later. Also in the draw, harmless to remove: u 4,672, v 4,672, w 0, x 148, y 4,672.
* removed: u 10,889, v 10,889, w 0, x 143, y 10,889; the loss came 142,425 steps later. Also in the draw, harmless to remove: u 10,307, v 10,307, w 0, x 159, y 10,307.
* removed: u 14,834, v 14,834, w 0, x 102, y 14,834; the loss came 1,086,795 steps later. Also in the draw, harmless to remove: u 13,078, v 13,078, w 0, x 150, y 13,078.
* removed: u 10,243, v 10,243, w 0, x 139, y 10,243; the loss came 21,500 steps later. Also in the draw, harmless to remove: u 3,071, v 3,071, w 0, x 168, y 3,071.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
