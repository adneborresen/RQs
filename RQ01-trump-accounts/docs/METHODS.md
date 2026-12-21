# Methods

How the simulation works, what it leaves out, and how it was checked. Every parameter is in `config.yaml`, tagged as observed, calibrated or assumed. AI-generated.

## In one paragraph

The model follows 24,000 simulated children, 4,800 in each fifth of parental income and 100 per birth month, from birth in 2025–2028 to their 18th birthday. Each child is paired with the **same child without the program**: same family, same planned saving, same birth month, same market returns. The difference between the two is the effect. Whether a family receives the deposit, cuts other saving or adds money is **assumed**, not predicted, and varied across scenarios.

## What is measured

- **Child assets:** real assets earmarked for the child on the 18th birthday, before tax and before any withdrawal, in July 2026 dollars. They are the Trump Account, 529 and Coverdell accounts, and deposit accounts titled to the child.
- **Gap:** mean of the highest fifth minus mean of the lowest fifth, counting children with nothing.
- **Change in the gap:** the gap with the program minus the gap without it. Positive means wider.
- **Not counted:** money in the parents' own name (even if meant for the child), custodial brokerage accounts, housing, debts, and what the government gives up elsewhere to pay for the program.

"Set aside for the child" is a narrower idea than spendable cash, family wealth or new national wealth. To keep these apart the model records where every dollar comes from: the child's other accounts, the parents' own saving, or lower spending.

## Who already has savings

1. **Data.** Families with children aged 7–17 in the 2022 and 2025 Survey of Consumer Finances, all five imputations. That is 2,020 sampled families.
2. **Income fifths** are ranks of family income among children of that age, fixed at birth.
3. **Children, not households.** The survey reports what a household holds. Siblings are assumed to have received the same real amount per year of life, so older children hold more of the balance. No other parental asset is ever given to a child.
4. **From balances to saving.** Today's balance is turned into a constant real amount saved each year since birth, using the returns that actually occurred. The simulated child saves that amount from birth to 18. This keeps one unusually good decade in the stock market out of the projection.
5. **529 plans.** The public file merges them with Coverdell and health savings accounts. Only accounts at least partly in stocks or funds are kept, because that rule reproduces the ownership rates in the SIPP, which lists education accounts separately.
6. **Survey error.** Standard errors combine 999 replicate weights with the spread across imputations.

## How accounts grow

| Account | Held in | Cost per year |
|---|---|---|
| Trump Account | US stock market | 0.02% |
| 529 and Coverdell | 80% stocks at birth, falling to 66% at 18; the rest in bonds | 0.43% |
| Deposit accounts | One-month Treasury bills | none |

- Returns, inflation and costs each enter once. The deposit is a fixed $1,000 in nominal dollars, so later payment is worth less.
- Returns that have already happened, January 2025 to October 2026, are the same on every path. Children born in the same month share the same calendar.
- **Central path:** constant real returns afterwards, equal to the 1926–2026 averages: 7.15% for stocks, 1.61% for bonds, 0.30% for bills, with 2.98% inflation.
- **Market uncertainty:** 2,000 paths drawn from the same history in blocks of 60 consecutive months, taking stocks, bonds, bills and inflation from the same dates. Blocks of 12 and 120 months, history since 1952, and stock returns 3 points lower are also run.

## When the deposit arrives

Two kinds of parents elect: **prompt** ones, soon after birth or after January 2026, and **late** ones, who take 5 years on average (2 to 8 in checks). The number and speed of the prompt group are set so that the model reproduces Treasury's payments at the end of July, August and September 2026. How many ever elect cannot be learned from payments so far and is assumed. Money arrives two months after the election, never before July 2026.

## Behavior

**Cuts in other saving.** From the deposit date, families that save for the child stop doing so until they have cut $0, $0.50 or $1 per $1 of deposit. They cannot cut more than they had planned to save.

**Family money.** A scenario sets dollars per eligible child per year, how these are spread over fifths, and their source:

| Source | Change in child assets | Change in the family's total |
|---|---|---|
| New: the family spends less | The full amount | The full amount |
| From the parents' own saving | The full amount | None |
| Moved from the child's 529 | Only the difference in returns and costs | Only that difference |

When a scenario asks a fifth to move more than its children have, the rest comes from the parents' saving and is counted as new to the child. The yearly limit of $5,000 applies.

The yearly amount runs from the month the account is claimed until the end of the year before the child turns 18. Averaged over all 18 years, $100 a year is therefore $85.

**Employer matches** and **donated shares** are one-off amounts for some account holders, run separately. Donated shares are given index-fund returns.

## Experiments

1. **Reaching children:** no program, the current election under six receipt scenarios, and automatic payment.
2. **Changes in saving:** each behavior alone, a combined case, and 504 combinations of receipt, cuts, amount, spread and source.
3. **Equal federal deposits:** the current election against automatic grants with the same expected federal deposits. Published weights by fifth, lowest to highest, are rescaled to that budget: uniform (1, 1, 1, 1, 1), progressive (1.5, 1.25, 1, 0.75, 0.5) and steeper (2, 1.5, 1, 0.5, 0). A $1,000 payment to every child is shown apart, with its extra cost. Tax revenue and administration are not included, so equal deposits do not mean equal total cost.

**Break-even.** For each receipt gap the model finds the cut in other saving per highest-fifth recipient that leaves the dollar gap unchanged. It marks cuts that would require more saving than families have.

**Rule of thumb.** Four slopes from the central case, added up, predict the change in the gap. They are compared with the full model in all 504 combinations.

## Three kinds of uncertainty, never mixed

| Kind | Shown as | Is it a probability? |
|---|---|---|
| Market returns | 10th to 90th percentile of 2,000 paths, behavior held fixed | Yes, if the future resembles 1926–2026 |
| Behavior | Range across named scenarios on one market path | **No** |
| Survey data | Standard errors, plus 15 alternative baselines | Standard errors only |

**Which assumptions matter most** is measured with a Sobol variance decomposition: 1,024 base samples, ten inputs, 14,336 model runs, intervals from 1,000 bootstrap draws. It describes the ranges in `config.yaml`. A wider range makes an input look more important, so it is repeated with less family money ($0–50 instead of $0–200 a year).

## Checks

- **By hand:** the illustration in the assignment ($1,215 against $1,823, a gap of $608, closed by a $333.33 cut) through the formula and through the engine.
- **Conservation:** every dollar in an account is matched to a source; moved money leaves family wealth unchanged when returns are equal.
- **Against published data:** the return series reproduces Treasury's Table 3 for $1,000 invested at birth, and the payment model reproduces the outlays it was fitted to.
- **Alternative routes:** formulas against month-by-month loops, and two ways of computing group averages.
- **Reproducibility:** fixed seeds; `run_all.py` recomputes every table and compares it with the committed version.

## Known limits

- **Not a causal estimate.** Behavior is assumed. The model shows what follows from assumptions.
- **Small samples at the bottom.** Five sampled families in the lowest fifth hold a 529. The dollar gap is robust to this; the ratio is not.
- **Income rank is fixed.** A newborn in the highest fifth is given the saving of a school-age child in the highest fifth. A check lets rank persist for only 70% of children.
- **Constant saving.** Real saving per year does not change with age, income or returns.
- **Linear in time.** Families do not react to market returns.
- **US history.** The past century of US stock returns was high by international standards, so 3 points less is run as a check.
- **Shares treated as an index.** Donated single-company shares are riskier than modeled.
- **Before tax.** Trump Account gains are taxed on withdrawal; 529 gains used for education are not. After tax, moving money out of a 529 is less attractive than shown.
