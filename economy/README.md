# Danish Economy Pulse

One page of charts on the Danish economy, next to the euro area. Static files, no build step.

| File | What it does |
|---|---|
| `index.html` | The page: layout, chart code, wording rules |
| `data.json` | Chart series, written by `update.py` |
| `national.json` | Figures kept by hand |
| `update.py` | Downloads fresh series (Python 3.9+, no packages) |
| `home/` | Script that fetches StatBank data from a home computer |
| `nowcast/` | GDP nowcast model and its test. Not used on the page |

Live at https://jvkramer.github.io/economy/. The workflow
`.github/workflows/economy-data.yml` runs `update.py` on weekdays and commits
`data.json` when something changed. It can also be started by hand under
Actions > Economy data > Run workflow.

To view the page locally, run `python3 -m http.server` in this folder and open http://localhost:8000.

## StatBank

StatBank Denmark often does not answer cloud servers, so the refresh waits up to
90 seconds per request and gives up after three connections that never open. The
stored numbers are then kept. If the workflow log shows warnings for these tables
every day, run `python3 update.py` on your own computer about once a month and
commit `data.json`.

The plan is to move the Danish series to StatBank, fetched from home with
`home/fetch_danish_data.py`, and to keep Eurostat for the euro area. Danish
definitions then lead for inflation, wages and house prices, as they already do for
unemployment. If StatBank numbers are late, keep the last ones with their date. Do
not fall back to Eurostat, because the definition would change unnoticed.

| Table | Used for |
|---|---|
| `DNRNURI` | Mortgage rates |
| `DNRENTM` | Meant for the yield curve, but it stopped carrying bond yields in 2012. To be replaced by the daily table `DNRENTD`; until then the Danish curve is kept by hand |
| `DNNFU1`, `DNNFU2`, `DNNFU5` | Danmarks Nationalbank's Expectations Survey |

A new series replaces the stored one only if the two agree where they
overlap. If a series fails, the old values stay and the log gives the reason. The selections are in `STATBANK` and `CURVE` in `update.py`.

## Kept by hand in `national.json`

- Registered unemployment and employees
- Policy rates and Danish bond yields
- Euro area mortgage rates and expected inflation (ECB), and the short Danish mortgage rate
- Flat and house prices per square metre (Finans Danmark, BM010)
- Survey answers by region and age, and the release calendar

The page prints a date with each figure, so an old number is visible as old.

`gdp_revision` replaces Eurostat's latest Danish GDP growth only while Eurostat
still shows the earlier estimate. It switches itself off after that.

## One number per topic

Each topic uses a single definition across the whole page, so figures never
disagree at first glance. Keep it that way when adding charts:

- Growth: GDP, never value added. Growth without pharma is GDP minus pharma's value added.
- Prices: the EU-harmonised index, not the national one.
- Unemployment: the Danish registered rate (AUS07). The EU survey rate appears only under Sources and method.
- What drove GDP: contributions, with the last row making them add up.

## Sources and credit

Eurostat. Statistics Denmark and Danmarks Nationalbank (CC BY 4.0, credit required).
Mortgage rate history via realkredit.ai (CC BY 4.0). Finans Danmark: check its
terms before republishing the square-metre prices. ECB.
