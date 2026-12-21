# Program rules used in the model

Checked on 21 December 2026 against the documents linked here. AI-generated summary, not legal or tax advice.

## Four steps that are easy to confuse

| Step | Who acts | Automatic? |
|---|---|---|
| 1. An account is **created** | Treasury, for every eligible child without one, since 1 October 2026; or a parent | Yes |
| 2. The account is **claimed and activated** | A parent or guardian, in the app or online | No |
| 3. The $1,000 is **elected** | A person who expects the child to be their qualifying child for tax purposes (Form 4547, app or IRS account) | No |
| 4. The money is **received** | Treasury pays it into an existing account | Follows step 3 |

- The IRS keeps steps 1 and 3 apart: "You must elect the $1,000 contribution for your child, even if Treasury automatically opened the account" ([IRS](https://www.irs.gov/trumpaccounts)). The [FAQ](https://www.irs.gov/faqs/trump-accounts-frequently-asked-questions) (reviewed 21 October 2026), question 3, asks parents to claim and activate the account and, for the $1,000, to elect it as well.
- The Treasury Secretary creates accounts but "cannot make a pilot program election for the $1,000" ([T.D. 10056, IRB 2026-44](https://www.irs.gov/irb/2026-44_irb)). **Automatic payment of the $1,000, one of the designs simulated here, would need a change in the law.**
- **Unsettled:** whether step 2 is required for the $1,000. T.D. 10056 says an account that was elected for but never activated can receive the money "in limited circumstances". A [Treasury release of 1 October 2026](https://home.treasury.gov/news/press-releases/sb0642) says the account must be claimed. The model needs only the share of children who end up receiving the money, so it does not depend on the answer.

## Rules and how the model applies them

| Rule | In the model | Source |
|---|---|---|
| $1,000 for US citizens born 2025–2028 with a Social Security number | One nominal $1,000; 48 birth months; everyone in the simulated population is eligible | [REG-117002-25](https://www.govinfo.gov/content/pkg/FR-2026-03-09/html/2026-04534.htm) (proposed), [Notice 2025-68](https://www.irs.gov/irb/2025-52_IRB) |
| No contributions before 4 July 2026 | No money before July 2026, whatever the birth date | Notice 2025-68 |
| Election possible until 31 December of the year the child turns 17, no late relief | Late electors can arrive until then; contributions stop on the next 1 January | REG-117002-25 (**proposed**, not final on 21 December 2026) |
| $5,000 a year from family and employers together; $2,500 per employee from employers; both indexed after 2027 | Limits held constant in real terms | Notice 2025-68 |
| The $1,000 and gifts from governments and charities do not count toward the $5,000 | Not limited | Notice 2025-68 |
| Investment in a fund that tracks an index of mainly US companies, no leverage, yearly cost at most 0.1% | All US equity, 0.02% a year (the default fund); 0.1% as a check | Notice 2025-68, [fund page](https://www.ssga.com/us/en/intermediary/capabilities/low-cost-core/spdr-portfolio-etfs) |
| No withdrawals before the year the child turns 18, except rollovers and a few special cases | Assets measured on the 18th birthday, before any withdrawal | Notice 2025-68 |
| Later withdrawals are taxed like those from a traditional IRA. The $1,000, gifts and pre-tax employer money add no tax basis; family money does | Not modeled: every balance is **before tax** | Notice 2025-68 |
| Family and employer money needs an activated account | Families and employers can add money only where the deposit was claimed | T.D. 10056 |
| Trustees report contributions, their source above $25, and market value every year | Not used, but the data could answer this study's main open question | Section 530A(i), quoted in Notice 2025-68; [Form 5498-TA](https://www.federalregister.gov/documents/2026/07/27/2026-15094/) |

## Other money, and who is eligible for it

The core case contains the federal deposit only. Checked against each donor's own terms:

| Source | Children born 2025–2028 | In the model |
|---|---|---|
| Michael and Susan Dell, $250 | **Not eligible**: births 2016–2024 in ZIP codes with median family income up to $117,300 ([terms](https://investamerica.org/check-dell-250-eligibility/)) | Excluded |
| Slootman, Shotwell, Gerstner, Mehta and Bisignano gifts | **Not eligible**: births before 2025 ([rules file](https://investamerica.org/wp-content/uploads/2026/12/gift-eligibility.json), 7 December 2026) | Excluded |
| SpaceX and Elon Musk, two SpaceX shares per claimed account | Eligible only if born by 31 December 2026 and claimed by December 2028 ([SpaceX](https://ir.spacex.com/updates/releases-details/2026/SpaceX-Shares-Now-in-the-Hands-of-9-2-Million-American-Children-2026-uB7Rhg_vGQ/default.aspx), 21 December 2026) | Separate scenario |
| Tom and Michelle Brown, one Anthropic share | Births 2022–2026 on announced terms ([Fortune](https://fortune.com/2026/12/11/dad-little-money-savings-anthropic-cofounder-tom-brown-stock-20-million-kids/), 11 December 2026); no deposit found | Excluded |
| Loeb gift, $184.94 | Births up to 2026 in one ZIP code | Excluded, negligible nationally |
| Oklahoma, $250 | Any resident under 18, about 50,000 children, first come first served | Excluded: one state, rationed |
| Employer matches | Offered by some employers, usually $1,000 once; coverage by income is not measured | Separate scenario |
| Elon Musk's pledge of a further share each year | No published terms | Excluded |

Leaving out the SpaceX shares is a simplification for births in 2025 and 2026, not a finding: those shares have been deposited. The scenario "share gifts to claimed accounts" adds them.

## Benefits and aid

- **Supplemental Security Income:** the account is not counted before the year of the 18th birthday, and is a countable resource from 1 January of that year ([SSA POMS SI 01120.250](https://secure.ssa.gov/poms.nsf/lnx/0501120250)).
- **Federal student aid:** not reported as an asset from 2027–28 ([FSA Handbook](https://fsapartners.ed.gov/knowledge-center/fsa-handbook/2027-2028/application-and-verification-guide/ch2-filling-out-fafsa-form)).
- **SNAP, TANF, Medicaid:** no program guidance naming these accounts was found.

The model ignores these interactions. They matter for what the money is worth after 18, more so for lower-income families.

## What could still change

Final rules on the $1,000 (Treasury aimed for early January 2027), whether trustees may charge fees, the choice of further index funds, and sign-up through hospitals. Any of these could change who receives the deposit.
