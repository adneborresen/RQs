# Methods

How the simulation works, what it leaves out, and how it was checked. Every parameter is in `config.yaml`, tagged as observed, calibrated or assumed. AI-generated.

**Contents:** [In one paragraph](#in-one-paragraph) · [What is measured](#what-is-measured) · [Who already has savings](#who-already-has-savings) · [How accounts grow](#how-accounts-grow) · [When the deposit arrives](#when-the-deposit-arrives) · [Behavior](#behavior) · [Experiments](#experiments) · [Uncertainty](#four-kinds-of-uncertainty-never-mixed) · [Checks](#checks) · [Known limits](#known-limits)

## In one paragraph

The model follows 24,000 simulated children, 4,800 in each fifth of parental income and 100 per birth month, from birth in 2025–2028 to their 18th birthday. Each child is paired with the **same child without the program**: same family, same planned saving, same birth month, same market returns. The difference between the two is the effect. Whether a family receives the deposit, cuts other saving or adds money is **assumed**, not predicted, and varied across scenarios.

## What is measured

- **Child assets:** real assets earmarked for the child on the 18th birthday, before tax and before any withdrawal, in July 2026 dollars. They are the Trump Account, 529 and Coverdell accounts, and bank deposits in the child's name, including those held jointly with a parent.
- **Gap:** mean of the highest fifth minus mean of the lowest fifth, counting children with nothing.
- **Change in the gap:** the gap with the program minus the gap without it. Positive means wider.
- **Not counted:** money in the parents' own name (even if meant for the child), custodial brokerage accounts, housing, debts, and what the government gives up elsewhere to pay for the program.

"Set aside for the child" is a narrower idea than spendable cash, family wealth or new national wealth. To keep these apart the model records where every dollar comes from: the child's other accounts, the parents' own saving, or lower spending.

## Who already has savings

1. **Data.** Families with children aged 7–17 in the 2022 and 2025 Survey of Consumer Finances, all five imputations. That is 2,020 sampled families. Every year and imputation counts equally.
2. **Income fifths** are ranks of family income among children of that age. They are cut separately in each survey year and imputation, weighting families by their number of children aged 7–17. A simulated child keeps its fifth from birth.
3. **Children, not households.** The survey reports what a household holds. Siblings are assumed to have received the same real amount per year of life, so older children hold more of the balance. Ages are the midpoints of the survey's age groups (2, 5.5, 10 and 15.5 years). Children aged 18–25 living at home get no share, except in one check. No other parental asset is ever given to a child.
4. **From balances to saving.** The balance, dated at the end of September of the survey year, is turned into a constant real amount saved each year since birth, using the returns that actually occurred. The simulated child saves that amount from birth to 18. This keeps one unusually good decade in the stock market out of the projection.
5. **529 plans.** The public file merges them with Coverdell and health savings accounts. Only accounts at least partly in stocks or funds are kept, because that rule reproduces the ownership rates in the SIPP, which lists education accounts separately. In the check that uses SIPP balances, these are dated at the end of the year before the survey, and half a year is added to each child's age.
6. **Simulated children** are drawn from the surveyed families of their fifth in proportion to survey weights. A small adjustment makes average saving in each fifth equal to the survey's.
7. **Survey error.** Standard errors combine 999 replicate weights with the spread across imputations.

## How accounts grow

| Account | Held in | Cost per year |
|---|---|---|
| Trump Account | US stock market | 0.02% |
| 529 and Coverdell | 80% stocks at birth, falling to 66% at 18; the rest in bonds | 0.43% |
| Deposit accounts | One-month Treasury bills | none |

- Returns, inflation and costs each enter once. The deposit is a fixed $1,000 in nominal dollars, so later payment is worth less.
- Returns that have already happened, January 2025 to October 2026, are the same on every path. Children born in the same month share the same calendar.
- **Central path:** constant real returns afterwards, equal to the 1926–2026 geometric means: 7.15% for stocks, 1.61% for bonds, 0.30% for bills, with 2.98% inflation. The 529 earns the weighted average of the stock and bond means. That is about a third of a point a year less than such a mix earned when rebalanced monthly. The row "529 fee equals the Trump Account fee" [here](RESULTS.md#other-starting-data-and-settings) shows what a difference of that size does.
- **Market uncertainty:** 2,000 paths drawn from the same history in blocks of 60 consecutive months, taking stocks, bonds, bills and inflation from the same dates. A block that reaches October 2026 continues from July 1926. Blocks of 12 and 120 months, history since 1952, and lower stock returns are also run. "3 points lower" takes a quarter of a point off every monthly stock return.

## When the deposit arrives

- **Two kinds of parents ask for the deposit:** *prompt* ones, and *late* ones, who take 5 years on average (2 to 8 in checks). Waiting times are exponential. They start at birth, or on 1 January 2026 for children born earlier.
- **Fit to official payments.** The number and speed of the prompt group are set so that the model reproduces Treasury's payments at the end of July, August and September 2026. The simulated children reproduce those totals to within 1% in the central case and 1.5% in the others. How many ever ask cannot be learned from payments so far and is assumed.
- **Same speed in every fifth.** In two checks the late parents of the five fifths wait 10, 7.5, 5, 3.75 and 2.5 years instead, and the prompt group is fitted again.
- **Arrival.** Money arrives two months after the request, never before July 2026. Parents still waiting on 31 December of the year the child turns 17 are assumed to ask on that day (1% of children), so that the assumed shares are reached exactly.
- **Automatic payments** arrive two months after birth, and not before July 2026.
- **Who claims.** Within a fifth, claiming is unrelated to whether the family already saves for the child. In checks savers have five times the odds.

## Behavior

**Cuts in other saving.** From the deposit date, families that save for the child stop doing so until they have cut $0, $0.50 or $1 per $1 of deposit. They cannot cut more than they had planned to save. Two other rules are tested for the highest fifth: $1 per $1 in equal steps up to age 18, and cuts until the child has no more at 18 than without the deposit.

**Family money.** A scenario sets dollars per eligible child per year, how these are spread over fifths, and their source:

| Source | Change in child assets | Change in the family's total |
|---|---|---|
| New: the family spends less | The full amount | The full amount |
| From the parents' own saving | The full amount | None |
| Moved from the child's other accounts | Only the difference in returns and costs | Only that difference |

- **Moved money** comes from the child's 529 and bank deposits in proportion. Every account holder whose family saves for the child moves the same share of that saving. When a scenario asks a fifth to move more than its children have, the rest comes from the parents' own saving and is counted as new to the child.
- **Timing.** Family money runs from the month the deposit arrives until the end of the year before the child turns 18. Averaged over all 18 years, $100 a year is therefore $85.
- **Amount.** Family money is set per eligible child. It does not rise when more children have accounts; [one check](RESULTS.md#which-assumptions-matter-most) lets it do so.
- **Limit.** New and moved money together cannot exceed $5,000 a year per child. When existing balances are moved in, the limit is applied to what the family once paid in, not to the higher value it has reached. Applying it to the value would lower that result from +$924 to +$915.
- **Money drawn in by the deposit** (the Canadian result) is $1.12 of new parental money per $1 received, spread evenly over the remaining years.

**Employer matches** and **donated shares** are one-off amounts for some account holders, run separately. Donated shares are given index-fund returns.

## Experiments

1. **Reaching children:** no program, the current program under six receipt scenarios, and automatic payment.
2. **Changes in saving:** each behavior alone, a combined case with three answers to where the family money comes from, and 504 combinations of receipt, cuts, amount, spread and source. The example of $500 a year from three sources follows one child born in January 2027.
3. **Equal federal deposits:** the current program against automatic grants with the same expected federal deposits in nominal dollars. Published weights by fifth, lowest to highest, are rescaled to that budget: uniform (1, 1, 1, 1, 1), progressive (1.5, 1.25, 1, 0.75, 0.5) and steeper (2, 1.5, 1, 0.5, 0). A $1,000 payment to every child is shown apart, with its extra cost. Tax revenue and administration are not included, so equal deposits do not mean equal total cost. Automatic grants are also paid earlier: in present value, at 1.6% a year, they cost $568 per child instead of $528.

**Break-even.** For each receipt gap the model finds the cut in other saving per highest-fifth recipient that leaves the dollar gap unchanged. The largest cut allowed is $1 per $1, right after the deposit, by every highest-fifth family that saves. Larger cuts are marked as out of reach.

**Rule of thumb.** Four slopes from the central case, added up, predict the change in the gap. They are compared with the full model in all 504 combinations.

## Four kinds of uncertainty, never mixed

| Kind | Shown as | Is it a probability? |
|---|---|---|
| Market returns | 10th to 90th percentile of 2,000 paths, behavior held fixed | Yes, if the future resembles 1926–2026 |
| Behavior | Range across named scenarios on one market path | **No** |
| Survey data | Standard errors, plus 17 alternative baselines | Standard errors only |
| Random draw of the simulated children | Spread over 40 new draws | Yes, but it says nothing about the real world |

**Which assumptions matter most** is measured with a Sobol variance decomposition: 1,024 base samples, ten inputs, 14,336 model runs, intervals from 1,000 bootstrap draws. It describes the ranges in `config.yaml`. A wider range makes an input look more important, so it is repeated twice with narrower ranges for family money (512 base samples and 7,168 runs each): up to $50 a year instead of $200, and in the second repeat also spread less unevenly. A third repeat keeps the wide ranges but lets family money in each fifth rise and fall with the share of its children who have an account.

## Checks

- **By hand:** the illustration in the assignment ($1,215 against $1,823, a gap of $608, closed by a $333.33 cut) through the formula and through the engine.
- **Conservation:** every dollar in an account is matched to a source; moved money leaves family wealth unchanged when returns are equal.
- **Against Treasury's Table 3,** which shows what $1,000 invested at five different ages became by 18. Calculated the same way, from periods starting each January, the return series used here comes within 3% of all 15 figures. The random paths used for the ranges spread wider: for a deposit at birth their 10th percentile is about 29% below Treasury's.
- **Against payments not used in the fit:** the model gives 2.31 to 2.37 million payments by 21 December 2026, against a reported "more than $2.4 billion".
- **Alternative routes:** formulas against month-by-month loops, and two ways of computing group averages.
- **Rebuilt from these documents:** another AI agent, without access to the code, wrote its own version of the model. Where the gap moves by more than $500, its 504 combinations differ from this model's by 0.3% in the median, and nine in ten by less than 2.5%. The points it had to guess have since been added to this page.
- **Planted errors:** 230 errors were put into the code one at a time, most of them by another AI agent. The tests catch 225; the other five change no result.
- **Reproducibility:** fixed seeds; `run_all.py` recomputes every table, compares it with the committed version and reports failure if any number differs by more than 0.1%.

## Known limits

- **Not a causal estimate.** Behavior is assumed. The model shows what follows from assumptions.
- **Few families at both ends.** Five sampled families in the lowest fifth hold a 529. In the highest fifth, two families supply 21% of average savings and twelve supply 43%. The *change* in the dollar gap is robust to this; the starting gap is less so, and the ratio is not.
- **No ceiling on 529 plans in the main case.** States stop accepting money at $269,000 to $675,000 per child. Applying these limits lowers the starting gap to $36,658 or $42,860.
- **Income rank is fixed.** A newborn in the highest fifth is given the saving of a school-age child in the highest fifth. In one check 30% of children are given the saving of a child from any fifth.
- **Constant saving.** Real saving per year does not change with age, income or returns.
- **Linear in time.** Families do not react to market returns.
- **US history.** Returns are drawn from the United States since 1926, which may not repeat; 3 points less is run as a check.
- **Shares treated as an index.** Donated single-company shares are riskier than modeled.
- **Before tax.** Gains in a Trump Account and the $1,000 itself are taxed on withdrawal; money paid in by the family is not. 529 gains used for education are not taxed. After tax, moving money out of a 529 is less attractive than shown.
