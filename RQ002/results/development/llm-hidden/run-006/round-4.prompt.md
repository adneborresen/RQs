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
| 27 | 39.74 | 70.42 | 87.05 | 2.33 | 19.57 | 31.41 | 15.79 | 51.09 | 52.97 | 27.05 | `u * (x + 200) / (min(w, 12) + 0.3)` |
| 30 | 39.81 | 70.41 | 87.19 | 2.33 | 19.24 | 31.61 | 15.63 | 51.37 | 53.62 | 26.89 | `u * (x + 200) / (w + 0.55)` |
| 17 | 39.81 | 70.42 | 87.04 | 2.33 | 20.01 | 31.44 | 15.63 | 51.06 | 53.66 | 26.74 | `u * (x + 200) / (w + 0.3)` |
| 28 | 39.82 | 70.38 | 87.26 | 2.34 | 19.23 | 31.01 | 15.56 | 51.68 | 54.09 | 26.84 | `u * (x + 200) / (w * (v - u) / v + 0.3)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 25 | 39.83 | 70.43 | 87.12 | 2.34 | 18.92 | 31.78 | 15.64 | 51.17 | 54.18 | 26.87 | `u * (x + 200) / (w * 800 / (x + 200) + 1)` |
| 12 | 39.83 | 70.40 | 87.36 | 2.34 | 18.51 | 31.83 | 15.65 | 51.67 | 53.66 | 27.10 | `u * (x + 200) / (w + 1)` |
| 18 | 39.86 | 70.41 | 87.16 | 2.34 | 19.65 | 31.58 | 15.71 | 51.39 | 53.21 | 27.30 | `u * (x + 200) / (min(w * w, 20) + 1)` |
| 32 | 39.88 | 70.43 | 87.05 | 2.33 | 20.01 | 31.54 | 15.45 | 51.09 | 54.35 | 26.69 | `u * (x + 200) / (w * min(w, 3) * 500 / (x + 200) + 1)` |
| 24 | 39.89 | 70.40 | 87.40 | 2.34 | 19.52 | 31.69 | 15.82 | 51.84 | 53.21 | 26.82 | `u * (x + 200) / (w * 20000 / (u + 20000) + 0.3)` |
| 20 | 39.89 | 70.38 | 87.61 | 2.36 | 17.93 | 31.72 | 15.69 | 52.05 | 53.97 | 27.34 | `u * (x + 200) / (w * (v - u) / v + 1)` |
| 23 | 39.92 | 70.36 | 87.35 | 2.34 | 18.99 | 32.16 | 15.88 | 51.71 | 53.29 | 27.23 | `u * (x + 600) / (w + 1)` |
| 26 | 39.92 | 70.41 | 87.14 | 2.33 | 20.42 | 31.42 | 15.48 | 51.32 | 54.06 | 26.72 | `u * (x + 200) / (w * min(w, 3) + 1)` |
| 31 | 39.94 | 70.39 | 87.39 | 2.34 | 20.04 | 31.47 | 15.60 | 51.79 | 53.71 | 26.74 | `u * (x + 200) / (w * min(w, 3) * 40000 / (u + 40000) + 1)` |
| 19 | 39.95 | 70.39 | 87.66 | 2.35 | 18.13 | 32.22 | 15.90 | 52.21 | 53.46 | 27.24 | `u * (x + 200) / (w * 20000 / (u + 20000) + 1)` |
| 10 | 39.99 | 70.48 | 87.40 | 2.36 | 18.39 | 31.65 | 15.64 | 51.98 | 55.01 | 27.01 | `u * x / (w + 1)` |
| 21 | 40.10 | 70.38 | 87.46 | 2.36 | 17.90 | 32.69 | 16.22 | 52.18 | 53.67 | 28.03 | `u * (x + 200) / (w * min(4 * y / u, 1) + 1)` |
| 29 | 40.14 | 70.56 | 86.97 | 2.33 | 22.03 | 31.11 | 15.63 | 50.92 | 55.11 | 26.58 | `(u + 2000) * (x + 200) / (w + 0.3)` |
| 15 | 40.21 | 70.50 | 87.52 | 2.36 | 18.89 | 31.99 | 15.72 | 52.14 | 55.44 | 27.35 | `max(u, y) * x / (w + 1)` |
| 14 | 40.38 | 70.48 | 87.54 | 2.36 | 17.32 | 32.73 | 16.54 | 52.40 | 55.05 | 28.96 | `u * x / (min(w, 3) + 1)` |
| 22 | 40.41 | 70.35 | 87.35 | 2.33 | 20.65 | 32.40 | 16.09 | 51.95 | 55.37 | 27.24 | `u * u * (x + 200) / ((w + 1) * (w + 1))` |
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
| 25 | `u * (x + 200) / (w * 800 / (x + 200) + 1)` | mean 39.70; better on D, F | mean 39.83 | A +0.00, B +0.08, C +0.01, D -1.09, E +0.35, F +0.02, G +0.11, H +0.51, I +0.13 |
| 26 | `u * (x + 200) / (w * min(w, 3) + 1)` | mean 39.75; better on F, I, G | mean 39.92 | A -0.00, B -0.02, C -0.01, D +0.77, E -0.16, F -0.23, G -0.07, H +0.85, I -0.57 |
| 27 | `u * (x + 200) / (min(w, 12) + 0.3)` | mean 39.78; better on D, H | mean 39.74 | A -0.00, B +0.01, C +0.00, D -0.44, E -0.03, F +0.16, G +0.03, H -0.69, I +0.31 |
| 28 | `u * (x + 200) / (w * (v - u) / v + 0.3)` | mean 39.82; better on D, E | mean 39.82 | A -0.05, B +0.22, C +0.01, D -0.78, E -0.43, F -0.06, G +0.62, H +0.42, I +0.10 |
| 29 | `(u + 2000) * (x + 200) / (w + 0.3)` | mean 39.85; better on G, B, C | mean 40.14 | A +0.14, B -0.07, C -0.00, D +2.02, E -0.32, F +0.00, G -0.14, H +1.44, I -0.16 |
| 30 | `u * (x + 200) / (w + 0.55)` | mean 39.78; better on D | mean 39.81 | A -0.02, B +0.15, C +0.01, D -0.77, E +0.18, F +0.00, G +0.32, H -0.04, I +0.15 |
| 31 | `u * (x + 200) / (w * min(w, 3) * 40000 / (u + 40000) + 1)` | mean 39.80; better on F, I, D | mean 39.94 | A -0.01, B +0.24, C -0.00, D +0.40, E -0.11, F -0.11, G +0.40, H +0.50, I -0.56 |
| 32 | `u * (x + 200) / (w * min(w, 3) * 500 / (x + 200) + 1)` | mean 39.75; better on G, I, F | mean 39.88 | A +0.02, B -0.11, C -0.01, D +0.36, E -0.04, F -0.26, G -0.29, H +1.14, I -0.61 |

## Where rule 27 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 65,596, v 65,596, w 0, x 50, y 56,445 | u 45,571, v 45,571, w 1, x 50, y 548 |
| B | 86.56% | 36% | 25% | u 12,588, v 12,588, w 0, x 140, y 11,896 | u 6,684, v 6,823, w 0, x 160, y 3,686 |
| C | 2.31% | 10% | 9% | u 13,328, v 13,328, w 0, x 94, y 12,331 | u 6,075, v 6,134, w 0, x 94, y 4,492 |
| D | 11.45% | 5% | 1% | u 4,154, v 4,245, w 0, x 695, y 2,822 | u 9,021, v 15,937, w 6, x 900, y 992 |
| E | 29.36% | 58% | 21% | u 9,338, v 9,357, w 0, x 189, y 7,138 | u 6,462, v 7,110, w 1, x 314, y 77 |
| F | 12.33% | 63% | 13% | u 11,966, v 12,428, w 0, x 581, y 4,905 | u 3,019, v 3,590, w 1, x 844, y 892 |
| G | 50.73% | 52% | 27% | u 50,745, v 50,745, w 0, x 43, y 49,620 | u 22,158, v 22,797, w 0, x 117, y 14,779 |
| H | 48.47% | 87% | 17% | u 8,862, v 8,873, w 0, x 44, y 8,568 | u 8,738, v 20,208, w 4, x 143, y 2,087 |
| I | 22.45% | 90% | 8% | u 1,538, v 1,540, w 0, x 102, y 1,237 | u 770, v 938, w 1, x 243, y 191 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 10,800, v 10,800, w 0, x 107, y 10,800; the loss came 305,471 steps later. Also in the draw, harmless to remove: u 20,353, v 20,360, w 1, x 141, y 7.
* removed: u 12,317, v 12,317, w 0, x 137, y 12,317; the loss came 145,209 steps later. Also in the draw, harmless to remove: u 1,657, v 1,657, w 0, x 158, y 1,657.
* removed: u 8,840, v 8,840, w 0, x 134, y 8,840; the loss came 150,095 steps later. Also in the draw, harmless to remove: u 28,356, v 28,621, w 1, x 141, y 265.
* removed: u 15,030, v 15,030, w 0, x 125, y 15,030; the loss came 332,966 steps later. Also in the draw, harmless to remove: u 1,326, v 1,326, w 0, x 156, y 1,326.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
