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
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.10 | 60.36 | 30.89 | `u` |
| 4 | 44.41 | 71.01 | 89.52 | 2.86 | 24.68 | 37.71 | 20.88 | 53.87 | 58.68 | 40.52 | `x` |
| 1 | 44.83 | 70.64 | 88.41 | 2.49 | 28.78 | 38.87 | 21.75 | 56.63 | 60.90 | 34.99 | `v` |
| 8 | 45.21 | 71.62 | 88.47 | 2.49 | 27.38 | 39.20 | 22.74 | 56.60 | 63.07 | 35.35 | `0` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 45.36 | 73.42 | 87.63 | 2.34 | 39.87 | 34.69 | 17.06 | 51.25 | 74.27 | 27.72 | `0 - w` |
| 5 | 48.26 | 72.37 | 89.49 | 2.45 | 38.21 | 43.09 | 24.78 | 54.96 | 68.31 | 40.66 | `y` |
| 7 | 48.80 | 75.66 | 89.38 | 2.42 | 42.41 | 39.36 | 22.64 | 54.59 | 76.89 | 35.81 | `0 - v` |
| 6 | 53.99 | 75.74 | 90.25 | 3.35 | 43.06 | 47.69 | 39.08 | 61.41 | 73.84 | 51.45 | `0 - u` |

## Where rule 2 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 23,454, v 25,202, w 0, x 50, y 18,148 | u 10,610, v 10,927, w 0, x 86, y 6,968 |
| B | 87.57% | 37% | 26% | u 16,697, v 16,852, w 0, x 141, y 16,348 | u 7,402, v 7,557, w 0, x 161, y 6,896 |
| C | 2.33% | 10% | 9% | u 16,221, v 16,445, w 0, x 94, y 15,559 | u 7,341, v 7,412, w 0, x 94, y 6,990 |
| D | 11.10% | 2% | 1% | u 14,394, v 21,026, w 1, x 693, y 9,787 | u 5,144, v 10,333, w 4, x 1,110, y 1,014 |
| E | 34.84% | 64% | 35% | u 8,207, v 8,809, w 0, x 218, y 7,153 | u 3,581, v 3,693, w 0, x 510, y 2,556 |
| F | 15.39% | 70% | 32% | u 8,800, v 9,947, w 1, x 666, y 2,972 | u 3,742, v 3,926, w 0, x 1,474, y 2,635 |
| G | 54.29% | 53% | 29% | u 21,141, v 21,563, w 0, x 44, y 20,740 | u 8,945, v 9,044, w 0, x 123, y 8,454 |
| H | 57.34% | 89% | 12% | u 1,401, v 1,460, w 0, x 71, y 1,320 | u 616, v 743, w 0, x 4,588, y 526 |
| I | 25.80% | 91% | 11% | u 2,018, v 2,203, w 0, x 137, y 1,798 | u 876, v 950, w 0, x 346, y 654 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 15,945, v 15,945, w 0, x 135, y 15,945; the loss came 286,150 steps later. Also in the draw, harmless to remove: u 1,523, v 1,523, w 0, x 169, y 1,523.
* removed: u 15,078, v 15,078, w 0, x 43, y 15,078; the loss came 50,596 steps later. Also in the draw, harmless to remove: u 12,449, v 12,449, w 0, x 159, y 12,449.
* removed: u 23,946, v 23,946, w 0, x 145, y 23,946; the loss came 302,600 steps later. Also in the draw, harmless to remove: u 12,985, v 12,985, w 0, x 149, y 12,985.
* removed: u 12,067, v 12,067, w 0, x 146, y 12,067; the loss came 357 steps later. Also in the draw, harmless to remove: u 3,080, v 3,080, w 0, x 169, y 3,080.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 1 of 4; you will see the results before the next round.
