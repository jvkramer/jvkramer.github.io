#!/usr/bin/env python3
"""Refresh data.json from Eurostat, the ECB, the IMF, the OECD and the European Commission.
Standard library only.

Run:  python3 update.py
A series that fails to download keeps its previous values, so one outage
never blanks a chart. StatBank figures come from home/fetch_danish_data.py, and
hand-kept ones live in national.json (see README).
"""
import csv, datetime as dt, email.utils, json, os, re, statistics, sys, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data.json")
API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
ECB = "https://data-api.ecb.europa.eu/service/data/"

def comp(item, unit): return ("namq_10_gdp", {"unit": unit, "s_adj": "SCA", "na_item": item, "geo": "DK"}, "2022-Q1")
def hicp(code): return ("prc_hicp_minr", {"unit": "RCH_A", "coicop18": code, "geo": "DK"}, "2022-01")

# key: (dataset, filters that leave only time free, first period)
SERIES = {
    **{f"{k}_{s}": comp(i, u)
       for k, i in (("gdp", "B1GQ"), ("cons", "P31_S14_S15"), ("gov", "P3_S13"),
                    ("inv", "P51G"), ("exp", "P6"), ("imp", "P7"))
       for s, u in (("qoq", "CLV_PCH_PRE"), ("yoy", "CLV_PCH_SM"))},
    **{f"gdp_{s}_ea": ("namq_10_gdp", {"unit": u, "s_adj": "SCA", "na_item": "B1GQ", "geo": "EA21"}, "2022-Q1")
       for s, u in (("qoq", "CLV_PCH_PRE"), ("yoy", "CLV_PCH_SM"))},
    **{f"gdpa_{s}": ("nama_10_gdp", {"unit": u, "na_item": "B1GQ", "geo": "DK"}, "2011")
       for s, u in (("cp", "CP_MNAC"), ("pyp", "PYP_MNAC"))},
    # Other measures of growth: population, households' real disposable income per person (index), output per hour
    "people": ("namq_10_pe", {"unit": "THS_PER", "s_adj": "SCA", "na_item": "POP_NC", "geo": "DK"}, "2025-Q1"),
    "income_person": ("nasq_10_ki", {"unit": "PC", "s_adj": "SCA", "na_item": "B6G_R_HAB_2010", "sector": "S14_S15", "geo": "DK"}, "2025-Q1"),
    **{f"hourly_{s}": ("namq_10_lp_ulc", {"unit": u, "s_adj": "SCA", "na_item": "RLPR_HW", "geo": "DK"}, "2026-Q1") for s, u in (("qoq", "PCH_PRE"), ("yoy", "PCH_SM"))},
    **{f"cp_{k}": ("namq_10_gdp", {"unit": "CP_MNAC", "s_adj": "SCA", "na_item": i, "geo": "DK"}, "2025-Q3")
       for k, i in (("gdp", "B1GQ"), ("cons", "P31_S14_S15"), ("gov", "P3_S13"), ("inv", "P51G"), ("exp", "P6"), ("imp", "P7"))},
    **{f"{k}_{c}": ("lfsi_emp_q", {"indic_em": i, "s_adj": "SA", "sex": "T", "age": "Y20-64", "unit": "PC_POP", "geo": g}, "2019-Q4")
       for k, i in (("part", "ACT"),) for c, g in (("dk", "DK"), ("ea", "EA21"))},
    # Harmonised unemployment for the key figures, the measure that compares across countries
    **{f"une_{c}": ("une_rt_m", {"s_adj": "SA", "age": "TOTAL", "unit": "PC_ACT", "sex": "T", "geo": g}, "2026-01")
       for c, g in (("dk", "DK"), ("ea", "EA21"))},
    **{f"wages_{c}": ("lc_lci_r2_q", {"unit": "PCH_SM", "s_adj": "CA", "lcstruct": "D11", "nace_r2": "B-S", "geo": g}, "2019-Q4")
       for c, g in (("dk", "DK"), ("ea", "EA21"))},
    "hicp": hicp("TOTAL"), "hicp_core": hicp("TOT_X_NRG_FOOD"), "hicp_food": hicp("FOOD"),
    "hicp_energy": hicp("NRG"), "hicp_services": hicp("SERV"),
    "hicp_year": ("prc_hicp_ainr", {"unit": "RCH_A_AVG", "coicop18": "TOTAL", "geo": "DK"}, "2015"),   # whole years, to set against the forecasts
    **{k: ("prc_hicp_minr", {"unit": "RCH_A", "coicop18": c, "geo": "EA"}, "2022-01")
       for k, c in (("hicp_ea", "TOTAL"), ("hicp_core_ea", "TOT_X_NRG_FOOD"))},
    **{f"eur_{c.lower()}": ("ert_bil_eur_m", {"statinfo": "AVG", "unit": "NAC", "currency": c}, "2022-01") for c in ("DKK", "USD")},
    **{f"curve_ea_{m.lower()}": ("irt_euryld_m", {"yld_curv": "SPOT_RT", "maturity": m, "bonds": "CGB_EA_AAA", "geo": "EA"}, "2022-01") for m in ("Y2", "Y10")},
    "house_yoy": ("prc_hpi_q", {"unit": "RCH_A", "purchase": "TOTAL", "geo": "DK"}, "2019-Q1"),
    "house_yoy_ea": ("prc_hpi_q", {"unit": "RCH_A", "purchase": "TOTAL", "geo": "EA"}, "2019-Q1"),
    "confidence": ("ei_bsco_m", {"indic": "BS-CSMCI", "s_adj": "SA", "unit": "BAL", "geo": "DK"}, "2022-01"),
    "debt_dk": ("gov_10q_ggdebt", {"unit": "PC_GDP", "sector": "S13", "na_item": "GD", "geo": "DK"}, "2019-Q4"),
    "debt_ea": ("gov_10q_ggdebt", {"unit": "PC_GDP", "sector": "S13", "na_item": "GD", "geo": "EA20"}, "2019-Q4"),
    # Public financial assets minus debt, percent of GDP. Shown with the sign turned, as net debt
    "public_net": ("gov_10q_ggfa", {"unit": "PC_GDP", "sector": "S13", "na_item": "BF90", "finpos": "LIAB", "stk_flow": "STK", "sector2": "S1_S2", "co_nco": "CO", "geo": "DK"}, "2019-Q4"),
    # Households' saving rate
    **{f"save_{c}": ("nasq_10_ki", {"unit": "PC", "s_adj": "SCA", "na_item": "SRG_S14_S15", "sector": "S14_S15", "geo": g}, "2019-Q1")
       for c, g in (("dk", "DK"), ("ea", "EA21"))},
    # Investment by type, to split its contribution to GDP growth (NKN1 has the growth rates)
    **{f"cp_inv_{k}": ("namq_10_an6", {"unit": "CP_MNAC", "s_adj": "SCA", "asset10": a, "geo": "DK"}, "2025-Q3")
       for k, a in {"ip": "N117G", "build": "N112G", "mach": "N11MG", "homes": "N111G"}.items()},
    # The ECB's own figures: (flow, series key, first month). No first month means the latest value only
    "ecb_deposit": ("ECB:FM", "B.U2.EUR.4F.KR.DFR.LEV", None),                        # dated by the day it took effect
    **{f"mort_ea_{k}": ("ECB:MIR", f"M.U2.B.A2C.{m}.R.A.2250.EUR.N", "2026-01")       # new home loans, by years fixed
       for k, m in (("over10", "P"), ("1to5", "I"), ("to1", "F"))},
    "exp_infl_ea": ("ECB:CES", "M.Z18.ALL.T.C1120.NUM_VAR.WM", "2026-01"),            # median, next 12 months
    # Not on the page since 31 December 2026. Kept for browsers that still hold the old page; delete from 8 January 2027
    "vacancies_ea": ("jvs_q_r21", {"s_adj": "NSA", "nace_r2_1": "B-O", "sizeclas": "TOTAL", "indic_em": "JVR", "geo": "EA21"}, "2026-Q1"),
    "current_account": ("bop_gdp6_q", {"freq": "A", "unit": "PC_GDP", "s_adj": "NSA", "bop_item": "CA",
                        "stk_flow": "BAL", "partner": "WRL_REST", "geo": "DK"}, "2021"),
    "balance": ("gov_10dd_edpt1", {"unit": "PC_GDP", "sector": "S13", "na_item": "B9", "geo": "DK"}, "2015"),
    **{f"gva_pharma_{s}": ("nama_10_a64", {"unit": u, "na_item": "B1G", "nace_r2": "C21", "geo": "DK"}, "2011")
       for s, u in (("cp", "CP_MNAC"), ("pyp", "PYP_MNAC"))},
    "gdpa_ea": ("nama_10_gdp", {"unit": "CLV_I20", "na_item": "B1GQ", "geo": "EA21"}, "2015"),
}

# How unusual is the economy? Two indexes after Econvitals' composite indicators (public domain,
# https://github.com/econvitals/replication/tree/main/measures/composite-indicators). Each reading is
# compared with its own median and spread from 2013 to the year before, and capped at 4. The themes
# on an index count equally, and so do the readings within a theme. -1 turns the sign.
def dk(dataset, **filters): return (dataset, {**filters, "geo": "DK"}, "2013")
def volume(item): return dk("namq_10_gdp", unit="CLV_PCH_SM", s_adj="SCA", na_item=item)
def survey(code): return dk("ei_bsco_m", indic=code, s_adj="SA", unit="BAL")
def prices(code): return dk("prc_hicp_minr", unit="RCH_A", coicop18=code)
INDEX = {
    "activity": (
        {"registered unemployment": (-1, ("statbank.json", "unemployment", None)),
         "employment": (1, dk("namq_10_pe", unit="PCH_SM_PER", s_adj="SCA", na_item="EMP_DC")),
         "vacancy rate": (1, dk("jvs_q_r21", s_adj="NSA", nace_r2_1="B-O", sizeclas="TOTAL", indic_em="JVR"))},
        {"GDP": (1, volume("B1GQ")), "household spending": (1, volume("P31_S14_S15")),
         "retail sales": (1, dk("sts_trtu_m", indic_bt="VOL_SLS", nace_r2="G47", s_adj="CA", unit="PCH_SM")),
         "consumer confidence": (1, survey("BS-CSMCI"))}),
    "inflation": (
        {"core": (1, prices("TOT_X_NRG_FOOD")), "services": (1, prices("SERV")),
         "producer prices, consumer goods": (1, dk("sts_inppd_m", indic_bt="PRC_PRR_DOM", nace_r2="MIG_COG", s_adj="NSA", unit="PCH_SM"))},
        {"hourly pay": (1, dk("lc_lci_r2_q", unit="PCH_SM", s_adj="CA", lcstruct="D11", nace_r2="B-S")),
         "prices households expect": (1, survey("BS-PT-NY"))}),
}
SHOWN = 2022 * 12      # months are counted from year 0; the charts start in January 2022

# The IMF's forecasts for Denmark, every April and October: this year and next, growth and inflation.
# Older rounds stay in data.json under "imf" (from DBnomics and the IMF's archive)
IMF = "https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.RES/WEO/+/DNK.NGDP_RPCH+PCPIPCH.A?dimensionAtObservation=TIME_PERIOD&attributes=all&measures=all"

OECD = "https://sdmx.oecd.org/public/rest/data/OECD.ECO.MAD,DSD_EO@DF_EO,/DNK.GDPV_ANNPCT+CPI_YTYPCT.A?format=csvfilewithlabels&startPeriod="
COMMISSION = "https://economy-finance.ec.europa.eu/economic-surveillance-eu-member-states/country-pages-including-country-reports/denmark/economic-forecast-denmark_en"

# Kept by hand in data.json: a few Danish yield curve points
BY_HAND = ("slope_dk",)
WHO = {"User-Agent": "The Rye Bread Economy (https://jvkramer.github.io/economy/)"}

def record(dataset, start, values, updated):
    while values and values[-1] is None:
        values.pop()
    return {"dataset": dataset, "start": start, "updated": updated[:10], "values": values}

def parse(js, dataset):
    """JSON-stat cube in which every dimension except time has one member."""
    for name, size in zip(js["id"], js["size"]):
        if name != "time" and size != 1:
            raise ValueError(f"{dataset}: '{name}' has {size} members, expected 1: {', '.join(js['dimension'][name]['category']['index'])}")
    index = js["dimension"]["time"]["category"]["index"]
    periods = sorted(index, key=index.get)
    values = [js["value"].get(str(index[p])) for p in periods]
    if not any(v is not None for v in values):
        raise ValueError(f"{dataset}: no values")
    return record(dataset, periods[0], values, js["updated"])

def fetch_ecb(dataset, key, since):
    q = urllib.parse.urlencode({"format": "csvdata", "detail": "dataonly", **({"startPeriod": since} if since else {"lastNObservations": 1})})
    with urllib.request.urlopen(urllib.request.Request(f"{ECB}{dataset[4:]}/{key}?{q}", headers=WHO), timeout=60) as r:
        updated = email.utils.parsedate_to_datetime(r.headers["Last-Modified"]).date().isoformat()
        rows = list(csv.DictReader(r.read().decode("utf-8-sig").splitlines()))
    if not rows or len({x["KEY"] for x in rows}) != 1:
        raise ValueError(f"{dataset}/{key}: expected one series, got {len({x['KEY'] for x in rows})}")
    at = [x["TIME_PERIOD"] for x in rows]
    if since and [int(p[:4]) * 12 + int(p[5:]) for p in at] != list(range(int(at[0][:4]) * 12 + int(at[0][5:]), int(at[0][:4]) * 12 + int(at[0][5:]) + len(at))):
        raise ValueError(f"{dataset}/{key}: a month is missing")
    return record(dataset, at[0], [float(x["OBS_VALUE"]) for x in rows], updated)

def fetch(dataset, filters, since):
    if dataset == "statbank.json":
        with open(os.path.join(HERE, dataset)) as f: return json.load(f)["series"][filters]
    if dataset.startswith("ECB:"): return fetch_ecb(dataset, filters, since)
    q = urllib.parse.urlencode({"format": "JSON", "lang": "EN", **filters, "sinceTimePeriod": since})
    with urllib.request.urlopen(f"{API}{dataset}?{q}", timeout=60) as r:
        return parse(json.load(r), dataset)

def get(url, wait=60):
    with urllib.request.urlopen(urllib.request.Request(url, headers=WHO), timeout=wait) as r:
        return r.read().decode("utf-8-sig")

def agree(new, old, tol=None):
    """Stop a wrong selection from replacing good numbers: periods both hold must match.
    Without a tolerance, ordinary revisions pass and a changed definition does not."""
    if not old or old["start"] != new["start"]: return new
    pairs = [(a, b) for a, b in zip(new["values"], old["values"]) if a is not None and b is not None]
    if not pairs: return new
    known = sorted(b for _, b in pairs)
    gap = sorted(abs(a - b) for a, b in pairs)[len(pairs) // 2]
    if gap > (tol or max(0.15, 0.25 * (known[-1] - known[0]))):
        raise ValueError(f"differs from the stored series by {gap:.2f}; check the selection")
    return new

def against(value, history):
    """Distance from the usual, in standard deviations that a few extreme years cannot stretch."""
    mid = statistics.median(history)
    spread = 1.4826 * statistics.median(abs(x - mid) for x in history)
    return max(-4.0, min(4.0, (value - mid) / spread))

def index(themes):
    """Monthly average of how unusual each reading is. A reading stands until the next one, for six months at most."""
    scored, updated, latest = [], "", 0
    for theme in themes:
        scored.append([])
        for sign, spec in theme.values():
            r = fetch(*spec)
            quarterly, year = "Q" in r["start"], int(r["start"][:4])
            step, first = (3, int(r["start"][-1]) * 3 - 3) if quarterly else (1, int(r["start"][5:7]) - 1)
            at = [(year * 12 + first + i * step, v) for i, v in enumerate(r["values"]) if v is not None]
            z = {}
            for m, v in at:
                past = [x for k, x in at if 2013 <= k // 12 < m // 12]
                if m >= SHOWN - 12: z[m] = sign * against(v, past)
            scored[-1].append((step, z))
            updated = max(updated, r["updated"])
            if not quarterly: latest = max(latest, max(z))
    values = []
    for month in range(SHOWN, latest + 1):
        parts = []
        for theme in scored:
            now = [z[max(k for k in z if k <= month)] for step, z in theme if any(month - 5 - step <= k <= month for k in z)]
            if now: parts.append(statistics.mean(now))
        values.append(round(statistics.mean(parts), 3))
    return record("index", "2022-01", values, updated)

def by_period(geo, dataset, since="2010-Q1", **filters):
    """The date of the update and {(year, quarter or month from 0): value}."""
    r = fetch(dataset, {**filters, "geo": geo}, since)
    n, y = (4, int(r["start"][:4])) if "Q" in r["start"] else (12, int(r["start"][:4])); first = int(r["start"].split("-")[1].strip("Q")) - 1
    return r["updated"], {(y + (first + i) // n, (first + i) % n): v for i, v in enumerate(r["values"]) if v is not None}

def four_quarters(dataset, *sectors, **filters):
    """A Danish flow over the latest four quarters, percent of GDP in the same quarters, from 2015. Sectors are
    added up. For whole years this gives Eurostat's yearly figures. Stops if a quarter is missing in between."""
    def read(name, **f):
        updated, v = by_period("DK", name, "2014-Q2", **f)
        return updated, {y * 4 + q: x for (y, q), x in v.items()}
    gdp = read("namq_10_gdp", unit="CP_MNAC", s_adj="NSA", na_item="B1GQ")[1]
    flows = [read(dataset, **filters, **({"sector": s} if s else {})) for s in sectors or (None,)]
    kroner = (lambda f, q: f[q] / 100 * gdp[q]) if filters["unit"] == "PC_GDP" else (lambda f, q: f[q])
    values = [round(sum(kroner(f, q) for _, f in flows for q in range(end - 3, end + 1)) / sum(gdp[q] for q in range(end - 3, end + 1)) * 100, 2)
              for end in range(2015 * 4, min(max(gdp), *(max(f) for _, f in flows)) + 1)]
    return record(dataset, "2015-Q1", values, max(u for u, _ in flows))

def above_2019(geo, item, unit):
    """Percent above the 2019 average, by quarter."""
    r = fetch("namq_10_gdp", {"unit": unit, "s_adj": "SCA", "na_item": item, "geo": geo}, "2019-Q1")
    base = sum(r["values"][:4]) / 4
    return {**r, "values": [None if v is None else round((v / base - 1) * 100, 1) for v in r["values"]]}

def tightness(geo):
    """Vacancies per unemployed person, by quarter: the business economy and everyone who is looking for a job.
    Eurostat gives the number of vacancies for Denmark, but for the euro area only the rate. There the number
    is worked out from the rate and the employees in the same industries. Tried on Denmark, 2010 to 2026,
    that was within about 8% of the true number."""
    jobs = {"s_adj": "SA", "nace_r2_1": "B-O", "sizeclas": "TOTAL"}
    if geo == "DK":
        updated, vacant = by_period(geo, "jvs_q_r21", indic_em="JOBVAC", **jobs)
        vacant = {q: v / 1000 for q, v in vacant.items()}
    else:
        updated, rate = by_period(geo, "jvs_q_r21", indic_em="JVR", **jobs)
        staff = [by_period(geo, "namq_10_a10_e", nace_r2=n, na_item="SAL_DC", unit="THS_PER", s_adj="SCA")[1] for n in ("B-E", "F", "G-I", "J", "K", "L", "M_N")]
        vacant = {q: v / (100 - v) * sum(s[q] for s in staff) for q, v in rate.items() if all(q in s for s in staff)}
    seeking = by_period(geo, "une_rt_m", "2010-01", s_adj="SA", age="TOTAL", unit="THS_PER", sex="T")[1]
    values, (y, q) = [], min(vacant)
    while (y, q) in vacant and all((y, q * 3 + m) in seeking for m in range(3)):
        values.append(round(vacant[y, q] / (sum(seeking[y, q * 3 + m] for m in range(3)) / 3), 3))
        y, q = y + (q + 1) // 4, (q + 1) % 4
    return record("jvs_q_r21", "{}-Q{}".format(min(vacant)[0], min(vacant)[1] + 1), values, updated)

# Worked out from several series each: (how, tolerance for a changed definition)
SECTORS = {"unit": "CP_MNAC", "s_adj": "NSA", "direct": "PAID"}
MADE = {
    "gdp_2019_ea": (lambda: above_2019("EA21", "B1GQ", "CLV20_MEUR"), None),
    "exp_2019": (lambda: above_2019("DK", "P6", "CLV20_MNAC"), None),       # until NKN1 has it in statbank.json
    "tight_dk": (lambda: tightness("DK"), 0.05), "tight_ea": (lambda: tightness("EA21"), 0.05),
    "current_account_4q": (lambda: four_quarters("bop_gdp6_q", freq="Q", unit="PC_GDP", s_adj="NSA", bop_item="CA", stk_flow="BAL", partner="WRL_REST"), None),
    # The sector accounts, because the quarterly table on public finances (gov_10q_ggnfa) lacks 2024 and 2025 for Denmark
    "balance_4q": (lambda: four_quarters("nasq_10_nf_tr", "S13", na_item="B9", **SECTORS), None),
    "sav_firms_4q": (lambda: four_quarters("nasq_10_nf_tr", "S11", "S12", na_item="B8G", **SECTORS), None),
    "sav_households_4q": (lambda: four_quarters("nasq_10_nf_tr", "S14_S15", na_item="B8G", **SECTORS), None),
    "sav_public_4q": (lambda: four_quarters("nasq_10_nf_tr", "S13", na_item="B8G", **SECTORS), None),
}

def outlook(date, gdp, prices):
    """One forecaster's row for the table, {"2026": 4.2, ...}. Refuses anything that does not look like a forecast for Denmark."""
    gdp, prices = ({str(y): round(v, 2) for y, v in sorted(x.items()) if y >= int(date[:4])} for x in (gdp, prices))
    if date[:4] not in gdp or len(gdp) < 2 or gdp.keys() != prices.keys() or any(abs(v) > 15 for v in (*gdp.values(), *prices.values())):
        raise ValueError(f"unexpected forecast: {date} {gdp} {prices}")
    return {"date": date, "gdp": gdp, "prices": prices}

def fetch_imf():
    """The newest round, as {"2026-10": [growth this year, next year, inflation this year, next year]}, and its row."""
    req = urllib.request.Request(IMF, headers={**WHO, "Accept": "application/vnd.sdmx.data+csv;version=2.0.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        rows = list(csv.DictReader(r.read().decode("utf-8-sig").splitlines()))
    day, = {x["PUBLICATION_DATE"][:10] for x in rows}
    year, month = int(day[:4]), int(day[5:7])
    if month not in (4, 9, 10): raise ValueError(f"IMF: unexpected publication date {day}")
    at = {(x["INDICATOR"], int(x["TIME_PERIOD"])): float(x["OBS_VALUE"]) for x in rows if x["OBS_VALUE"]}
    name = f"{year}-{'04' if month == 4 else '10'}"
    row = outlook(name, *({y: v for (k, y), v in at.items() if k == code and y <= year + 2} for code in ("NGDP_RPCH", "PCPIPCH")))
    return {name: [round(at[k, year + n], 2) for k in ("NGDP_RPCH", "PCPIPCH") for n in (0, 1)]}, row

def fetch_oecd():
    rows = list(csv.DictReader(get(OECD + str(dt.date.today().year - 1)).splitlines()))
    name, = {x["STRUCTURE_NAME"] for x in rows}
    n = int(re.fullmatch(r"Economic Outlook No (\d+)", name)[1])       # No 120 is December 2026, No 121 June 2027
    return outlook(f"{2026 - (120 - n) // 2}-{'06' if n % 2 else '12'}",
                   *({int(x["TIME_PERIOD"]): float(x["OBS_VALUE"]) for x in rows if x["MEASURE"] == m and x["OBS_VALUE"]} for m in ("GDPV_ANNPCT", "CPI_YTYPCT")))

def fetch_commission():
    page = get(COMMISSION)
    day = dt.datetime.strptime(re.search(r'page-header__meta-item">\s*(\d+ [A-Z][a-z]+ \d{4})', page)[1], "%d %B %Y")
    table = next(t for t in re.findall(r"<table.*?</table>", page, re.S) if "GDP growth" in t)
    rows = [[re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<t[hd].*?</t[hd]>", r, re.S)] for r in re.findall(r"<tr.*?</tr>", table, re.S)]
    pick = lambda name: next({int(y): float(v) for y, v in zip(rows[0][1:], r[1:])} for r in rows if r[0].startswith(name))
    return outlook(f"{day:%Y-%m}", pick("GDP growth"), pick("Inflation"))

def save(series, fx, imf, forecasts):
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        f.write('{"generated":"%s","fx":%s,"imf":%s,"forecasts":%s,"series":{\n' % (dt.date.today().isoformat(), json.dumps(fx), *(json.dumps(x, separators=(",", ":")) for x in (imf, forecasts))))
        f.write(",\n".join(f"{json.dumps(k)}:{json.dumps(v, separators=(',', ':'))}" for k, v in series.items()))
        f.write("\n}}\n")
    os.replace(tmp, OUT)

def latest_fx():
    since = (dt.date.today() - dt.timedelta(days=21)).isoformat()
    r = {c: fetch("ert_bil_eur_d", {"statinfo": "AVG", "unit": "NAC", "currency": c}, since) for c in ("DKK", "USD")}
    q = urllib.parse.urlencode({"format": "JSON", "statinfo": "AVG", "unit": "NAC", "currency": "USD", "sinceTimePeriod": since})
    days = json.loads(get(f"{API}ert_bil_eur_d?{q}"))["dimension"]["time"]["category"]["index"]
    return {"date": sorted(days)[len(r["USD"]["values"]) - 1], "dkk": r["DKK"]["values"][-1], "usd": r["USD"]["values"][-1]}

def main():
    before = json.load(open(OUT)) if os.path.exists(OUT) else {"series": {}, "fx": None}
    old, fx = before["series"], before["fx"]
    new, failed, imf, forecasts = {}, [], before.get("imf", {}), dict(before.get("forecasts", {}))
    for key, spec in SERIES.items():
        try:
            new[key] = fetch(*spec); agree(new[key], old.get(key))
        except Exception as e:
            print(f"{'FAILED ' if key in old else '::warning::not available yet: '}{key}: {type(e).__name__}: {e}", flush=True)
            if key in old: new[key] = old[key]; failed.append(key)
            else: new.pop(key, None)
    new.update({k: old[k] for k in BY_HAND if k in old})
    for axis, themes in INDEX.items():
        key = f"index_{axis}"
        try: new[key] = agree(index(themes), old.get(key))
        except Exception as e:
            failed.append(key); print(f"FAILED {key}: {type(e).__name__}: {e}", flush=True)
            if key in old: new[key] = old[key]
    for key, (make, tol) in MADE.items():
        try: new[key] = agree(make(), old.get(key), tol)
        except Exception as e:
            failed.append(key); print(f"FAILED {key}: {type(e).__name__}: {e}", flush=True)
            if key in old: new[key] = old[key]
    try:
        newest, forecasts["imf"] = fetch_imf(); imf = dict(sorted({**imf, **newest}.items()))
    except Exception as e:
        failed.append("imf"); print(f"FAILED imf: {type(e).__name__}: {e}", flush=True)
    for who, read in (("oecd", fetch_oecd), ("commission", fetch_commission)):
        try: forecasts[who] = read()
        except Exception as e: failed.append(who); print(f"FAILED {who}: {type(e).__name__}: {e}", flush=True)
    try: fx = latest_fx()
    except Exception as e: failed.append("fx"); print(f"FAILED fx: {e}")
    if not any(new[k] is not old.get(k) for k in new) and "fx" in failed:
        sys.exit("Nothing downloaded; data.json left as it was.")
    if new != old or fx != before["fx"] or imf != before.get("imf") or forecasts != before.get("forecasts"): save(new, fx, imf, forecasts)
    print(f"{len(failed)} of {len(SERIES) + len(INDEX) + 4} known series failed")
    if failed: sys.exit(1)

if __name__ == "__main__":
    main()
