# Run log

Written by `run_all.py`. Shows the last complete run; times differ between machines.

- Command: `python run_all.py --rebuild-data`
- Finished: 2026-12-22 01:20 UTC
- Python 3.13.18, numpy 2.5.3, pandas 3.0.5, scipy 1.18.1, matplotlib 3.11.2, PyYAML 6.0.3, pytest 9.1.1; Linux x86_64, 4 CPUs

## Checks

- data/processed/ rebuilt from the original files; checksums match data/raw_manifest.json
- tests of the model: 136 passed in 5.72s
- 14.7 s  experiments 1-3, break-even boundary, scenario grid and robustness runs
- 31.6 s  2,000 market paths under 5 market models
- 41.2 s  sensitivity: 14,336 model runs
- 47.2 s  sensitivity low pace: 7,168 model runs
- 53.6 s  sensitivity low pace and spread: 7,168 model runs
- 59.4 s  sensitivity money follows accounts: 7,168 model runs
- 33 tables written to outputs/ and compared with the last commit
- largest relative difference in any number: 0.0e+00
- 5 figures, 7 tables in README.md and 10 in docs/RESULTS.md redrawn from outputs/
- 7 tables written to followups/norway/outputs/ and compared with the last commit
- largest relative difference in any number: 0.0e+00
- 7 tables written to followups/us_equity_demand/outputs/ and compared with the last commit
- largest relative difference in any number: 0.0e+00
- tests of outputs, follow-ups and README files: 182 passed in 2.42s
- reproduced: every number agrees with the committed tables
- finished in 92 s
