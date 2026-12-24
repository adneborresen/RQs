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
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.89 | 55.09 | 60.37 | 30.88 | `u` |
| 4 | 44.41 | 71.00 | 89.53 | 2.86 | 24.66 | 37.69 | 20.88 | 53.92 | 58.66 | 40.49 | `x` |
| 1 | 44.81 | 70.64 | 88.41 | 2.49 | 28.65 | 38.87 | 21.74 | 56.62 | 60.89 | 35.00 | `v` |
| 8 | 45.20 | 71.62 | 88.46 | 2.49 | 27.26 | 39.20 | 22.73 | 56.63 | 63.05 | 35.37 | `0` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 45.35 | 73.44 | 87.62 | 2.34 | 39.76 | 34.68 | 17.07 | 51.27 | 74.29 | 27.68 | `0 - w` |
| 5 | 48.29 | 72.39 | 89.48 | 2.46 | 38.51 | 43.10 | 24.80 | 54.98 | 68.27 | 40.63 | `y` |
| 7 | 48.75 | 75.62 | 89.38 | 2.40 | 42.43 | 39.16 | 22.63 | 54.73 | 76.75 | 35.64 | `0 - v` |
| 6 | 54.00 | 75.74 | 90.25 | 3.37 | 43.20 | 47.64 | 39.15 | 61.31 | 73.73 | 51.58 | `0 - u` |

## Where rule 2 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 23,276, v 25,424, w 0, x 50, y 18,814 | u 10,203, v 10,428, w 0, x 86, y 6,113 |
| B | 87.58% | 37% | 26% | u 16,827, v 17,028, w 0, x 140, y 16,379 | u 7,310, v 7,408, w 0, x 161, y 6,816 |
| C | 2.33% | 10% | 9% | u 16,229, v 16,449, w 0, x 94, y 15,697 | u 7,148, v 7,222, w 0, x 94, y 6,863 |
| D | 11.10% | 2% | 1% | u 14,184, v 21,130, w 1, x 692, y 9,808 | u 5,016, v 10,381, w 4, x 1,086, y 1,021 |
| E | 34.82% | 64% | 35% | u 8,130, v 8,614, w 0, x 222, y 7,188 | u 3,602, v 3,716, w 0, x 508, y 2,651 |
| F | 15.40% | 70% | 32% | u 8,634, v 9,838, w 1, x 678, y 2,864 | u 3,734, v 3,928, w 0, x 1,478, y 2,782 |
| G | 54.29% | 53% | 29% | u 20,994, v 21,434, w 0, x 43, y 20,592 | u 9,370, v 9,523, w 0, x 123, y 8,918 |
| H | 57.33% | 89% | 12% | u 1,416, v 1,464, w 0, x 71, y 1,325 | u 621, v 744, w 0, x 4,304, y 541 |
| I | 25.79% | 91% | 11% | u 2,030, v 2,190, w 0, x 138, y 1,777 | u 865, v 953, w 0, x 346, y 658 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 14,802, v 26,120, w 1, x 132, y 11,318; the loss came 9,072 steps later. Also in the draw, harmless to remove: u 1,518, v 1,518, w 0, x 156, y 1,518.
* removed: u 11,275, v 11,275, w 0, x 117, y 11,275; the loss came 18,188 steps later. Also in the draw, harmless to remove: u 10,229, v 10,229, w 0, x 139, y 10,229.
* removed: u 12,367, v 12,367, w 0, x 163, y 12,367; the loss came 2,400 steps later. Also in the draw, harmless to remove: u 4,203, v 4,203, w 0, x 168, y 4,203.
* removed: u 19,661, v 19,661, w 0, x 103, y 19,661; the loss came 297,564 steps later. Also in the draw, harmless to remove: u 7,003, v 7,003, w 0, x 149, y 7,003.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 1 of 4; you will see the results before the next round.
