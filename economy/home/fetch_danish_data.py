#!/usr/bin/env python3
"""Download Danmarks Nationalbank, Statistics Denmark and Finans Danmark data.
All three are served by the same open API, api.statbank.dk.

    python3 fetch_danish_data.py            everything on the list
    python3 fetch_danish_data.py --new      only tables updated since the last run
    python3 fetch_danish_data.py AUS07 ...  only these tables

Needs Python 3.8+ and nothing else. Writes to a folder "danish_data" next to this
file and packs it into danish_data.zip. No login or key is needed, nothing on the
computer is changed outside that folder, and nothing is uploaded.
Sources to cite: Danmarks Nationalbank; Statistics Denmark, StatBank; Finans Danmark
(tables that start with FD_). In Finans Danmark's tables 0 and .. mean "too few sales".
"""
import csv, datetime as dt, io, json, os, re, socket, ssl, sys, time, urllib.error, urllib.request, zipfile

API = "https://api.statbank.dk/v1/"
HOSTED = {"FD_": "s20/"}      # Finans Danmark's own StatBank lives under this address
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "danish_data")
MAX_CELLS = 300_000          # per table; larger tables are narrowed automatically
PAUSE = 0.7                  # seconds between requests, to be a polite guest

NATIONAL = r"^(all denmark|denmark|whole|total)|^00$"

# (what for, table ids to try, words in the title if none of the ids exists, values to keep, first year)
# "Values to keep" maps words in a variable's name or code to words in its values.
WANT = [
  # --- Danmarks Nationalbank ---
  ("Expectations: income",        ["DNNFU1"], None, {}, 2024),
  ("Expectations: inflation",     ["DNNFU2"], None, {}, 2024),
  ("Expectations: interest",      ["DNNFU3"], None, {}, 2024),
  ("Expectations: consumption",   ["DNNFU4"], None, {}, 2024),
  ("Expectations: house prices",  ["DNNFU5"], None, {}, 2024),
  ("Interest rates, monthly",     ["DNRENTM"], None, {}, 1995),
  # The monthly table stopped carrying bond yields in 2012, so the yield curve needs the daily one.
  ("Interest rates, daily",       ["DNRENTD"], None, {"item|instrument": r"bond|yield|official|deposit|swap"}, 2012),
  ("Exchange rates, monthly",     ["DNVALM"], None, {"currenc|valuta": r"USD|EUR|SEK|NOK|GBP|effective|^EFF"}, 1995),
  ("Exchange rates, daily",       ["DNVALD"], None, {"currenc|valuta": r"USD|EUR|SEK|NOK|GBP|effective|^EFF"}, 2025),
  ("New mortgage loans, rates",   ["DNRNURI"], None, {"sector|indsek": r"1400|household"}, 2003),
  ("Mortgage loans outstanding",  ["DNRUURI"], None, {"sector|indsek": r"1400|household"}, 2003),
  ("New bank loans, rates",       ["DNRNUM", "DNRNUPI"], None, {"sector|indsek": r"1400|household|1100|non-financial"}, 2003),
  ("Bank deposits, rates",        ["DNRUIM", "DNRNIM"], None, {"sector|indsek": r"1400|household"}, 2003),
  ("Card payments",               ["DNBSK1"], r"transactions.*cards", {}, 2003),
  ("Lending survey",              [], r"lending survey", {}, 2008),
  # --- Labour market ---
  ("Unemployment, adjusted",      ["AUS07", "AUS09", "AUS08"], r"unemployed.*seasonally adjusted", {}, 2000),
  ("Employees, monthly",          ["LBESK104", "LBESK02", "LBESK03"], r"employees.*seasonally adjusted", {}, 2008),
  ("Labour force survey",         ["AKU111K", "AKU121K", "AKU101K"], r"labour force.*seasonally adjusted", {}, 2008),
  ("Wage index",                  ["SBLON1", "ILON12", "ILON15"], r"index of average earnings|wage index", {}, 2005),
  ("Job adverts and vacancies",   ["LSK01", "LSK02"], r"job vacanc", {}, 2010),
  # --- Growth ---
  ("Quarterly GDP and spending",  ["NKN1", "NKHO2", "NKH1"], r"^(demand and supply|key figures).*(quarter|seasonal)", {}, 1995),
  ("Quarterly value added",       ["NKBP10", "NKB10", "NKBB10"], r"gross value added.*(quarter|seasonal)|production.*generation of income.*quarter", {}, 1995),
  ("Growth without pharma",       [], r"pharma|medicin", {}, 1995),
  ("GDP indicator",               [], r"gdp[- ]indicator|flash", {}, 2010),
  # --- Monthly indicators, for the GDP nowcast ---
  ("Industrial production",       ["IPOP21", "IPOP2015", "IPOP2021"], r"production index|index of production", {}, 2000),
  ("Industrial turnover",         [], r"industr.*turnover|turnover.*industr", {}, 2000),
  ("Retail trade index",          ["DETA212", "DETA152", "DETA21"], r"retail (trade|sales).*index|index.*retail", {}, 2000),
  ("Consumer confidence",         ["FORV1"], r"consumer (confidence|expectations)", {}, 1995),
  ("Business confidence",         ["KBS2", "KBI2", "KBYG33", "KBD2"], r"(confidence|sentiment) indicator", {}, 1998),
  ("Goods trade, monthly",        ["UHM1", "UHMB", "SMDB"], r"(imports|exports).*seasonally adjusted|balance of trade", {}, 2000),
  ("Balance of payments",         ["BBM", "BB1"], r"balance of payments.*(month|seasonal)", {}, 2005),
  ("New car registrations",       ["BIL53", "BIL51", "BIL5"], r"new registrations.*(vehicles|cars)", {}, 2000),
  ("Bankruptcies",                ["KONK4", "KONK3", "KONK9"], r"bankruptcies.*seasonal|declared bankruptcies", {}, 2000),
  ("Hotel nights",                ["TURIST"], r"nights spent.*(month|period)", {}, 2000),
  ("Building activity",           ["BYGV80", "BYGV05B"], r"construction.*seasonally adjusted|building.*seasonally adjusted", {}, 2000),
  # --- Prices and housing ---
  ("Consumer price index",        ["PRIS01", "PRIS111", "PRIS113"], r"^consumer price index", {"unit|enhed": r"^index"}, 2000),
  ("Producer prices",             ["PRIS4321", "PRIS1521", "PRIS4315"], r"producer price index", {}, 2000),
  ("House price index",           ["EJ56", "EJ55", "EJ67"], r"price index.*(sales of property|property)", {}, 1995),
  ("Forced sales",                ["TVANG1"], r"forced sales", {}, 1993),
  # --- Finans Danmark: housing market and mortgage lending ---
  ("Prices per square metre",     ["FD_BM010"], None, {}, 1992),
  ("Homes sold",                  ["FD_BM020"], None, {}, 2004),
  ("Days on the market, sold",    ["FD_BM030"], None, {}, 2004),
  ("Homes for sale, monthly",     ["FD_UDB010"], None, {}, 2004),
  ("Asking prices, monthly",      ["FD_UDB020"], None, {}, 2004),
  ("Days on the market, monthly", ["FD_UDB030"], None, {}, 2004),
  ("Mortgage lending",            ["FD_UL10"], None, {"area|omr": NATIONAL}, 1995),
  ("Interest-only mortgages",     ["FD_UL30"], None, {"area|omr": NATIONAL}, 2003),
  ("Mortgage loan offers",        ["FD_LT10"], None, {"area|omr": NATIONAL}, 1995),
  ("Arrears and repossessions",   ["FD_ROE1"], None, {"area|omr": NATIONAL}, 1995),
]
TOTAL = r"^(total|all\b|whole|denmark|entire|in all)"

log_lines = []
def log(text=""):
    print(text, flush=True); log_lines.append(text)

def call(path, body=None, tries=3):
    """GET, or POST when there is a body. Retries when the server is busy."""
    data = json.dumps(body).encode() if body is not None else None
    for n in range(tries):
        time.sleep(PAUSE)
        req = urllib.request.Request(API + path, data, {"Content-Type": "application/json", "User-Agent": "fetch_danish_data.py (personal research)"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read().decode("utf-8-sig")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and n < tries - 1:
                time.sleep(10 * (n + 1)); continue
            raise RuntimeError(f"HTTP {e.code}: {e.read(400).decode('utf-8', 'replace').strip()}")
        except (urllib.error.URLError, socket.timeout, ConnectionError) as e:
            if isinstance(getattr(e, "reason", None), ssl.SSLCertVerificationError):
                raise RuntimeError("Certificate check failed. On a Mac, run 'Install Certificates.command' in the Python folder under Applications, then try again.")
            if n == tries - 1: raise RuntimeError(f"No answer: {getattr(e, 'reason', e)}")
            time.sleep(5 * (n + 1))

def where(key):
    """Split a table name into the address it is served from and its id there."""
    for mark, folder in HOSTED.items():
        if key.startswith(mark): return folder, key[len(mark):]
    return "", key

def has(pattern, *texts):
    return any(re.search(pattern, t or "", re.I) for t in texts)

def plan(info, keep, since):
    """Choose values for each variable, then narrow the table until it is small enough."""
    pick, optional = {}, {}
    for v in info["variables"]:
        vals = v["values"]
        if v.get("time"):
            years = [x["id"] for x in vals if re.match(r"\d{4}", x["id"]) and int(x["id"][:4]) >= since]
            pick[v["id"]] = years or [x["id"] for x in vals][-120:]; tid = v["id"]; continue
        for name, pat in keep.items():
            if has(name, v["id"], v["text"]):
                sel = [x["id"] for x in vals if has(pat, x["id"], x["text"])]
                if sel: vals = [x for x in vals if x["id"] in sel]
        pick[v["id"]] = [x["id"] for x in vals]
        if len(vals) > 1:
            optional[v["id"]] = [x["id"] for x in vals if has(TOTAL, x["text"])][:1] or (None if v.get("elimination") else False)
    def cells():
        n = 1
        for s in pick.values(): n *= max(1, len(s))
        return n
    notes = []
    while cells() > MAX_CELLS:
        if int(pick[tid][0][:4]) < 2010:
            pick[tid] = [p for p in pick[tid] if int(p[:4]) >= 2010] or pick[tid][-120:]; notes.append("from 2010"); continue
        big = max((k for k, v in optional.items() if v is not False), key=lambda k: len(pick.get(k, [])), default=None)
        if big is None:                           # nothing left to drop: keep the most recent periods
            fit = MAX_CELLS * len(pick[tid]) // cells()
            if fit < 12: raise RuntimeError(f"too large ({cells():,} cells)")
            pick[tid] = pick[tid][-fit:]; notes.append(f"from {pick[tid][0]}"); break
        total = optional.pop(big)
        if total: pick[big] = total
        else: del pick[big]                       # left out: StatBank then returns the total
        notes.append(f"{big}: total only")
    return pick, cells(), notes

def fetch(table, keep, since):
    folder, name = where(table)
    info = json.loads(call(f"{folder}tableinfo/{name}?lang=en"))
    write(f"meta/{table}.json", json.dumps(info, ensure_ascii=False, indent=1))
    pick, n, notes = plan(info, keep, since)
    text = call(folder + "data", {"table": name, "format": "CSV", "lang": "en", "valuePresentation": "Code",
                         "variables": [{"code": k, "values": v} for k, v in pick.items()]})
    rows = list(csv.reader(io.StringIO(text), delimiter=";"))
    if len(rows) < 2: raise RuntimeError("no rows came back: " + text[:200])
    write(f"data/{table}.csv", text)
    return info, len(rows) - 1, notes

def write(name, text):
    path = os.path.join(OUT, *name.split("/")); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f: f.write(text)

def main():
    args = sys.argv[1:]; only_new = "--new" in args; chosen = [a.upper() for a in args if not a.startswith("-")]
    os.makedirs(OUT, exist_ok=True)
    state_file = os.path.join(OUT, "state.json")
    state = json.load(open(state_file)) if os.path.exists(state_file) else {}
    log(f"Danish data, {dt.datetime.now():%Y-%m-%d %H:%M}, Python {sys.version.split()[0]} on {sys.platform}")
    try:
        cat = json.loads(call("tables?lang=en&format=JSON"))
    except RuntimeError as e:
        log(f"Could not reach StatBank. {e}"); return finish(1)
    write("catalogue.json", json.dumps(cat, ensure_ascii=False))
    by_id = {t["id"].upper(): t for t in cat}
    log(f"StatBank answers: {len(cat)} tables, {sum(i.startswith('DN') for i in by_id)} from Danmarks Nationalbank")
    for mark, folder in HOSTED.items():
        try:
            hosted = json.loads(call(folder + "tables?lang=en&format=JSON"))
            write(f"catalogue_{mark.strip('_')}.json", json.dumps(hosted, ensure_ascii=False))
            by_id.update({mark + t["id"].upper(): t for t in hosted})
            log(f"Finans Danmark answers: {len(hosted)} tables")
        except (RuntimeError, ValueError) as e:
            log(f"  !!  Finans Danmark's tables could not be listed: {e}")
    log()

    jobs = []
    if chosen:                                      # BM010 works as well as FD_BM010
        jobs = [("Asked for", next((m + c for m in HOSTED if c not in by_id and m + c in by_id), c), {}, 1990) for c in chosen]
    else:
        for label, ids, title, keep, since in WANT:
            found = [i for i in ids if i in by_id]
            if not found and title:
                hits = [t for t in cat if t.get("active", True) and has(title, t["text"])]
                hits.sort(key=lambda t: str(t.get("updated")), reverse=True); found = [t["id"].upper() for t in hits[:4]]
            if not found: log(f"  --  {label}: no such table (tried {', '.join(ids) or 'title search'})")
            jobs += [(label, i, keep, since) for i in found]
    good = bad = same = 0; done = set()
    for label, table, keep, since in jobs:
        if table in done: continue
        done.add(table); stamp = str(by_id.get(table, {}).get("updated"))
        have = os.path.exists(os.path.join(OUT, "data", table + ".csv"))
        if only_new and have and state.get(table) == stamp: same += 1; continue
        try:
            info, n, notes = fetch(table, keep, since); state[table] = stamp; good += 1
            log(f"  ok  {table:9} {n:>7,} rows  {label}: {info['text'][:70]}" + (f"  [{'; '.join(notes)}]" if notes else ""))
        except Exception as e:
            bad += 1; log(f"  !!  {table:9} {label}: {e}")
    if not chosen:                                  # descriptions of the other tables from both, for later
        for i in sorted(by_id):
            if i.startswith(("DN", *HOSTED)) and not os.path.exists(os.path.join(OUT, "meta", i + ".json")):
                try: write(f"meta/{i}.json", call("{}tableinfo/{}?lang=en".format(*where(i))))
                except Exception as e: log(f"  !!  {i} description: {e}")
    write("state.json", json.dumps(state, indent=1))
    log(f"\nDone: {good} tables downloaded, {same} unchanged, {bad} failed.")
    return finish(0 if good or same else 1)

def finish(code):
    write("report.txt", "\n".join(log_lines) + "\n")
    path = OUT + ".zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for d, _, files in os.walk(OUT):
            for f in files: p = os.path.join(d, f); z.write(p, os.path.relpath(p, HERE))
    print(f"Packed into {path} ({os.path.getsize(path) / 1e6:.1f} MB). This is the file to send back.")
    return code

if __name__ == "__main__":
    try: result = main()
    except KeyboardInterrupt: result = 1; print("\nStopped.")
    if os.name == "nt" and sys.stdin and sys.stdin.isatty() and len(sys.argv) == 1:
        input("Press Enter to close.")
    sys.exit(result)
