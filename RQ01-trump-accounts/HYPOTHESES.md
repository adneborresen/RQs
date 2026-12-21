# Hypotheses and analysis plan

Written on 21 December 2026 and committed together with `config.yaml` before any policy scenario was run. AI-generated.

**What was already known when this was written.** The survey baseline (who has earmarked savings and how much), the market history, the fit to official payment totals, the literature, and the unit tests on made-up inputs. Rough hand arithmetic had also been done: $1,000 at birth is worth about as much at 18 as $77 a year for 18 years at 4% real, and the top fifth's planned saving for a child averages about $1,700 a year. These hypotheses are therefore informed guesses, not blind ones. No scenario built on the configured receipt, displacement or contribution values had been evaluated.

## Outcome

- **Gap**: mean real assets earmarked for the child at 18, highest minus lowest fifth of parental income. Earmarked assets are the Trump Account, 529 and Coverdell accounts, and deposit accounts titled to the child.
- **Change in the gap**: gap with the program minus gap for the same children, families and market path without it. Positive means wider.
- **Ratio**: highest-fifth mean divided by lowest-fifth mean.
- **Deposit only**: nobody changes any other saving, and no private, employer or donor money arrives. This is the core case.

## Hypotheses and decision rules

The rules are applied by `src/ta_sim/hypotheses.py`, which writes `outputs/hypotheses.csv`.

| # | Hypothesis | Supported if | What could contradict it, and where it is tested |
|---|---|---|---|
| H1 | With the deposit only, the receipt gap decides the sign of the change in the dollar gap | Wider in `central`, `low`, `high`, `wide`; narrower in `reversed`; within $50 of zero in `equal` and under automatic payment | Later claims at the bottom could widen the gap even with equal eventual receipt (experiment 1) |
| H2 | The deposit alone is small next to the existing gap | Change below 5% of the no-program gap in every receipt scenario except the stress test `wide` | A baseline that overstates top-fifth saving (robustness runs) |
| H3 | Never receiving the deposit costs the lowest fifth more than receiving it late | In `central`, delay explains less than 25% of the lowest fifth's shortfall against automatic payment | Long waits among late electors (sensitivity to 2–8 years) |
| H4 | Cuts in other saving at the top can offset a small receipt gap but not a large one | Break-even cut is out of reach when lowest-fifth receipt is below 0.6 of highest-fifth receipt and within reach above 0.7, with no private money | Few top-fifth families have earmarked savings to cut; a dollar cut from a 529 is worth less at 18 than a dollar in an all-equity account, which raises the break-even cut above the hand formula |
| H5 | Private money matters more for the size of the change than anything about the federal deposit | Total-order sensitivity of the contribution inputs (pace, concentration, share shifted) exceeds that of receipt level, receipt gap, delay and displacement combined | Early contributions are small, and 529 plans are usually better taxed, so high-income families may not contribute |
| H6 | The source of private money decides how much it matters | Contributions distributed like education saving widen the gap by more than the deposit itself if new, and by less than a quarter as much if moved from the child's other accounts | Moving money can still raise balances, because the Trump Account is all equity with a lower fee (H6b: the change stays positive when all of it is shifted) |
| H7 | The dollar gap and the ratio often disagree | The ratio falls in at least 90% of the scenario grid, including most cells where the dollar gap widens | Private money so concentrated that even the ratio rises |
| H8 | With a fixed deposit budget, how it is allocated matters less than the size of the existing gap | A uniform automatic grant leaves the gap within $50 of unchanged; both progressive designs narrow it, by less than 5% of the no-program gap | If low-income receipt is already higher (`reversed`), moving to a uniform grant widens the gap relative to the current design |
| H9 | Market luck changes the size of the effect, not its direction | Deposit-only sign is the same on at least 95% of 2,000 market paths in `central`, `low`, `reversed` | When money only moves between accounts, the sign depends on whether equities beat the 529 mix, so it should be less stable |

## Analysis plan

1. **Illustration.** Reproduce the three hand-checkable results as unit tests, through both the formula and the policy engine.
2. **Central path first.** Constant real returns equal to the 1926–2026 geometric means, realised returns up to October 2026. All point estimates come from this path.
3. **Market uncertainty.** 2,000 joint block-bootstrap paths of equity, bond and bill returns with inflation, 60-month blocks; repeated with 12 and 120 months and with equity returns 3 points lower. Reported as ranges across paths with behaviour held fixed.
4. **Behavioural variation.** Reported as ranges across named scenarios and a full grid, on the central path. Never merged with market ranges and never called probabilities.
5. **Sensitivity.** Sobol variance decomposition over the ranges in `config.yaml`. Shares of the scenario space describe the chosen ranges, not likelihoods.
6. **Baseline uncertainty.** Survey standard errors from replicate weights and five implicates; alternative surveys, waves, income definitions and mappings.
7. **No significance tests on simulated data.**

The headline table uses `central` receipt with the deposit only, because every other channel rests on assumptions. Any departure from this plan will be listed in the README.
