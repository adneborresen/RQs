# What each part is worth: extension

Written by `python -m rq2.ablate extension` on the full windows of the 9 development and
9 validation clusters. Object miss ratios in percent. Test traffic was not used. The candidate was chosen on
this traffic, so small differences in its favour prove little.

| variant | rule | development | validation | misses the candidate saves, % [95%] | clusters worse / better | BMR |
|---|---|---:|---:|---:|---:|---:|
| the candidate | `priority: clock + if(hits, hits * 25 / (hits + 25) + 1, 0.5) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 6 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1.5` | 37.43 | 54.03 |  |  | 52.43 |
| an object never hit gets 1 credit instead of 0.5 | `priority: clock + if(hits, hits * 25 / (hits + 25) + 1, 1) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 6 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1.5` | 37.49 | 54.65 | +0.75 [+0.01, +1.38] | 12 / 5 | 52.96 |
| credit without limit | `priority: clock + if(hits, hits + 1, 0.5) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 6 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1.5` | 37.71 | 53.79 | +0.05 [-0.53, +0.84] | 5 / 9 | 51.98 |
| credit with a hard limit of 17 | `priority: clock + if(hits, min(hits, 16) + 1, 0.5) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 6 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1.5` | 37.43 | 53.89 | -0.15 [-0.36, +0.08] | 3 / 11 | 52.42 |
| no memory of evicted objects | `priority: clock + if(hits, hits * 25 / (hits + 25) + 1, 0.5) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | 38.46 | 54.35 | +1.45 [+0.47, +2.65] | 11 / 5 | 53.47 |
| on return only the bonus, old count forgotten | `priority: clock + if(hits, hits * 25 / (hits + 25) + 1, 0.5) * 1000000 / (size + 40); renew: -1; start: (away > 0) * 6 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1.5` | 37.71 | 54.29 | +0.59 [+0.32, +0.96] | 15 / 0 | 53.31 |
| on return only half the old count, no bonus | `priority: clock + if(hits, hits * 25 / (hits + 25) + 1, 0.5) * 1000000 / (size + 40); renew: -1; start: past / 2; ghosts: 1.5` | 38.58 | 54.62 | +1.87 [+0.87, +3.12] | 13 / 3 | 53.18 |
| on return the full old count, no bonus | `priority: clock + if(hits, hits * 25 / (hits + 25) + 1, 0.5) * 1000000 / (size + 40); renew: -1; start: past; ghosts: 1.5` | 38.87 | 54.63 | +2.18 [+0.73, +4.10] | 11 / 6 | 51.38 |
| constant bonus of 2 | `priority: clock + if(hits, hits * 25 / (hits + 25) + 1, 0.5) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 2; ghosts: 1.5` | 37.79 | 54.77 | +1.18 [+0.41, +2.07] | 12 / 0 | 52.44 |
| constant bonus of 4 | `priority: clock + if(hits, hits * 25 / (hits + 25) + 1, 0.5) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 4; ghosts: 1.5` | 37.80 | 54.90 | +1.34 [+0.44, +2.38] | 11 / 4 | 52.17 |
| bonus of 6 only if one more hit would have kept the object | `priority: clock + if(hits, hits * 25 / (hits + 25) + 1, 0.5) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 6 * (away * clock / now * (size + 40) < 1000000); ghosts: 1.5` | 37.60 | 53.96 | +0.11 [-0.26, +0.56] | 6 / 4 | 52.68 |
| bonus graded by requests, not by the clock | `priority: clock + if(hits, hits * 25 / (hits + 25) + 1, 0.5) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 6 / (1 + away / 300000); ghosts: 1.5` | 37.78 | 54.96 | +1.38 [+0.43, +2.48] | 11 / 5 | 52.06 |
| memory of 0.5 evicted keys per resident | `priority: clock + if(hits, hits * 25 / (hits + 25) + 1, 0.5) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 6 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 0.5` | 37.75 | 54.03 | +0.35 [-0.08, +0.84] | 9 / 5 | 52.00 |
| memory of 3 evicted keys per resident | `priority: clock + if(hits, hits * 25 / (hits + 25) + 1, 0.5) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 6 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 3` | 37.59 | 54.27 | +0.43 [+0.07, +0.91] | 10 / 3 | 52.97 |
| only the memory: plain GDSF count | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 6 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1.5` | 37.72 | 54.27 | +0.58 [+0.18, +1.07] | 12 / 2 | 52.27 |
| GDSF with 40 bytes of metadata added to the size | `GDSF-footprint` | 38.65 | 54.95 | +2.28 [+1.17, +3.62] | 14 / 3 | 53.14 |
| GDSF | `GDSF` | 38.69 | 54.91 | +2.28 [+1.22, +3.53] | 15 / 2 | 53.70 |
| best setting of the grid: count capped at 16, old count halved plus 2, memory 2 | `priority: clock + min(hits + 0.5, 16) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 2, 0); ghosts: 2` | 37.85 | 54.85 | +1.34 [+0.46, +2.35] | 12 / 2 | 52.45 |
