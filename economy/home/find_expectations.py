#!/usr/bin/env python3
"""One-off: find where the StatBank API keeps Danmarks Nationalbank's expectations tables.

Run it on a connection in Denmark or a Danish VPN. It downloads no data and changes no
files; it only asks for table descriptions, one a second, and stops when it finds them.
About 50 small requests at most. Run it once, then paste what it prints.
"""
import json, re, sys, time, urllib.error, urllib.request

API = "https://api.statbank.dk/v1/"
PAGE = "https://nationalbanken.statbank.dk/statbank5a/SelectVarVal/Define.asp?Maintable=DNNFU2&PLanguage=1"
TABLES = ["DNNFU1", "DNNFU2", "DNNFU3", "DNNFU4", "DNNFU5"]
LAST = 40                       # numbers to try if the page gives no hint
PAUSE, WAIT = 1.0, 30           # seconds between requests, and for an answer


def get(url):
    """(status, text). Status 0 means no answer at all."""
    time.sleep(PAUSE)
    req = urllib.request.Request(url, headers={"User-Agent": "Danish Economy Pulse (https://jvkramer.github.io/economy/)"})
    try:
        with urllib.request.urlopen(req, timeout=WAIT) as r:
            return r.status, r.read().decode("utf-8", "replace").lstrip("\ufeff")
    except urllib.error.HTTPError as e:
        return e.code, e.read(300).decode("utf-8", "replace").strip()
    except OSError as e:
        return 0, str(getattr(e, "reason", e))


def table(folder, name):
    """(description, reply code). The description is None if the table is not in this folder."""
    code, text = get(f"{API}{folder}tableinfo/{name}?lang=en")
    if code == 0:
        sys.exit(f"StatBank stopped answering ({text}). Try again later.")
    if code in (429, 503):
        sys.exit(f"StatBank asks us to slow down (HTTP {code}). Try again later.")
    try:
        info = json.loads(text)
    except ValueError:
        return None, code
    return (info if code == 200 and str(info.get("id", "")).upper() == name else None), code


def hints():
    """Numbers suggested by the table's own web page, best first."""
    code, text = get(PAGE)
    if code != 200:
        print(f"The table's web page did not open ({code or text}). Going on without it.")
        return []
    found = [int(n) for n in re.findall(r"/v1/s(\d+)/", text, re.I)]
    names = sorted(set(re.findall(r"\b(?!UTF|ISO|DNNFU)[A-ZÆØÅ]{3,}\d{1,2}\b", text)))
    print("Names ending in a number on the table's web page:", ", ".join(names[:20]) or "none")
    ends = [int(re.search(r"\d+$", n).group()) for n in names]
    found += sorted(set(ends), key=lambda n: -ends.count(n))
    return list(dict.fromkeys(found))[:5]


def main():
    code, text = get(API + "tableinfo/AUS07?lang=en")
    if code != 200:
        sys.exit(f"StatBank does not answer ({code or text}). Is the Danish VPN on?")
    print("StatBank answers.")
    first = hints()
    for n in first + [n for n in range(1, LAST + 1) if n not in first]:
        folder = f"s{n}/"
        info, code = table(folder, "DNNFU2")
        if info:
            break
        print(f"  {folder} no (HTTP {code})", flush=True)
    else:
        sys.exit(f"Not found under s1 to s{LAST}. Paste this output anyway.")
    print(f"\nFOUND: {API}{folder}\n")
    for name in TABLES:
        show(name, info if name == "DNNFU2" else table(folder, name)[0])


def show(name, info):
    if not info:
        print(f"{name}: not there\n")
        return
    print(f"{name}: {info.get('text')} | unit {info.get('unit')} | updated {info.get('updated')}")
    for v in info["variables"]:
        x = [f"{i['id']}={i['text']}" for i in v["values"]]
        x = [x[0], "...", x[-1]] if v.get("time") and len(x) > 2 else x[:40] + ["..."] * (len(x) > 40)
        print(f"  {v['id']} ({len(v['values'])}): " + "; ".join(x))
    print()


if __name__ == "__main__":
    main()
