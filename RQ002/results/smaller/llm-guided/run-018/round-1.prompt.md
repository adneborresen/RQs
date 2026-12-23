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
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.09 | 60.35 | 30.89 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.62 | 37.67 | 20.88 | 53.87 | 58.67 | 40.47 | `size` |
| 1 | 44.81 | 70.64 | 88.41 | 2.49 | 28.66 | 38.87 | 21.74 | 56.62 | 60.88 | 34.99 | `res` |
| 8 | 45.20 | 71.63 | 88.47 | 2.49 | 27.29 | 39.22 | 22.74 | 56.57 | 63.03 | 35.39 | `0` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 45.32 | 73.44 | 87.60 | 2.34 | 39.51 | 34.68 | 17.06 | 51.27 | 74.26 | 27.70 | `0 - hits` |
| 5 | 48.24 | 72.38 | 89.49 | 2.46 | 38.08 | 43.13 | 24.70 | 54.96 | 68.29 | 40.63 | `gap` |
| 7 | 48.80 | 75.69 | 89.38 | 2.40 | 42.71 | 39.37 | 22.50 | 54.66 | 76.65 | 35.88 | `0 - res` |
| 6 | 54.02 | 75.82 | 90.24 | 3.36 | 43.09 | 47.71 | 39.24 | 61.14 | 73.76 | 51.81 | `0 - age` |

## Where rule 2 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 22,976, res 25,219, hits 0, size 50, gap 18,149 | age 10,520, res 10,765, hits 0, size 86, gap 6,402 |
| B | 87.57% | 37% | 26% | age 16,800, res 16,992, hits 0, size 140, gap 16,302 | age 7,366, res 7,471, hits 0, size 160, gap 6,842 |
| C | 2.33% | 10% | 9% | age 16,327, res 16,506, hits 0, size 94, gap 15,640 | age 7,202, res 7,243, hits 0, size 94, gap 6,882 |
| D | 11.10% | 2% | 1% | age 14,115, res 21,088, hits 1, size 692, gap 10,057 | age 5,524, res 10,969, hits 4, size 1,113, gap 1,016 |
| E | 34.82% | 64% | 35% | age 8,150, res 8,661, hits 0, size 226, gap 7,252 | age 3,583, res 3,723, hits 0, size 506, gap 2,470 |
| F | 15.39% | 70% | 32% | age 8,647, res 9,908, hits 1, size 682, gap 2,404 | age 3,730, res 3,960, hits 0, size 1,452, gap 2,642 |
| G | 54.29% | 53% | 29% | age 21,091, res 21,457, hits 0, size 43, gap 20,808 | age 9,086, res 9,177, hits 0, size 123, gap 8,560 |
| H | 57.32% | 89% | 12% | age 1,406, res 1,465, hits 0, size 71, gap 1,326 | age 624, res 749, hits 0, size 3,875, gap 540 |
| I | 25.82% | 91% | 11% | age 2,012, res 2,181, hits 0, size 138, gap 1,764 | age 874, res 967, hits 0, size 348, gap 642 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 16,606, res 16,606, hits 0, size 132, gap 16,606; it was requested again 249,760 requests later. Also in the sample, never requested again: age 3,499, res 3,499, hits 0, size 161, gap 3,499.
* evicted: age 13,284, res 13,284, hits 0, size 160, gap 13,284; it was requested again 48,999 requests later. Also in the sample, never requested again: age 217, res 217, hits 0, size 162, gap 217.
* evicted: age 26,198, res 26,198, hits 0, size 117, gap 26,198; it was requested again 339,922 requests later. Also in the sample, never requested again: age 7,133, res 7,133, hits 0, size 145, gap 7,133.
* evicted: age 18,930, res 18,930, hits 0, size 97, gap 18,930; it was requested again 162,899 requests later. Also in the sample, never requested again: age 8,474, res 8,474, hits 0, size 158, gap 8,474.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 1 of 4; you will see the results before the next round.
