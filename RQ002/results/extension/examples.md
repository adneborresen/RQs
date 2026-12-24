# Short sequences: extension

Written by `python -m rq2.examples extension`. The finalist is `priority: clock + if(hits, hits * 25 / (hits + 25) + 1, 0.5) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 6 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1.5`, the comparator GDSF.

## The finalist saves a miss

Budget: 764 bytes with metadata. Objects: A 500 bytes, C 60 bytes, D 60 bytes.

```
request  1    2    3    4    5    6   
object   A    D    A    A    C    A   
finalist miss miss hit  hit  miss hit 
GDSF     miss miss hit  hit  miss miss
```

Up to request 5 both caches hold the same objects. Then C needs room.

Finalist throws out D. The lowest priority leaves. Clock: 0.

| object | size | counter | priority |
|---|---:|---:|---:|
| A | 500 | 2 | 5,281 |
| **D** | 60 | 0 | 5,000 |

GDSF throws out A. The lowest priority leaves. Clock: 0.

| object | size | counter | priority |
|---|---:|---:|---:|
| **A** | 500 | 2 | 6,000 |
| D | 60 | 0 | 16,667 |

Afterwards the outcome differs at request 6 (A: finalist hits, GDSF misses). Misses in total: finalist 3, GDSF 4.

## The finalist costs a miss

Budget: 1,064 bytes with metadata. Objects: B 200 bytes, C 500 bytes, D 200 bytes.

```
request  1    2    3    4    5    6   
object   C    C    D    B    B    D   
finalist miss hit  miss miss hit  miss
GDSF     miss hit  miss miss hit  hit 
```

Up to request 4 both caches hold the same objects. Then B needs room.

Finalist throws out D. The lowest priority leaves. Clock: 0.

| object | size | counter | priority |
|---|---:|---:|---:|
| C | 500 | 1 | 3,632 |
| **D** | 200 | 0 | 2,083 |

GDSF throws out C. The lowest priority leaves. Clock: 0.

| object | size | counter | priority |
|---|---:|---:|---:|
| **C** | 500 | 1 | 4,000 |
| D | 200 | 0 | 5,000 |

Afterwards the outcome differs at request 6 (D: finalist misses, GDSF hits). Misses in total: finalist 4, GDSF 3.

## What the memory of evicted objects is good for: the finalist against itself without memory

Budget: 2,264 bytes with metadata. Objects: A 1000 bytes, B 200 bytes, D 1000 bytes.

```
request   1    2    3    4    5    6   
object    A    D    B    A    D    A   
finalist  miss miss miss miss miss hit 
no memory miss miss miss miss miss miss
```

Up to request 5 both caches hold the same objects. Then D needs room.

Finalist throws out B. The lowest priority leaves. Clock: 480.8. It remembers D, thrown out at request 4 with counter 0.

| object | size | counter | priority |
|---|---:|---:|---:|
| A | 1,000 | 5 | 5,449 |
| **B** | 200 | 0 | 2,564 |

No memory throws out A. The lowest priority leaves. Clock: 480.8.

| object | size | counter | priority |
|---|---:|---:|---:|
| **A** | 1,000 | 0 | 961.5 |
| B | 200 | 0 | 2,564 |

Afterwards the outcome differs at request 6 (A: finalist hits, no memory misses). Misses in total: finalist 5, no memory 6.
