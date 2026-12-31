# Fetch StatBank data from a home computer

StatBank does not answer GitHub's servers, so its numbers have to be fetched from
an ordinary connection: a home computer now, a Raspberry Pi later.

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
page still uses values read off the bank's charts.

Tested on a stand-in for StatBank built from a full download on 31 December 2026, except
`DNRNURI`: that download lacked the split by type of loan. Until the first real run the
page keeps the mortgage rates read from realkredit.ai.
