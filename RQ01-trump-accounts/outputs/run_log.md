# Run log

Written by `run_all.py`. Shows the last complete run; times differ between machines.

- Command: `python run_all.py`
- Finished: 2026-12-21 23:07 UTC
- Python 3.13.18, numpy 2.5.3, pandas 3.0.5, scipy 1.18.1, matplotlib 3.11.2, PyYAML 6.0.3, pytest 9.1.1; Linux x86_64, 4 CPUs

## Checks

- tests of the model: 83 passed in 1.48s
- 6.6 s  experiments 1-3, break-even boundary, scenario grid and robustness runs
- 15.2 s  2,000 market paths under 5 market models
- 27.1 s  sensitivity: 14,336 model runs
- 32.4 s  sensitivity low pace: 7,168 model runs
- 25 tables written to outputs/
- largest relative difference in any number: 0.0e+00
- 5 figures and 7 README tables redrawn from outputs/
- tests of outputs and README: 45 passed in 1.01s
- finished in 38 s
