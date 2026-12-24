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
| 29 | 39.71 | 70.42 | 87.10 | 2.33 | 19.16 | 31.51 | 15.80 | 51.10 | 52.99 | 26.96 | `u * (x + 200) * u * (x + 200) * u * (x + 200) / ((w + 0.1) * (w + 0.1))` |
| 20 | 39.75 | 70.41 | 87.19 | 2.34 | 18.63 | 31.77 | 15.95 | 51.28 | 52.88 | 27.28 | `u * u * (x + 200) * (x + 200) / (w + 0.05)` |
| 19 | 39.76 | 70.44 | 87.01 | 2.33 | 19.84 | 31.46 | 15.90 | 50.88 | 52.84 | 27.12 | `u * (x + 200) / (min(w, 8) + 0.2)` |
| 28 | 39.81 | 70.39 | 87.04 | 2.35 | 18.55 | 31.84 | 16.13 | 51.61 | 52.93 | 27.47 | `u * u * (x + 200) * (x + 200) / (w * min(1, 20 * y / u) + 0.05)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 32 | 39.82 | 70.44 | 87.30 | 2.35 | 18.03 | 31.83 | 15.86 | 51.55 | 53.66 | 27.39 | `u * u * (x + 80) * (x + 80) / (w + 0.1)` |
| 16 | 39.83 | 70.39 | 87.36 | 2.34 | 18.49 | 31.81 | 15.65 | 51.68 | 53.65 | 27.12 | `u * (x + 200) / (w + 1)` |
| 31 | 39.84 | 70.40 | 87.04 | 2.35 | 18.51 | 31.77 | 16.05 | 51.58 | 53.14 | 27.68 | `u * u * (x + 200) * (x + 200) / (w * y / (y + 300) + 0.05)` |
| 17 | 39.84 | 70.44 | 86.98 | 2.33 | 20.44 | 31.41 | 15.68 | 50.82 | 53.76 | 26.68 | `u * (x + 200) / (w + 0.2)` |
| 14 | 39.85 | 70.51 | 87.01 | 2.33 | 20.11 | 31.21 | 15.46 | 50.99 | 54.48 | 26.55 | `u * x / (w + 0.2)` |
| 25 | 39.87 | 70.42 | 87.21 | 2.34 | 18.49 | 32.13 | 16.22 | 51.33 | 52.81 | 27.83 | `u * u * (x + 200) * (x + 200) / (min(w, 8) + 0.05)` |
| 21 | 39.90 | 70.41 | 87.31 | 2.33 | 19.94 | 31.59 | 15.84 | 51.70 | 53.23 | 26.73 | `u * (x + 200) / (w * 20000 / (u + 20000) + 0.2)` |
| 30 | 39.90 | 70.40 | 87.26 | 2.35 | 18.25 | 32.22 | 16.16 | 51.52 | 52.99 | 27.96 | `u * (x + 200) / (min(w, 4) + 0.5)` |
| 9 | 39.98 | 70.48 | 87.39 | 2.35 | 18.39 | 31.65 | 15.63 | 51.98 | 55.00 | 26.97 | `u * x / (w + 1)` |
| 23 | 40.02 | 70.45 | 87.08 | 2.33 | 21.05 | 31.66 | 15.74 | 50.95 | 54.07 | 26.89 | `max(u, y) * (x + 200) / (w + 0.2)` |
| 18 | 40.05 | 70.54 | 87.10 | 2.32 | 21.88 | 31.38 | 15.91 | 50.33 | 54.25 | 26.71 | `u * (x + 200) / (w + 0.05)` |
| 24 | 40.11 | 70.59 | 86.98 | 2.33 | 21.73 | 31.34 | 15.98 | 50.64 | 54.64 | 26.74 | `(u + 3000 * (w < 1)) * (x + 200) / (w + 0.2)` |
| 26 | 40.17 | 70.42 | 87.46 | 2.35 | 18.28 | 32.97 | 16.48 | 51.69 | 53.31 | 28.60 | `u * v * (x + 200) * (x + 200) / (w + 0.05)` |
| 27 | 40.18 | 70.40 | 86.83 | 2.35 | 20.85 | 32.00 | 16.42 | 51.43 | 53.54 | 27.83 | `u * (x + 200) / (w * (u < 50 * y) + 0.2)` |
| 22 | 40.24 | 70.46 | 87.77 | 2.33 | 20.66 | 32.65 | 16.02 | 51.48 | 53.81 | 26.99 | `u * (x + 200) * (y + 5000) / (w + 0.2)` |
| 15 | 40.26 | 70.52 | 87.45 | 2.35 | 19.95 | 32.03 | 15.64 | 51.83 | 55.30 | 27.29 | `(u + y) * x / (w + 1)` |
| 13 | 40.54 | 70.63 | 87.26 | 2.36 | 22.17 | 31.35 | 15.80 | 51.92 | 56.48 | 26.90 | `(u + 5000) * x / (w + 1)` |
| 10 | 40.59 | 70.51 | 87.02 | 2.33 | 22.90 | 31.55 | 15.29 | 51.08 | 58.21 | 26.39 | `u * x / ((w + 1) * (w + 1))` |
| 12 | 41.20 | 70.51 | 87.95 | 2.37 | 18.82 | 34.33 | 17.04 | 52.93 | 56.50 | 30.34 | `v * x / (w + 1)` |
| 11 | 42.54 | 70.51 | 87.34 | 2.33 | 28.86 | 33.65 | 16.78 | 53.48 | 62.43 | 27.47 | `u / (w + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `u` |
| 4 | 44.39 | 71.01 | 89.53 | 2.86 | 24.56 | 37.71 | 20.87 | 53.86 | 58.63 | 40.48 | `x` |
| 1 | 44.83 | 70.64 | 88.40 | 2.49 | 28.80 | 38.87 | 21.74 | 56.62 | 60.89 | 34.99 | `v` |
| 8 | 45.20 | 71.63 | 88.46 | 2.49 | 27.32 | 39.17 | 22.74 | 56.60 | 63.04 | 35.37 | `0` |
| 3 | 45.48 | 73.46 | 87.63 | 2.34 | 40.78 | 34.71 | 17.07 | 51.27 | 74.33 | 27.77 | `0 - w` |
| 5 | 48.25 | 72.37 | 89.48 | 2.45 | 38.24 | 43.11 | 24.70 | 54.96 | 68.29 | 40.65 | `y` |
| 7 | 48.74 | 75.57 | 89.37 | 2.40 | 42.33 | 39.47 | 22.64 | 54.62 | 76.56 | 35.74 | `0 - v` |
| 6 | 54.09 | 75.83 | 90.25 | 3.36 | 43.69 | 47.71 | 39.04 | 61.60 | 73.62 | 51.69 | `0 - u` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `u * u * (x + 200) * (x + 200) / (min(w, 8) + 0.05)` | mean 39.72; better on H, D | mean 39.87 | A +0.00, B +0.03, C +0.00, D -0.13, E +0.36, F +0.27, G +0.05, H -0.07, I +0.56 |
| 26 | `u * v * (x + 200) * (x + 200) / (w + 0.05)` | mean 39.80; better on D, H | mean 40.17 | A +0.01, B +0.27, C +0.01, D -0.35, E +1.20, F +0.53, G +0.40, H +0.44, I +1.32 |
| 27 | `u * (x + 200) / (w * (u < 50 * y) + 0.2)` | mean 39.70; better on D, H, E | mean 40.18 | A -0.04, B -0.15, C +0.02, D +0.41, E +0.60, F +0.74, G +0.61, H -0.21, I +1.15 |
| 28 | `u * u * (x + 200) * (x + 200) / (w * min(1, 20 * y / u) + 0.05)` | mean 39.65; better on E, H, F | mean 39.81 | A -0.02, B -0.15, C +0.01, D -0.08, E +0.06, F +0.18, G +0.33, H +0.05, I +0.19 |
| 29 | `u * (x + 200) * u * (x + 200) * u * (x + 200) / ((w + 0.1) * (w + 0.1))` | mean 39.70; better on E, G, I | mean 39.71 | A +0.01, B -0.08, C -0.01, D +0.54, E -0.26, F -0.15, G -0.18, H +0.12, I -0.32 |
| 30 | `u * (x + 200) / (min(w, 4) + 0.5)` | mean 39.72; better on D, F | mean 39.90 | A -0.04, B +0.25, C +0.01, D -1.58, E +0.76, F +0.25, G +0.64, H +0.14, I +0.84 |
| 31 | `u * u * (x + 200) * (x + 200) / (w * y / (y + 300) + 0.05)` | mean 39.68; better on E, I, F | mean 39.84 | A -0.01, B -0.15, C +0.01, D -0.12, E -0.00, F +0.10, G +0.29, H +0.27, I +0.40 |
| 32 | `u * u * (x + 80) * (x + 80) / (w + 0.1)` | mean 39.72; better on F, I, E | mean 39.82 | A +0.02, B +0.11, C +0.01, D -0.60, E +0.06, F -0.09, G +0.27, H +0.78, I +0.12 |

## Where rule 29 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 65,013, v 65,013, w 0, x 50, y 55,913 | u 43,885, v 43,885, w 1, x 50, y 568 |
| B | 86.64% | 36% | 25% | u 12,680, v 12,680, w 0, x 140, y 11,924 | u 6,858, v 6,952, w 0, x 160, y 3,466 |
| C | 2.31% | 10% | 9% | u 13,157, v 13,157, w 0, x 94, y 12,222 | u 6,127, v 6,194, w 0, x 94, y 4,491 |
| D | 11.36% | 4% | 1% | u 5,014, v 5,064, w 0, x 695, y 3,400 | u 9,460, v 15,702, w 6, x 928, y 995 |
| E | 29.56% | 58% | 22% | u 9,084, v 9,108, w 0, x 186, y 7,046 | u 8,514, v 9,398, w 2, x 303, y 66 |
| F | 12.36% | 63% | 13% | u 12,186, v 12,621, w 0, x 573, y 4,904 | u 3,450, v 4,082, w 1, x 833, y 861 |
| G | 50.76% | 52% | 27% | u 49,409, v 49,409, w 0, x 43, y 48,328 | u 22,660, v 23,178, w 0, x 117, y 14,440 |
| H | 48.53% | 87% | 17% | u 9,045, v 9,053, w 0, x 44, y 8,812 | u 7,583, v 15,745, w 3, x 122, y 2,124 |
| I | 22.38% | 90% | 8% | u 1,552, v 1,556, w 0, x 102, y 1,252 | u 854, v 1,004, w 1, x 241, y 194 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 10,406, v 10,406, w 0, x 131, y 10,406; the loss came 133,308 steps later. Also in the draw, harmless to remove: u 1,054, v 1,054, w 0, x 158, y 1,054.
* removed: u 11,937, v 11,937, w 0, x 156, y 11,937; the loss came 9,080 steps later. Also in the draw, harmless to remove: u 4,540, v 4,540, w 0, x 162, y 4,540.
* removed: u 7,414, v 7,414, w 0, x 175, y 7,414; the loss came 440,425 steps later. Also in the draw, harmless to remove: u 11,030, v 11,095, w 1, x 175, y 65.
* removed: u 17,832, v 17,832, w 0, x 146, y 17,832; the loss came 256,395 steps later. Also in the draw, harmless to remove: u 5,970, v 5,970, w 0, x 161, y 5,970.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
