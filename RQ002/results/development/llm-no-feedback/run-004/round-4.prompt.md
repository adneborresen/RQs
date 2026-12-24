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


## Starting rules

| id | rule | |
|---|---|---|
| 1 | `res` | oldest first |
| 2 | `age` | least recent first |
| 3 | `0 - hits` | least frequent first |
| 4 | `size` | largest first |
| 5 | `gap` | longest gap first |
| 6 | `0 - age` | most recent first |
| 7 | `0 - res` | newest first |
| 8 | `0` | random |

## Rules you proposed earlier

| id | rule |
|---|---|
| 9 | `(size + 30) * age / (hits + 1)` |
| 10 | `(size + 30) * res / (hits + 1)` |
| 11 | `(size + 30) * age * res / ((hits + 1) * (hits + 1))` |
| 12 | `(size + 30) * (age + gap) / (hits + 1)` |
| 13 | `(size + 30) * age / (hits * hits + 0.3)` |
| 14 | `(size + 300) * age / (hits + 1)` |
| 15 | `(size + 30) * (age + 500) / (hits + 0.5)` |
| 16 | `(size + 30) * (age + gap) / (hits + 1) * if(age - 4 * gap - 1000, 5, 1)` |
| 17 | `(size + 40) * (age + res / (hits + 1)) / (hits + 1)` |
| 18 | `(size + 40) * (age + gap + res / (hits + 1)) / (hits + 0.5)` |
| 19 | `(size + 30) * age / (min(hits, 10) + 0.5)` |
| 20 | `(size + 40) * age * (age + gap) / ((hits + 1) * (hits + 1))` |
| 21 | `(size + 40) * (age + 200) * (res + 2000) / ((hits + 0.4) * (hits + 1))` |
| 22 | `(size + 40) * (age + gap) / (hits + 0.5) * (1 + age / (gap + 1000))` |
| 23 | `(min(size, 4000) + 60) * (age + gap) / (hits + 0.4)` |
| 24 | `(size + 40) * age / (hits / (1 + age / 20000) + 0.5)` |
| 25 | `(size + 40) * (age + gap + res / (hits + 1)) / (hits + 0.5) * (1 + age / (gap + 1000))` |
| 26 | `(size + 40) * (age + gap) / (min(hits, 30) + 0.4)` |
| 27 | `(size / (1 + size / 3000) + 50) * (age + gap) / (hits + 0.4)` |
| 28 | `(size + 40) * (age + gap + 100) * (res + 5000) / ((hits + 0.4) * (hits + 2))` |
| 29 | `(size + 40) * (age + gap) / (hits + 0.5) * if(age - 3 * res / (hits + 1) - 1000, 4, 1)` |
| 30 | `(size + 40) * (age + gap) / (hits / (1 + age / 5000) + 0.4)` |
| 31 | `(size + 40) * (age + gap) / (hits + 0.15)` |
| 32 | `(size + 40) * (age + max(gap, res / (hits + 1))) / (hits + 0.5)` |

## Your task

Propose exactly 8 new rules. Build on any of the rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure you expect from the
starting rules. This is batch 4 of 4. No results are shown until all batches are in.
