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
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `u` |
| 4 | 44.39 | 71.01 | 89.53 | 2.86 | 24.56 | 37.71 | 20.87 | 53.86 | 58.63 | 40.48 | `x` |
| 1 | 44.83 | 70.64 | 88.40 | 2.49 | 28.80 | 38.87 | 21.74 | 56.62 | 60.89 | 34.99 | `v` |
| 8 | 45.20 | 71.63 | 88.46 | 2.49 | 27.32 | 39.17 | 22.74 | 56.60 | 63.04 | 35.37 | `0` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 45.48 | 73.46 | 87.63 | 2.34 | 40.78 | 34.71 | 17.07 | 51.27 | 74.33 | 27.77 | `0 - w` |
| 5 | 48.25 | 72.37 | 89.48 | 2.45 | 38.24 | 43.11 | 24.70 | 54.96 | 68.29 | 40.65 | `y` |
| 7 | 48.74 | 75.57 | 89.37 | 2.40 | 42.33 | 39.47 | 22.64 | 54.62 | 76.56 | 35.74 | `0 - v` |
| 6 | 54.09 | 75.83 | 90.25 | 3.36 | 43.69 | 47.71 | 39.04 | 61.60 | 73.62 | 51.69 | `0 - u` |

## Where rule 2 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 23,324, v 25,065, w 0, x 50, y 18,517 | u 9,986, v 10,089, w 0, x 86, y 6,752 |
| B | 87.58% | 37% | 26% | u 16,720, v 16,954, w 0, x 140, y 16,256 | u 7,436, v 7,555, w 0, x 161, y 6,782 |
| C | 2.33% | 10% | 9% | u 16,220, v 16,384, w 0, x 94, y 15,540 | u 7,008, v 7,102, w 0, x 94, y 6,767 |
| D | 11.10% | 2% | 1% | u 14,781, v 21,227, w 1, x 695, y 9,889 | u 5,497, v 10,901, w 4, x 1,163, y 1,015 |
| E | 34.83% | 64% | 35% | u 8,184, v 8,746, w 0, x 218, y 7,164 | u 3,634, v 3,770, w 0, x 502, y 2,576 |
| F | 15.38% | 70% | 32% | u 8,778, v 10,062, w 1, x 668, y 2,685 | u 3,701, v 3,963, w 0, x 1,460, y 2,680 |
| G | 54.30% | 53% | 29% | u 20,975, v 21,376, w 0, x 43, y 20,608 | u 9,064, v 9,172, w 0, x 123, y 8,588 |
| H | 57.33% | 89% | 12% | u 1,407, v 1,462, w 0, x 71, y 1,328 | u 614, v 736, w 0, x 3,903, y 526 |
| I | 25.80% | 91% | 11% | u 2,024, v 2,206, w 0, x 170, y 1,785 | u 860, v 932, w 0, x 371, y 653 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 16,244, v 16,244, w 0, x 178, y 16,244; the loss came 317,649 steps later. Also in the draw, harmless to remove: u 3,811, v 3,811, w 0, x 185, y 3,811.
* removed: u 19,146, v 19,146, w 0, x 134, y 19,146; the loss came 23,821 steps later. Also in the draw, harmless to remove: u 8,775, v 8,775, w 0, x 177, y 8,775.
* removed: u 15,313, v 15,313, w 0, x 102, y 15,313; the loss came 470,940 steps later. Also in the draw, harmless to remove: u 361, v 361, w 0, x 167, y 361.
* removed: u 15,931, v 15,931, w 0, x 102, y 15,931; the loss came 321,396 steps later. Also in the draw, harmless to remove: u 198, v 198, w 0, x 132, y 198.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 1 of 4; you will see the results before the next round.
