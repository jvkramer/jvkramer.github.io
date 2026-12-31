# Fetch StatBank data from a home computer

StatBank seems to answer only connections in Denmark, so its numbers have to be fetched
from there: a computer in Denmark or on a Danish VPN now, a Raspberry Pi later.

Tested on 31 December 2026: no answer to GitHub's machines in three American regions, by
three different systems, nor to a connection in Portugal. The same PC got through at once
on a Danish VPN. The whole of dst.dk is closed to GitHub, not only the API, so the script
is not the cause. Statistics Denmark has not confirmed the limit.

    git pull
    python fetch_danish_data.py            only tables that changed since the last run
    git add ../statbank.json
    git commit -m "Economy: refresh StatBank data"
    git push

Add `--all` to fetch every table on the list again. Run it on the morning new figures come out (08:00
Danish time) if the page should be current the same day: unemployment, inflation and GDP matter most.

**It downloads only what the page uses**: 15 tables, about 2,500 numbers, 30 small
requests a second apart. When nothing changed it asks 15 short questions and stops.
Please keep it that way. Other useful tables are described in `TABLES.md`; add one to
the script only when the page needs it.

| Table | Used for |
|---|---|
| `NKN1` | GDP, spending, trade, and investment by type |
| `NKN3` | Households' disposable income, after inflation. The page divides by the population |
| `PRIS07` | Inflation, the EU-harmonised index |
| `FORV1` | Consumer confidence, Statistics Denmark's own index |
| `EDP6` | Gross public debt |
| `OFF22` | What the public sector owns and owes: net debt |
| `AUS07` | Registered unemployment |
| `LBESK104` | Employees, and the change from month to month |
| `LBESK103` | Employees by industry: the two largest gains and losses |
| `DNRENTD` | Danmarks Nationalbank's deposit rate and the date it took effect |
| `DNRNURI` | Mortgage rates by type of loan |
| `DNNFU1` | Households' expected change in own income |
| `DNNFU2` | Felt and expected inflation |
| `DNNFU3` | Interest rate households expect on savings |
| `DNNFU5` | Expected change in local house prices |

The result is `../statbank.json`. If a table fails or its numbers clash with the stored
ones, the old numbers stay and the reason is printed.

**Growth without pharma** needs an Excel file that is not in StatBank: "Særudtræk af tal for
medicinalindustrien i dansk økonomi", linked from https://www.dst.dk/da/Statistik/emner/oekonomi/nationalregnskab.
It is updated with every GDP release. Save it in the Downloads folder before running the script,
which picks the newest one by the date in the file name. Without a new file the old numbers stay
and the script says so. The file itself is not committed.

**Public debt.** StatBank gives kroner. The script divides by GDP over four quarters from `NKN1`, as
Eurostat does. The first time a series replaces Eurostat's copy it has to match it.

**The Expectations Survey** is not in StatBank's own catalogue but in Danmarks
Nationalbank's separate bank, nationalbanken.statbank.dk. The API serves it under
`https://api.statbank.dk/v1/s9/` (found on 31 December 2026 by asking for `DNNFU2` under one
number after another). The first run, the same day, matched the values that had been read off
the bank's charts exactly, month by month.

First full run against StatBank: 31 December 2026, all seven tables it then had.
