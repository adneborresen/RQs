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
| 12 | 39.83 | 70.40 | 87.36 | 2.34 | 18.51 | 31.83 | 15.65 | 51.67 | 53.66 | 27.10 | `u * (x + 200) / (w + 1)` |
| 10 | 39.99 | 70.48 | 87.40 | 2.36 | 18.39 | 31.65 | 15.64 | 51.98 | 55.01 | 27.01 | `u * x / (w + 1)` |
| 15 | 40.21 | 70.50 | 87.52 | 2.36 | 18.89 | 31.99 | 15.72 | 52.14 | 55.44 | 27.35 | `max(u, y) * x / (w + 1)` |
| 14 | 40.38 | 70.48 | 87.54 | 2.36 | 17.32 | 32.73 | 16.54 | 52.40 | 55.05 | 28.96 | `u * x / (min(w, 3) + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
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
| 9 | `u * x` | mean 42.00; better on D, G, H, E | mean 41.03 | A -0.01, B +0.02, C +0.04, D -13.47, E -2.52, F -1.49, G -1.92, H -4.06, I +0.15 |
| 10 | `u * x / (w + 1)` | mean 40.40; better on G, H, E, D, F | mean 39.99 | A -0.01, B -0.51, C +0.00, D -11.55, E -4.95, F -3.24, G -3.12, H -5.35, I -3.87 |
| 11 | `v * x / (w + 1)` | mean 40.80; better on G, H, E, I, F | mean 41.20 | A -0.12, B -0.46, C -0.12, D -9.99, E -4.53, F -4.69, G -3.69, H -4.36, I -4.65 |
| 12 | `u * (x + 200) / (w + 1)` | mean 40.70; better on G, E, F, D, I | mean 39.83 | A -0.10, B -0.55, C -0.01, D -11.44, E -4.77, F -3.22, G -3.43, H -6.70, I -3.79 |
| 13 | `u * x / (w * w + 1)` | mean 40.80; better on G, F, I, E, H | mean 40.77 | A +0.01, B -0.75, C -0.02, D -6.70, E -4.99, F -3.65, G -3.64, H -1.43, I -4.40 |
| 14 | `u * x / (min(w, 3) + 1)` | mean 40.70; better on D, H, G, E | mean 40.38 | A -0.01, B -0.38, C +0.01, D -12.63, E -3.86, F -2.33, G -2.70, H -5.31, I -1.92 |
| 15 | `max(u, y) * x / (w + 1)` | mean 40.70; better on G, H, E, F | mean 40.21 | A +0.01, B -0.40, C +0.00, D -11.06, E -4.61, F -3.16, G -2.96, H -4.92, I -3.53 |
| 16 | `(u + v / (w + 1)) * x` | mean 40.90; better on G, H, D, E | mean 41.06 | A +0.01, B +0.12, C +0.04, D -13.18, E -2.62, F -1.57, G -1.81, H -3.99, I +0.06 |

## Where rule 12 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | u 99,282, v 99,282, w 0, x 50, y 74,481 | u 50,040, v 50,140, w 0, x 86, y 4,482 |
| B | 86.92% | 36% | 25% | u 15,257, v 15,260, w 0, x 140, y 14,402 | u 6,694, v 6,756, w 0, x 160, y 5,176 |
| C | 2.32% | 10% | 9% | u 15,238, v 15,238, w 0, x 94, y 14,070 | u 6,413, v 6,466, w 0, x 94, y 5,680 |
| D | 11.29% | 4% | 1% | u 8,063, v 8,314, w 0, x 700, y 4,756 | u 9,970, v 16,888, w 6, x 1,017, y 992 |
| E | 29.87% | 59% | 23% | u 11,928, v 12,062, w 0, x 183, y 9,176 | u 6,558, v 7,058, w 1, x 295, y 136 |
| F | 12.35% | 63% | 14% | u 13,445, v 14,305, w 0, x 589, y 5,808 | u 2,744, v 3,153, w 0, x 872, y 1,184 |
| G | 51.19% | 52% | 27% | u 56,708, v 56,737, w 0, x 43, y 55,408 | u 21,871, v 22,603, w 0, x 112, y 17,898 |
| H | 49.19% | 87% | 16% | u 12,702, v 12,721, w 0, x 44, y 12,413 | u 8,023, v 11,212, w 2, x 97, y 2,627 |
| I | 22.49% | 90% | 8% | u 1,946, v 1,982, w 0, x 102, y 1,594 | u 697, v 791, w 0, x 241, y 285 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 16,165, v 16,165, w 0, x 161, y 16,165; the loss came 117,833 steps later. Also in the draw, harmless to remove: u 4,286, v 19,255, w 1, x 161, y 14,969.
* removed: u 15,322, v 15,322, w 0, x 130, y 15,322; the loss came 302,537 steps later. Also in the draw, harmless to remove: u 11,293, v 11,293, w 0, x 171, y 11,293.
* removed: u 12,429, v 12,429, w 0, x 147, y 12,429; the loss came 48,109 steps later. Also in the draw, harmless to remove: u 1,079, v 1,079, w 0, x 152, y 1,079.
* removed: u 16,251, v 16,251, w 0, x 131, y 16,251; the loss came 458,345 steps later. Also in the draw, harmless to remove: u 2,085, v 2,085, w 0, x 154, y 2,085.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
