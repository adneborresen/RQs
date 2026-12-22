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
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.97 | 36.59 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.59 | 37.67 | 20.85 | 53.91 | 58.67 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.77 | 38.86 | 21.74 | 56.62 | 60.91 | 34.98 | `res` |
| 8 | 45.21 | 71.64 | 88.47 | 2.49 | 27.36 | 39.19 | 22.75 | 56.61 | 63.06 | 35.36 | `0` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 45.36 | 73.42 | 87.62 | 2.34 | 39.82 | 34.74 | 17.06 | 51.22 | 74.26 | 27.74 | `0 - hits` |
| 5 | 48.27 | 72.38 | 89.48 | 2.46 | 38.36 | 43.12 | 24.73 | 54.97 | 68.32 | 40.61 | `gap` |
| 7 | 48.72 | 75.65 | 89.37 | 2.41 | 42.70 | 39.32 | 22.66 | 54.47 | 76.70 | 35.15 | `0 - res` |
| 6 | 54.01 | 75.75 | 90.25 | 3.35 | 43.32 | 47.64 | 39.25 | 61.31 | 73.59 | 51.64 | `0 - age` |

## Where rule 2 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 23,089, res 25,378, hits 0, size 50, gap 18,201 | age 10,395, res 10,759, hits 0, size 86, gap 6,973 |
| B | 87.58% | 37% | 27% | age 16,677, res 16,869, hits 0, size 140, gap 16,176 | age 7,446, res 7,560, hits 0, size 161, gap 6,857 |
| C | 2.33% | 10% | 9% | age 16,334, res 16,514, hits 0, size 94, gap 15,666 | age 7,096, res 7,156, hits 0, size 94, gap 6,813 |
| D | 11.10% | 2% | 1% | age 14,137, res 21,598, hits 1, size 692, gap 9,794 | age 5,322, res 10,882, hits 5, size 1,122, gap 1,011 |
| E | 34.82% | 64% | 35% | age 8,186, res 8,697, hits 0, size 227, gap 7,276 | age 3,561, res 3,672, hits 0, size 522, gap 2,558 |
| F | 15.39% | 70% | 32% | age 8,740, res 10,026, hits 1, size 672, gap 2,572 | age 3,686, res 3,916, hits 0, size 1,470, gap 2,680 |
| G | 54.29% | 53% | 29% | age 21,143, res 21,564, hits 0, size 43, gap 20,850 | age 9,146, res 9,330, hits 0, size 123, gap 8,708 |
| H | 57.34% | 89% | 12% | age 1,413, res 1,469, hits 0, size 72, gap 1,332 | age 611, res 752, hits 0, size 4,320, gap 515 |
| I | 25.81% | 91% | 11% | age 2,028, res 2,192, hits 0, size 170, gap 1,784 | age 861, res 946, hits 0, size 379, gap 657 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 18,536, res 18,536, hits 0, size 144, gap 18,536; it was requested again 195,698 requests later. Also in the sample, never requested again: age 472, res 472, hits 0, size 163, gap 472.
* evicted: age 13,651, res 13,651, hits 0, size 133, gap 13,651; it was requested again 29,684 requests later. Also in the sample, never requested again: age 9,416, res 9,416, hits 0, size 166, gap 9,416.
* evicted: age 10,357, res 10,357, hits 0, size 101, gap 10,357; it was requested again 387,688 requests later. Also in the sample, never requested again: age 7,363, res 7,363, hits 0, size 101, gap 7,363.
* evicted: age 12,119, res 12,119, hits 0, size 99, gap 12,119; it was requested again 376,864 requests later. Also in the sample, never requested again: age 9,744, res 9,744, hits 0, size 102, gap 9,744.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 1 of 4; you will see the results before the next round.
