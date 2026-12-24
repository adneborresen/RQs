# Which disks belong together?

Written by `python scripts/related_disks.py` after all tests. It decides nothing. Compared are the different places (address and number of blocks) that two disks
ask for, as a share of those of the disk that has fewer. Share in percent.

| first 300,000 of | pairs | number | median | 99% | largest | pairs with at least 2% | pairs with at least 10% |
|---|---|---:|---:|---:|---:|---:|---:|
| reads | two disks of CloudPhysics | 5460 | 0.00 | 4.42 | 39.81 | 166 | 7 |
| reads | two disks of Alibaba | 2278 | 0.04 | 30.16 | 73.16 | 193 | 83 |
| reads | two disks of Tencent block | 2080 | 0.21 | 4.96 | 17.12 | 86 | 4 |
| reads | two disks of different sources | 18385 | 0.01 | 1.98 | 10.94 | 183 | 2 |
| requests | two disks of CloudPhysics | 5460 | 0.00 | 4.09 | 31.99 | 156 | 8 |
| requests | two disks of Alibaba | 2278 | 0.06 | 26.32 | 47.14 | 500 | 166 |
| requests | two disks of Tencent block | 2080 | 0.37 | 14.42 | 36.76 | 292 | 58 |
| requests | two disks of different sources | 18385 | 0.01 | 1.81 | 15.56 | 152 | 4 |

9 disks read fewer than 100 different places, so only their requests of any kind are compared: alibaba-80, alibaba-217, alibaba-337, alibaba-430, alibaba-474, alibaba-606, alibaba-672, alibaba-507, tencentblock-12474.

## Families

Of the pairs from different sources, which cannot belong together, 0.01 and 0.02% share at least 10% (among reads and among requests), and 1.0 and 0.8% share at least 2%.
So 10% is hardly ever chance. With that limit the 238 disks form 166 families:

| source | disks | members | median share within |
|---|---:|---|---:|
| CloudPhysics | 4 | 89, 105, 88, 95 | 10% |
| CloudPhysics | 3 | 32, 92, 81 | 15% |
| CloudPhysics | 3 | 45, 47, 41 | 12% |
| CloudPhysics | 2 | 66, 82 | 40% |
| CloudPhysics | 2 | 93, 99 | 11% |
| CloudPhysics | 2 | 97, 100 | 10% |
| CloudPhysics | 2 | 12, 77 | 11% |
| Alibaba | 18 | 80, 168, 217, 272, 334, 337, 457, 474, 606, 643, 672, 692, 707, 170, 477, 507, 667, 687 | 20% |
| Alibaba | 12 | 62, 24, 30, 33, 46, 48, 72, 76, 86, 131, 173, 239 | 24% |
| Alibaba | 4 | 731, 221, 725, 749 | 13% |
| Alibaba | 3 | 434, 460, 242 | 69% |
| Alibaba | 3 | 726, 177, 261 | 17% |
| Alibaba | 2 | 81, 179 | 13% |
| Alibaba | 2 | 366, 271 | 19% |
| Alibaba | 2 | 45, 79 | 23% |
| Tencent block | 19 | 5543, 5756, 6279, 8222, 9959, 14748, 17860, 22724, 1746, 3774, 4851, 9193, 9810, 11200, 12525, 12612, 15581, 17680, 23491 | 7% |
| Tencent block | 3 | 11261, 11429, 12474 | 26% |
| Tencent block | 3 | 23324, 23398, 18072 | 13% |
| Tencent block | 2 | 1727, 25697 | 17% |

All other disks stand alone. With 2% they form 53 families, but there chance links a lot: the largest has 58 members, most of which share nothing.

## The intervals again

Fewer misses than GDSF in percent [95% interval]. Twitter clusters count as unrelated.

| test | every disk by itself, as reported | families from 10%, drawn as a whole | families from 10%, each counts like one disk | families from 2%, drawn as a whole | families from 2%, each counts like one disk |
|---|---:|---:|---:|---:|---:|
| main study, its rule | -1.7 [-2.7, -0.7] | -1.7 [-2.7, -0.7] | -1.7 [-2.7, -0.7] | -1.7 [-2.6, -0.4] | -1.0 [-1.9, -0.0] |
| first test of the program | +3.1 [+2.1, +4.0] | +3.1 [+2.1, +4.1] | +3.1 [+2.2, +4.2] | +3.1 [+2.1, +4.2] | +3.2 [+2.1, +4.5] |
| second test | +3.1 [+2.2, +4.1] | +3.1 [+2.2, +4.1] | +3.1 [+2.2, +4.1] | +3.1 [+2.1, +4.1] | +2.7 [+1.8, +3.7] |
| third test | +4.1 [+3.4, +4.9] | +4.1 [+3.0, +4.9] | +3.6 [+2.8, +4.5] | +4.1 [+2.2, +4.9] | +3.5 [+2.2, +5.2] |
| fourth test | +5.4 [+4.5, +6.4] | +5.4 [+4.2, +6.5] | +4.8 [+3.8, +5.9] | +5.4 [+2.2, +6.0] | +3.3 [+1.7, +5.2] |

| test | systems | with fewer misses than GDSF | families from 10% and single systems | with fewer misses than GDSF |
|---|---:|---:|---:|---:|
| main study, its rule | 49 | 17 | 49 | 17 |
| first test of the program | 40 | 38 | 36 | 35 |
| second test | 49 | 45 | 49 | 45 |
| third test | 104 | 101 | 78 | 75 |
| fourth test | 74 | 72 | 46 | 44 |

35 volumes of the fourth test share at least 10% with a volume of the third: alibaba-24, alibaba-30, alibaba-33, alibaba-46, alibaba-48, alibaba-72, alibaba-76, alibaba-86, alibaba-131, alibaba-170, alibaba-173, alibaba-177, alibaba-221, alibaba-239, alibaba-242, alibaba-261, alibaba-271, alibaba-477, alibaba-507, alibaba-667, alibaba-687, alibaba-725, alibaba-749, tencentblock-1746, tencentblock-4851, tencentblock-9193, tencentblock-9810, tencentblock-11200, tencentblock-12525, tencentblock-12612, tencentblock-15581, tencentblock-17680, tencentblock-18072, tencentblock-23491, tencentblock-25697. Without them the program has +4.9 [+3.7, +6.2]% fewer misses
than GDSF on the other 39.

## The volumes that a reviewer drew

Of the 53 volumes in [the second draw](fourth/reviewers-draw.md) 26 share at least 10% with a disk of the four tests, and 13 with each other. They belong to 35 families, counting
relations through disks of the tests. Fewer misses than GDSF in percent [95% interval]:

| every volume by itself, as reported | families from 10%, drawn as a whole | each family counts like one volume |
|---:|---:|---:|
| +4.6 [+3.4, +5.9] | +4.6 [+3.6, +6.4] | +5.1 [+3.7, +6.7] |

| volumes | number | won | fewer misses than GDSF |
|---|---:|---:|---:|
| Alibaba, with a relative in the tests | 11 | 11 | +5.1 [+2.9, +7.8] |
| Alibaba, without a relative in the tests | 1 | 1 | +2.5 |
| Tencent block, with a relative in the tests | 15 | 13 | +4.4 [+2.1, +7.0] |
| Tencent block, without a relative in the tests | 26 | 25 | +4.4 [+3.0, +6.1] |

Relatives in the tests: alibaba-26, alibaba-44, alibaba-115, alibaba-117, alibaba-118, alibaba-161, alibaba-171, alibaba-250, alibaba-445, alibaba-736, alibaba-759, tencentblock-1591, tencentblock-1911, tencentblock-2737, tencentblock-3367, tencentblock-3622, tencentblock-4253, tencentblock-4858, tencentblock-5206, tencentblock-8546, tencentblock-10198, tencentblock-16072, tencentblock-18581, tencentblock-19120, tencentblock-22313, tencentblock-23519.
