# From the candidate to simpler rules: pilot

Written by `python -m rq2.explain pilot`. Object miss ratio in percent on development and
validation traffic. The tool only looked at development traffic. Test traffic was not used.

| rule | nodes | development | validation |
|---|---:|---:|---:|
| `if(hits, (size + 400) * max(age, min(130, 133120 / size) - age), (size + 400) * age + 427200)` | 22 | 29.64 | 29.57 |
| `if(hits, size * max(age, min(100, 100000 / size) - age), size + 400000)` | 16 | 29.60 | 29.53 |
| `if(hits, size * max(age, 100000 / size - age), size + 400000)` | 14 | 29.80 | 29.74 |
| `if(hits, size * max(age, 100000 / size), size + 400000)` | 12 | 30.17 | 30.09 |
