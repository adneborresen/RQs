# Sources

Everything was opened on 21 December 2026 unless noted. Keys such as [S4] are the ones used in `config.yaml`. Studies behind the assumptions are linked in [EVIDENCE.md](EVIDENCE.md); the law is in [RULES.md](RULES.md).

## Numbers used by the model

| Key | Used for | Source | Date |
|---|---|---|---|
| S1 | Deposit, dates, limits, investment rule | [IRS Notice 2025-68, Bulletin 2025-52](https://www.irs.gov/irb/2025-52_IRB); [T.D. 10056, Bulletin 2026-44](https://www.irs.gov/irb/2026-44_irb); [REG-117002-25, 91 FR 11203](https://www.govinfo.gov/content/pkg/FR-2026-03-09/html/2026-04534.htm) | December 2025; 30 September 2026; 9 March 2026 |
| S3 | Early sign-ups by income: Forms 4547 and eligible children, all ages | [T.D. 10056, 91 FR 61705, Table 1](https://www.federalregister.gov/documents/2026/09/30/2026-20026/trump-accounts) | Forms processed before 30 July 2026 |
| S4 | Savings earmarked for children by parental income; stock share of 529 plans by child age | [Survey of Consumer Finances](https://www.federalreserve.gov/econres/scfindex.htm), public files | 2016, 2019, 2022, 2025 |
| S5 | Children paid so far (outlays ÷ $1,000) | [Treasury Combined Statement, fiscal year 2026, p. 452](https://fiscaldata.treasury.gov/static-data/published-reports/combined-statements/cs2026/2026_cs-final.pdf); monthly figures from [USAspending, account 020-0966](https://www.usaspending.gov/federal_account/020-0966) | 30 June to 30 September 2026 |
| – | The same on 21 December 2026, "more than $2.4 billion"; a check, not used in the fit | White House statement reported by [KOMO News](https://komonews.com/news/nation-world/president-donald-trump-set-to-spotlight-trump-accounts-as-spacex-stock-reaches-kids-portfolios-elon-musk-young-americans-christmas-contributions-parent-guardian); original not found | 21 December 2026 |
| S6 | Births: 3,606,400 in 2025 | [CDC, *Births: Provisional Data for 2025*](https://www.cdc.gov/nchs/data/vsrr/vsrr043.pdf), VSRR 43 | April 2026 |
| S7 | Family and friends' money: $600 million, $1 billion from 3 million givers, $1.5 billion | [White House](https://www.whitehouse.gov/releases/2026/10/a-financial-stake-in-the-future-for-nearly-70-million-american-children-trump-accounts-made-it-possible/); [Treasury](https://trumpaccounts.gov/news/friends-and-family-contributions-cross-one-billion/); KOMO News as above | 7 October, 24 November, 21 December 2026 |
| S8 | Share gift: two shares at $151.77, claim by December 2028 | [SpaceX](https://ir.spacex.com/updates/releases-details/2026/SpaceX-Shares-Now-in-the-Hands-of-9-2-Million-American-Children-2026-uB7Rhg_vGQ/default.aspx); closing price from stockanalysis.com and Forbes | 21 December 2026 |
| S9 | Typical employer match: $1,000 once | [Treasury release](https://home.treasury.gov/news/press-releases/sb0602) and employers' own pages; no source measures coverage | August 2026 |
| S10 | Slope of employer money by pay: access to dependent-care accounts, 20/40/50/68% by wage quarter | [BLS, National Compensation Survey](https://www.bls.gov/ebs/), private industry, March 2026 workbook | 25 September 2026 |
| S11 | Displacement, Oklahoma trial | [RTI, *SEED for Oklahoma Kids: The Impact Evaluation*](https://www.rti.org/sites/default/files/resources/seed_ok_impact_eval_rpt.pdf), chapter 6. The address in the assignment returned an error, so this copy on RTI's site was used | February 2014 |
| S12 | Displacement, Michigan trial | [Engelhardt and others, National Tax Association *Proceedings*](https://www.ntanet.org/wp-content/uploads/proceedings/2012/006-engelhardt-educational-saving-incentives-2012-nta-proceedings.pdf); [RTI report](https://www.rti.org/sites/default/files/resources/mi_seed_report.pdf) | 2012; November 2009 |
| S13 | Default fund cost, 0.02% | [State Street fact sheet](https://www.ssga.com/us/en/intermediary/library-content/products/factsheets/etfs/us/factsheet-us-en-spym.pdf); choice of fund in [Treasury release](https://home.treasury.gov/news/press-releases/sb0551) | 30 September 2026; 1 July 2026 |
| S14 | Average 529 cost, 0.43%; target stock share by age | [Morningstar, *2026 529 Landscape*](https://assets.contentstack.io/v3/assets/blt9415ea4cc4157833/blt765bd1ac7b18722f/6a18a5e6c66ad19a61426307/2026_529_Landscape.pdf) | May 2026 |
| S15 | Family money in UK Child Trust Funds by income | [HMRC, *Detailed Distributional Analysis*, Table 2](https://assets.publishing.service.gov.uk/government/uploads/system/uploads/attachment_data/file/255881/dda.pdf); withdrawn from publication in March 2022 | February 2013, tax year 2011–12 |
| S16 | Family money beside Pennsylvania's automatic $100 accounts | [Keystone Scholars annual report, p. 14](https://www.pa529.com/keystone/pdf/2025-Keystone%20Scholars-Annual-Report.pdf) | Year to June 2025 |
| S17 | Actual stock share of 529 accounts by age | [Vanguard, *Saving and Investing in 529s*](https://nast.org/wp-content/uploads/investor-behavior-research-general-2.6.24.pdf), p. 12, read from a chart | End of 2022 |
| S18 | Parents' own money drawn in by a grant: $720 per $642, or $1.12 per $1, among low-income children in British Columbia followed to age 17 | [Arbour, Renée and Saltiel, IZA Discussion Paper 19113](https://docs.iza.org/dp19113.pdf) (working paper) | November 2026 |

`tests/test_config.py` recomputes the numbers that were derived by hand from S3, S7, S15 and S16.

## Data files

Downloaded on 21 December 2026. Addresses, sizes and SHA-256 checksums are in `data/raw_manifest.json`. The raw files (about 300 MB) are not in the repository; small extracts are, in `data/processed/`.

| Extract | Built from | By |
|---|---|---|
| `scf_families.csv.gz`: families with children, five imputations | SCF full public files and summary extracts, 2016–2025 | `build_scf.py` |
| `scf_baseline_errors.csv`: standard errors | The same, with 999 replicate weights, 2022 and 2025 | `build_scf_errors.py` |
| `sipp_children.csv.gz`: children with their own 529 balances | [Census SIPP](https://www.census.gov/programs-surveys/sipp.html), 2024 and 2025 | `build_sipp.py` |
| `market_monthly.csv`: real returns and inflation, July 1926 to October 2026 | [Kenneth French data library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) (US market and bills); FRED series [GS10](https://fred.stlouisfed.org/series/GS10), [LTGOVTBD](https://fred.stlouisfed.org/series/LTGOVTBD), [CPIAUCNS](https://fred.stlouisfed.org/series/CPIAUCNS) | `build_markets.py` |

- **SCF codebooks:** the public file merges 529, Coverdell and health savings accounts. The rule used to separate them is explained in [METHODS.md](METHODS.md#who-already-has-savings).
- **Bond returns** are computed from yields, because no free total-return series covers the whole period.
- **October 2025 inflation** was never published (government shutdown). It is interpolated between September and November.

## What the assignment's starting sources can and cannot show

| Source | Used for | Cannot show |
|---|---|---|
| IRS FAQ, questions 3–5 | Separate steps: account, claim, election | How many complete each step |
| Notice 2025-68 | Dates, limits, tax basis, growth period | Anything about behavior |
| T.D. 10056, Table 1 | Sign-up forms by income, all ages | Who receives the $1,000. It counts forms, not children, before automatic accounts began, for ages 0–17 |
| Survey of Consumer Finances | Education accounts and deposits titled to a child, by family income | Which child a household balance is for; custodial brokerage accounts; saving in the parents' own name meant for a child |
| SEED for Oklahoma Kids, chapter 6 | Whether an automatic $1,000 reduced other saving | Effects by income, effects after age 4, and total family wealth (too imprecise) |

## Searched for and not found

- Any count of $1,000 elections or payments by family income.
- Any count of Trump Accounts receiving family money, or of amounts, by income.
- Balances in custodial (UTMA/UGMA) accounts by parental income.
- Employer matches by workers' income.
- The Joint Committee on Taxation's yearly cost table (site refused access; secondary sources give $14.6 billion over ten years).

Web search was limited during part of the work, so a very recent source may have been missed. Some figures exist only behind paywalls (Wall Street Journal and Washington Post analyses, December 2026).
