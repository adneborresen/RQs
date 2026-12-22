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
| 28 | 39.78 | 70.42 | 87.14 | 2.34 | 18.94 | 31.63 | 15.85 | 51.28 | 53.09 | 27.34 | `u * (x + 150) / (min(w, 8) + 0.4)` |
| 26 | 39.79 | 70.40 | 86.97 | 2.34 | 19.77 | 31.03 | 15.75 | 51.31 | 53.67 | 26.84 | `u * (x + 300) / (min(w, (v - u) / 200) + 0.4)` |
| 27 | 39.82 | 70.40 | 87.07 | 2.34 | 18.95 | 31.76 | 16.17 | 51.46 | 52.69 | 27.58 | `u * (x + 300) / (min(min(w, 5), (v - u) / 100) + 0.4)` |
| 24 | 39.83 | 70.40 | 87.10 | 2.33 | 19.81 | 31.59 | 15.69 | 51.22 | 53.54 | 26.84 | `u * (x + 300) / (w + 0.4)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 32 | 39.85 | 70.37 | 87.34 | 2.34 | 19.03 | 31.27 | 15.64 | 51.75 | 53.92 | 26.96 | `u * (x + 300) / (w * (v - u) / v + 0.4)` |
| 25 | 39.85 | 70.40 | 87.17 | 2.34 | 18.84 | 32.05 | 16.13 | 51.36 | 52.64 | 27.71 | `u * (x + 300) / (min(w, 5) + 0.4)` |
| 23 | 39.85 | 70.42 | 87.37 | 2.35 | 18.40 | 31.73 | 15.58 | 51.73 | 54.05 | 27.04 | `u * (x + 100) / (w + 1)` |
| 14 | 39.85 | 70.38 | 87.35 | 2.34 | 18.65 | 31.93 | 15.71 | 51.67 | 53.47 | 27.16 | `u * (x + 300) / (w + 1)` |
| 29 | 39.86 | 70.41 | 87.08 | 2.33 | 19.83 | 31.72 | 15.90 | 51.23 | 52.84 | 27.41 | `u * (x + 300) / (min(w * w, 12) + 0.6)` |
| 31 | 39.86 | 70.57 | 86.96 | 2.34 | 19.73 | 31.29 | 15.72 | 50.75 | 54.31 | 27.09 | `u * (x + 300) * (x + 300) / ((min(w, 4) + 0.7) * (min(w, 4) + 0.7))` |
| 20 | 39.89 | 70.40 | 87.12 | 2.33 | 20.29 | 31.49 | 15.69 | 51.33 | 53.19 | 27.17 | `u * (x + 300) / (min(w * w, 30) + 1)` |
| 30 | 39.90 | 70.44 | 87.10 | 2.33 | 19.61 | 32.10 | 16.34 | 50.89 | 52.50 | 27.73 | `u * (x + 300) / (min(w, 3) + 0.15)` |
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
| 25 | `u * (x + 300) / (min(w, 5) + 0.4)` | mean 39.72; better on D, H | mean 39.85 | A -0.00, B +0.07, C +0.01, D -0.98, E +0.47, F +0.44, G +0.14, H -0.90, I +0.87 |
| 26 | `u * (x + 300) / (min(w, (v - u) / 200) + 0.4)` | mean 39.78; better on D, E, B | mean 39.79 | A -0.00, B -0.13, C +0.00, D -0.04, E -0.55, F +0.05, G +0.10, H +0.13, I -0.00 |
| 27 | `u * (x + 300) / (min(min(w, 5), (v - u) / 100) + 0.4)` | mean 39.74; better on D, H, E | mean 39.82 | A -0.00, B -0.03, C +0.01, D -0.87, E +0.18, F +0.47, G +0.25, H -0.85, I +0.74 |
| 28 | `u * (x + 150) / (min(w, 8) + 0.4)` | mean 39.74; better on D, E, I | mean 39.78 | A +0.02, B +0.04, C +0.01, D -0.87, E +0.04, F +0.15, G +0.07, H -0.45, I +0.51 |
| 29 | `u * (x + 300) / (min(w * w, 12) + 0.6)` | mean 39.78; better on D, H, G | mean 39.86 | A +0.01, B -0.04, C +0.00, D -0.46, E +0.23, F +0.21, G -0.10, H -0.35, I +0.25 |
| 30 | `u * (x + 300) / (min(w, 3) + 0.15)` | mean 39.85; better on B, G, H | mean 39.90 | A +0.04, B -0.00, C +0.00, D -0.20, E +0.52, F +0.65, G -0.32, H -1.03, I +0.89 |
| 31 | `u * (x + 300) * (x + 300) / ((min(w, 4) + 0.7) * (min(w, 4) + 0.7))` | mean 39.95; better on D, E, F | mean 39.86 | A +0.17, B -0.14, C +0.01, D -0.09, E -0.30, F +0.03, G -0.46, H +0.77, I +0.25 |
| 32 | `u * (x + 300) / (w * (v - u) / v + 0.4)` | mean 39.86; better on D, E | mean 39.85 | A -0.04, B +0.24, C +0.01, D -0.78, E -0.32, F -0.05, G +0.54, H +0.38, I +0.12 |

## Where rule 28 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 75,452, v 75,452, w 0, x 50, y 63,198 | u 42,822, v 42,822, w 1, x 68, y 816 |
| B | 86.66% | 36% | 25% | u 13,622, v 13,626, w 0, x 140, y 12,908 | u 6,690, v 6,764, w 0, x 160, y 4,088 |
| C | 2.31% | 10% | 9% | u 13,923, v 13,923, w 0, x 94, y 12,922 | u 6,063, v 6,118, w 0, x 94, y 5,040 |
| D | 11.41% | 5% | 1% | u 5,700, v 5,876, w 0, x 696, y 3,658 | u 9,121, v 15,413, w 6, x 915, y 1,002 |
| E | 29.61% | 58% | 21% | u 11,348, v 11,363, w 0, x 187, y 8,738 | u 5,760, v 6,264, w 1, x 310, y 107 |
| F | 12.44% | 63% | 13% | u 13,802, v 14,495, w 0, x 584, y 5,306 | u 3,111, v 3,632, w 1, x 844, y 936 |
| G | 50.86% | 52% | 27% | u 53,534, v 53,534, w 0, x 43, y 52,492 | u 22,058, v 22,782, w 0, x 116, y 15,706 |
| H | 48.70% | 87% | 16% | u 11,366, v 11,371, w 0, x 44, y 11,135 | u 8,104, v 12,328, w 2, x 97, y 2,594 |
| I | 22.71% | 90% | 8% | u 1,749, v 1,756, w 0, x 102, y 1,378 | u 834, v 979, w 1, x 243, y 208 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 11,406, v 11,406, w 0, x 140, y 11,406; the loss came 222,030 steps later. Also in the draw, harmless to remove: u 7,274, v 7,274, w 0, x 146, y 7,274.
* removed: u 13,399, v 13,399, w 0, x 146, y 13,399; the loss came 395,851 steps later. Also in the draw, harmless to remove: u 39,755, v 74,831, w 2, x 179, y 27,823.
* removed: u 12,794, v 12,794, w 0, x 132, y 12,794; the loss came 390,076 steps later. Also in the draw, harmless to remove: u 35,352, v 35,364, w 1, x 142, y 12.
* removed: u 38,033, v 38,045, w 1, x 148, y 12; the loss came 656,445 steps later. Also in the draw, harmless to remove: u 27,779, v 27,809, w 1, x 153, y 30.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
