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
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `u` |
| 4 | 44.41 | 71.00 | 89.53 | 2.86 | 24.64 | 37.69 | 20.88 | 53.89 | 58.68 | 40.51 | `x` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.73 | 38.87 | 21.74 | 56.62 | 60.89 | 34.99 | `v` |
| 8 | 45.21 | 71.62 | 88.47 | 2.50 | 27.33 | 39.18 | 22.75 | 56.60 | 63.08 | 35.37 | `0` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 45.36 | 73.44 | 87.64 | 2.34 | 39.91 | 34.65 | 17.08 | 51.22 | 74.19 | 27.73 | `0 - w` |
| 5 | 48.23 | 72.38 | 89.48 | 2.45 | 37.98 | 43.11 | 24.74 | 54.96 | 68.31 | 40.68 | `y` |
| 7 | 48.69 | 75.68 | 89.36 | 2.40 | 42.16 | 39.22 | 22.60 | 54.61 | 76.70 | 35.44 | `0 - v` |
| 6 | 54.13 | 75.82 | 90.25 | 3.35 | 43.28 | 47.78 | 39.48 | 61.39 | 73.82 | 51.97 | `0 - u` |

## Where rule 2 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 23,040, v 25,160, w 0, x 50, y 18,616 | u 9,574, v 9,968, w 0, x 86, y 6,672 |
| B | 87.57% | 37% | 27% | u 16,746, v 16,890, w 0, x 140, y 16,260 | u 7,176, v 7,273, w 0, x 160, y 6,599 |
| C | 2.33% | 10% | 9% | u 16,158, v 16,397, w 0, x 94, y 15,518 | u 6,973, v 7,063, w 0, x 94, y 6,730 |
| D | 11.10% | 2% | 1% | u 14,569, v 21,254, w 1, x 694, y 9,989 | u 5,373, v 10,825, w 4, x 1,157, y 1,013 |
| E | 34.84% | 64% | 34% | u 8,236, v 8,776, w 0, x 226, y 7,218 | u 3,600, v 3,698, w 0, x 507, y 2,546 |
| F | 15.39% | 70% | 32% | u 8,742, v 9,960, w 1, x 666, y 2,609 | u 3,821, v 3,988, w 0, x 1,482, y 2,732 |
| G | 54.29% | 53% | 29% | u 20,996, v 21,366, w 0, x 43, y 20,624 | u 8,936, v 9,056, w 0, x 123, y 8,540 |
| H | 57.33% | 89% | 12% | u 1,419, v 1,471, w 0, x 71, y 1,345 | u 610, v 738, w 0, x 4,590, y 521 |
| I | 25.80% | 91% | 11% | u 2,018, v 2,190, w 0, x 138, y 1,784 | u 872, v 934, w 0, x 381, y 627 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 16,719, v 16,719, w 0, x 166, y 16,719; the loss came 333,077 steps later. Also in the draw, harmless to remove: u 10,844, v 10,861, w 1, x 177, y 17.
* removed: u 11,493, v 11,493, w 0, x 53, y 11,493; the loss came 16,647 steps later. Also in the draw, harmless to remove: u 3,158, v 3,179, w 1, x 134, y 21.
* removed: u 18,432, v 18,432, w 0, x 126, y 18,432; the loss came 201,290 steps later. Also in the draw, harmless to remove: u 27, v 27, w 0, x 170, y 27.
* removed: u 23,284, v 23,284, w 0, x 147, y 23,284; the loss came 399,958 steps later. Also in the draw, harmless to remove: u 9,711, v 9,711, w 0, x 167, y 9,711.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 1 of 4; you will see the results before the next round.
