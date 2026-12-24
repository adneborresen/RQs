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
| 20 | 39.75 | 70.41 | 87.19 | 2.34 | 18.63 | 31.77 | 15.95 | 51.28 | 52.88 | 27.28 | `u * u * (x + 200) * (x + 200) / (w + 0.05)` |
| 19 | 39.76 | 70.44 | 87.01 | 2.33 | 19.84 | 31.46 | 15.90 | 50.88 | 52.84 | 27.12 | `u * (x + 200) / (min(w, 8) + 0.2)` |
| 16 | 39.83 | 70.39 | 87.36 | 2.34 | 18.49 | 31.81 | 15.65 | 51.68 | 53.65 | 27.12 | `u * (x + 200) / (w + 1)` |
| 17 | 39.84 | 70.44 | 86.98 | 2.33 | 20.44 | 31.41 | 15.68 | 50.82 | 53.76 | 26.68 | `u * (x + 200) / (w + 0.2)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 14 | 39.85 | 70.51 | 87.01 | 2.33 | 20.11 | 31.21 | 15.46 | 50.99 | 54.48 | 26.55 | `u * x / (w + 0.2)` |
| 21 | 39.90 | 70.41 | 87.31 | 2.33 | 19.94 | 31.59 | 15.84 | 51.70 | 53.23 | 26.73 | `u * (x + 200) / (w * 20000 / (u + 20000) + 0.2)` |
| 9 | 39.98 | 70.48 | 87.39 | 2.35 | 18.39 | 31.65 | 15.63 | 51.98 | 55.00 | 26.97 | `u * x / (w + 1)` |
| 23 | 40.02 | 70.45 | 87.08 | 2.33 | 21.05 | 31.66 | 15.74 | 50.95 | 54.07 | 26.89 | `max(u, y) * (x + 200) / (w + 0.2)` |
| 18 | 40.05 | 70.54 | 87.10 | 2.32 | 21.88 | 31.38 | 15.91 | 50.33 | 54.25 | 26.71 | `u * (x + 200) / (w + 0.05)` |
| 24 | 40.11 | 70.59 | 86.98 | 2.33 | 21.73 | 31.34 | 15.98 | 50.64 | 54.64 | 26.74 | `(u + 3000 * (w < 1)) * (x + 200) / (w + 0.2)` |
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
| 17 | `u * (x + 200) / (w + 0.2)` | mean 39.70; better on E, G, I, H | mean 39.84 | A +0.05, B -0.39, C -0.02, D +1.95, E -0.41, F +0.03, G -0.85, H +0.10, I -0.44 |
| 18 | `u * (x + 200) / (w + 0.05)` | mean 39.80; better on B, E, G, I | mean 40.05 | A +0.15, B -0.27, C -0.02, D +3.40, E -0.43, F +0.26, G -1.35, H +0.60, I -0.41 |
| 19 | `u * (x + 200) / (min(w, 8) + 0.2)` | mean 39.75; better on E, G, H | mean 39.76 | A +0.05, B -0.36, C -0.01, D +1.35, E -0.35, F +0.25, G -0.80, H -0.81, I +0.00 |
| 20 | `u * u * (x + 200) * (x + 200) / (w + 0.05)` | mean 39.70; better on D, H, E | mean 39.75 | A +0.02, B -0.18, C -0.00, D +0.14, E -0.04, F +0.30, G -0.40, H -0.77, I +0.16 |
| 21 | `u * (x + 200) / (w * 20000 / (u + 20000) + 0.2)` | mean 39.70; better on E, H, G | mean 39.90 | A +0.01, B -0.05, C -0.01, D +1.45, E -0.22, F +0.19, G +0.02, H -0.42, I -0.39 |
| 22 | `u * (x + 200) * (y + 5000) / (w + 0.2)` | mean 40.00; better on E, F, I | mean 40.24 | A +0.06, B +0.41, C -0.01, D +2.17, E +0.84, F +0.37, G -0.20, H +0.15, I -0.12 |
| 23 | `max(u, y) * (x + 200) / (w + 0.2)` | mean 39.95; better on H, G, D | mean 40.02 | A -0.06, B +0.06, C -0.00, D +0.94, E +0.46, F +0.28, G -0.04, H -0.40, I +0.33 |
| 24 | `(u + 3000 * (w < 1)) * (x + 200) / (w + 0.2)` | mean 39.90; better on B, G, E | mean 40.11 | A +0.08, B -0.04, C -0.00, D +1.62, E +0.13, F +0.51, G -0.34, H +0.16, I +0.18 |

## Where rule 20 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 71,294, v 71,294, w 0, x 50, y 60,070 | u 50,838, v 50,838, w 1, x 50, y 598 |
| B | 86.74% | 36% | 25% | u 13,163, v 13,163, w 0, x 140, y 12,414 | u 6,878, v 6,994, w 0, x 160, y 3,646 |
| C | 2.31% | 10% | 9% | u 13,538, v 13,538, w 0, x 94, y 12,570 | u 6,204, v 6,282, w 0, x 94, y 4,716 |
| D | 11.30% | 4% | 1% | u 6,729, v 6,755, w 0, x 699, y 4,239 | u 9,574, v 15,178, w 6, x 928, y 999 |
| E | 29.78% | 59% | 22% | u 10,154, v 10,165, w 0, x 190, y 8,025 | u 6,340, v 6,955, w 1, x 310, y 102 |
| F | 12.54% | 63% | 14% | u 13,575, v 14,056, w 0, x 580, y 5,094 | u 3,652, v 4,358, w 1, x 832, y 893 |
| G | 50.89% | 52% | 27% | u 50,907, v 50,907, w 0, x 43, y 49,625 | u 23,126, v 23,948, w 0, x 118, y 15,064 |
| H | 48.47% | 87% | 16% | u 10,506, v 10,522, w 0, x 44, y 10,275 | u 7,544, v 11,428, w 2, x 110, y 2,468 |
| I | 22.66% | 90% | 8% | u 1,658, v 1,659, w 0, x 102, y 1,322 | u 829, v 983, w 1, x 241, y 199 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 11,686, v 11,686, w 0, x 102, y 11,686; the loss came 299,060 steps later. Also in the draw, harmless to remove: u 36,431, v 44,008, w 1, x 157, y 7,577.
* removed: u 10,335, v 10,335, w 0, x 92, y 10,335; the loss came 388,325 steps later. Also in the draw, harmless to remove: u 4,857, v 4,857, w 0, x 157, y 4,857.
* removed: u 12,351, v 12,351, w 0, x 117, y 12,351; the loss came 363,160 steps later. Also in the draw, harmless to remove: u 800, v 800, w 0, x 125, y 800.
* removed: u 17,385, v 17,385, w 0, x 143, y 17,385; the loss came 367,522 steps later. Also in the draw, harmless to remove: u 2,397, v 2,397, w 0, x 174, y 2,397.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
