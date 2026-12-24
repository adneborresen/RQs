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
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.11 | 60.35 | 30.88 | `age` |
| 4 | 44.40 | 71.00 | 89.53 | 2.86 | 24.63 | 37.67 | 20.87 | 53.85 | 58.72 | 40.49 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.75 | 38.87 | 21.74 | 56.62 | 60.90 | 34.99 | `res` |
| 8 | 45.20 | 71.62 | 88.47 | 2.49 | 27.30 | 39.19 | 22.74 | 56.57 | 63.04 | 35.37 | `0` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 45.36 | 73.46 | 87.61 | 2.34 | 39.92 | 34.68 | 17.07 | 51.26 | 74.20 | 27.76 | `0 - hits` |
| 5 | 48.28 | 72.39 | 89.49 | 2.46 | 38.38 | 43.13 | 24.70 | 54.97 | 68.33 | 40.67 | `gap` |
| 7 | 48.71 | 75.62 | 89.40 | 2.39 | 42.60 | 39.26 | 22.47 | 54.43 | 76.64 | 35.59 | `0 - res` |
| 6 | 54.03 | 75.76 | 90.25 | 3.36 | 43.14 | 47.67 | 39.05 | 61.37 | 73.83 | 51.85 | `0 - age` |

## Where rule 2 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 23,365, res 25,390, hits 0, size 50, gap 18,469 | age 9,906, res 10,073, hits 0, size 86, gap 6,786 |
| B | 87.57% | 37% | 26% | age 16,753, res 16,987, hits 0, size 140, gap 16,240 | age 7,284, res 7,412, hits 0, size 160, gap 6,741 |
| C | 2.33% | 10% | 9% | age 16,189, res 16,399, hits 0, size 94, gap 15,535 | age 7,158, res 7,194, hits 0, size 94, gap 6,845 |
| D | 11.11% | 2% | 1% | age 13,546, res 20,949, hits 1, size 690, gap 9,395 | age 5,186, res 10,325, hits 4, size 1,019, gap 1,011 |
| E | 34.84% | 64% | 35% | age 8,214, res 8,733, hits 0, size 227, gap 7,216 | age 3,574, res 3,704, hits 0, size 547, gap 2,462 |
| F | 15.39% | 70% | 32% | age 8,680, res 9,928, hits 1, size 668, gap 2,440 | age 3,710, res 3,946, hits 0, size 1,484, gap 2,662 |
| G | 54.31% | 53% | 29% | age 20,754, res 21,163, hits 0, size 44, gap 20,289 | age 9,087, res 9,239, hits 0, size 123, gap 8,562 |
| H | 57.32% | 89% | 12% | age 1,417, res 1,476, hits 0, size 71, gap 1,338 | age 618, res 758, hits 0, size 4,396, gap 528 |
| I | 25.80% | 91% | 11% | age 2,029, res 2,209, hits 0, size 138, gap 1,786 | age 850, res 939, hits 0, size 379, gap 638 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,458, res 13,458, hits 0, size 143, gap 13,458; it was requested again 132,123 requests later. Also in the sample, never requested again: age 12,611, res 12,611, hits 0, size 155, gap 12,611.
* evicted: age 16,825, res 16,825, hits 0, size 139, gap 16,825; it was requested again 72,508 requests later. Also in the sample, never requested again: age 1,542, res 1,543, hits 1, size 180, gap 1.
* evicted: age 10,781, res 10,782, hits 1, size 123, gap 1; it was requested again 396,315 requests later. Also in the sample, never requested again: age 10,143, res 10,143, hits 0, size 134, gap 10,143.
* evicted: age 19,678, res 19,678, hits 0, size 158, gap 19,678; it was requested again 68,495 requests later. Also in the sample, never requested again: age 487, res 487, hits 0, size 159, gap 487.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 1 of 4; you will see the results before the next round.
