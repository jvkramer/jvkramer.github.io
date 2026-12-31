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

Add `--all` to fetch every table on the list again. Once a month is enough.

**It downloads only what the page uses**: 7 tables, about 1,800 numbers, 14 small
requests a second apart. When nothing changed it asks 7 short questions and stops.
Please keep it that way. Other useful tables are described in `TABLES.md`; add one to
the script only when the page needs it.

| Table | Used for |
|---|---|
| `NKN1` | GDP, spending, trade, and investment by type |
| `LSK14`, `LSK12` | Vacancies, private sector (see below) |
| `AUS07` | Registered unemployment |
| `LBESK104` | Employees |
| `DNRENTD` | Danmarks Nationalbank's deposit rate and the date it took effect |
| `DNRNURI` | Mortgage rates by type of loan |

The result is `../statbank.json`. If a table fails or its numbers clash with the stored
ones, the old numbers stay and the reason is printed.

**Vacancies.** From 2026 the total in `LSK14` also counts public workplaces, which lifts
the number of vacancies by half without any change in the economy. The script uses
`LSK14` up to 2025 and the private sector in `LSK12` after that.

**Not solved: the Expectations Survey** (`DNNFU1` to `DNNFU5`). These tables are not in
StatBank's own catalogue but in Danmarks Nationalbank's separate bank,
nationalbanken.statbank.dk. The address of that bank's API is not known yet, so the
page still uses values read off the bank's charts. The plain address
(`api.statbank.dk/v1/tableinfo/DNNFU2`) gives an error. Finans Danmark's tables sit under
a number, `/v1/s20/`, so these may too. `find_expectations.py` looks for it. Run it once, in
Denmark or on a Danish VPN; it asks for table descriptions only (about 50 small requests at
most) and stops when it finds them. Delete it once the address is known.

First full run against StatBank: 31 December 2026, all seven tables.
