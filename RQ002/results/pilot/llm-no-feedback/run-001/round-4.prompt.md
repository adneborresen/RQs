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

Synthetic traces of 20,000 requests. The cache has 64 KiB; objects have 1 KiB unless stated.
The score is the mean miss ratio over 6 patterns with 3 seeds each.

* `hot`: a stable hot set of 32 objects takes 80% of requests, the rest goes to a cold tail of 20,000.
* `scan`: the same hot set, interrupted once by a scan over 2,000 new objects.
* `bursts`: groups of 24 new objects are popular for about 400 requests and then never again; 16 steady objects underneath.
* `reversal`: Zipf popularity over 400 objects; halfway through, the ranking is reversed.
* `loop`: a loop over 65 objects.
* `mixed`: half of the requests go to 600 small objects (128 B), half to 60 large ones (8 KiB), both Zipf.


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
| 9 | `size * age` |
| 10 | `size * age / (hits + 1)` |
| 11 | `size * (age + gap) / (hits + 1)` |
| 12 | `size * age / ((hits + 1) * (hits + 1))` |
| 13 | `size * (age + res / (hits + 1))` |
| 14 | `size * age * if(hits, 1, 10)` |
| 15 | `size * age / (min(hits, 8) + 1)` |
| 16 | `size * age / (if(age > gap * 8 + 200, 0, hits) + 1)` |
| 17 | `size * age / (hits * 10 + 1)` |
| 18 | `size * age * res / ((hits + 1) * (hits + 1))` |
| 19 | `size * age / (if(size * age > 500000, 0, hits * hits) + 1)` |
| 20 | `size * (age + res / (hits + 1) + if(hits, 0, 200))` |
| 21 | `size * size * age * res / ((hits + 1) * (hits + 1) * (hits + 1))` |
| 22 | `size * age / (min(hits * hits * 2, 50) + 1)` |
| 23 | `size * age / (if(size * age > 500000, 0, hits * 10) + 1)` |
| 24 | `size * age / (max(min(hits, 16) * 4 - size * age / 8000, 0) + 1)` |
| 25 | `size * max(res / (hits + 0.1), age)` |
| 26 | `size * max(res / (hits + 0.1) - age / 2, age / 2)` |
| 27 | `size * max((res + 50) / (hits + 0.2), age * 2)` |
| 28 | `(size + 30) * age * res / ((hits + 0.3) * (hits + 0.3))` |
| 29 | `size * (age + gap) * res / ((hits + 0.3) * (hits + 0.3))` |
| 30 | `size * res / (hits + 0.1) * if(age * hits > res * 4, 10, 1)` |
| 31 | `size * (res / (hits + 0.1) + age * age * hits / res / 4)` |
| 32 | `(size + 30) * (max(res / (hits + 0.1) - age / 2, age / 2) + if(hits, 0, 300))` |

## Your task

Propose exactly 8 new rules. Build on any of the rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure you expect from the
starting rules. This is batch 4 of 4. No results are shown until all batches are in.
