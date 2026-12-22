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
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.11 | 60.36 | 30.89 | `u` |
| 4 | 44.40 | 71.00 | 89.52 | 2.86 | 24.59 | 37.69 | 20.86 | 53.95 | 58.63 | 40.47 | `x` |
| 1 | 44.82 | 70.63 | 88.41 | 2.49 | 28.72 | 38.86 | 21.74 | 56.62 | 60.89 | 35.00 | `v` |
| 8 | 45.20 | 71.62 | 88.47 | 2.49 | 27.30 | 39.21 | 22.73 | 56.61 | 63.03 | 35.37 | `0` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 45.36 | 73.44 | 87.62 | 2.34 | 39.81 | 34.71 | 17.07 | 51.22 | 74.29 | 27.71 | `0 - w` |
| 5 | 48.25 | 72.38 | 89.48 | 2.45 | 38.12 | 43.11 | 24.74 | 54.98 | 68.30 | 40.67 | `y` |
| 7 | 48.71 | 75.64 | 89.39 | 2.40 | 42.27 | 39.24 | 22.58 | 54.67 | 76.70 | 35.53 | `0 - v` |
| 6 | 53.99 | 75.79 | 90.25 | 3.36 | 42.64 | 47.72 | 39.16 | 61.63 | 73.70 | 51.68 | `0 - u` |

## Where rule 2 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 23,338, v 25,479, w 0, x 50, y 18,252 | u 10,274, v 10,616, w 0, x 86, y 6,396 |
| B | 87.57% | 37% | 27% | u 16,878, v 17,062, w 0, x 140, y 16,465 | u 7,265, v 7,382, w 0, x 160, y 6,712 |
| C | 2.33% | 10% | 9% | u 16,173, v 16,389, w 0, x 94, y 15,515 | u 6,956, v 7,005, w 0, x 94, y 6,712 |
| D | 11.09% | 2% | 1% | u 14,711, v 21,345, w 1, x 692, y 10,036 | u 5,474, v 10,465, w 4, x 1,085, y 1,011 |
| E | 34.83% | 64% | 35% | u 8,224, v 8,687, w 0, x 224, y 7,224 | u 3,640, v 3,758, w 0, x 518, y 2,626 |
| F | 15.39% | 70% | 32% | u 8,758, v 9,959, w 1, x 673, y 2,251 | u 3,634, v 3,884, w 0, x 1,404, y 2,682 |
| G | 54.31% | 53% | 29% | u 21,000, v 21,433, w 0, x 43, y 20,288 | u 9,126, v 9,261, w 0, x 123, y 8,714 |
| H | 57.34% | 89% | 12% | u 1,417, v 1,472, w 0, x 71, y 1,332 | u 620, v 750, w 0, x 3,751, y 546 |
| I | 25.82% | 91% | 11% | u 2,024, v 2,186, w 0, x 137, y 1,774 | u 854, v 948, w 0, x 347, y 632 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 22,459, v 22,459, w 0, x 170, y 22,459; the loss came 294,671 steps later. Also in the draw, harmless to remove: u 2,181, v 2,181, w 0, x 180, y 2,181.
* removed: u 16,641, v 25,602, w 1, x 58, y 8,961; the loss came 32,073 steps later. Also in the draw, harmless to remove: u 9,796, v 9,796, w 0, x 141, y 9,796.
* removed: u 18,828, v 18,845, w 1, x 140, y 17; the loss came 273,958 steps later. Also in the draw, harmless to remove: u 7,762, v 7,762, w 0, x 164, y 7,762.
* removed: u 17,865, v 17,865, w 0, x 167, y 17,865; the loss came 296,207 steps later. Also in the draw, harmless to remove: u 5,244, v 5,244, w 0, x 169, y 5,244.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 1 of 4; you will see the results before the next round.
