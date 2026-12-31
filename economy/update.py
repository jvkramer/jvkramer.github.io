#!/usr/bin/env python3
"""Refresh data.json from Eurostat and StatBank Denmark. Standard library only.

Run:  python3 update.py
A series that fails to download keeps its previous values, so one outage
never blanks a chart. Hand-kept figures live in national.json (see README).
"""
import csv, datetime as dt, io, json, os, re, sys, urllib.parse, urllib.request, time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data.json")
API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"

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
    **{f"gva_pharma_{s}": ("nama_10_a64", {"unit": u, "na_item": "B1G", "nace_r2": "C21", "geo": "DK"}, "2011")
       for s, u in (("cp", "CP_MNAC"), ("pyp", "PYP_MNAC"))},
    **{f"gdpa_{s}": ("nama_10_gdp", {"unit": u, "na_item": "B1GQ", "geo": "DK"}, "2011")
       for s, u in (("cp", "CP_MNAC"), ("pyp", "PYP_MNAC"))},
    "gdpa_ea": ("nama_10_gdp", {"unit": "CLV_I20", "na_item": "B1GQ", "geo": "EA21"}, "2015"),
    **{f"cp_{k}": ("namq_10_gdp", {"unit": "CP_MNAC", "s_adj": "SCA", "na_item": i, "geo": "DK"}, "2025-Q3")
       for k, i in (("gdp", "B1GQ"), ("cons", "P31_S14_S15"), ("gov", "P3_S13"), ("inv", "P51G"), ("exp", "P6"), ("imp", "P7"))},
    **{f"{k}_{c}": ("lfsi_emp_q", {"indic_em": i, "s_adj": "SA", "sex": "T", "age": "Y20-64", "unit": "PC_POP", "geo": g}, "2019-Q4")
       for k, i in (("part", "ACT"),) for c, g in (("dk", "DK"), ("ea", "EA21"))},
    **{f"wages_{c}": ("lc_lci_r2_q", {"unit": "PCH_SM", "s_adj": "CA", "lcstruct": "D11", "nace_r2": "B-S", "geo": g}, "2019-Q4")
       for c, g in (("dk", "DK"), ("ea", "EA21"))},
    "hicp": hicp("TOTAL"), "hicp_core": hicp("TOT_X_NRG_FOOD"), "hicp_food": hicp("FOOD"),
    "hicp_energy": hicp("NRG"), "hicp_services": hicp("SERV"),
    **{k: ("prc_hicp_minr", {"unit": "RCH_A", "coicop18": c, "geo": "EA"}, "2022-01")
       for k, c in (("hicp_ea", "TOTAL"), ("hicp_core_ea", "TOT_X_NRG_FOOD"))},
    **{f"eur_{c.lower()}": ("ert_bil_eur_m", {"statinfo": "AVG", "unit": "NAC", "currency": c}, "2022-01") for c in ("DKK", "USD")},
    **{f"curve_ea_{m.lower()}": ("irt_euryld_m", {"yld_curv": "SPOT_RT", "maturity": m, "bonds": "CGB_EA_AAA", "geo": "EA"}, "2022-01") for m in ("Y2", "Y10")},
    "house_yoy": ("prc_hpi_q", {"unit": "RCH_A", "purchase": "TOTAL", "geo": "DK"}, "2019-Q1"),
    "house_yoy_ea": ("prc_hpi_q", {"unit": "RCH_A", "purchase": "TOTAL", "geo": "EA"}, "2019-Q1"),
    "confidence": ("ei_bsco_m", {"indic": "BS-CSMCI", "s_adj": "SA", "unit": "BAL", "geo": "DK"}, "2022-01"),
    **{f"retail_{c}": ("sts_trtu_m", {"unit": "PCH_SM", "s_adj": "CA", "nace_r2": "G47", "indic_bt": "VOL_SLS", "geo": g}, "2022-01")
       for c, g in (("dk", "DK"), ("ea", "EA21"))},
    "current_account": ("bop_gdp6_q", {"freq": "A", "unit": "PC_GDP", "s_adj": "NSA", "bop_item": "CA",
                        "stk_flow": "BAL", "partner": "WRL_REST", "geo": "DK"}, "2021"),
    "balance": ("gov_10dd_edpt1", {"unit": "PC_GDP", "sector": "S13", "na_item": "B9", "geo": "DK"}, "2015"),
    "debt_dk": ("gov_10q_ggdebt", {"unit": "PC_GDP", "sector": "S13", "na_item": "GD", "geo": "DK"}, "2019-Q4"),
    "debt_ea": ("gov_10q_ggdebt", {"unit": "PC_GDP", "sector": "S13", "na_item": "GD", "geo": "EA20"}, "2019-Q4"),
}

# StatBank Denmark (also carries Danmarks Nationalbank's tables).
# key: (table, patterns, first period). In each variable the value whose code or
# English text matches a pattern is used; other variables must have a total.
STATBANK = {
    "mort_fixed": ("DNRNURI", [r"^AL51EFFR$", r"^1400$", r"^S10A$", r"^DKK$|Danish kron"], "2022-04"),
    "mort_5y":    ("DNRNURI", [r"^AL51EFFR$", r"^1400$", r"^5A$", r"^DKK$|Danish kron"], "2022-04"),
    "exp_infl":   ("DNNFU2", [r"^Expectations of the inflation.*12 months", r"^Median"], "2024-10"),
    "exp_perc":   ("DNNFU2", [r"^Perceptions of the inflation.*12 months", r"^Median"], "2024-10"),
    "exp_pay":    ("DNNFU1", [r"change.* in own income.*12 months", r"^Median"], "2024-10"),
    "exp_pay_lo": ("DNNFU1", [r"change.* in own income.*12 months", r"^Lower quartile"], "2024-10"),
    "exp_pay_hi": ("DNNFU1", [r"change.* in own income.*12 months", r"^Upper quartile"], "2024-10"),
    "exp_house":  ("DNNFU5", [r"house prices in one.s municipality.*12 months", r"^Median"], "2024-10"),
    "exp_house_lo": ("DNNFU5", [r"house prices in one.s municipality.*12 months", r"^Lower quartile"], "2024-10"),
    "exp_house_hi": ("DNNFU5", [r"house prices in one.s municipality.*12 months", r"^Upper quartile"], "2024-10"),
}
CURVE = ("DNRENTM", {"2": [r"government bond.*\b2[- ]year|\b2[- ]year.*government bond", r"Denmark"],
                     "10": [r"government bond.*\b10[- ]year|\b10[- ]year.*government bond", r"Denmark"]}, "2022-01")
SB = "https://api.statbank.dk/v1/"
SB_WAIT = 90      # seconds; StatBank can be slow to answer cloud servers
WHO = {"User-Agent": "Danish Economy Pulse (https://jvkramer.github.io/economy/)"}
TOTAL = r"^(total|all\b|whole|everyone|population)"

def record(dataset, start, values, updated):
    while values and values[-1] is None:
        values.pop()
    return {"dataset": dataset, "start": start, "updated": updated[:10], "values": values}

def parse(js, dataset):
    """JSON-stat cube in which every dimension except time has one member."""
    for name, size in zip(js["id"], js["size"]):
        if name != "time" and size != 1:
            raise ValueError(f"{dataset}: '{name}' has {size} members, expected 1")
    index = js["dimension"]["time"]["category"]["index"]
    periods = sorted(index, key=index.get)
    values = [js["value"].get(str(index[p])) for p in periods]
    if not any(v is not None for v in values):
        raise ValueError(f"{dataset}: no values")
    return record(dataset, periods[0], values, js["updated"])

def fetch(dataset, filters, since):
    q = urllib.parse.urlencode({"format": "JSON", "lang": "EN", **filters, "sinceTimePeriod": since})
    with urllib.request.urlopen(f"{API}{dataset}?{q}", timeout=60) as r:
        return parse(json.load(r), dataset)

def get(url, wait=60):
    with urllib.request.urlopen(urllib.request.Request(url, headers=WHO), timeout=wait) as r:
        return r.read().decode("utf-8-sig")

def choose(variables, patterns):
    """Pick one code per StatBank variable; time gets every period."""
    out, used = {}, set()
    for v in variables:
        if v.get("time"):
            out[v["id"]] = "*"; continue
        for i, pat in enumerate(patterns):
            hit = [x["id"] for x in v["values"] if re.search(pat, x["id"], re.I) or re.search(pat, x["text"], re.I)]
            if hit:
                out[v["id"]] = hit[0]; used.add(i); break
        else:
            if v.get("elimination"): continue
            hit = [x["id"] for x in v["values"] if re.search(TOTAL, x["text"], re.I)]
            if not hit and len(v["values"]) == 1: hit = [v["values"][0]["id"]]
            if not hit: raise ValueError(f"no match for variable '{v['id']}'")
            out[v["id"]] = hit[0]
    if len(used) != len(patterns):
        raise ValueError("not found: " + ", ".join(p for i, p in enumerate(patterns) if i not in used))
    return out

def statbank(table, patterns, since):
    info = json.loads(get(f"{SB}tableinfo/{table}?lang=en", SB_WAIT))
    query = urllib.parse.urlencode({"lang": "en", "valuePresentation": "Code", **choose(info["variables"], patterns)}, safe="*")
    rows = list(csv.DictReader(io.StringIO(get(f"{SB}data/{table}/CSV?{query}", SB_WAIT)), delimiter=";"))
    return sb_record(table, rows, since, info["updated"])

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

def sb_record(table, rows, since, updated):
    got = {}
    for r in rows:
        p = r["TID"].replace("K", "-Q").replace("M", "-")
        try: got[p] = float(r["INDHOLD"])
        except ValueError: got[p] = None          # ".." means not available
    periods = [p for p in sorted(got) if p >= since]
    if not periods: raise ValueError(f"{table}: no values")
    return record(table, periods[0], [got[p] for p in periods], updated)

def save(series, fx):
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        f.write('{"generated":"%s","fx":%s,"series":{\n' % (dt.date.today().isoformat(), json.dumps(fx)))
        f.write(",\n".join(f"{json.dumps(k)}:{json.dumps(v, separators=(',', ':'))}" for k, v in series.items()))
        f.write("\n}}\n")
    os.replace(tmp, OUT)

def slope():
    """Danish ten-year minus two-year government yield, monthly."""
    table, want, since = CURVE
    two, ten = statbank(table, want["2"], since), statbank(table, want["10"], since)
    if (two["start"], len(two["values"])) != (ten["start"], len(ten["values"])): raise ValueError("maturities do not line up")
    r = record(table, two["start"], [None if a is None or b is None else round(round(b, 2) - round(a, 2), 2)
                                     for a, b in zip(two["values"], ten["values"])], two["updated"])
    n = len(r["values"]) - 1
    return {**r, "two": round(two["values"][n], 2), "ten": round(ten["values"][n], 2)}

def latest_fx():
    since = (dt.date.today() - dt.timedelta(days=21)).isoformat()
    r = {c: fetch("ert_bil_eur_d", {"statinfo": "AVG", "unit": "NAC", "currency": c}, since) for c in ("DKK", "USD")}
    q = urllib.parse.urlencode({"format": "JSON", "statinfo": "AVG", "unit": "NAC", "currency": "USD", "sinceTimePeriod": since})
    days = json.loads(get(f"{API}ert_bil_eur_d?{q}"))["dimension"]["time"]["category"]["index"]
    return {"date": sorted(days)[len(r["USD"]["values"]) - 1], "dkk": r["DKK"]["values"][-1], "usd": r["USD"]["values"][-1]}

def main():
    before = json.load(open(OUT)) if os.path.exists(OUT) else {"series": {}, "fx": None}
    old, fx = before["series"], before["fx"]
    new, failed = {}, []
    jobs = {**{k: (fetch, s) for k, s in SERIES.items()}, **{k: (statbank, s) for k, s in STATBANK.items()}, "slope_dk": (slope, ())}
    dead = 0                                    # StatBank connections that never opened
    for key, (how, spec) in jobs.items():
        began = time.time()
        try:
            if how is not fetch and dead >= 3: raise ConnectionError("skipped, StatBank does not answer")
            new[key] = how(*spec)
            agree(new[key], old.get(key), None if how is fetch else 0.3 if key == "slope_dk" else 0.15)
            if how is not fetch: print(f"StatBank answered for {key} in {time.time() - began:.0f} s", flush=True)
        except Exception as e:
            failed.append(key); soft = how is not fetch
            if soft and isinstance(e, OSError) and not hasattr(e, "code"): dead += 1
            print(f"{'::warning::' if soft and os.environ.get('GITHUB_ACTIONS') else 'FAILED '}{key}: {type(e).__name__}: {e} ({time.time() - began:.0f} s)", flush=True)
            if key in old: new[key] = old[key]
    try: fx = latest_fx()
    except Exception as e: failed.append("fx"); print(f"FAILED fx: {e}")
    if len(failed) > len(jobs):
        sys.exit("Nothing downloaded; data.json left as it was.")
    if new != old or fx != before["fx"]: save(new, fx)
    print(f"{len(jobs) + 1 - len(failed)} of {len(jobs) + 1} series refreshed")
    if any(k in SERIES or k == "fx" for k in failed): sys.exit(1)

if __name__ == "__main__":
    main()
