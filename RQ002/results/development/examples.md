# Two short sequences: development

Written by `python -m rq2.examples development`. The finalist is `age * (size + 30) / (min(hits, 3 * (res - age) / age) + 0.1)`, the comparator GDSF.

## The finalist saves a miss

Budget: 764 bytes with metadata. Objects: A 60 bytes, B 500 bytes, E 60 bytes.

```
request  1    2    3    4    5    6   
object   A    B    B    E    E    B   
finalist miss miss hit  miss hit  hit 
GDSF     miss miss hit  miss hit  miss
```

Up to request 4 both caches hold the same objects. Then E needs room.

Finalist throws out A. The highest score leaves.

| object | size | hits | age | res | score |
|---|---:|---:|---:|---:|---:|
| **A** | 60 | 0 | 3 | 3 | 2,700 |
| B | 500 | 1 | 1 | 2 | 481.8 |

GDSF throws out B. The lowest priority leaves. Clock: 0.

| object | size | counter | priority |
|---|---:|---:|---:|
| A | 60 | 0 | 16,667 |
| **B** | 500 | 1 | 4,000 |

Afterwards the outcome differs at request 6 (B: finalist hits, GDSF misses). Misses in total: finalist 3, GDSF 4.

## The finalist costs a miss

Budget: 764 bytes with metadata. Objects: B 60 bytes, C 60 bytes, D 500 bytes.

```
request  1    2    3    4    5    6   
object   D    B    D    C    B    B   
finalist miss miss hit  miss miss hit 
GDSF     miss miss hit  miss hit  hit 
```

Up to request 4 both caches hold the same objects. Then C needs room.

Finalist throws out B. The highest score leaves.

| object | size | hits | age | res | score |
|---|---:|---:|---:|---:|---:|
| **B** | 60 | 0 | 2 | 2 | 1,800 |
| D | 500 | 1 | 1 | 3 | 481.8 |

GDSF throws out D. The lowest priority leaves. Clock: 0.

| object | size | counter | priority |
|---|---:|---:|---:|
| B | 60 | 0 | 16,667 |
| **D** | 500 | 1 | 4,000 |

Afterwards the outcome differs at request 5 (B: finalist misses, GDSF hits). Misses in total: finalist 4, GDSF 3.
