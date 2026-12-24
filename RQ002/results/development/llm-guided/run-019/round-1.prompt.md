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
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 4 | 44.41 | 71.01 | 89.53 | 2.86 | 24.61 | 37.69 | 20.89 | 53.89 | 58.68 | 40.49 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.68 | 38.87 | 21.74 | 56.62 | 60.90 | 35.00 | `res` |
| 8 | 45.20 | 71.62 | 88.47 | 2.49 | 27.29 | 39.19 | 22.74 | 56.58 | 63.08 | 35.38 | `0` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 45.41 | 73.46 | 87.63 | 2.34 | 40.34 | 34.70 | 17.07 | 51.27 | 74.19 | 27.70 | `0 - hits` |
| 5 | 48.28 | 72.38 | 89.48 | 2.47 | 38.37 | 43.10 | 24.75 | 54.95 | 68.37 | 40.68 | `gap` |
| 7 | 48.77 | 75.72 | 89.39 | 2.40 | 42.11 | 39.37 | 22.67 | 54.67 | 76.74 | 35.82 | `0 - res` |
| 6 | 54.05 | 75.74 | 90.25 | 3.35 | 43.34 | 47.92 | 39.01 | 61.30 | 73.85 | 51.67 | `0 - age` |

## Where rule 2 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 23,419, res 25,238, hits 0, size 50, gap 18,693 | age 10,949, res 11,123, hits 0, size 86, gap 7,052 |
| B | 87.58% | 37% | 26% | age 16,714, res 16,885, hits 0, size 141, gap 16,318 | age 7,383, res 7,498, hits 0, size 161, gap 6,895 |
| C | 2.33% | 10% | 9% | age 16,119, res 16,352, hits 0, size 94, gap 15,534 | age 7,204, res 7,240, hits 0, size 94, gap 6,854 |
| D | 11.11% | 2% | 1% | age 14,110, res 21,504, hits 1, size 692, gap 9,851 | age 5,490, res 10,958, hits 4, size 1,026, gap 1,012 |
| E | 34.82% | 64% | 34% | age 8,194, res 8,782, hits 0, size 224, gap 7,245 | age 3,505, res 3,629, hits 0, size 504, gap 2,511 |
| F | 15.40% | 70% | 32% | age 8,754, res 10,035, hits 1, size 697, gap 2,462 | age 3,654, res 3,838, hits 0, size 1,547, gap 2,736 |
| G | 54.30% | 53% | 29% | age 21,218, res 21,692, hits 0, size 44, gap 20,834 | age 9,385, res 9,534, hits 0, size 123, gap 8,805 |
| H | 57.32% | 89% | 12% | age 1,414, res 1,469, hits 0, size 72, gap 1,332 | age 607, res 758, hits 0, size 4,290, gap 525 |
| I | 25.81% | 91% | 11% | age 2,021, res 2,186, hits 0, size 138, gap 1,774 | age 835, res 920, hits 0, size 378, gap 616 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,822, res 12,822, hits 0, size 148, gap 12,822; it was requested again 129,651 requests later. Also in the sample, never requested again: age 7,020, res 7,020, hits 0, size 162, gap 7,020.
* evicted: age 17,858, res 17,858, hits 0, size 160, gap 17,858; it was requested again 18,869 requests later. Also in the sample, never requested again: age 16,545, res 16,545, hits 0, size 162, gap 16,545.
* evicted: age 19,548, res 19,548, hits 0, size 134, gap 19,548; it was requested again 488,318 requests later. Also in the sample, never requested again: age 10,952, res 10,952, hits 0, size 189, gap 10,952.
* evicted: age 20,169, res 20,169, hits 0, size 95, gap 20,169; it was requested again 368,656 requests later. Also in the sample, never requested again: age 10,321, res 10,321, hits 0, size 143, gap 10,321.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 1 of 4; you will see the results before the next round.
