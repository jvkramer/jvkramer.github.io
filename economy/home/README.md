# Fetch Danish data from a home computer

StatBank does not answer GitHub's servers, so its numbers have to be fetched from
an ordinary connection: a home computer now, a Raspberry Pi later.

    python3 fetch_danish_data.py            everything on the list
    python3 fetch_danish_data.py --new      only tables updated since the last run
    python3 fetch_danish_data.py AUS07      only the tables named

Python 3.8 or later, no packages, no key. The script writes `danish_data/` and
`danish_data.zip` next to itself. Git keeps the folder, except the Finans Danmark
files (`FD`), whose republishing terms are not settled, and ignores the zip. `report.txt` inside lists what
worked and what did not.

It covers Danmarks Nationalbank, Statistics Denmark and Finans Danmark (tables that
start with `FD_`, where 0 and `..` mean too few sales).

Not run against the live service yet: tested on a stand-in that uses the real
descriptions of nine tables. Sending the results on to the site is not built yet.
