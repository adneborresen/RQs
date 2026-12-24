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
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.10 | 60.36 | 30.88 | `u` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.63 | 37.69 | 20.86 | 53.90 | 58.67 | 40.48 | `x` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.74 | 38.87 | 21.75 | 56.61 | 60.90 | 34.99 | `v` |
| 8 | 45.21 | 71.63 | 88.47 | 2.49 | 27.37 | 39.17 | 22.73 | 56.61 | 63.07 | 35.38 | `0` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 45.35 | 73.44 | 87.62 | 2.34 | 39.95 | 34.67 | 17.08 | 51.25 | 74.09 | 27.70 | `0 - w` |
| 5 | 48.26 | 72.38 | 89.48 | 2.46 | 38.24 | 43.12 | 24.71 | 54.97 | 68.31 | 40.64 | `y` |
| 7 | 48.80 | 75.70 | 89.39 | 2.40 | 42.45 | 39.39 | 22.61 | 54.76 | 76.87 | 35.58 | `0 - v` |
| 6 | 53.97 | 75.82 | 90.25 | 3.36 | 42.63 | 47.76 | 39.02 | 61.31 | 73.80 | 51.77 | `0 - u` |

## Where rule 2 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 23,331, v 25,448, w 0, x 50, y 17,912 | u 10,404, v 10,678, w 0, x 86, y 5,888 |
| B | 87.57% | 37% | 27% | u 16,812, v 16,980, w 0, x 140, y 16,432 | u 7,482, v 7,581, w 0, x 161, y 6,944 |
| C | 2.33% | 10% | 9% | u 16,174, v 16,398, w 0, x 94, y 15,492 | u 7,068, v 7,121, w 0, x 94, y 6,810 |
| D | 11.10% | 2% | 1% | u 14,696, v 20,950, w 1, x 695, y 9,866 | u 5,416, v 10,975, w 4, x 1,184, y 1,008 |
| E | 34.83% | 64% | 34% | u 8,189, v 8,691, w 0, x 223, y 7,290 | u 3,570, v 3,706, w 0, x 500, y 2,496 |
| F | 15.40% | 70% | 32% | u 8,658, v 9,962, w 1, x 679, y 2,270 | u 3,674, v 3,862, w 0, x 1,466, y 2,675 |
| G | 54.29% | 53% | 29% | u 21,174, v 21,638, w 0, x 43, y 20,728 | u 9,098, v 9,160, w 0, x 123, y 8,494 |
| H | 57.34% | 89% | 12% | u 1,406, v 1,459, w 0, x 71, y 1,329 | u 608, v 729, w 0, x 4,030, y 521 |
| I | 25.79% | 91% | 11% | u 2,026, v 2,207, w 0, x 138, y 1,790 | u 867, v 946, w 0, x 347, y 646 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 17,274, v 17,274, w 0, x 149, y 17,274; the loss came 261,242 steps later. Also in the draw, harmless to remove: u 9,064, v 9,064, w 0, x 170, y 9,064.
* removed: u 16,374, v 16,374, w 0, x 155, y 16,374; the loss came 58,307 steps later. Also in the draw, harmless to remove: u 5,501, v 5,501, w 0, x 158, y 5,501.
* removed: u 21,912, v 21,912, w 0, x 133, y 21,912; the loss came 378,847 steps later. Also in the draw, harmless to remove: u 7,535, v 7,535, w 0, x 151, y 7,535.
* removed: u 12,464, v 12,464, w 0, x 170, y 12,464; the loss came 227,186 steps later. Also in the draw, harmless to remove: u 311, v 311, w 0, x 173, y 311.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 1 of 4; you will see the results before the next round.
