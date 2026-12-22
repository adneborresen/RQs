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
| 15 | 39.84 | 70.47 | 87.26 | 2.35 | 18.42 | 31.65 | 15.70 | 51.51 | 54.13 | 27.03 | `u * (x + 30) / if(w, w + 3, 1)` |
| 9 | 39.91 | 70.46 | 87.39 | 2.35 | 18.40 | 31.67 | 15.54 | 51.83 | 54.59 | 26.99 | `u * (x + 30) / (w + 1)` |
| 14 | 40.18 | 70.49 | 87.43 | 2.35 | 19.90 | 32.00 | 15.59 | 51.69 | 54.90 | 27.22 | `(u + y) * (x + 30) / (w + 1)` |
| 13 | 40.33 | 70.47 | 87.66 | 2.36 | 18.30 | 32.77 | 15.92 | 52.23 | 55.18 | 28.03 | `u * v * (x + 30) * (x + 30) / ((w + 1) * (w + 1))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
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
| 9 | `u * (x + 30) / (w + 1)` | mean 40.60; better on D, E, F, G, H, I | mean 39.91 | A -0.03, B -0.53, C -0.00, D -11.55, E -4.92, F -3.35, G -3.27, H -5.78, I -3.89 |
| 10 | `u * (x + 30) / ((w + 1) * (w + 1))` | mean 40.70; better on E, F, G, H, I | mean 40.63 | A -0.01, B -0.89, C -0.03, D -6.90, E -5.00, F -3.55, G -4.11, H -1.98, I -4.43 |
| 11 | `v * (x + 30) / (w + 1)` | mean 41.00; better on E, F, G, H, I | mean 41.04 | A -0.15, B -0.47, C -0.13, D -10.06, E -4.56, F -5.01, G -3.92, H -4.82, I -4.87 |
| 12 | `u / (w + 1)` | mean 42.50; better on B, E, F, G, I | mean 42.54 | A +0.02, B -0.57, C -0.02, D -1.08, E -2.96, F -2.11, G -1.62, H +2.07, I -3.40 |
| 13 | `u * v * (x + 30) * (x + 30) / ((w + 1) * (w + 1))` | mean 40.60; better on D, E, F, G, H, I | mean 40.33 | A -0.02, B -0.25, C +0.00, D -11.65, E -3.81, F -2.97, G -2.86, H -5.18, I -2.85 |
| 14 | `(u + y) * (x + 30) / (w + 1)` | mean 40.90; better on D, E, F, H, I | mean 40.18 | A -0.00, B -0.48, C -0.00, D -10.05, E -4.58, F -3.30, G -3.41, H -5.47, I -3.66 |
| 15 | `u * (x + 30) / if(w, w + 3, 1)` | mean 40.50; better on B, E, F, G, H, I | mean 39.84 | A -0.02, B -0.65, C -0.00, D -11.53, E -4.94, F -3.19, G -3.58, H -6.23, I -3.85 |
| 16 | `(x + 30) / (w + 1)` | mean 42.30; better on C, E, F, G, I | mean 41.17 | A +0.12, B -1.53, C -0.50, D +1.33, E -4.61, F -4.62, G -4.39, H -1.65, I -13.24 |

## Where rule 15 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.32% | 0% | 0% | u 97,270, v 97,270, w 0, x 50, y 67,906 | u 47,500, v 47,500, w 1, x 50, y 707 |
| B | 86.85% | 36% | 24% | u 13,756, v 13,756, w 0, x 139, y 12,858 | u 6,485, v 6,548, w 0, x 159, y 3,824 |
| C | 2.31% | 10% | 9% | u 14,166, v 14,166, w 0, x 94, y 13,155 | u 6,255, v 6,329, w 0, x 94, y 4,825 |
| D | 11.33% | 4% | 1% | u 7,337, v 7,631, w 0, x 699, y 4,094 | u 7,538, v 13,760, w 6, x 926, y 997 |
| E | 29.71% | 59% | 20% | u 12,852, v 12,941, w 0, x 184, y 9,424 | u 8,430, v 9,338, w 1, x 287, y 75 |
| F | 12.34% | 63% | 11% | u 16,036, v 17,430, w 0, x 582, y 5,434 | u 3,760, v 4,462, w 1, x 821, y 1,020 |
| G | 51.17% | 52% | 25% | u 63,960, v 63,960, w 0, x 43, y 62,291 | u 22,128, v 22,656, w 0, x 62, y 16,243 |
| H | 50.13% | 88% | 15% | u 16,762, v 16,782, w 0, x 44, y 16,359 | u 9,522, v 11,580, w 0, x 68, y 3,759 |
| I | 22.38% | 90% | 7% | u 2,104, v 2,122, w 0, x 102, y 1,645 | u 807, v 958, w 1, x 206, y 208 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 10,027, v 10,027, w 0, x 163, y 10,027; the loss came 231,958 steps later. Also in the draw, harmless to remove: u 1,920, v 1,920, w 0, x 181, y 1,920.
* removed: u 11,113, v 11,113, w 0, x 100, y 11,113; the loss came 236,836 steps later. Also in the draw, harmless to remove: u 16,689, v 16,694, w 1, x 129, y 5.
* removed: u 9,631, v 9,631, w 0, x 154, y 9,631; the loss came 32,912 steps later. Also in the draw, harmless to remove: u 8,811, v 8,811, w 0, x 161, y 8,811.
* removed: u 15,085, v 15,085, w 0, x 93, y 15,085; the loss came 326,265 steps later. Also in the draw, harmless to remove: u 10,273, v 10,273, w 0, x 147, y 10,273.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
