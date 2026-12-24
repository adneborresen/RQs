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
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 4 | 44.39 | 71.01 | 89.53 | 2.86 | 24.56 | 37.71 | 20.87 | 53.86 | 58.63 | 40.48 | `size` |
| 1 | 44.83 | 70.64 | 88.40 | 2.49 | 28.80 | 38.87 | 21.74 | 56.62 | 60.89 | 34.99 | `res` |
| 8 | 45.20 | 71.63 | 88.46 | 2.49 | 27.32 | 39.17 | 22.74 | 56.60 | 63.04 | 35.37 | `0` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 45.48 | 73.46 | 87.63 | 2.34 | 40.78 | 34.71 | 17.07 | 51.27 | 74.33 | 27.77 | `0 - hits` |
| 5 | 48.25 | 72.37 | 89.48 | 2.45 | 38.24 | 43.11 | 24.70 | 54.96 | 68.29 | 40.65 | `gap` |
| 7 | 48.74 | 75.57 | 89.37 | 2.40 | 42.33 | 39.47 | 22.64 | 54.62 | 76.56 | 35.74 | `0 - res` |
| 6 | 54.09 | 75.83 | 90.25 | 3.36 | 43.69 | 47.71 | 39.04 | 61.60 | 73.62 | 51.69 | `0 - age` |

## Where rule 2 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 23,324, res 25,065, hits 0, size 50, gap 18,517 | age 9,986, res 10,089, hits 0, size 86, gap 6,752 |
| B | 87.58% | 37% | 26% | age 16,720, res 16,954, hits 0, size 140, gap 16,256 | age 7,436, res 7,555, hits 0, size 161, gap 6,782 |
| C | 2.33% | 10% | 9% | age 16,220, res 16,384, hits 0, size 94, gap 15,540 | age 7,008, res 7,102, hits 0, size 94, gap 6,767 |
| D | 11.10% | 2% | 1% | age 14,781, res 21,227, hits 1, size 695, gap 9,889 | age 5,497, res 10,901, hits 4, size 1,163, gap 1,015 |
| E | 34.83% | 64% | 35% | age 8,184, res 8,746, hits 0, size 218, gap 7,164 | age 3,634, res 3,770, hits 0, size 502, gap 2,576 |
| F | 15.38% | 70% | 32% | age 8,778, res 10,062, hits 1, size 668, gap 2,685 | age 3,701, res 3,963, hits 0, size 1,460, gap 2,680 |
| G | 54.30% | 53% | 29% | age 20,975, res 21,376, hits 0, size 43, gap 20,608 | age 9,064, res 9,172, hits 0, size 123, gap 8,588 |
| H | 57.33% | 89% | 12% | age 1,407, res 1,462, hits 0, size 71, gap 1,328 | age 614, res 736, hits 0, size 3,903, gap 526 |
| I | 25.80% | 91% | 11% | age 2,024, res 2,206, hits 0, size 170, gap 1,785 | age 860, res 932, hits 0, size 371, gap 653 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 16,244, res 16,244, hits 0, size 178, gap 16,244; it was requested again 317,649 requests later. Also in the sample, never requested again: age 3,811, res 3,811, hits 0, size 185, gap 3,811.
* evicted: age 19,146, res 19,146, hits 0, size 134, gap 19,146; it was requested again 23,821 requests later. Also in the sample, never requested again: age 8,775, res 8,775, hits 0, size 177, gap 8,775.
* evicted: age 15,313, res 15,313, hits 0, size 102, gap 15,313; it was requested again 470,940 requests later. Also in the sample, never requested again: age 361, res 361, hits 0, size 167, gap 361.
* evicted: age 15,931, res 15,931, hits 0, size 102, gap 15,931; it was requested again 321,396 requests later. Also in the sample, never requested again: age 198, res 198, hits 0, size 132, gap 198.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 1 of 4; you will see the results before the next round.
