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
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.10 | 60.36 | 30.88 | `u` |
| 4 | 44.40 | 71.01 | 89.53 | 2.85 | 24.58 | 37.70 | 20.86 | 53.90 | 58.68 | 40.49 | `x` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.71 | 38.86 | 21.75 | 56.63 | 60.88 | 34.99 | `v` |
| 8 | 45.21 | 71.62 | 88.46 | 2.49 | 27.36 | 39.19 | 22.74 | 56.62 | 63.05 | 35.38 | `0` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 45.36 | 73.44 | 87.61 | 2.34 | 39.75 | 34.72 | 17.06 | 51.24 | 74.34 | 27.72 | `0 - w` |
| 5 | 48.27 | 72.37 | 89.48 | 2.46 | 38.31 | 43.10 | 24.75 | 54.97 | 68.31 | 40.65 | `y` |
| 7 | 48.75 | 75.66 | 89.38 | 2.39 | 42.43 | 39.26 | 22.61 | 54.62 | 76.70 | 35.66 | `0 - v` |
| 6 | 54.05 | 75.78 | 90.25 | 3.35 | 43.20 | 47.69 | 39.03 | 61.32 | 73.84 | 51.98 | `0 - u` |

## Where rule 2 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 23,367, v 25,670, w 0, x 50, y 18,040 | u 10,274, v 10,538, w 0, x 86, y 6,770 |
| B | 87.58% | 37% | 26% | u 16,738, v 16,929, w 0, x 140, y 16,282 | u 7,348, v 7,456, w 0, x 160, y 6,700 |
| C | 2.33% | 11% | 9% | u 16,224, v 16,386, w 0, x 94, y 15,551 | u 6,958, v 7,044, w 0, x 94, y 6,788 |
| D | 11.10% | 2% | 1% | u 14,139, v 21,142, w 1, x 693, y 9,915 | u 5,492, v 10,475, w 4, x 1,169, y 1,012 |
| E | 34.82% | 64% | 35% | u 8,211, v 8,750, w 0, x 225, y 7,174 | u 3,540, v 3,643, w 0, x 513, y 2,484 |
| F | 15.39% | 70% | 33% | u 8,713, v 9,960, w 1, x 675, y 2,482 | u 3,629, v 3,878, w 0, x 1,470, y 2,594 |
| G | 54.30% | 53% | 29% | u 20,929, v 21,317, w 0, x 44, y 20,488 | u 9,266, v 9,424, w 0, x 123, y 8,854 |
| H | 57.33% | 89% | 12% | u 1,408, v 1,465, w 0, x 71, y 1,334 | u 645, v 775, w 0, x 4,133, y 538 |
| I | 25.80% | 91% | 11% | u 2,028, v 2,214, w 0, x 138, y 1,784 | u 874, v 946, w 0, x 348, y 648 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 17,255, v 17,255, w 0, x 86, y 17,255; the loss came 294,519 steps later. Also in the draw, harmless to remove: u 12,829, v 12,829, w 0, x 133, y 12,829.
* removed: u 18,003, v 18,003, w 0, x 158, y 18,003; the loss came 52,839 steps later. Also in the draw, harmless to remove: u 4,614, v 4,614, w 0, x 186, y 4,614.
* removed: u 15,218, v 15,218, w 0, x 148, y 15,218; the loss came 629,297 steps later. Also in the draw, harmless to remove: u 14,376, v 14,376, w 0, x 158, y 14,376.
* removed: u 20,643, v 20,699, w 1, x 145, y 56; the loss came 55,089 steps later. Also in the draw, harmless to remove: u 9,698, v 9,698, w 0, x 153, y 9,698.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 1 of 4; you will see the results before the next round.
