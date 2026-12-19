#!/usr/bin/env python3
"""Among very like car loans, does the rate go with a second signer and with whether income and employment were checked?

Definition, fixed before this reading was run. Known when it was written: data/auto-rate-steps.json and data/auto-rate-signer.json.
Not known: any figure here.

  files, loans   those of scripts/auto_rate_steps.py (same files, checksums, filter).
  cell           as in auto_rate_steps.py: issuer shelf | origination month | new or used | 20-point score bin | term band |
                 band of amount financed against value; used only with at least 50 loans.
  deviation      the loan's rate less the median rate of its cell, in points.
  groups         second signer: coObligorIndicator as filed (true, false; anything else "not filed");
                 income check: obligorIncomeVerificationLevelCode as filed (the code itself; empty is "not filed");
                 employment check: obligorEmploymentVerificationCode as filed (the code itself; empty is "not filed").
                 The codes are printed as filed. Their meaning is taken from the SEC's own schedule when the result is written up.
  figures        for used and for new cars separately: loans; for each grouping the share of the variance of the deviation
                 that lies between its groups, and per group the number of loans, the median deviation and the share of loans
                 above their cell's median. Further, the same three groupings computed only inside cells in which the
                 grouping takes at least two values with 10 loans each (so that a lender that files one value for every
                 loan does not enter), with the number of such cells.
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: for used cars, inside cells where both occur, loans with a second
signer have a lower median deviation than loans without one.

What it cannot establish: that adding a signer or handing over a pay slip lowers a rate. Who brings a second signer and whose
income a lender chooses to check are not random, and the score in the cell is the first signer's only.

    python3 scripts/auto_rate_signer.py --shard K N out.json   --combine DIR data/auto-rate-signer.json   --selftest
"""
import datetime as dt, glob, hashlib, json, os, re, statistics, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_state_excess as S
import auto_offer_twins as T
from auto_realized_return import fetch_retry
MIN_CELL = 50; NAMES = ("second signer", "income check", "employment check")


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
        co = g.get("coObligorIndicator", "").lower(); co = co if co in ("true", "false") else "not filed"
        rows.append((month, nu, int(sc // 20 * 20), S.term_band(int(n)), S.ltv_band(P / v * 100), round(rate * 100, 3), co, g.get("obligorIncomeVerificationLevelCode", "") or "not filed", g.get("obligorEmploymentVerificationCode", "") or "not filed")); c["kept"] += 1
    return rows, c


def _group(d, idx):
    N = len(d)
    if not N: return {"loans": 0}
    mean = sum(x[0] for x in d) / N; tot = sum((x[0] - mean) ** 2 for x in d); g = defaultdict(list)
    for x in d: g[x[idx]].append(x[0])
    between = sum(len(v) * (sum(v) / len(v) - mean) ** 2 for v in g.values())
    return {"loans": N, "share_of_variance_between_groups": round(between / tot, 4) if tot else None,
            "groups": {k: {"loans": len(g[k]), "median_deviation": round(statistics.median(g[k]), 2), "share_above_cell_median": round(sum(1 for z in g[k] if z > 0) / len(g[k]), 3)} for k in sorted(g)}}


def tabulate(rows):
    """rows: (shelf, month, nu, score bin, term band, ltv band, rate, second signer, income code, employment code)."""
    cells = defaultdict(list)
    for r in rows: cells[r[:6]].append(r)
    dev = {"used": [], "new": []}; mixed = {nu: {1: [], 2: [], 3: []} for nu in dev}; nmixed = {nu: Counter() for nu in dev}; ncell = Counter()
    for k, v in cells.items():
        if len(v) < MIN_CELL: continue
        med = statistics.median(x[6] for x in v); ncell[k[2]] += 1; d = [(round(x[6] - med, 3), x[7], x[8], x[9]) for x in v]; dev[k[2]] += d
        for idx in (1, 2, 3):
            if sum(1 for n in Counter(x[idx] for x in d).values() if n >= 10) >= 2: mixed[k[2]][idx] += d; nmixed[k[2]][idx] += 1
    out = {"cells_in_all": len(cells), "by_new_used": {}}
    for nu, d in dev.items():
        if not d: continue
        out["by_new_used"][nu] = {"cells": ncell[nu], "loans": len(d), "all_cells": {NAMES[i - 1]: _group(d, i) for i in (1, 2, 3)},
                                  "cells_where_it_varies": {NAMES[i - 1]: dict(_group(mixed[nu][i], i), cells=nmixed[nu][i]) for i in (1, 2, 3)}}
    return out


def selftest():
    import random
    rnd = random.Random(5); rows = []
    for cell in range(40):
        key = ("S%d" % (cell % 2), "2025-07", "used", 500 + 20 * cell, "61-72", "90-110")
        for i in range(100):
            co = "true" if (cell % 2 and rnd.random() < 0.3) else "false"; rows.append(key + (round(9 - (1.0 if co == "true" else 0) + rnd.gauss(0, 0.5), 3), co, "2", "1" if cell % 2 else "3"))
    rows += [("S9", "2025-07", "new", 700, "61-72", "up to 90", 5.0, "false", "2", "1")] * 10
    t = tabulate(rows); u = t["by_new_used"]["used"]; w = u["cells_where_it_varies"]
    ch = [t["cells_in_all"] == 41, u["cells"] == 40, "new" not in t["by_new_used"], w["second signer"]["cells"] == 20, w["second signer"]["loans"] == 2000,
          w["second signer"]["groups"]["true"]["median_deviation"] < w["second signer"]["groups"]["false"]["median_deviation"] - 0.5, w["income check"]["loans"] == 0, w["employment check"]["cells"] == 0,
          set(u["all_cells"]["employment check"]["groups"]) == {"1", "3"}, u["loans"] == 4000]
    print("auto rate signer selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


def shard(k, n, out):
    import time; time.sleep(30 * k)
    fl, since, _ = T.files(); mine = [f for i, f in enumerate(fl) if i % n == k]; rows = []; log = []; tmp = os.path.join(tempfile.mkdtemp(), "a.xml")
    for f in mine:
        try:
            sha = fetch_retry(f["file"], to_file=tmp)
            if sha != f["sha256"]: log.append(f"{f['trust']}: checksum differs from the one recorded, left out"); print(log[-1], flush=True); continue
            r, c = read(open(tmp, "rb"), since); rows += [(f["shelf"],) + x for x in r]; log.append(f"{f['trust']} sha256 {sha} kept {c['kept']} of {c['loans_read']}")
        except Exception as e:
            log.append(f"{f['trust']}: error {str(e)[:150]}, left out")
        print(log[-1], flush=True)
    json.dump({"shard": [k, n], "files": len(mine), "rows": rows, "log": log}, open(out, "w", encoding="utf-8")); print("shard", k, n, "rows", len(rows))


def combine(d, out):
    rows = []; log = []; nf = 0
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        x = json.load(open(f, encoding="utf-8")); rows += [tuple(r) for r in x["rows"]]; log += x["log"]; nf += x["files"]
    fl, since, base_sha = T.files()
    r = {"id": "frc:data:auto-rate-signer", "generated": dt.date.today().isoformat(), "window": f"loans originated from {since} on", "base_file_sha256": base_sha, "files_in_definition": len(fl), "files_handled": nf,
         "files_left_out": [l for l in log if "left out" in l], "loans_read_into_cells": len(rows), "min_loans_per_cell": MIN_CELL, 
         "definition": "docstring of scripts/auto_rate_signer.py at the commit that registered it", "order": "no shelf, trust or lender figure"}
    r.update(tabulate(rows))
    r["does_not_establish"] = ["that adding a signer or proving income lowers a rate: who brings a signer and whose income is checked are not random", "anything about loans that were not sold into these securities", "what anyone will be offered"]
    r["log"] = log; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, {k: v["loans"] for k, v in r["by_new_used"].items()})


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3])
    elif a[:1] == ["--combine"]: combine(a[1], a[2])
    else: sys.exit(__doc__)
