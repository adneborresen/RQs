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
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.10 | 60.37 | 30.89 | `u` |
| 4 | 44.41 | 71.01 | 89.53 | 2.86 | 24.61 | 37.71 | 20.91 | 53.88 | 58.67 | 40.48 | `x` |
| 1 | 44.83 | 70.63 | 88.41 | 2.49 | 28.79 | 38.87 | 21.75 | 56.62 | 60.88 | 35.00 | `v` |
| 8 | 45.22 | 71.62 | 88.47 | 2.49 | 27.37 | 39.22 | 22.75 | 56.61 | 63.04 | 35.38 | `0` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 45.40 | 73.45 | 87.63 | 2.34 | 40.17 | 34.70 | 17.08 | 51.30 | 74.22 | 27.75 | `0 - w` |
| 5 | 48.25 | 72.38 | 89.47 | 2.46 | 38.06 | 43.13 | 24.77 | 54.97 | 68.34 | 40.64 | `y` |
| 7 | 48.73 | 75.60 | 89.41 | 2.40 | 42.14 | 39.27 | 22.77 | 54.59 | 76.76 | 35.64 | `0 - v` |
| 6 | 54.02 | 75.78 | 90.25 | 3.36 | 43.09 | 47.79 | 39.15 | 61.28 | 73.67 | 51.83 | `0 - u` |

## Where rule 2 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 23,335, v 25,490, w 0, x 50, y 18,074 | u 10,511, v 10,672, w 0, x 86, y 6,718 |
| B | 87.58% | 37% | 26% | u 16,746, v 16,922, w 0, x 141, y 16,254 | u 7,280, v 7,449, w 0, x 161, y 6,798 |
| C | 2.33% | 10% | 9% | u 16,103, v 16,301, w 0, x 94, y 15,489 | u 7,155, v 7,204, w 0, x 94, y 6,900 |
| D | 11.10% | 2% | 1% | u 14,296, v 21,205, w 1, x 693, y 9,990 | u 5,339, v 10,829, w 4, x 1,201, y 1,012 |
| E | 34.82% | 64% | 35% | u 8,186, v 8,751, w 0, x 225, y 7,196 | u 3,704, v 3,806, w 0, x 502, y 2,626 |
| F | 15.39% | 70% | 32% | u 8,728, v 9,894, w 1, x 667, y 2,571 | u 3,715, v 3,932, w 0, x 1,488, y 2,676 |
| G | 54.30% | 53% | 29% | u 20,872, v 21,235, w 0, x 44, y 20,532 | u 9,152, v 9,330, w 0, x 123, y 8,758 |
| H | 57.32% | 89% | 12% | u 1,402, v 1,460, w 0, x 71, y 1,325 | u 610, v 733, w 0, x 4,246, y 522 |
| I | 25.81% | 91% | 11% | u 2,024, v 2,177, w 0, x 138, y 1,780 | u 858, v 932, w 0, x 378, y 632 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 11,704, v 11,704, w 0, x 90, y 11,704; the loss came 324,877 steps later. Also in the draw, harmless to remove: u 6,533, v 6,533, w 0, x 153, y 6,533.
* removed: u 14,542, v 14,542, w 0, x 53, y 14,542; the loss came 11,719 steps later. Also in the draw, harmless to remove: u 13,878, v 13,878, w 0, x 106, y 13,878.
* removed: u 16,862, v 16,862, w 0, x 116, y 16,862; the loss came 359,569 steps later. Also in the draw, harmless to remove: u 6,615, v 6,615, w 0, x 121, y 6,615.
* removed: u 21,605, v 21,605, w 0, x 130, y 21,605; the loss came 121,656 steps later. Also in the draw, harmless to remove: u 8,718, v 8,718, w 0, x 147, y 8,718.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 1 of 4; you will see the results before the next round.
