#!/usr/bin/env python3
"""Fetch the StatBank figures the page uses, and nothing else. Writes ../statbank.json.

    python fetch_danish_data.py          only tables that changed since the last run
    python fetch_danish_data.py --all    every table on the list again

Run it from the repository, on a connection in Denmark or a Danish VPN: StatBank does
not answer GitHub's servers, nor a connection in Portugal. Needs Python 3.8+ and nothing else. No login or key.
Per table it asks once for the description (small) and, if the table changed, once for
exactly the values listed below: about 30 small requests in all, a second apart.
Other tables that could be useful are listed in TABLES.md. Do not add one here before
the page uses it.

Growth without pharma comes from an Excel file that is not in StatBank. Download it from the
address below when new GDP figures come out; the script finds it in the Downloads folder.
"""
import csv, datetime as dt, glob, io, json, os, re, ssl, sys, time, urllib.error, urllib.request, zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.dont_write_bytecode = True
from update import agree, record              # same checks as for the Eurostat series

OUT = os.path.join(os.path.dirname(HERE), "statbank.json")
API = "https://api.statbank.dk/v1/"
NB_BANK = "s9/"                 # Danmarks Nationalbank's own StatBank lives under this address
PAUSE = 1.0
PHARMA = "Medicinalindustrien"  # the name the page gives the Excel file as a source
PHARMA_PAGE = "https://www.dst.dk/da/Statistik/emner/oekonomi/nationalregnskab"
FOLDERS = (os.path.join(os.path.expanduser("~"), "Downloads"), HERE)

NA = {"gdp": "B1GQK", "cons": "P31S1MD", "gov": "P3S13D", "inv": "P51GD", "exp": "P6D", "imp": "P7K"}
# Industries in the 20-grouping of DB25. TUV is three small ones together
SECTORS = [*"ABCDEFGHIJKLMNOPQRS", "TUV"]
KIND = {"ip": "P51GD_N117", "build": "P51GD_N112", "mach": "P51GD_N11N", "homes": "P51GD_N111"}

# table: (first period, values wanted per variable). Every variable is spelled out, so
# nothing is summed or narrowed behind our back. The time variable is always "Tid", and "*"
# stands for the only other one, whatever it is called.
TABLES = {
    "NKN1": ("2014K1", {"TRANSAKT": [*NA.values(), *KIND.values()], "PRISENHED": ["V_M", "LKV_M"], "SÆSON": ["Y"]}),
    "AUS07": ("2010M01", {"YD": ["TOT"], "SAESONFAK": ["9"]}),
    "LBESK103": (f"{dt.date.today() - dt.timedelta(days=490):%YM%m}", {"*": SECTORS}),      # enough for a change on the year
    "LBESK104": ("2018M01", {"SEKTOR": ["1000"]}),
    "NKN3": ("2025K1", {"TRANSAKT": ["B6G"], "PRISENHED": ["RKV_M"]}),      # disposable income after inflation. Per person it is too rounded for growth rates
    "FORV1": ("2022M01", {"INDIKATOR": ["F1"]}),
    "EDP6": ("2019K4", {"SEKTOR": ["S.13"], "FININS": ["GD"]}),
    # Everything the public sector owns (AS) and owes (LI) at the end of the quarter
    "OFF22": ("2019K4", {"KONTO": ["U"], "FININS": ["F"], "AKTPAS": ["AS", "LI"], "KONSOL": ["CO"], "MODSEKNAT": ["MO"]}),
    "PRIS07": ("2022M01", {"VAREGR": ["000001"], "ENHED": ["300"]}),         # EU-harmonised, all items, on the year
    "DNRENTD": (f"{dt.date.today() - dt.timedelta(days=400):%YM%mD%d}", {"INSTRUMENT": ["OFONAA"], "LAND": ["DK"], "OPGOER": ["E"]}),
    "DNRNURI": ("2022M04", {"DATA": ["AL51EFFR"], "INDSEK": ["1400"], "VALUTA": ["DKK"], "LØBETID1": ["ALLE"],
                            "RENTFIX": ["S10A", "5A", "M1A"], "LAANSTR": ["ALLE"]}),
    # Danmarks Nationalbank's Expectations Survey, all persons: P50 median, P25 and P75 the middle half
    "DNNFU1": ("2024M10", {"DNINDIKATOR": ["QINDKOMST2"], "DATA": ["P50", "P25", "P75"], "DNPOPU": ["ALLE"]}),
    "DNNFU2": ("2024M10", {"DNINDIKATOR": ["QINFLATION2", "QINFLATION4"], "DATA": ["P50"], "DNPOPU": ["ALLE"]}),
    "DNNFU3": ("2024M10", {"DNINDIKATOR": ["QRENTE1"], "DATA": ["P50"], "DNPOPU": ["ALLE"]}),
    "DNNFU5": ("2024M10", {"DNINDIKATOR": ["QBOLIG5"], "DATA": ["P50", "P25", "P75"], "DNPOPU": ["ALLE"]}),
}
def bank(table): return NB_BANK if table.startswith("DNNFU") else ""

def call(path, body=None, tries=3):
    """GET, or POST when there is a body. Waits and retries when the server is busy."""
    data = json.dumps(body).encode() if body is not None else None
    for n in range(tries):
        time.sleep(PAUSE)
        req = urllib.request.Request(API + path, data, {"Content-Type": "application/json", "User-Agent": "The Rye Bread Economy (https://jvkramer.github.io/economy/)"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r: return r.read().decode("utf-8-sig")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and n < tries - 1: time.sleep(10 * (n + 1)); continue
            raise RuntimeError(f"HTTP {e.code}: {e.read(400).decode('utf-8', 'replace').strip()}")
        except OSError as e:
            why = getattr(e, "reason", e)
            if isinstance(why, ssl.SSLCertVerificationError):
                raise RuntimeError("Certificate check failed. On a Mac, run 'Install Certificates.command' in the Python folder.")
            if n == tries - 1: raise ConnectionError(f"No answer: {why}")
            time.sleep(5 * (n + 1))

def periods(info, since):
    return [x["id"] for v in info["variables"] if v.get("time") for x in v["values"] if x["id"] >= since]

def download(table, info):
    """Rows as {(codes in the order of TABLES): {period: value}}."""
    since, want = TABLES[table]
    have = {v["id"]: {x["id"] for x in v["values"]} for v in info["variables"] if not v.get("time")}
    if list(want) == ["*"] and len(have) == 1: want = {next(iter(have)): want["*"]}
    if set(have) != set(want): raise ValueError(f"variables are now {sorted(have)}, expected {sorted(want)}")
    gone = [f"{k}={c}" for k, codes in want.items() for c in codes if c not in have[k]]
    if gone: raise ValueError("no longer in the table: " + ", ".join(gone))
    body = {"table": table, "format": "CSV", "lang": "en", "valuePresentation": "Code",
            "variables": [{"code": k, "values": v} for k, v in {**want, "Tid": periods(info, since)}.items()]}
    out = {}
    for r in csv.DictReader(io.StringIO(call(bank(table) + "data", body)), delimiter=";"):
        try: v = float(r["INDHOLD"])
        except ValueError: v = None                       # ".." means not available
        out.setdefault(tuple(r[k] for k in want), {})[r["TID"].replace("K", "-Q").replace("M", "-").replace("D", "-")] = v
    if not out: raise ValueError("no rows came back")
    return out

def line(table, d, since, updated, digits=None):
    p = [x for x in sorted(d) if x >= since]
    return record(table, p[0], [d[x] if digits is None or d[x] is None else round(d[x], digits) for x in p], updated)

def newest_extract():
    """(date, file) of the newest "Særudtræk af tal for medicinalindustrien", or None. The date is in the file name."""
    found = []
    for path in (p for folder in FOLDERS for p in glob.glob(os.path.join(glob.escape(folder), "*.xlsx"))):
        if "medicinalindustri" not in os.path.basename(path).lower(): continue
        d = re.search(r"(\d{1,2})-(\d{1,2})-(20\d\d)", os.path.basename(path))
        found.append((f"{d[3]}-{int(d[2]):02d}-{int(d[1]):02d}" if d else dt.date.fromtimestamp(os.path.getmtime(path)).isoformat(), path))
    return max(found, default=None)

def read_extract(path):
    """Pharma's value added, not adjusted for season: ({quarter: DKK billion}, {quarter: volume index})."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(path) as z:
        text = ["".join(t.text or "" for t in si.iterfind(".//m:t", ns)) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iterfind("m:si", ns)]
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    rows = []
    for r in sheet.iterfind(".//m:row", ns):
        cells = {re.match("[A-Z]+", c.get("r"))[0]: (c.get("t"), c.findtext("m:v", None, ns)) for c in r.iterfind("m:c", ns)}
        rows.append({k: text[int(v)].strip() if t == "s" else v for k, (t, v) in cells.items() if v is not None})
    quarter = next({k: v.replace("K", "-Q") for k, v in r.items() if re.fullmatch(r"20\d\dK[1-4]", v)} for r in rows if "2019K1" in r.values())
    at = next(i for i, r in enumerate(rows) if r.get("A") == "BVT for medicinalindustri")
    cash, volume = rows[at + 1], rows[at + 2]
    if not cash["A"].startswith("Løbende priser, mio") or not volume["A"].startswith("Kædede værdier"): raise ValueError("the rows of the Excel file have moved")
    return {q: float(cash[k]) / 1000 for k, q in quarter.items()}, {q: float(volume[k]) for k, q in quarter.items()}

def without_pharma(gdp_cash, gdp_real, cash, volume):
    """GDP less pharma's value added, percent above the 2019 average. Both are put in last year's prices,
    subtracted, and the growth is chained. For whole years that gives the same as Eurostat's yearly figures."""
    of = lambda d, y: [d[f"{y}-Q{i}"] for i in (1, 2, 3, 4)]
    level = {f"2018-Q{i}": 1.0 for i in (1, 2, 3, 4)}
    for q in sorted(q for q in volume if q >= "2019" and q in gdp_real):
        y = int(q[:4]) - 1
        old = lambda now, c, v: now[q] * sum(of(c, y)) / sum(of(v, y))
        level[q] = (old(gdp_real, gdp_cash, gdp_real) - old(volume, cash, volume)) / (sum(of(gdp_cash, y)) - sum(of(cash, y))) * sum(of(level, y))
    base = sum(of(level, 2019)) / 4
    return {q: (v / base - 1) * 100 for q, v in level.items() if q >= "2019"}

# Each builder turns the rows of its tables into the series the page reads
def accounts(R, upd, series):
    d, u, out = R["NKN1"], upd["NKN1"], {}
    real = lambda c: d[(c, "LKV_M", "Y")]
    cash = lambda c: d[(c, "V_M", "Y")]
    q = sorted(real("B1GQK"))
    def growth(c, back): return {p: (real(c)[p] / real(c)[q[i - back]] - 1) * 100 for i, p in enumerate(q) if i >= back}
    for k, c in NA.items():
        out[f"{k}_qoq"] = line("NKN1", growth(c, 1), "2022-Q1", u, 1)
        out[f"{k}_yoy"] = line("NKN1", growth(c, 4), "2022-Q1", u, 1)
        out[f"cp_{k}"] = line("NKN1", cash(c), "2025-Q1", u)
    for k in ("gdp", "cons", "gov", "exp"):               # percent above the 2019 average
        base = sum(real(NA[k])[f"2019-Q{i}"] for i in (1, 2, 3, 4)) / 4
        out[f"{k}_2019"] = line("NKN1", {p: (v / base - 1) * 100 for p, v in real(NA[k]).items()}, "2019-Q1", u, 1)
    year = lambda s, i: sum(s[p] for p in q[i - 3:i + 1])
    out["gdp_year"] = line("NKN1", {p: year(cash("B1GQK"), i) for i, p in enumerate(q) if i >= 3}, "2019-Q4", u, 1)   # for the debt ratios
    for k, c in KIND.items():                             # percent of GDP over four quarters
        out[f"inv_{k}"] = line("NKN1", {p: year(cash(c), i) / year(cash("B1GQK"), i) * 100 for i, p in enumerate(q) if i >= 3}, "2015-Q1", u, 2)
        out[f"inv_{k}_yoy"] = line("NKN1", growth(c, 4), "2022-Q1", u, 1)
    extract = newest_extract()
    if extract:
        try: out["rest_2019"] = line(PHARMA, without_pharma(cash("B1GQK"), real("B1GQK"), *read_extract(extract[1])), "2019-Q1", extract[0], 1)
        except Exception as e: print(f"  FAILED  {os.path.basename(extract[1])}: {type(e).__name__}: {e}. GDP itself is fine")
    return out

def of_gdp(million, series):
    """Percent of GDP over the past four quarters, as Eurostat does it. A quarter without GDP is left out."""
    g = series["gdp_year"]; y, n = int(g["start"][:4]), int(g["start"][-1]) - 1
    gdp = {f"{y + (n + i) // 4}-Q{(n + i) % 4 + 1}": v for i, v in enumerate(g["values"])}
    return {p: v / gdp[p] / 10 for p, v in million.items() if v is not None and p in gdp}

def debt(R, upd, series):
    return {"debt_dk": line("EDP6", of_gdp(R["EDP6"][("S.13", "GD")], series), "2019-Q4", upd["EDP6"], 1)}

def net_assets(R, upd, series):
    own, owe = (R["OFF22"][("U", "F", side, "CO", "MO")] for side in ("AS", "LI"))
    net = {p: own[p] - owe[p] for p in own if own[p] is not None and owe.get(p) is not None}
    return {"public_net": line("OFF22", of_gdp(net, series), "2019-Q4", upd["OFF22"], 1)}

def sectors(R, upd, series):
    """Employees by industry. Together they are everybody, so they have to add up to the total."""
    d = {c: R["LBESK103"][(c,)] for c in SECTORS}
    start, end = min(d["A"]), max(d["A"])
    total, everyone = series["employees"]["values"][-1], sum(v[end] for v in d.values())
    if abs(everyone / total - 1) > 0.01: raise ValueError(f"the industries add up to {everyone:.0f}, all employees are {total:.0f}")
    return {f"emp_{c}": line("LBESK103", v, start, upd["LBESK103"]) for c, v in d.items()}

def official_rate(R, upd, series):
    d = {p: v for p, v in R["DNRENTD"][("OFONAA", "DK", "E")].items() if v is not None}
    days = sorted(d); i = len(days) - 1
    while i > 0 and d[days[i - 1]] == d[days[-1]]: i -= 1
    return {"dn_deposit": record("DNRENTD", days[i], [d[days[-1]]], upd["DNRENTD"])}     # start = in force since

def mortgages(R, upd, series):
    get = lambda code: line("DNRNURI", R["DNRNURI"][("AL51EFFR", "1400", "DKK", "ALLE", code, "ALLE")], "2022-04", upd["DNRNURI"])
    return {"mort_fixed": get("S10A"), "mort_5y": get("5A"), "mort_1y": get("M1A")}

def survey(table, **keys):
    """The page's name for each series, and the question and the statistic it holds."""
    def build(R, upd, series):
        return {k: line(table, R[table][(*code, "ALLE")], "2024-10", upd[table]) for k, code in keys.items()}
    return (table,), build

def one(table, key, code, since):
    """A table that gives the page one series as it is."""
    return (table,), lambda R, upd, series: {key: line(table, R[table][code], since, upd[table])}

# The tables, the function that turns them into series, and a series without which the job
# runs even if the tables are unchanged. The debt ratios need GDP, so NKN1 comes first.
JOBS = [
    (("NKN1",), accounts, "gdp_year"),
    (*one("NKN3", "income_real", ("B6G", "RKV_M"), "2025-Q1"), "income_real"),
    one("PRIS07", "hicp", ("000001", "300"), "2022-01"),
    one("FORV1", "confidence_dst", ("F1",), "2022-01"),
    (("EDP6",), debt),
    (("OFF22",), net_assets),
    one("AUS07", "unemployment", ("TOT", "9"), "2010-01"),
    one("LBESK104", "employees", ("1000",), "2018-01"),
    (("LBESK103",), sectors),
    (("DNRENTD",), official_rate),
    (("DNRNURI",), mortgages),
    survey("DNNFU1", exp_pay=("QINDKOMST2", "P50"), exp_pay_lo=("QINDKOMST2", "P25"), exp_pay_hi=("QINDKOMST2", "P75")),
    survey("DNNFU2", exp_infl=("QINFLATION4", "P50"), exp_perc=("QINFLATION2", "P50")),
    survey("DNNFU3", exp_save=("QRENTE1", "P50")),
    survey("DNNFU5", exp_house=("QBOLIG5", "P50"), exp_house_lo=("QBOLIG5", "P25"), exp_house_hi=("QBOLIG5", "P75")),
]

SAME = {"hicp", "debt_dk", "public_net"}
EXACT = {"mort_fixed", "mort_5y", "mort_1y", "hicp"}      # hardly ever revised

def main():
    every = "--all" in sys.argv
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {"tables": {}, "series": {}}
    stamps, series = dict(old["tables"]), dict(old["series"])
    with open(os.path.join(os.path.dirname(HERE), "data.json"), encoding="utf-8") as f: euro = json.load(f)["series"]
    changed = failed = 0
    extract, had = newest_extract(), series.get("rest_2019", {}).get("updated", "")
    if extract and extract[0] > had: stamps.pop("NKN1", None)          # a new Excel file: work out GDP again
    for tables, build, *made in JOBS:
        name = " and ".join(tables)
        try:
            info = {t: json.loads(call(f"{bank(t)}tableinfo/{t}?lang=en")) for t in tables}
            upd = {t: info[t]["updated"] for t in tables}
            if not every and all(stamps.get(t) == upd[t] for t in tables) and all(k in series for k in made): print(f"  same    {name}"); continue
            new = build({t: download(t, info[t]) for t in tables}, upd, series)
            for k, r in new.items():
                # Employees by industry are checked against the total instead. The first time, compare with Eurostat's copy where it measures the same thing in the same unit
                known = series.get(k) or (euro.get(k) if k in SAME else None)
                if k != "dn_deposit" and not k.startswith("emp_"): agree(r, known, 0.15 if k in EXACT else None)
            series.update(new); stamps.update(upd); changed += 1
            print(f"  new     {name}, updated {min(upd.values())[:10]}")
        except ConnectionError as e:
            print(f"StatBank does not answer. {e}\nNothing was changed for {name} and the tables after it."); failed += 1; break
        except Exception as e:                            # keep the old numbers of this table
            failed += 1; print(f"  FAILED  {name}: {type(e).__name__}: {e}")
    if changed:
        series = {k: r for k, r in series.items() if r["dataset"] in TABLES or r["dataset"] == PHARMA}; stamps = {t: d for t, d in stamps.items() if t in TABLES}   # drop what is no longer used
        tmp = OUT + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write('{"tables":%s,"series":{\n' % json.dumps(stamps))
            f.write(",\n".join(f"{json.dumps(k)}:{json.dumps(v, separators=(',', ':'))}" for k, v in series.items()) + "\n}}\n")
        os.replace(tmp, OUT)
        print("\nWrote economy/statbank.json. To publish:\n  git add ../statbank.json\n  git commit -m \"Economy: refresh StatBank data\"\n  git push")
    else: print("\nNothing new, no file written.")
    if stamps.get("NKN1", "")[:10] > series.get("rest_2019", {}).get("updated", ""):
        print(f"\nGrowth without pharma is older than the GDP figures. To update it, download the Excel file\n\"Særudtræk af tal for medicinalindustrien\" from {PHARMA_PAGE}\nand run this again. The rest can be published without it.")
    return 1 if failed else 0

if __name__ == "__main__":
    sys.exit(main())
