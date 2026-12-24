You design the eviction rule of an in-memory object cache.

Answer from this text alone. Do not read files, run commands or search; the only tool you
may use is the one that returns your answer.

## The cache

* Read-only cache with a fixed memory budget in bytes. A request for a resident object is
  a hit. A miss loads the object and always stores it.
* When memory is short, 8 distinct residents are drawn at random. Your rule gives each
  one a score and the one with the HIGHEST score is evicted. This repeats until the new
  object fits.
* Goal: the lowest object miss ratio, misses divided by requests. Every miss counts the
  same, whatever the size of the object.

## What a rule can use

Values describe the candidate at the moment of the eviction. Time is counted in requests.

| name | meaning | before the first hit |
|---|---|---|
| `age` | requests since its last hit, or since insertion | time since insertion |
| `res` | requests since insertion | |
| `hits` | hits since insertion | 0 |
| `size` | payload in bytes | |
| `gap` | requests between its last two accesses | equals `age` |

Nothing is remembered about an object once it is evicted. Metadata is paid from the same
memory budget: 20 bytes per resident, plus 4 bytes for each value a rule needs stored
(`age` 4, `res` 4, `hits` 4, `gap` 4 on top of `age`; `size` is free). Rules that use
fewer values hold slightly more objects.

## Language

* Numbers, the five names, `+ - * /`, `<` and `>` (1 if true, else 0), `min(a, b)`,
  `max(a, b)`, `if(c, a, b)` (a when c > 0, else b), parentheses.
* `a / b` is safe: it returns `a` when b is 0.
* There is no power, logarithm, square root, `<=`, `==`, `and` or `or`.
* At most 31 nodes. Every name, number and operator is one node; `min`, `max` and
  `if` are one node each. `max(size, 3) - gap * gap` has 7. Constants up to 1e9.
* Only the order of the scores matters.
* A rule that is invalid, too long or makes the same decisions as an earlier one is wasted.

## Development traffic

Reads from 9 production key-value caches, 2,000,000 requests each, replayed at three cache sizes.
The score is the mean miss ratio over all 27 replays, counted after a warm-up. First-time reads miss
under every rule.

| trace | distinct objects | first-time reads | objects read once | reads to top 1% of objects | requests between reads of the same object (median / 90%) | object size in bytes (10% / 50% / 90% / 99%) | objects that fit (three cache sizes) |
|---|---|---|---|---|---|---|---|
| A | 1,410,132 | 70% | 75% | 6% | 259 / 1,230 | 50 / 50 / 5,576 / 23,292 | 3,514 / 17,569 / 35,137 |
| B | 1,070,263 | 47% | 65% | 9% | 166,491 / 573,816 | 89 / 143 / 170 / 185 | 3,031 / 15,156 / 30,312 |
| C | 39,151 | 2% | 80% | 98% | 1 / 16 | 84 / 94 / 94 / 94 | 86 / 430 / 861 |
| D | 220,835 | 11% | 3% | 20% | 954 / 1,208 | 221 / 342 / 1,728 / 12,565 | 619 / 3,097 / 6,193 |
| E | 232,362 | 10% | 52% | 46% | 183 / 96,356 | 95 / 262 / 1,381 / 3,307 | 838 / 4,188 / 8,376 |
| F | 85,272 | 3% | 48% | 79% | 146 / 13,323 | 23 / 723 / 3,020 / 7,605 | 331 / 1,653 / 3,306 |
| G | 446,357 | 15% | 45% | 47% | 1,738 / 567,453 | 34 / 44 / 132 / 7,288 | 1,382 / 6,912 / 13,825 |
| H | 106,599 | 3% | 16% | 20% | 2,121 / 120,189 | 44 / 110 / 15,703 / 55,787 | 692 / 3,461 / 6,923 |
| I | 40,064 | 1% | 20% | 70% | 180 / 17,820 | 44 / 136 / 520 / 711 | 200 / 998 / 1,995 |


## The four best rules so far (miss ratio in percent, lower is better)

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.59 | 18.87 | 55.10 | 60.37 | 30.88 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.59 | 37.69 | 20.88 | 53.90 | 58.67 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.70 | 38.87 | 21.73 | 56.62 | 60.90 | 35.00 | `res` |
| 8 | 45.20 | 71.61 | 88.46 | 2.49 | 27.33 | 39.16 | 22.73 | 56.60 | 63.04 | 35.36 | `0` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 45.41 | 73.44 | 87.63 | 2.34 | 40.29 | 34.70 | 17.09 | 51.25 | 74.29 | 27.69 | `0 - hits` |
| 5 | 48.24 | 72.37 | 89.47 | 2.46 | 38.07 | 43.10 | 24.77 | 54.96 | 68.31 | 40.67 | `gap` |
| 7 | 48.70 | 75.66 | 89.38 | 2.39 | 42.33 | 39.20 | 22.49 | 54.51 | 76.84 | 35.45 | `0 - res` |
| 6 | 54.05 | 75.75 | 90.24 | 3.37 | 43.61 | 47.69 | 39.20 | 61.37 | 73.60 | 51.61 | `0 - age` |

## Where rule 2 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 23,258, res 25,383, hits 0, size 50, gap 18,347 | age 10,879, res 11,123, hits 0, size 86, gap 6,553 |
| B | 87.57% | 37% | 26% | age 16,772, res 16,966, hits 0, size 140, gap 16,294 | age 7,402, res 7,529, hits 0, size 161, gap 6,740 |
| C | 2.33% | 10% | 9% | age 16,130, res 16,317, hits 0, size 94, gap 15,512 | age 7,065, res 7,100, hits 0, size 94, gap 6,746 |
| D | 11.10% | 2% | 1% | age 14,305, res 21,396, hits 1, size 691, gap 9,929 | age 5,413, res 10,602, hits 4, size 1,119, gap 1,014 |
| E | 34.84% | 64% | 35% | age 8,216, res 8,734, hits 0, size 221, gap 7,182 | age 3,442, res 3,585, hits 0, size 498, gap 2,468 |
| F | 15.39% | 70% | 32% | age 8,674, res 9,930, hits 1, size 684, gap 2,332 | age 3,658, res 3,882, hits 0, size 1,518, gap 2,740 |
| G | 54.30% | 53% | 29% | age 20,982, res 21,368, hits 0, size 43, gap 20,618 | age 9,381, res 9,516, hits 0, size 123, gap 8,790 |
| H | 57.35% | 89% | 12% | age 1,413, res 1,458, hits 0, size 71, gap 1,335 | age 618, res 759, hits 0, size 3,913, gap 536 |
| I | 25.81% | 91% | 11% | age 2,020, res 2,186, hits 0, size 138, gap 1,772 | age 868, res 952, hits 0, size 348, gap 625 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 17,579, res 17,579, hits 0, size 114, gap 17,579; it was requested again 287,563 requests later. Also in the sample, never requested again: age 71, res 71, hits 0, size 167, gap 71.
* evicted: age 21,654, res 21,654, hits 0, size 150, gap 21,654; it was requested again 80,664 requests later. Also in the sample, never requested again: age 3,174, res 3,174, hits 0, size 158, gap 3,174.
* evicted: age 17,185, res 17,185, hits 0, size 139, gap 17,185; it was requested again 335,782 requests later. Also in the sample, never requested again: age 1,469, res 1,469, hits 0, size 148, gap 1,469.
* evicted: age 18,348, res 20,097, hits 1, size 141, gap 1,749; it was requested again 121,580 requests later. Also in the sample, never requested again: age 3,248, res 3,248, hits 0, size 161, gap 3,248.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 1 of 4; you will see the results before the next round.
