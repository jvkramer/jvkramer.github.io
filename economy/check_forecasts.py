#!/usr/bin/env python3
"""Check a change to the forecast list in national.json before it is published.

Run:  python3 economy/check_forecasts.py        (compares with origin/main)
Prints what changed and "OK", or stops with the reason. Used by the scheduled task that
reads the reports of the six forecasters without a data service. Standard library only.
"""
import datetime as dt, json, os, subprocess, sys
from urllib.parse import urlparse

FILE = "economy/national.json"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Each forecaster's numbers may only come from its own site
SITES = {"The government": ("svmn.dk", "oem.dk", "fm.dk", "regeringen.dk"), "Danmarks Nationalbank": ("nationalbanken.dk",),
         "Danish Economic Councils": ("dors.dk",), "Danske Bank": ("danskebank.com", "danskebank.fi", "danskebank.dk"),
         "SEB": ("sebgroup.com", "seb.dk"), "Nordea": ("nordea.com", "nordeamarkets.com")}

def stop(why): sys.exit("STOP: " + why)

def check(old, new, today):
    if {k: v for k, v in old.items() if k != "forecasts"} != {k: v for k, v in new.items() if k != "forecasts"}: stop("something besides the forecasts changed")
    was, now = ({r["en"]: r for r in x["forecasts"]} for x in (old, new))
    if list(was) != list(now) and sorted(was) != sorted(now) or len(now) != len(new["forecasts"]): stop("a forecaster was added, removed or renamed")
    changed = []
    for name, r in now.items():
        o = was[name]
        if r == o: continue
        if "auto" in o or "auto" in r: stop(f"{name} is filled in by update.py")
        if r.keys() != o.keys() or r["da"] != o["da"]: stop(f"{name}: fields changed")
        month = f"{today:%Y-%m}"
        if not o["date"] < r["date"] <= month: stop(f"{name}: date {r['date']} must be after {o['date']} and not after {month}")
        site = urlparse(r["url"])
        if site.scheme != "https" or not any(site.hostname == s or site.hostname.endswith("." + s) for s in SITES[name]): stop(f"{name}: {r['url']} is not its own site")
        if r["gdp"].keys() != r["prices"].keys() or len(r["gdp"]) < 2 or r["date"][:4] not in r["gdp"]: stop(f"{name}: years do not fit")
        for k in ("gdp", "prices"):
            for y, v in r[k].items():
                if not isinstance(v, (int, float)) or round(v, 1) != v or abs(v) > 10: stop(f"{name}: {k} {y} is {v}")
                if y in o[k] and abs(v - o[k][y]) > 2: stop(f"{name}: {k} {y} moved from {o[k][y]} to {v}; a person should look")
        changed.append(r)
    if not changed: stop("nothing changed")
    for r in changed:
        o = was[r["en"]]; print(f"{r['en']}, {r['date']} (before: {o['date']})  {r['url']}")
        for k, t in (("gdp", "GDP growth"), ("prices", "Inflation")):
            print(f"  {t}: " + ", ".join(f"{y} {v}" + (f" (was {o[k][y]})" if y in o[k] else "") for y, v in r[k].items()))
    print("OK")

if __name__ == "__main__":
    before = subprocess.run(["git", "show", "origin/main:" + FILE], cwd=ROOT, capture_output=True, text=True, check=True, encoding="utf-8").stdout
    with open(os.path.join(ROOT, FILE), encoding="utf-8") as f: check(json.loads(before), json.load(f), dt.date.today())
