#!/usr/bin/env python3
"""Among very like car loans, does the rate go with the car: its age, its value, its make?

Definition, fixed before this reading was run. Known when it was written: data/auto-rate-steps.json (loans in one cell of
issuer, month, score, term and amount financed against value still differ by several points). Not known: any figure here.

  files, loans   those of scripts/auto_rate_steps.py (same files, checksums, filter), further needing a model year and a make.
  cell           as in auto_rate_steps.py: issuer shelf | origination month | new or used | 20-point score bin | term band |
                 band of amount financed against value; used only with at least 50 loans.
  deviation      the loan's rate less the median rate of its cell, in points.
  groups         age: origination year less model year (0 or less, 1-2, 3-5, 6-8, 9 and over);
                 value: the vehicle value as filed (under 15,000; 15,000-25,000; 25,000-40,000; 40,000 and over);
                 make: the manufacturer name as filed, upper-cased, letters and digits only; a make with fewer than 2,000
                 loans in cells is counted under OTHER.
  figures        for used and for new cars separately: loans; for each grouping the share of the variance of the deviation
                 that lies between its groups (between-group sum of squares over the total), and per group the number of
                 loans, the median deviation and the share of loans above their cell's median. Makes in name order, no ranking.
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: for used cars the age grouping carries a larger share of the variance
than the value grouping and than the make grouping, and the median deviation rises from each age group to the next.

What it cannot establish: that the car causes the rate. Who buys an older or a cheaper car differs in income and history that
the files do not show, and the value is on each issuer's own basis. The cell already holds amount financed against value, so
the value grouping here is the price of the car, not the down payment.

    python3 scripts/auto_rate_vehicle.py --shard K N out.json   --combine DIR data/auto-rate-vehicle.json   --selftest
"""
import datetime as dt, glob, hashlib, json, os, re, statistics, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_state_excess as S
import auto_offer_twins as T
from auto_realized_return import fetch_retry
MIN_CELL = 50; MIN_MAKE = 2000
AGES = ["0 or less", "1-2", "3-5", "6-8", "9 and over"]; VALUES = ["under 15,000", "15,000-25,000", "25,000-40,000", "40,000 and over"]
age_band = lambda a: AGES[0] if a <= 0 else AGES[1] if a <= 2 else AGES[2] if a <= 5 else AGES[3] if a <= 8 else AGES[4]
value_band = lambda v: VALUES[0] if v < 15000 else VALUES[1] if v < 25000 else VALUES[2] if v < 40000 else VALUES[3]


def read(stream, since):
    rows = []; c = Counter()
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        g = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear(); c["loans_read"] += 1
        m = re.match(r"^(\d{2})/(\d{4})$", g.get("originationDate", ""))
        if not m: c["no_origination_date"] += 1; continue
        month = f"{m.group(2)}-{m.group(1)}"
        if month < since: c["outside_window"] += 1; continue
        if g.get("subvented", "0") != "0": c["subvented"] += 1; continue
        rate = T._f(g.get("originalInterestRatePercentage")); nu = {"1": "new", "2": "used"}.get(g.get("vehicleNewUsedCode", "")); sc = T._f(g.get("obligorCreditScore"))
        P, n, v = T._f(g.get("originalLoanAmount")), T._f(g.get("originalLoanTerm")), T._f(g.get("vehicleValueAmount"))
        if rate is None or not nu or sc is None or not (300 <= sc <= 850) or not P or not n or not v or P <= 0 or n <= 0 or v <= 0: c["missing_a_field"] += 1; continue
        my = g.get("vehicleModelYear", ""); make = re.sub(r"[^A-Z0-9]", "", g.get("vehicleManufacturerName", "").upper())
        if not re.match(r"^(19|20)\d{2}$", my) or not make: c["no_model_year_or_make"] += 1; continue
        rows.append((month, nu, int(sc // 20 * 20), S.term_band(int(n)), S.ltv_band(P / v * 100), round(rate * 100, 3), age_band(int(m.group(2)) - int(my)), value_band(v), make)); c["kept"] += 1
    return rows, c


def tabulate(rows):
    """rows: (shelf, month, nu, score bin, term band, ltv band, rate, age band, value band, make)."""
    cells = defaultdict(list)
    for r in rows: cells[r[:6]].append(r)
    dev = {"used": [], "new": []}; ncell = Counter()
    for k, v in cells.items():
        if len(v) < MIN_CELL: continue
        med = statistics.median(x[6] for x in v); ncell[k[2]] += 1
        dev[k[2]] += [(round(x[6] - med, 3), x[7], x[8], x[9]) for x in v]
    out = {"cells_in_all": len(cells), "by_new_used": {}}
    for nu, d in dev.items():
        if not d: continue
        N = len(d); mean = sum(x[0] for x in d) / N; tot = sum((x[0] - mean) ** 2 for x in d); mk = Counter(x[3] for x in d); res = {"cells": ncell[nu], "loans": N, "groupings": {}}
        for name, idx, order in (("age", 1, AGES), ("value", 2, VALUES), ("make", 3, None)):
            g = defaultdict(list)
            for x in d: g[x[idx] if idx < 3 or mk[x[3]] >= MIN_MAKE else "OTHER"].append(x[0])
            between = sum(len(v) * (sum(v) / len(v) - mean) ** 2 for v in g.values())
            keys = [k for k in order if k in g] if order else sorted(g)
            res["groupings"][name] = {"share_of_variance_between_groups": round(between / tot, 4) if tot else None,
                                      "groups": {k: {"loans": len(g[k]), "median_deviation": round(statistics.median(g[k]), 2), "share_above_cell_median": round(sum(1 for z in g[k] if z > 0) / len(g[k]), 3)} for k in keys}}
        out["by_new_used"][nu] = res
    return out


def selftest():
    import random
    rnd = random.Random(5); rows = []
    for cell in range(40):
        key = ("S%d" % (cell % 2), "2025-07", "used", 500 + 20 * cell, "61-72", "90-110")
        for i in range(100):
            a = rnd.choice(AGES); rows.append(key + (round(9 + 1.0 * AGES.index(a) + rnd.gauss(0, 0.5), 3), a, rnd.choice(VALUES), rnd.choice(["FORD", "KIA", "BMW"])))
    rows += [("S9", "2025-07", "new", 700, "61-72", "up to 90", 5.0, AGES[0], VALUES[1], "FORD")] * 10
    t = tabulate(rows); u = t["by_new_used"]["used"]["groupings"]; md = [u["age"]["groups"][a]["median_deviation"] for a in AGES]
    ch = [t["cells_in_all"] == 41, t["by_new_used"]["used"]["cells"] == 40, "new" not in t["by_new_used"], u["age"]["share_of_variance_between_groups"] > 0.8, u["value"]["share_of_variance_between_groups"] < 0.01,
          md == sorted(md) and md[4] - md[0] > 3.5, list(u["make"]["groups"]) == ["OTHER"], t["by_new_used"]["used"]["loans"] == 4000]
    print("auto rate vehicle selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


def shard(k, n, out):
    import time; time.sleep(30 * k)
    fl, since, _ = T.files(); mine = [f for i, f in enumerate(fl) if i % n == k]; rows = []; log = []; tmp = os.path.join(tempfile.mkdtemp(), "a.xml")
    for f in mine:
        try:
            sha = fetch_retry(f["file"], to_file=tmp)
            if sha != f["sha256"]: log.append(f"{f['trust']}: checksum differs from the one recorded, left out"); print(log[-1], flush=True); continue
            r, c = read(open(tmp, "rb"), since); rows += [(f["shelf"],) + x for x in r]; log.append(f"{f['trust']} sha256 {sha} kept {c['kept']} of {c['loans_read']} (no model year or make: {c['no_model_year_or_make']})")
        except Exception as e:
            log.append(f"{f['trust']}: error {str(e)[:150]}, left out")
        print(log[-1], flush=True)
    json.dump({"shard": [k, n], "files": len(mine), "rows": rows, "log": log}, open(out, "w", encoding="utf-8")); print("shard", k, n, "rows", len(rows))


def combine(d, out):
    rows = []; log = []; nf = 0
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        x = json.load(open(f, encoding="utf-8")); rows += [tuple(r) for r in x["rows"]]; log += x["log"]; nf += x["files"]
    fl, since, base_sha = T.files()
    r = {"id": "frc:data:auto-rate-vehicle", "generated": dt.date.today().isoformat(), "window": f"loans originated from {since} on", "base_file_sha256": base_sha, "files_in_definition": len(fl), "files_handled": nf,
         "files_left_out": [l for l in log if "left out" in l], "loans_read_into_cells": len(rows), "min_loans_per_cell": MIN_CELL, "min_loans_per_make": MIN_MAKE,
         "definition": "docstring of scripts/auto_rate_vehicle.py at the commit that registered it", "order": "name order for makes; no ranking; no shelf, trust or lender figure"}
    r.update(tabulate(rows))
    r["does_not_establish"] = ["that the car causes the rate: buyers of older or cheaper cars differ in income and history the files do not show", "anything about loans that were not sold into these securities", "what anyone will be offered"]
    r["log"] = log; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, {k: (v["loans"], {g: x["share_of_variance_between_groups"] for g, x in v["groupings"].items()}) for k, v in r["by_new_used"].items()})


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3])
    elif a[:1] == ["--combine"]: combine(a[1], a[2])
    else: sys.exit(__doc__)
