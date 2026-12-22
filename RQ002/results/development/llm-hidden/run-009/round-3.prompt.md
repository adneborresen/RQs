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
| 21 | 39.84 | 70.41 | 87.37 | 2.34 | 18.47 | 31.76 | 15.61 | 51.71 | 53.81 | 27.06 | `u * (x + 150) / (w + 1)` |
| 13 | 39.89 | 70.37 | 87.35 | 2.33 | 18.88 | 32.06 | 15.83 | 51.69 | 53.30 | 27.20 | `u * (x + 500) / (w + 1)` |
| 9 | 39.91 | 70.46 | 87.38 | 2.35 | 18.36 | 31.67 | 15.53 | 51.83 | 54.58 | 27.00 | `u * (x + 30) / (w + 1)` |
| 20 | 39.92 | 70.36 | 87.38 | 2.34 | 18.36 | 32.35 | 16.09 | 51.75 | 52.79 | 27.83 | `u * (x + 500) / min(w + 1, 12)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 22 | 39.92 | 70.38 | 87.15 | 2.33 | 19.97 | 31.85 | 15.90 | 51.41 | 52.84 | 27.45 | `u * (x + 500) / min(w * w + 1, 20)` |
| 24 | 39.94 | 70.37 | 87.16 | 2.33 | 20.05 | 31.32 | 15.73 | 51.45 | 54.17 | 26.85 | `u * u * (x + 500) / (v * (w + 1))` |
| 17 | 39.95 | 70.35 | 87.60 | 2.35 | 18.25 | 32.01 | 15.89 | 52.07 | 53.56 | 27.44 | `u * (x + 500) / (1 + w * (v - u) / v)` |
| 23 | 40.09 | 70.50 | 87.28 | 2.33 | 20.97 | 31.44 | 15.63 | 51.55 | 54.51 | 26.61 | `(u + 2000) * (x + 500) / (w + 1)` |
| 19 | 40.15 | 70.35 | 87.46 | 2.36 | 18.29 | 33.02 | 16.40 | 52.16 | 53.19 | 28.12 | `u * (x + 500) / (1 + w * min(1, y * 4 / u))` |
| 15 | 40.18 | 70.49 | 87.44 | 2.35 | 19.92 | 32.00 | 15.59 | 51.67 | 54.89 | 27.25 | `(u + y) * (x + 30) / (w + 1)` |
| 14 | 40.27 | 70.45 | 87.53 | 2.36 | 17.27 | 32.73 | 16.39 | 52.20 | 54.61 | 28.85 | `u * (x + 30) / min(w + 1, 4)` |
| 12 | 40.54 | 70.36 | 87.63 | 2.35 | 19.87 | 33.18 | 16.20 | 52.25 | 55.04 | 28.02 | `u * v * (x + 30) / ((w + 1) * (w + 1))` |
| 16 | 40.81 | 70.47 | 87.15 | 2.33 | 23.43 | 31.65 | 15.27 | 51.37 | 59.05 | 26.53 | `u * (x + 30) / (w * w + 1)` |
| 18 | 40.97 | 70.35 | 87.35 | 2.34 | 22.78 | 31.63 | 15.67 | 51.71 | 59.95 | 26.93 | `u * (x + 500) / (1 + w * w * (v - u) / v)` |
| 10 | 41.05 | 70.48 | 87.94 | 2.36 | 18.72 | 34.30 | 16.73 | 52.70 | 56.05 | 30.13 | `v * (x + 30) / (w + 1)` |
| 11 | 42.54 | 70.51 | 87.34 | 2.33 | 28.89 | 33.63 | 16.77 | 53.48 | 62.44 | 27.50 | `u / (w + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.59 | 18.88 | 55.10 | 60.34 | 30.88 | `u` |
| 4 | 44.40 | 71.01 | 89.52 | 2.86 | 24.63 | 37.68 | 20.89 | 53.90 | 58.70 | 40.46 | `x` |
| 1 | 44.82 | 70.63 | 88.40 | 2.49 | 28.70 | 38.88 | 21.75 | 56.62 | 60.89 | 35.00 | `v` |
| 8 | 45.20 | 71.63 | 88.46 | 2.49 | 27.28 | 39.21 | 22.73 | 56.61 | 63.06 | 35.35 | `0` |
| 3 | 45.34 | 73.44 | 87.62 | 2.34 | 39.74 | 34.69 | 17.09 | 51.27 | 74.15 | 27.70 | `0 - w` |
| 5 | 48.25 | 72.37 | 89.49 | 2.46 | 38.18 | 43.09 | 24.75 | 54.97 | 68.25 | 40.66 | `y` |
| 7 | 48.67 | 75.62 | 89.38 | 2.41 | 42.03 | 39.39 | 22.64 | 54.51 | 76.66 | 35.41 | `0 - v` |
| 6 | 54.07 | 75.71 | 90.25 | 3.35 | 43.05 | 47.64 | 39.40 | 61.46 | 74.04 | 51.72 | `0 - u` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `u * (x + 500) / (1 + w * (v - u) / v)` | mean 39.60; better on D, H, E | mean 39.95 | A -0.01, B +0.25, C +0.01, D -0.63, E -0.05, F +0.05, G +0.38, H +0.27, I +0.24 |
| 18 | `u * (x + 500) / (1 + w * w * (v - u) / v)` | mean 39.80; better on B, E, F, G, I | mean 40.97 | A -0.01, B -0.01, C +0.00, D +3.90, E -0.43, F -0.17, G +0.03, H +6.65, I -0.27 |
| 19 | `u * (x + 500) / (1 + w * min(1, y * 4 / u))` | mean 39.80; better on D, E, H | mean 40.15 | A -0.01, B +0.11, C +0.02, D -0.59, E +0.96, F +0.57, G +0.48, H -0.11, I +0.92 |
| 20 | `u * (x + 500) / min(w + 1, 12)` | mean 39.80; better on D, H | mean 39.92 | A -0.00, B +0.02, C +0.01, D -0.52, E +0.30, F +0.26, G +0.06, H -0.51, I +0.63 |
| 21 | `u * (x + 150) / (w + 1)` | mean 39.75; better on D, E, F | mean 39.84 | A +0.04, B +0.02, C +0.01, D -0.41, E -0.29, F -0.22, G +0.02, H +0.51, I -0.14 |
| 22 | `u * (x + 500) / min(w * w + 1, 20)` | mean 39.90; better on E, F, G, I | mean 39.92 | A +0.01, B -0.20, C +0.00, D +1.10, E -0.21, F +0.06, G -0.28, H -0.46, I +0.25 |
| 23 | `(u + 2000) * (x + 500) / (w + 1)` | mean 40.00; better on B, G, D | mean 40.09 | A +0.13, B -0.07, C -0.00, D +2.09, E -0.62, F -0.20, G -0.14, H +1.21, I -0.59 |
| 24 | `u * u * (x + 500) / (v * (w + 1))` | mean 39.90; better on E, F, I | mean 39.94 | A -0.00, B -0.19, C -0.00, D +1.18, E -0.74, F -0.10, G -0.23, H +0.87, I -0.35 |

## Where rule 21 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | u 108,011, v 108,011, w 0, x 50, y 84,402 | u 53,475, v 53,475, w 1, x 50, y 1,247 |
| B | 86.93% | 36% | 25% | u 15,448, v 15,452, w 0, x 141, y 14,523 | u 6,642, v 6,744, w 0, x 160, y 5,096 |
| C | 2.32% | 10% | 9% | u 15,489, v 15,492, w 0, x 94, y 14,248 | u 6,427, v 6,517, w 0, x 94, y 5,709 |
| D | 11.31% | 4% | 1% | u 7,704, v 8,096, w 0, x 699, y 4,812 | u 8,556, v 16,076, w 7, x 968, y 978 |
| E | 29.84% | 59% | 23% | u 12,270, v 12,370, w 0, x 188, y 9,438 | u 6,606, v 7,141, w 1, x 301, y 129 |
| F | 12.30% | 62% | 13% | u 14,088, v 15,010, w 0, x 590, y 5,940 | u 2,902, v 3,276, w 0, x 862, y 1,176 |
| G | 51.22% | 52% | 26% | u 57,667, v 57,686, w 0, x 43, y 56,420 | u 21,916, v 22,800, w 0, x 110, y 18,472 |
| H | 49.42% | 87% | 15% | u 13,770, v 13,782, w 0, x 44, y 13,488 | u 8,665, v 11,134, w 1, x 89, y 2,916 |
| I | 22.46% | 90% | 8% | u 2,023, v 2,062, w 0, x 102, y 1,650 | u 665, v 750, w 0, x 241, y 272 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 10,987, v 10,987, w 0, x 147, y 10,987; the loss came 161,103 steps later. Also in the draw, harmless to remove: u 6,115, v 6,115, w 0, x 175, y 6,115.
* removed: u 10,594, v 10,594, w 0, x 125, y 10,594; the loss came 158,293 steps later. Also in the draw, harmless to remove: u 5,104, v 5,104, w 0, x 143, y 5,104.
* removed: u 17,783, v 17,783, w 0, x 153, y 17,783; the loss came 791,710 steps later. Also in the draw, harmless to remove: u 5,436, v 5,436, w 0, x 171, y 5,436.
* removed: u 17,157, v 17,157, w 0, x 131, y 17,157; the loss came 281,705 steps later. Also in the draw, harmless to remove: u 5,940, v 5,940, w 0, x 137, y 5,940.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
