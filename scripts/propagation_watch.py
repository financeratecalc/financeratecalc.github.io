#!/usr/bin/env python3
"""Propagation of the 2027 figures: once a day, read a fixed list of public sources of US federal figures and record,
for each source and item, whether the text holds the 2027 amount, the 2026 amount, both or neither.

No model is called. Each source is one GET of a public address, once a day, with a User-Agent that names this site.
The amounts are read from this site's rule files (rules/*-2026.json and rules/*-2027.json), not typed here.
The reading is a fixed rule (eval/propagation-2027/protocol.json): separators inside numbers are removed and the
amount is looked for as a whole number. It shows that an amount is in the text; it does not show which year the
source attaches to it.

  python3 scripts/propagation_watch.py            read today, write eval/propagation-2027/days/<date>.json and summary.json
  python3 scripts/propagation_watch.py --selftest reader on fixed cases
"""
import datetime, hashlib, json, os, re, sys, urllib.request
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(R, "eval", "propagation-2027")
ITEMS = [("irs-retirement-plan-limits", "deferral"), ("irs-retirement-plan-limits", "catchup6063"), ("irs-inflation-adjustments", "std_mfj"),
         ("irs-inflation-adjustments", "std_hoh"), ("ssa-cola-and-wage-base", "taxable_max"), ("cms-medicare-premiums-deductibles", "part_b_premium")]
def amounts():
    out = {}
    for fam, role in ITEMS:
        v = {}
        for y in ("2026", "2027"):
            for c in json.load(open(os.path.join(R, "rules", f"{fam}-{y}.json")))["cells"]:
                if c["role"] == role: v[y] = c["limit_usd"]
        out[f"{fam}/{role}"] = v
    return out
def norm(text):
    return re.sub(r"(?<=\d)[,_](?=\d{3})", "", text)
def has(text, amount):
    s = ("%f" % amount).rstrip("0").rstrip(".")
    pat = r"(?<![\d.])" + re.escape(s) + (r"(?:\.0+)?" if "." not in s else r"0*") + r"(?![\d])(?!\.\d)"
    return re.search(pat, text) is not None
def read(text, v):
    t = norm(text); a, b = has(t, v["2027"]), has(t, v["2026"])
    return "2027" if a and not b else "2026 and 2027" if a and b else "2026 only" if b else "neither"
NOT_PUB = re.compile(r"not (?:yet )?(?:been )?(?:published|announced)|has not announced", re.I)
def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "frc-propagation-watch/1 (+https://financeratecalc.com/eval/propagation-2027/protocol.json; press@financeratecalc.com)", "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r: return r.status, r.read(3_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e: return e.code, ""
    except Exception as e: return type(e).__name__, ""
def selftest():
    v = {"2026": 24500, "2027": 25500}; p = {"2026": 202.9, "2027": 209.4}
    cases = [("limit is $25,500 for 2027", v, "2027"), ("2026: 24_500\n2027: 25_500", v, "2026 and 2027"), ("value: 24500.0", v, "2026 only"), ("125500 and 245000", v, "neither"),
             ("premium $209.40", p, "2027"), ("202.90 then 209.4", p, "2026 and 2027"), ("1209.4 or 209.45", p, "neither"), ("25500.5", v, "neither")]
    bad = [(t, read(t, vv), w) for t, vv, w in cases if read(t, vv) != w]
    print(f"propagation reader: {len(cases)} cases, {len(bad)} wrong", bad or ""); return 1 if bad else 0
def main():
    if "--selftest" in sys.argv: sys.exit(selftest())
    proto = json.load(open(os.path.join(D, "protocol.json"))); am = amounts()
    day = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"); rows = []
    for s in proto["sources"]:
        for u in s["urls"]:
            status, body = fetch(u["url"])
            row = {"source": s["id"], "url": u["url"], "status": status, "bytes": len(body), "sha256": hashlib.sha256(body.encode()).hexdigest() if body else None,
                   "says_not_published": bool(NOT_PUB.search(body)) if body else None, "items": {i: (read(body, am[i]) if body else "not read") for i in u["items"]}}
            rows.append(row)
    out = {"date": day, "read_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "amounts_looked_for": am, "rows": rows}
    os.makedirs(os.path.join(D, "days"), exist_ok=True)
    json.dump(out, open(os.path.join(D, "days", day + ".json"), "w"), indent=1)
    first = {}
    for f in sorted(os.listdir(os.path.join(D, "days"))):
        d = json.load(open(os.path.join(D, "days", f)))
        for r in d["rows"]:
            for i, c in r["items"].items():
                k = f"{r['source']} | {i}"; e = first.setdefault(k, {"first_read": d["date"], "first_day_with_2027": None, "latest": None})
                e["latest"] = c
                if c in ("2027", "2026 and 2027") and not e["first_day_with_2027"]: e["first_day_with_2027"] = d["date"]
    json.dump({"what": "For each source and item: the first day this watch read it, the first day its text held the 2027 amount, and the latest reading. A source that already held 2027 on the first day read shows that day, not the day it was added.",
               "updated": day, "by_source_and_item": first}, open(os.path.join(D, "summary.json"), "w"), indent=1)
    print(day, len(rows), "addresses read;", sum(1 for r in rows if not r["bytes"]), "gave no text")
main()
