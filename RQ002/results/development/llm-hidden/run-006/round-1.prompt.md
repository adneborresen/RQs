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
| 2 | 43.61 | 70.49 | 87.92 | 2.35 | 29.95 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `u` |
| 4 | 44.40 | 71.00 | 89.53 | 2.86 | 24.63 | 37.68 | 20.87 | 53.86 | 58.70 | 40.48 | `x` |
| 1 | 44.82 | 70.63 | 88.40 | 2.49 | 28.78 | 38.86 | 21.74 | 56.62 | 60.90 | 34.98 | `v` |
| 8 | 45.21 | 71.62 | 88.46 | 2.49 | 27.31 | 39.20 | 22.75 | 56.65 | 63.04 | 35.35 | `0` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 45.33 | 73.42 | 87.64 | 2.34 | 39.59 | 34.69 | 17.08 | 51.25 | 74.25 | 27.67 | `0 - w` |
| 5 | 48.30 | 72.39 | 89.48 | 2.45 | 38.60 | 43.15 | 24.75 | 54.97 | 68.29 | 40.61 | `y` |
| 7 | 48.67 | 75.65 | 89.38 | 2.40 | 42.20 | 39.20 | 22.55 | 54.58 | 76.72 | 35.36 | `0 - v` |
| 6 | 54.06 | 75.77 | 90.25 | 3.36 | 43.03 | 47.82 | 39.12 | 61.37 | 73.80 | 52.05 | `0 - u` |

## Where rule 2 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 23,140, v 25,146, w 0, x 50, y 18,425 | u 10,726, v 10,839, w 0, x 86, y 6,596 |
| B | 87.58% | 37% | 26% | u 16,858, v 17,045, w 0, x 140, y 16,317 | u 7,144, v 7,268, w 0, x 160, y 6,528 |
| C | 2.33% | 10% | 9% | u 16,134, v 16,369, w 0, x 94, y 15,536 | u 7,206, v 7,259, w 0, x 94, y 6,938 |
| D | 11.10% | 2% | 1% | u 14,325, v 21,324, w 1, x 693, y 9,898 | u 5,337, v 10,798, w 4, x 1,083, y 1,020 |
| E | 34.83% | 64% | 35% | u 8,152, v 8,636, w 0, x 227, y 7,212 | u 3,584, v 3,704, w 0, x 524, y 2,530 |
| F | 15.38% | 70% | 32% | u 8,704, v 10,071, w 1, x 664, y 2,326 | u 3,698, v 3,950, w 0, x 1,450, y 2,761 |
| G | 54.30% | 53% | 29% | u 21,018, v 21,458, w 0, x 43, y 20,538 | u 9,111, v 9,220, w 0, x 123, y 8,618 |
| H | 57.32% | 89% | 12% | u 1,419, v 1,470, w 0, x 68, y 1,333 | u 614, v 742, w 0, x 3,620, y 531 |
| I | 25.81% | 91% | 11% | u 2,017, v 2,167, w 0, x 170, y 1,790 | u 850, v 936, w 0, x 380, y 643 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 16,901, v 16,901, w 0, x 168, y 16,901; the loss came 375,796 steps later. Also in the draw, harmless to remove: u 8,758, v 8,758, w 0, x 175, y 8,758.
* removed: u 21,361, v 21,361, w 0, x 153, y 21,361; the loss came 76,426 steps later. Also in the draw, harmless to remove: u 15,466, v 15,466, w 0, x 163, y 15,466.
* removed: u 27,733, v 27,733, w 0, x 84, y 27,733; the loss came 130,221 steps later. Also in the draw, harmless to remove: u 8,525, v 8,525, w 0, x 153, y 8,525.
* removed: u 11,700, v 11,700, w 0, x 136, y 11,700; the loss came 254,168 steps later. Also in the draw, harmless to remove: u 10,693, v 10,693, w 0, x 171, y 10,693.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 1 of 4; you will see the results before the next round.
