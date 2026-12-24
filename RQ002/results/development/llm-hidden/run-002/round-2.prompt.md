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
| 12 | 39.84 | 70.38 | 87.36 | 2.34 | 18.59 | 31.91 | 15.71 | 51.67 | 53.49 | 27.11 | `u * (x + 300) / (w + 1)` |
| 9 | 40.00 | 70.49 | 87.40 | 2.35 | 18.42 | 31.66 | 15.63 | 51.98 | 55.02 | 27.02 | `u * x / (w + 1)` |
| 14 | 40.17 | 70.49 | 87.42 | 2.35 | 19.94 | 32.00 | 15.59 | 51.67 | 54.83 | 27.25 | `(u + y) * (x + 36) / (w + 1)` |
| 13 | 40.26 | 70.46 | 87.45 | 2.36 | 17.61 | 32.79 | 16.70 | 51.83 | 54.21 | 28.94 | `u * (x + 32) * if(w, 1, 5)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 | 40.29 | 70.61 | 87.28 | 2.35 | 21.40 | 31.24 | 15.47 | 51.75 | 55.89 | 26.60 | `(u + 3000) * (x + 32) / (w + 1)` |
| 11 | 40.63 | 70.49 | 87.01 | 2.33 | 23.04 | 31.58 | 15.37 | 50.98 | 58.38 | 26.48 | `(x + 32) * u / ((w + 1) * (w + 1))` |
| 10 | 41.06 | 70.49 | 87.93 | 2.36 | 18.71 | 34.31 | 16.76 | 52.71 | 56.10 | 30.14 | `v * (x + 28) / (w + 1)` |
| 15 | 42.54 | 70.51 | 87.35 | 2.33 | 28.89 | 33.62 | 16.78 | 53.49 | 62.46 | 27.48 | `u / (w + 1)` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.11 | 60.36 | 30.89 | `u` |
| 4 | 44.40 | 71.00 | 89.52 | 2.86 | 24.59 | 37.69 | 20.86 | 53.95 | 58.63 | 40.47 | `x` |
| 1 | 44.82 | 70.63 | 88.41 | 2.49 | 28.72 | 38.86 | 21.74 | 56.62 | 60.89 | 35.00 | `v` |
| 8 | 45.20 | 71.62 | 88.47 | 2.49 | 27.30 | 39.21 | 22.73 | 56.61 | 63.03 | 35.37 | `0` |
| 3 | 45.36 | 73.44 | 87.62 | 2.34 | 39.81 | 34.71 | 17.07 | 51.22 | 74.29 | 27.71 | `0 - w` |
| 5 | 48.25 | 72.38 | 89.48 | 2.45 | 38.12 | 43.11 | 24.74 | 54.98 | 68.30 | 40.67 | `y` |
| 7 | 48.71 | 75.64 | 89.39 | 2.40 | 42.27 | 39.24 | 22.58 | 54.67 | 76.70 | 35.53 | `0 - v` |
| 6 | 53.99 | 75.79 | 90.25 | 3.36 | 42.64 | 47.72 | 39.16 | 61.63 | 73.70 | 51.68 | `0 - u` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `u * x / (w + 1)` | mean 40.20; better on H, D, F, E, G | mean 40.00 | A -0.00, B -0.51, C +0.00, D -11.53, E -4.93, F -3.26, G -3.13, H -5.34, I -3.87 |
| 10 | `v * (x + 28) / (w + 1)` | mean 40.40; better on G, H, E, F | mean 41.06 | A -0.15, B -0.47, C -0.13, D -10.01, E -4.56, F -4.98, G -3.91, H -4.80, I -4.86 |
| 11 | `(x + 32) * u / ((w + 1) * (w + 1))` | mean 40.20; better on G, F, I, E | mean 40.63 | A -0.00, B -0.91, C -0.02, D -6.91, E -5.02, F -3.51, G -4.13, H -1.98, I -4.41 |
| 12 | `u * (x + 300) / (w + 1)` | mean 40.50; better on H, I, F, E | mean 39.84 | A -0.11, B -0.55, C -0.01, D -11.36, E -4.68, F -3.18, G -3.43, H -6.87, I -3.78 |
| 13 | `u * (x + 32) * if(w, 1, 5)` | mean 40.70; better on H, E, G, F | mean 40.26 | A -0.02, B -0.46, C +0.00, D -12.33, E -3.80, F -2.18, G -3.27, H -6.15, I -1.95 |
| 14 | `(u + y) * (x + 36) / (w + 1)` | mean 40.60; better on H, E, G, D | mean 40.17 | A -0.00, B -0.49, C -0.01, D -10.01, E -4.59, F -3.29, G -3.44, H -5.53, I -3.64 |
| 15 | `u / (w + 1)` | mean 42.30; better on G, F, E, I | mean 42.54 | A +0.02, B -0.57, C -0.02, D -1.06, E -2.98, F -2.10, G -1.62, H +2.10, I -3.41 |
| 16 | `(u + 3000) * (x + 32) / (w + 1)` | mean 40.10; better on H, G, D, E | mean 40.29 | A +0.12, B -0.64, C -0.00, D -8.55, E -5.36, F -3.41, G -3.35, H -4.47, I -4.29 |

## Where rule 12 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | u 104,755, v 104,755, w 0, x 50, y 75,306 | u 42,830, v 42,830, w 0, x 50, y 2,483 |
| B | 86.92% | 36% | 26% | u 15,236, v 15,236, w 0, x 140, y 14,396 | u 6,906, v 7,042, w 0, x 160, y 5,358 |
| C | 2.31% | 10% | 9% | u 15,224, v 15,242, w 0, x 94, y 14,170 | u 6,538, v 6,606, w 0, x 94, y 5,838 |
| D | 11.27% | 3% | 1% | u 8,052, v 8,292, w 0, x 700, y 4,865 | u 9,636, v 16,204, w 7, x 1,026, y 990 |
| E | 29.95% | 59% | 24% | u 11,027, v 11,136, w 0, x 189, y 8,604 | u 6,396, v 6,918, w 1, x 316, y 114 |
| F | 12.40% | 63% | 15% | u 12,906, v 13,644, w 0, x 582, y 6,138 | u 2,906, v 3,300, w 0, x 888, y 1,130 |
| G | 51.18% | 52% | 27% | u 54,614, v 54,638, w 0, x 43, y 53,752 | u 21,641, v 22,248, w 0, x 116, y 17,936 |
| H | 48.90% | 87% | 16% | u 10,924, v 10,946, w 0, x 44, y 10,696 | u 6,701, v 9,610, w 2, x 110, y 2,394 |
| I | 22.55% | 90% | 8% | u 1,842, v 1,867, w 0, x 136, y 1,501 | u 690, v 782, w 0, x 275, y 288 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 15,562, v 15,562, w 0, x 146, y 15,562; the loss came 162,310 steps later. Also in the draw, harmless to remove: u 7,927, v 16,428, w 1, x 147, y 8,501.
* removed: u 14,719, v 14,719, w 0, x 131, y 14,719; the loss came 125,031 steps later. Also in the draw, harmless to remove: u 12,295, v 12,295, w 0, x 137, y 12,295.
* removed: u 17,121, v 17,121, w 0, x 110, y 17,121; the loss came 1,005,739 steps later. Also in the draw, harmless to remove: u 7,276, v 7,276, w 0, x 151, y 7,276.
* removed: u 12,701, v 12,701, w 0, x 142, y 12,701; the loss came 153,993 steps later. Also in the draw, harmless to remove: u 8,316, v 8,316, w 0, x 147, y 8,316.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
