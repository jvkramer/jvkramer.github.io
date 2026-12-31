# StatBank tables that exist but are not downloaded

A note for later, from StatBank's catalogue on 31 December 2026 (2,296 tables). Do not fetch
these until the page uses them. Look a table up at `https://www.statbank.dk/<table>`.

## Growth and spending

| Table | What | Period |
|---|---|---|
| `NKN3` | Households' income, spending and saving, quarterly | 1999Q1 to 2026Q3 |
| `NKSO2` | Saving and net lending of households, firms and the public sector, quarterly | 1999Q1 to 2026Q3 |
| `NKHI` | Investment by finer type, such as software and transport equipment | 1990Q1 to 2026Q3 |
| `NRBI10` | Investment by industry | 2000 to 2024 |
| `NKBP10` | Value added by industry | 1990Q1 to 2026Q3 |
| `NKHC021` | Household spending by purpose | 1990Q1 to 2026Q3 |

## Monthly indicators

| Table | What | Period |
|---|---|---|
| `IPOP21` | Industrial production, with and without pharma | 2021-01 to 2026-10 |
| `IPOO21` | Industrial turnover at home and abroad | 2021-01 to 2026-10 |
| `DETA212A` | Shop sales | 2015-01 to 2026-11 |
| `DNBSK1` | Card payments, daily | 2019-01 to 2026-12 |
| `FORV1` | Consumer confidence, Danish version | 1974-10 to 2026-12 |
| `ETILLID` | Business confidence by sector | 1998-01 to 2026-12 |
| `KBI04` | Capacity use in industry | 2015Q1 to 2026Q4 |
| `BIL5` | New cars | 1992-01 to 2026-11 |
| `KONK3` | Bankruptcies | 2009-01 to 2026-11 |
| `BBM` | Balance of payments. Very large: always name the values wanted | 2005-01 to 2026-10 |
| `VEJ22` | Road traffic by stretch, yearly only | 1988 to 2025 |

## Labour market

| Table | What | Period |
|---|---|---|
| `LSK15` | Vacancies adjusted for season. Check for the 2026 break described in README | 2010Q1 to 2026Q3 |
| `AKU101K` | Labour force survey | 2008Q1 to 2026Q3 |
| `SBLON10` | Wage index | 2016Q1 to 2026Q3 |

## Prices and housing

| Table | What | Period |
|---|---|---|
| `PRIS01` | Consumer prices | 2000-12 to 2026-11 |
| `PRIS4321` | Producer and import prices | 2005-01 to 2026-11 |
| `EJ56` | House prices | 1992Q1 to 2026Q2 |
| `TVANG1` | Forced sales | 1993-01 to 2026-11 |
| `BYGV80` | Building activity | 1998-01 to 2026-09 |

## Public finances

| Table | What | Period |
|---|---|---|
| `EDP6` | Gross public debt, quarterly | 2000Q1 to 2026Q3 |
| `OFF22` | Public financial assets and debt, quarterly: net debt | 1995Q1 to 2026Q3 |
| `OFF14` | Public finances by sector | 1993 to 2025 |

## Danmarks Nationalbank

| Table | What | Period |
|---|---|---|
| `DNRNUPI` | New bank loans | 2003-01 to 2026-10 |
| `DNRUIM` | Bank deposits | 2003-01 to 2026-10 |
| `DNUDPRIV` | Lending survey, households | 2008Q4 to 2026Q3 |
| `DNUDERHV` | Lending survey, firms | 2008Q4 to 2026Q3 |
| `DNVALM` | Exchange rates, monthly | 1970-01 to 2026-11 |

## Expectations Survey, Danmarks Nationalbank

Monthly from October 2024, in the bank's own StatBank (`https://api.statbank.dk/v1/s9/`).
The page uses the answers of all persons from `DNNFU1`, `DNNFU2`, `DNNFU3` and `DNNFU5`. Not used:

- `DNNFU4`: expected change in consumption, next 12 months and in 3 years
- `DNNFU2`: expected inflation in 3 years (`QINFLATION6`)
- `DNNFU3`: expected interest rate on a bank loan (`QRENTE2`)
- `DNNFU5`: felt change in local house prices, past 12 months (`QBOLIG3`)
- All five by age, sex, income and region (`DNPOPU`)

## Finans Danmark

Prices per square metre, homes for sale and mortgage lending are in Finans Danmark's own
bank, reached at `https://api.statbank.dk/v1/s20/`. Its terms for republishing are not
settled, so the page's repository must not hold a raw download.

## Not in StatBank

- Lorries across the Storebælt bridge, monthly: published by Sund & Bælt, not in StatBank.
- Danish government bond yields: `DNRENTM` stopped in 2012 and `DNRENTD` has only the
  official rates and DESTR, so the Danish yield curve is still kept by hand.
- A GDP indicator: no such table.
