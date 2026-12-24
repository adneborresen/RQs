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
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.59 | 18.88 | 55.10 | 60.34 | 30.88 | `u` |
| 4 | 44.40 | 71.01 | 89.52 | 2.86 | 24.63 | 37.68 | 20.89 | 53.90 | 58.70 | 40.46 | `x` |
| 1 | 44.82 | 70.63 | 88.40 | 2.49 | 28.70 | 38.88 | 21.75 | 56.62 | 60.89 | 35.00 | `v` |
| 8 | 45.20 | 71.63 | 88.46 | 2.49 | 27.28 | 39.21 | 22.73 | 56.61 | 63.06 | 35.35 | `0` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 45.34 | 73.44 | 87.62 | 2.34 | 39.74 | 34.69 | 17.09 | 51.27 | 74.15 | 27.70 | `0 - w` |
| 5 | 48.25 | 72.37 | 89.49 | 2.46 | 38.18 | 43.09 | 24.75 | 54.97 | 68.25 | 40.66 | `y` |
| 7 | 48.67 | 75.62 | 89.38 | 2.41 | 42.03 | 39.39 | 22.64 | 54.51 | 76.66 | 35.41 | `0 - v` |
| 6 | 54.07 | 75.71 | 90.25 | 3.35 | 43.05 | 47.64 | 39.40 | 61.46 | 74.04 | 51.72 | `0 - u` |

## Where rule 2 still fails (middle setting)

A removal is an avoidable mistake if it caused loss although the same draw held an item with at
least the same x whose removal would have caused none.

| data set | loss | removals that caused loss | avoidable mistakes / loss | typical removed item (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | u 23,012, v 25,028, w 0, x 50, y 18,064 | u 10,782, v 10,872, w 0, x 86, y 7,340 |
| B | 87.57% | 37% | 26% | u 16,749, v 16,916, w 0, x 140, y 16,331 | u 7,355, v 7,502, w 0, x 160, y 6,785 |
| C | 2.33% | 10% | 9% | u 16,225, v 16,418, w 0, x 94, y 15,612 | u 7,037, v 7,103, w 0, x 94, y 6,792 |
| D | 11.10% | 2% | 1% | u 14,320, v 21,342, w 1, x 692, y 9,920 | u 5,500, v 10,759, w 4, x 1,024, y 1,009 |
| E | 34.82% | 64% | 35% | u 8,303, v 8,764, w 0, x 226, y 7,320 | u 3,667, v 3,790, w 0, x 514, y 2,528 |
| F | 15.39% | 70% | 32% | u 8,748, v 10,031, w 1, x 680, y 2,480 | u 3,764, v 3,981, w 0, x 1,460, y 2,793 |
| G | 54.30% | 53% | 29% | u 20,946, v 21,389, w 0, x 43, y 20,557 | u 9,246, v 9,340, w 0, x 123, y 8,703 |
| H | 57.33% | 89% | 12% | u 1,410, v 1,462, w 0, x 71, y 1,330 | u 600, v 719, w 0, x 4,120, y 518 |
| I | 25.81% | 91% | 11% | u 2,021, v 2,190, w 0, x 138, y 1,794 | u 870, v 948, w 0, x 378, y 676 |

Examples from data set B, the one with the most avoidable mistakes:

* removed: u 18,548, v 18,548, w 0, x 148, y 18,548; the loss came 53,966 steps later. Also in the draw, harmless to remove: u 9,196, v 9,196, w 0, x 172, y 9,196.
* removed: u 14,394, v 14,394, w 0, x 176, y 14,394; the loss came 7,306 steps later. Also in the draw, harmless to remove: u 11,814, v 11,814, w 0, x 181, y 11,814.
* removed: u 14,352, v 14,352, w 0, x 125, y 14,352; the loss came 7,931 steps later. Also in the draw, harmless to remove: u 3,954, v 3,954, w 0, x 165, y 3,954.
* removed: u 15,117, v 15,155, w 1, x 160, y 38; the loss came 372,713 steps later. Also in the draw, harmless to remove: u 10,409, v 10,409, w 0, x 173, y 10,409.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 1 of 4; you will see the results before the next round.
