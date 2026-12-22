# Byte accounting

Every policy gets the same total budget `B`. Payload, index, counters, queues,
sampling structures and records of evicted keys are all paid from it.

    used = sum over residents (size + R) + G * ghosts
    F + used <= B      after every request

`F = 64` bytes covers the fixed header (pointers, counters, random state, targets).

## Bytes per resident object, `R`

Every policy needs the same 20 bytes to find an object at all.

| part | bytes |
|---|---:|
| opaque key | 8 |
| size (upper bits carry the 1-3 flag bits some policies need) | 4 |
| hash chain link | 4 |
| hash bucket head, one bucket per object | 4 |
| **base** | **20** |

Links and slot numbers are 32-bit indices, not pointers.

| policy | added to the base | `R` | `G` |
|---|---|---:|---:|
| Random | nothing: residents live in a dense array | 20 | - |
| FIFO, CLOCK | nothing: the queue is a ring of entries; CLOCK's bit is a flag | 20 | - |
| S3-FIFO | nothing: two rings; counter and queue id are flags | 20 | 8 |
| SIEVE | previous and next link (8); its bit is a flag | 28 | - |
| LRU | previous and next link (8) | 28 | - |
| ARC | previous and next link (8); list id is a flag | 28 | 8 |
| LFU | links (8), counter (4); frequency nodes not charged | 32 | - |
| GDSF | counter (4), priority (8), heap position (4), heap slot (4) | 40 | - |
| sampled rule | 4 for each stored field, see below | 20-36 | - |

A sampled rule stores only what its expression reads:

| the rule reads | it stores |
|---|---|
| `age` | time of last access (4) |
| `res` | time of insertion (4) |
| `hits` | hit counter (4) |
| `gap` | last gap (4) and time of last access (4, shared with `age`) |
| `size` | nothing: every policy already keeps the size |

So sampled LRU (`age`) costs 24 bytes and a rule using all five features 36.
Sampling itself needs no structure beyond the dense array of residents.

## Where the charges lean

When in doubt the baselines get the cheaper number. S3-FIFO and ARC pay 8 bytes per
ghost: the authors of S3-FIFO describe a table of 4-byte fingerprints with an insertion
time stamp (section 4.2 of their paper), and 4 bytes is the smallest practical stamp.
Exact byte-sized ghost queues need more. LFU's frequency nodes are
free. Sampled rules pay for the fields that their native implementation really has.

The native caches in `src/native.cpp` hold their entries in exactly the charged sizes, with
one exception that favours the baselines again: FIFO, CLOCK and S3-FIFO use a 4-byte link
per entry instead of a ring, so they need 24 bytes and are charged 20. With a ring, entries
that are kept move in memory and the index has to follow. GDSF and the priority programs share one
layout: an entry with its hash bucket (28 bytes for GDSF) and a 12-byte heap node that holds the priority and
the entry's number.

Native tables are allocated for the peak number of residents, which is known here from the
simulator. A real cache has to guess it or grow. Whenever fewer objects are resident, the unused rows
push the cache above its budget. On development traffic this is 1.0% on average for GDSF, 0.8% for the best evolved
rule and 2.3% for the leading program, whose table of evicted keys also has the size of the peak; at most it is 8, 10 and 13%. The
timing report lists the peak, and runs candidate and comparator once more with tables that are paid in full
from the start and therefore never exceed the budget.

Left out for everyone alike: allocator fragmentation, locks, and expiry times. Also left out is the
reference to the payload. Where payloads are found by the entry's position it costs nothing, but the dense
array of a sampled rule moves entries and needs at least 4 more bytes per object. Charging them raises
the misses of the best evolved rule by 0.14% on development traffic.
Results with all metadata charges set to zero are reported next to the main results,
so a reader can see how much depends on this table.
