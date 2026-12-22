# Run log

Written by `run_all.py`. Shows the last complete run; times differ between machines.

- Command: `python run_all.py --rebuild-data`
- Finished: 2026-12-22 00:58 UTC
- Python 3.13.18, numpy 2.5.3, pandas 3.0.5, scipy 1.18.1, matplotlib 3.11.2, PyYAML 6.0.3, pytest 9.1.1; Linux x86_64, 4 CPUs

## Checks

- data/processed/ rebuilt from the original files; checksums match data/raw_manifest.json
- tests of the model: 136 passed in 6.59s
- 16.8 s  experiments 1-3, break-even boundary, scenario grid and robustness runs
- 32.9 s  2,000 market paths under 5 market models
- 44.0 s  sensitivity: 14,336 model runs
- 50.9 s  sensitivity low pace: 7,168 model runs
- 57.8 s  sensitivity low pace and spread: 7,168 model runs
- 64.1 s  sensitivity money follows accounts: 7,168 model runs
- 33 tables written to outputs/ and compared with the last commit
- largest relative difference in any number: 0.0e+00
- 5 figures, 7 tables in README.md and 9 in docs/RESULTS.md redrawn from outputs/
- 7 tables written to followups/norway/outputs/ and compared with the last commit
- largest relative difference in any number: 0.0e+00
- 7 tables written to followups/us_equity_demand/outputs/ and compared with the last commit
- largest relative difference in any number: 0.0e+00
- tests of outputs, follow-ups and README files: 178 passed in 2.56s
- reproduced: every number agrees with the committed tables
- finished in 104 s
