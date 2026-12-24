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
| 16 | 39.83 | 70.49 | 87.01 | 2.33 | 20.20 | 31.20 | 15.45 | 50.98 | 54.30 | 26.53 | `u * (x + 28) * if(w, 1 / w, 5)` |
| 10 | 39.85 | 70.38 | 87.36 | 2.34 | 18.64 | 31.89 | 15.72 | 51.69 | 53.48 | 27.11 | `u * (x + 300) / (w + 1)` |
| 9 | 39.92 | 70.46 | 87.38 | 2.35 | 18.39 | 31.66 | 15.55 | 51.83 | 54.61 | 27.01 | `u * (x + 28) / (w + 1)` |
| 15 | 40.17 | 70.49 | 87.42 | 2.35 | 19.89 | 32.01 | 15.58 | 51.69 | 54.86 | 27.26 | `(u + y) * (x + 32) / (w + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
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
| 9 | `u * (x + 28) / (w + 1)` | mean 40.60; better on D, F, G, H, I | mean 39.92 | A -0.04, B -0.52, C -0.00, D -11.56, E -4.93, F -3.33, G -3.26, H -5.75, I -3.87 |
| 10 | `u * (x + 300) / (w + 1)` | mean 40.90; better on D, E, F, I | mean 39.85 | A -0.11, B -0.55, C -0.02, D -11.31, E -4.70, F -3.16, G -3.41, H -6.88, I -3.77 |
| 11 | `u * (x + 28) / ((w + 1) * (w + 1))` | mean 40.70; better on E, F, G, I | mean 40.61 | A -0.00, B -0.89, C -0.03, D -7.02, E -5.02, F -3.54, G -4.09, H -2.03, I -4.43 |
| 12 | `u / (w + 1)` | mean 42.20; better on E, F, G, I | mean 42.55 | A +0.01, B -0.57, C -0.02, D -1.02, E -2.99, F -2.09, G -1.61, H +2.10, I -3.40 |
| 13 | `v * (x + 24) / (w + 1)` | mean 41.10; better on D, E, F, G, I | mean 41.07 | A -0.15, B -0.47, C -0.13, D -10.07, E -4.56, F -4.96, G -3.89, H -4.77, I -4.84 |
| 14 | `u * v * (x + 32) / (w + 1)` | mean 41.00; better on D, E, F, I | mean 41.04 | A -0.14, B +0.09, C +0.00, D -11.34, E -2.12, F -1.65, G -2.12, H -5.37, I -0.49 |
| 15 | `(u + y) * (x + 32) / (w + 1)` | mean 40.90; better on D, F, G, H | mean 40.17 | A -0.01, B -0.48, C -0.00, D -10.07, E -4.58, F -3.30, G -3.41, H -5.51, I -3.63 |
| 16 | `u * (x + 28) * if(w, 1 / w, 5)` | mean 40.80; better on E, F, G, I | mean 39.83 | A -0.00, B -0.90, C -0.02, D -9.75, E -5.39, F -3.43, G -4.11, H -6.07, I -4.36 |

## Where rule 16 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | u 71,408, v 71,408, w 0, x 50, y 61,226 | u 62,086, v 62,294, w 1, x 50, y 560 |
| B | 86.57% | 36% | 24% | u 12,095, v 12,095, w 0, x 140, y 11,380 | u 6,490, v 6,674, w 0, x 160, y 3,287 |
| C | 2.31% | 10% | 9% | u 12,959, v 12,959, w 0, x 94, y 12,074 | u 5,868, v 5,916, w 0, x 94, y 4,211 |
| D | 11.69% | 7% | 2% | u 2,005, v 2,030, w 0, x 535, y 1,112 | u 9,598, v 16,970, w 7, x 853, y 980 |
| E | 29.26% | 58% | 21% | u 9,087, v 9,131, w 0, x 184, y 6,575 | u 16,338, v 18,346, w 3, x 278, y 40 |
| F | 12.02% | 62% | 10% | u 13,459, v 14,230, w 0, x 570, y 5,089 | u 3,497, v 4,160, w 1, x 814, y 928 |
| G | 50.72% | 52% | 25% | u 58,279, v 58,279, w 0, x 43, y 56,946 | u 21,718, v 22,252, w 0, x 67, y 14,266 |
| H | 50.05% | 87% | 17% | u 11,173, v 11,173, w 0, x 44, y 10,874 | u 18,000, v 41,483, w 6, x 110, y 2,264 |
| I | 21.97% | 90% | 7% | u 1,676, v 1,688, w 0, x 102, y 1,328 | u 887, v 1,054, w 1, x 207, y 164 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 7,431, v 7,431, w 0, x 131, y 7,431; the loss came 184,152 steps later. Also in the draw, harmless to remove: u 4,636, v 4,636, w 0, x 142, y 4,636.
* removed: u 8,877, v 8,877, w 0, x 150, y 8,877; the loss came 28,966 steps later. Also in the draw, harmless to remove: u 3,559, v 3,560, w 1, x 152, y 1.
* removed: u 15,239, v 15,239, w 0, x 139, y 15,239; the loss came 22,144 steps later. Also in the draw, harmless to remove: u 5,099, v 5,099, w 0, x 168, y 5,099.
* removed: u 11,216, v 11,216, w 0, x 157, y 11,216; the loss came 297,614 steps later. Also in the draw, harmless to remove: u 5,856, v 5,856, w 0, x 161, y 5,856.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
