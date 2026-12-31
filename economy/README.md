# Rugbrødsøkonomien (The Rye Bread Economy)

One page of charts on the Danish economy, next to the euro area, in Danish (default) and
English. Static files, no build step.

| File | What it does |
|---|---|
| `index.html` | The page: layout, chart code, wording rules |
| `data.json` | Eurostat, ECB and IMF series and three forecasts, written by `update.py` |
| `statbank.json` | Danish series, written by `home/fetch_danish_data.py` |
| `national.json` | Figures kept by hand |
| `update.py` | Downloads fresh series and the IMF, OECD and Commission forecasts (Python 3.9+, no packages) |
| `check_forecasts.py` | Checks a change to the other six forecasts before it is published |
| `home/` | Script that fetches StatBank data from a home computer, and a note of what else exists there |
| `nowcast/` | GDP nowcast model and its test. Not used on the page |

Live at https://jvkramer.github.io/economy/. The workflow
`.github/workflows/economy-data.yml` runs `update.py` on weekdays and commits
`data.json` when something changed. It can also be started by hand under
Actions > Economy data > Run workflow.

To view the page locally, run `python3 -m http.server` in this folder and open http://localhost:8000.

## Two languages

Danish is the default. The DK/EN switch is at the top, the browser remembers the choice, and
`?lang=en` or `?lang=da` in the address opens one of them directly.

Every text in `index.html` holds both languages side by side, so change them together:

- In the script: `T('English', 'Dansk')`.
- In the markup: `<span lang="da">Dansk</span><span lang="en">English</span>`.

Danish style: decimal comma, a hard space before % (`U` in the script), the comma before
subordinate clauses, and Statistics Denmark's terms (bruttoledighed, ledige stillinger,
privatforbrug, faste bruttoinvesteringer). Dates in `national.json` are codes such as
`2026-10`, `2026-Q3` or `2026-12-23`; the page writes them out. Copied tables use semicolons
and decimal commas in Danish, so Danish Excel reads them.

## Layout

Charts and tables in a row share four lines: heading, chart, source, numbers. A new item
needs its heading and small print in one block (`figcaption` or `.cap`), or it breaks the line.

Each section starts with a dark line and a dark heading. Red is kept for Denmark and the header.

Chart colours always come in the same order: red, blue, gold, grey. The first or main series is red.
The euro area is always grey, so grey is otherwise used only for a fourth series. The label at the end
of a line has the line's colour (gold text is a darker gold, `--goldt`, so it can be read).
The comparison with the IMF's forecast is a pair of bars per year, up or down from zero.

Two charts show growth since 2019 with different end dates, so their headings state the end date.

Headings name the measure ("House prices") or ask a question. They do not state the finding: the
numbers do that.

## StatBank

StatBank Denmark does not answer GitHub's servers, so the workflow does not ask it. Run
`home/fetch_danish_data.py` in Denmark or on a Danish VPN when new figures come out and commit
`statbank.json`; `home/README.md` has the steps. It downloads only what the page uses.

Where both files hold a series, the page shows StatBank's, unless Eurostat already has a
newer quarter. So GDP and its parts follow Statistics Denmark's latest revision, and a
missed home run never holds the page back.

If StatBank numbers are late, keep the last ones with their date. Do not fall back to
Eurostat where the definition differs, because it would change unnoticed.

## Release days

Statistics Denmark publishes at 08:00, Eurostat often days earlier or later. So Denmark and the euro
area can have different latest periods. Never set the last numbers side by side without checking:
`same(a,b)` in the page finds the euro area's number for Denmark's latest period, and `when(a,b)` prints
both periods if they differ. A chart may run a month longer for one of them.

Danish inflation (`hicp`) comes from `PRIS07`, the EU-harmonised index, the same morning as the national
one. Core inflation, services, food and energy come from Eurostat about a week later, so they can be a
month behind the total. The table of price groups waits until it has all of them. Consumer confidence is Statistics Denmark's own
(`confidence_dst`), which is several points lower than the EU's version, so do not mix the two.

## Dropping or adding a series

Browsers keep the page for ten minutes, so for a short while an old page can meet new data. When the
page stops using a series, leave it in `data.json` for a day before removing it from `update.py`. A
missing series should hide its own chart or box, not the section around it.

## As usual, as expected, and the forecasts

As usual: `update.py` builds the two indexes (`INDEX` lists the 12 readings). The method follows
Econvitals' composite indicators, which are in the public domain.

As expected: the page takes the outcome for each year (GDP growth and `hicp_year`, both Eurostat)
minus the IMF's forecast from October the year before, in percentage points. Always compare a
forecast with an outcome here, never with another forecast. A new year appears when Eurostat has it:
inflation in January or February, growth a little later. How the IMF has changed its forecast for the current year is
said in words above the forecast tables.

The IMF publishes in April and October,
and the workflow picks up a new round by itself. Older rounds are kept under `imf` in
`data.json` (this year and next, growth then inflation), so do not delete them. October 2011 is
missing.

The forecast list has nine rows in `national.json` under `forecasts`. Rows marked `auto` (IMF,
OECD, European Commission) get their numbers from `update.py`. The other six publish reports, not
data. Copy numbers only from the institution's own publication, and check that the table is
Denmark's: the banks' reports cover all the Nordic countries, and Danske Bank's table is a
picture. Then run `python3 economy/check_forecasts.py`, which compares with `origin/main` and
stops at anything odd.

The page sorts the rows, moves the years forward each March, shows a year when at least half of
the forecasters cover it, and leaves out forecasts more than a year old.

## Charts that can hide

Household saving, saving by sector, the current account and the public balance stay hidden while
their series are missing from `data.json`. The workflow log says why a series is missing ("not available yet").

## Kept by hand in `national.json`

- Danish bond yields
- Forecasts from six of the nine institutions
- Flat and house prices per square metre (Finans Danmark, BM010)
- The release calendar

The Danish yield curve (`slope_dk`) is also kept by hand, in `data.json`.

The page prints a date with each figure, so an old number is visible as old.

## One number per topic

Each topic uses a single definition across the whole page, so figures never
disagree at first glance. Keep it that way when adding charts:

- Growth: GDP, never value added. Growth without pharma (`rest_2019`) is GDP minus pharma's value added, by quarter.
  Pharma comes from Statistics Denmark's Excel extract, which the home script reads (see `home/README.md`).
- GDP since 2019: always percent above the 2019 average, by quarter, so the key figures, the question about pharma
  and both charts show the same number.
- Other measures of growth: GDP comes first and is the same number as everywhere else. The GDP price index is left out on purpose: in Denmark it mostly follows export prices and would disagree with inflation.
- Prices: the EU-harmonised index, not the national one.
- Unemployment: the Danish registered rate (AUS07). The EU survey rate appears only under Sources and method.
- Vacancies: per unemployed person (`tight_dk`, `tight_ea`), worked out in `update.py` (`tightness`) the same way
  for both: business economy, harmonised unemployed. Do not set it beside a number based on the registered
  unemployed, who are less than half as many.
- Investment by type: percent of GDP over four quarters, because single patent purchases swing a quarter.
- Everything about investment is over GDP. Do not mix in shares of investment or growth rates: the
  parts then no longer add up to the investment line in "What drove GDP".
- Current account, public balance and saving by sector: the latest four quarters added up, percent of GDP in
  the same quarters (`four_quarters` in `update.py`). The public balance comes from the sector accounts, because
  Eurostat's quarterly table on public finances has no Danish numbers for 2024 and 2025.
- What drove GDP: contributions, with the last row making them add up.

## Free to reuse

The numbers, calculations and charts are free to copy, share and adapt, also commercially,
with credit: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This covers the page
and the files `data.json`, `statbank.json` and `national.json`. Credit the original source and
Rugbrødsøkonomien (The Rye Bread Economy), https://jvkramer.github.io/economy/.
The code has no licence.

The original figures follow their publishers' terms. All of them ask for credit:

- Statistics Denmark: free, also commercially, as CC BY 4.0.
- Eurostat: CC BY 4.0. Say so if you changed the figures.
- ECB: free if the source is quoted and the figures are not changed.
- Danmarks Nationalbank: name it as the source.
- Finans Danmark: its other housing statistics are free to use with a clear source. Not
  confirmed for the square-metre prices (Boligmarkedsstatistikken).
