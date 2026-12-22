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
| 26 | 39.71 | 70.42 | 87.08 | 2.33 | 19.09 | 31.60 | 15.60 | 51.00 | 53.40 | 26.87 | `u * (x + if(w, 50, 300)) / (w + 1)` |
| 30 | 39.72 | 70.43 | 87.08 | 2.33 | 19.26 | 31.50 | 15.66 | 50.82 | 53.57 | 26.80 | `u * (x + 100) * if(w, 1, min(5, 2 + u / 5000)) / (w + 1)` |
| 32 | 39.72 | 70.45 | 87.07 | 2.33 | 19.46 | 31.31 | 15.70 | 50.96 | 53.35 | 26.86 | `u * (x + 100) * if(w, 1, 3) / (min(w, 30) + 1)` |
| 31 | 39.73 | 70.45 | 87.12 | 2.33 | 19.19 | 31.47 | 15.72 | 51.03 | 53.47 | 26.81 | `u * (x + 100) * if(w, 1, 4) / (w + 2)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 25 | 39.73 | 70.40 | 87.05 | 2.33 | 19.54 | 31.65 | 15.72 | 50.90 | 53.13 | 26.89 | `u * (x + if(w, 100, 600)) / (w + 1)` |
| 29 | 39.75 | 70.40 | 87.16 | 2.33 | 19.34 | 31.77 | 15.88 | 51.19 | 52.74 | 26.94 | `u * (x + if(w, 100, 600)) / (min(w, 400000 / u) + 1)` |
| 19 | 39.75 | 70.45 | 87.06 | 2.33 | 19.66 | 31.36 | 15.64 | 50.96 | 53.63 | 26.68 | `u * (x + 100) * if(w, 1, 3) / (w + 1)` |
| 27 | 39.76 | 70.42 | 87.01 | 2.33 | 20.01 | 31.49 | 15.67 | 50.77 | 53.37 | 26.77 | `u * (x + if(w, 100, 400)) / (w + 0.5)` |
| 13 | 39.83 | 70.52 | 87.07 | 2.33 | 20.03 | 31.26 | 15.61 | 50.81 | 54.23 | 26.62 | `u * x * if(w, 1, 5) / (w + 1)` |
| 18 | 39.84 | 70.41 | 87.04 | 2.33 | 20.16 | 31.52 | 15.71 | 51.06 | 53.58 | 26.75 | `u * (x + 300) / (w + 0.3)` |
| 12 | 39.84 | 70.38 | 87.35 | 2.34 | 18.58 | 31.93 | 15.72 | 51.68 | 53.48 | 27.13 | `u * (x + 300) / (w + 1)` |
| 17 | 39.86 | 70.45 | 87.05 | 2.33 | 20.57 | 31.53 | 15.90 | 50.68 | 53.44 | 26.82 | `u * (x + 300) * if(w, 1, 5) / (w + 1)` |
| 28 | 39.90 | 70.44 | 87.33 | 2.34 | 19.27 | 32.00 | 16.06 | 51.62 | 53.06 | 27.00 | `u * (x + 100) * if(w, 1, 3) / (min(w, 100000 / u) + 1)` |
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
| 25 | `u * (x + if(w, 100, 600)) / (w + 1)` | mean 39.65; better on D, G, H | mean 39.73 | A -0.05, B -0.01, C -0.00, D -0.13, E +0.29, F +0.08, G -0.06, H -0.50, I +0.21 |
| 26 | `u * (x + if(w, 50, 300)) / (w + 1)` | mean 39.68; better on D, G, E | mean 39.71 | A -0.04, B +0.02, C +0.00, D -0.57, E +0.24, F -0.05, G +0.04, H -0.23, I +0.19 |
| 27 | `u * (x + if(w, 100, 400)) / (w + 0.5)` | mean 39.70; better on D, G, H | mean 39.76 | A +0.01, B -0.03, C -0.00, D -0.14, E -0.03, F -0.04, G -0.29, H -0.21, I +0.02 |
| 28 | `u * (x + 100) * if(w, 1, 3) / (min(w, 100000 / u) + 1)` | mean 39.68; better on D, H, B | mean 39.90 | A -0.01, B +0.27, C +0.01, D -0.39, E +0.64, F +0.42, G +0.66, H -0.57, I +0.32 |
| 29 | `u * (x + if(w, 100, 600)) / (min(w, 400000 / u) + 1)` | mean 39.62; better on D, H, G | mean 39.75 | A -0.06, B +0.10, C +0.00, D -0.32, E +0.41, F +0.24, G +0.23, H -0.88, I +0.26 |
| 30 | `u * (x + 100) * if(w, 1, min(5, 2 + u / 5000)) / (w + 1)` | mean 39.68; better on D, G, H | mean 39.72 | A -0.02, B +0.02, C -0.00, D -0.40, E +0.14, F +0.02, G -0.14, H -0.06, I +0.12 |
| 31 | `u * (x + 100) * if(w, 1, 4) / (w + 2)` | mean 39.74; better on D, H | mean 39.73 | A -0.00, B +0.06, C +0.00, D -0.47, E +0.11, F +0.08, G +0.07, H -0.15, I +0.13 |
| 32 | `u * (x + 100) * if(w, 1, 3) / (min(w, 30) + 1)` | mean 39.76; better on D, H | mean 39.72 | A +0.00, B +0.01, C +0.00, D -0.21, E -0.05, F +0.06, G +0.00, H -0.28, I +0.18 |

## Where rule 26 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 63,542, v 63,542, w 0, x 50, y 55,495 | u 47,077, v 47,993, w 1, x 50, y 690 |
| B | 86.60% | 36% | 25% | u 12,664, v 12,664, w 0, x 140, y 11,922 | u 6,848, v 6,934, w 0, x 160, y 3,665 |
| C | 2.31% | 10% | 9% | u 12,990, v 12,990, w 0, x 94, y 12,088 | u 5,941, v 5,987, w 0, x 94, y 4,301 |
| D | 11.36% | 4% | 1% | u 5,855, v 6,261, w 0, x 696, y 3,940 | u 8,958, v 15,454, w 7, x 929, y 986 |
| E | 29.67% | 58% | 22% | u 9,730, v 9,794, w 0, x 183, y 7,394 | u 8,796, v 9,868, w 2, x 296, y 72 |
| F | 12.26% | 62% | 13% | u 12,251, v 12,835, w 0, x 603, y 5,464 | u 2,692, v 3,154, w 0, x 884, y 1,048 |
| G | 50.67% | 52% | 27% | u 47,962, v 47,962, w 0, x 43, y 46,978 | u 22,610, v 23,294, w 0, x 119, y 14,589 |
| H | 49.09% | 87% | 17% | u 9,716, v 9,744, w 0, x 44, y 9,524 | u 12,226, v 28,400, w 4, x 119, y 2,036 |
| I | 22.29% | 90% | 8% | u 1,595, v 1,605, w 0, x 102, y 1,292 | u 780, v 898, w 1, x 241, y 204 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 8,764, v 8,764, w 0, x 130, y 8,764; the loss came 212,000 steps later. Also in the draw, harmless to remove: u 4,976, v 4,976, w 0, x 131, y 4,976.
* removed: u 19,330, v 19,330, w 0, x 133, y 19,330; the loss came 219,635 steps later. Also in the draw, harmless to remove: u 1,563, v 1,563, w 0, x 143, y 1,563.
* removed: u 11,845, v 11,845, w 0, x 144, y 11,845; the loss came 464,798 steps later. Also in the draw, harmless to remove: u 15,447, v 16,660, w 2, x 170, y 1,007.
* removed: u 9,407, v 9,407, w 0, x 141, y 9,407; the loss came 232,874 steps later. Also in the draw, harmless to remove: u 3,493, v 3,493, w 0, x 162, y 3,493.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
