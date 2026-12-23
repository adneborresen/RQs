# Traffic

All real traces come from the public cacheMon collection
(`https://cache-datasets.s3.amazonaws.com/`, CC BY 4.0). They are not redistributed here.
`python -m rq2.prepare <split>` streams the published files and keeps only the part that is
replayed. The manifest holds the SHA-256 of every converted trace.

| file | content |
|---|---|
| `data/splits.json` | which trace belongs to which split |
| `data/sources.json` | URL, size, date and ETag of every published file, recorded before any search (169 entries later, see below) |
| `data/manifest.json` | per converted trace: counts, checksum, warm-up, budgets, reason for exclusion |
| `data/fourth.json`, `data/fourth-manifest.json` | the same for the [fourth test](FOURTH_TEST.md): its volumes, the files, and every reading of the disk logs |
| `data/reviewers-draw.json`, `data/reviewers-draw-manifest.json` | the same for the 60 volumes that a [reviewer drew](REFERENCE_CHECKS.md#the-fourth-test-attacked-by-two-more-reviewers) after the fourth test |

`prepare` refuses a file whose ETag differs from the recorded one, a download that breaks off, and a
converted trace that differs from its entry in the manifest. It
also refuses to fetch test and transfer traffic before the finalists of the main study are committed,
and reserve traffic before those of the extension are. The 44 entries `twitterbin` and `twitterall` in
`data/sources.json` (other versions of the test clusters, for the sensitivity check) were
added later than the rest, but before any test traffic was opened. The 125 files of the
[third test](THIRD_TEST.md) were added after both studies, before any of them was opened.

## Sources and splits

| Source | Traffic | Unit that is never split | Use |
|---|---|---|---|
| Twitter 2020 | key-value caches, 10% key sample of one week | cache cluster (54) | 10 development, 10 validation, 22 test, 12 reserve |
| CloudPhysics 2015 | block I/O of virtual machines, one week | virtual machine (106) | 30 transfer test, 30 reserve, 46 third test |
| Wikimedia CDN 2016, 2019 | images and page views at one site | trace (3) | transfer test |
| Meta key-value 2022-2024 | one production pool, sampled 1/100 to 1/125 | collection period (3) | transfer test |
| Meta CDN 2023, Tencent Photo 2016 | CDN and photo store | trace (3 and 2) | reserve |
| Alibaba 2020, Tencent 2020 | block storage in the cloud | volume (603 and 3,611 with more than 100,000 objects) | 30 and 30 third test, 40 and 40 fourth test (with at least 5 million blocks read), 12 and 48 more drawn by a reviewer |
| MSR Cambridge 2007, Meta 2022 | block storage of servers, of one storage system | volume (14), period (5) | third test |

The draw was random with fixed seeds (see the note in `data/splits.json`). Clusters 12 and
26 had been opened to learn the file format and were therefore forced into development.
Reserve traces are kept closed for the extension.

## Window, warm-up and budgets

* The first 5,000,000 requests of a trace are used. Searches replay only the first
  2,000,000 of them to save time; warm-up and budgets stay the same. Before the searches, both
  lengths gave 48 rules the same order (Spearman 0.999) and the same best rule. That script was not kept;
  `scripts/window_check.py` repeats the check with rules and programs of the searches (`results/window-check.md`).
* The first 10% of the 5,000,000 requests warm the cache and are not scored.
* The three memory budgets are 1%, 5% and 10% of the bytes of all distinct objects in
  that prefix. Payload and metadata share the budget (`docs/MEMORY.md`).

A trace is excluded, from its request counts alone, if fewer than 500,000 reads turn up in
its first 60,000,000 log lines, or if at least 95% of the scored reads are first-time
reads, because no cache can do anything there. The rule removes seven Twitter clusters, five disk logs of the third test and six of the fourth:

| part | removed | reason |
|---|---|---|
| development | Twitter 32 | no key is ever read twice |
| validation | Twitter 21 | writes only |
| test of the main study | Twitter 10, 39 | at least 99.9% first-time reads |
| test of the main study | Twitter 15 | 59,107 reads in 60 million lines |
| test of the extension | Twitter 31, 38 | no key is ever read twice |
| third test | CloudPhysics 64, MSR proj_1, proj_2, usr_1 | 96.0 to 99.7% first-time requests |
| third test | Tencent block 25641 | 436,446 requests in the whole log |
| fourth test | Alibaba 225, 740, Tencent block 6434, 7255, 12825, 19873 | 5 to 464,087 reads in the whole log or its first 60 million requests |

## From logs to a read-only replay

**Twitter.** The raw logs are used, not the published binary files, for a reason given
below. A record holds time, key, key size, value size, client, operation and expiry time.

* *Operations.* Only `get` and `gets` are replayed. Writes and deletes are dropped, except
  that they teach us object sizes.
* *Sizes.* An object is key plus value. A read that missed in production is logged with
  value size 0. Its size is taken from, in this order: the value this read returned; the
  latest value seen earlier for the key; the next value seen, which is the write that fills
  the miss; the key alone if no value ever appears (a lookup of something absent).
* *Changes in size.* The size found this way is fixed for the whole trace. In most
  clusters under 8% of the reads carry another size. Cluster 49 is the exception: 84% of
  its reads do.
* *Expiry* is ignored.

**Meta key-value.** `GET` and `GET_LEASE` rows are replayed and repeated `op_count` times,
because a row stands for all operations of one second. Sizes are repaired as above. Of each
collection, only the first of its files is read.

**Binary sources** (Wikimedia, CDN, photos and all disk logs). The published
`oracleGeneral` records are `{time, object, size, next access}`. The converter skips the
next access and never writes it: a converted record has 8 bytes, a dense object number and
a size. Operations are not in these files, so reads and writes are both replayed, except in the
[fourth test](#the-disk-logs-with-operations-and-true-lengths). The size of the first request to an object is used throughout.

In the logs of CloudPhysics, MSR Cambridge, Alibaba and Tencent an object is an address, and its size the length of the
request. The files of the first two give each address one length only. In those of Alibaba and Tencent 25 and 28% of the
requests (median log) have another length than the first to the same address. The replay ignores that;
`scripts/block_sizes.py`, `scripts/second_simulator.py` and `python -m rq2.fourth` try other readings.

### The disk logs with operations and true lengths

The collection holds the logs of CloudPhysics, MSR Cambridge, Alibaba and Tencent a second time, as LCS files. They have a record for every 4 KB block of
every read and write, with the operation, but do not say where one request ends and the next begins. `src/disks.cpp` lays both files side by side and deals the blocks out
to the requests, as an exact alignment of two sequences: every block belongs to a request, and as few requests as possible stay without. We noticed these files only after
the third test. They show (first 5 million requests of each log, [table](../results/fourth/readings.md)):

* **Most of the cloud volumes hardly read.** In the middle volume of the third test 1.7% of the requests are reads at Alibaba and 3.2% at Tencent. In the CloudPhysics logs of all
  tests it is about half, in those of MSR Cambridge 71%. So what the first three tests call a miss is often a write to an address that is not in the cache.
* **CloudPhysics and MSR do change their lengths.** In the middle log 10 and 4% of the requests have another number of blocks than the first request to the address, at most 35 and 20%.
* **A few requests are neither reads nor writes** but other commands to the disk. Only the CloudPhysics logs have them, at most 0.5% of the requests of a log. The first three tests counted them, too.
* **Two files have a false start.** Those of CloudPhysics machines 1 and 3 begin with 30 and 193 million blocks of an earlier conversion; the log starts behind them.
  The program skips them. In all 255 logs that it read, every block finds its request, except in 44 CloudPhysics logs for the very last request, which the file without operations lacks.

**Meta storage is different.** There the number names a block of 40 MB of which each request reads a part, and the size in
the published file is the length of that part (41% of the requests have another length than the first). The replay
counts a later read of another part as a hit, so these five logs say little about any policy. We noticed this only after the third
test. The logs belong to no average of miss ratios that decides anything; without them the condition on bytes holds as well.

**Meta CDN has objects of unknown size.** The original text logs give 0.3 to 0.4% of the objects the size -1. The published binary files
turn that into 4,294,967,295 bytes, and we took it at its word. These objects make up 95% of all bytes, so the budgets of the three logs
were 14 to 20 times too large, and their byte miss ratios mean nothing. We noticed this only after all tests.
`scripts/unknown_sizes.py` replays the logs without these objects; with `--origin` it also looks up the first million records of every
binary log in the text log: all 18,635 records of 4,294,967,295 bytes have -1 there ([results](../results/extension/known-sizes.md)). The
raw results of the test stay as they were. In all other logs the largest object has 236 MB. 56 to 61% of the objects without a size
at their first request get one in a later request of the same log. The notes of the collection do not mention these sizes (version of
4 September 2026).

**Meta CDN has requests for parts of files.** 12 to 23% of the requests ask for less than the whole file, with a first and a last byte. That is in the
text logs only. The replay charges the whole file each time and takes a later request for another part for a hit. Such requests make up 92 to 98% of
all bytes that it counts on these logs, so the byte miss ratios there say little even without the objects of unknown size. A reviewer noticed this last.
`scripts/partial_requests.py` checks that the text logs hold exactly the replayed requests (the binary files lack only the very first row and all
rows of size 0), and replays them with every part as an object of its own, with all files cut into pieces of 1 MB, and with the sizes from later
requests ([results](../results/extension/partial-requests.md)).

**Wikimedia.** The published files give every object one size. In the original log of page views from 2019 28% of the requests have another size than the
first one to the same page, but only 1% differ from it by more than a tenth. (One look at the first 1.7 million lines; there is no script for it.)

Object numbers count first appearances. They carry no information about the future, and no
policy reads them for anything but equality.

## What the replay leaves out

Deletes and expiry, and the writes of Twitter and Meta key-value. Production caches drop expired and deleted objects, so a real
cache has more free space and more forced misses than this replay. Also left out: the
concurrency of requests, the cost of a miss, allocator fragmentation and admission control.
Time is measured in requests, not in seconds.

## Why not the published binary Twitter files

They pin every object to the size of its first record, and that record is often a missed
read with an empty value. Such an object shrinks to the length of its key. In the first
five million records of clusters 13, 35 and 52, 30%, 53% and 18% of the objects are listed
at that length (recounted after the tests; an earlier version said 30%, 60% and 11%). The files also keep writes as if they were reads. A size-aware rule would
see tiny objects that do not exist. Results on the published files are reported as a
sensitivity check.
