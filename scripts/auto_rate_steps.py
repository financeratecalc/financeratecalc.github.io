#!/usr/bin/env python3
"""How far above the lowest rates of very like loans do the others sit, and does that distance stop at round steps?

Definition, fixed before this reading was run. Known when it was written: the offer distribution and its finer cut
(data/auto-offer-distribution.json, data/auto-offer-twins.json). Not known: any figure of this reading.

Background, not a finding of this reading: studies with lenders' own records describe a rate the lender approves and an amount
a dealer may add up to a limit. The public files carry only the rate on the contract. This reading asks whether the contract
rates alone show a step. It cannot say what any step is caused by.

  files, loans   those of scripts/auto_offer_twins.py (same asset files, checksums compared, same filter), with a usable term
                 and value, an origination month and a numeric credit score.
  cell           issuer shelf | origination month | new or used | credit score in a 20-point bin | term band | band of amount
                 financed against the car's value. A cell is used only with at least 50 loans.
  floor          the 10th percentile (nearest rank) of the rates in the cell.
  distance       rate less the cell's floor, in points, rounded to 0.01, for loans at or above the floor.
  figures        pooled over all cells, and separately for terms up to 60 months and longer: the number of cells and loans;
                 the share of loans at the floor (distance 0.00); the share in each 0.25-point interval (lo, hi] up to 5
                 points and above; the distance half, three quarters and nine tenths of loans are at or below; and for each
                 boundary c from 1.00 to 3.50 in steps of 0.25 the cliff index: the share in (c - 0.25, c] divided by the
                 share in (c, c + 0.25].
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: pooled, the largest cliff index among the boundaries 1.00 to 3.50
falls at 2.00 or at 2.50.

What it cannot establish: that a distance is an amount added by a dealer, or anything a dealer or a lender did. Loans in one
cell still differ in income, the car and the exact score, term and value, and all of that is in the distance. Rates are often
set on a grid, which by itself makes distances fall on quarter points; the cliff index compares neighbouring intervals for
that reason and does not count quarter points.

    python3 scripts/auto_rate_steps.py --shard K N out.json   --combine DIR data/auto-rate-steps.json   --selftest
"""
import datetime as dt, glob, hashlib, json, math, os, re, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_state_excess as S
import auto_offer_twins as T
from auto_realized_return import fetch_retry
MIN_CELL = 50; EDGES = [round(0.25 * i, 2) for i in range(0, 21)]; BOUNDS = [round(1 + 0.25 * i, 2) for i in range(0, 11)]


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
        rows.append((month, nu, int(sc // 20 * 20), S.term_band(int(n)), S.ltv_band(P / v * 100), round(rate * 100, 3))); c["kept"] += 1
    return rows, c


def tabulate(rows):
    """rows: (shelf, month, nu, score bin, term band, ltv band, rate)."""
    cells = defaultdict(list)
    for r in rows: cells[r[:6]].append(r[6])
    groups = {"all terms": [], "terms up to 60 months": [], "terms over 60 months": []}; ncell = Counter(); below = Counter(); shelves = set()
    for k, v in cells.items():
        if len(v) < MIN_CELL: continue
        v.sort(); floor = v[max(0, math.ceil(0.10 * len(v)) - 1)]; g = "terms up to 60 months" if k[4] == "up to 60" else "terms over 60 months"; shelves.add(k[0])
        d = [round(x - floor, 2) for x in v if x >= floor]
        for name in ("all terms", g): groups[name] += d; ncell[name] += 1; below[name] += len(v) - len(d)
    out = {"cells_in_all": len(cells), "shelves_with_a_cell": len(shelves), "groups": {}}
    for name, d in groups.items():
        if not d: continue
        d.sort(); N = len(d); pc = lambda p: d[max(0, math.ceil(p * N) - 1)]
        share = {"at the floor": round(sum(1 for x in d if x == 0) / N, 4)}
        for lo, hi in zip(EDGES, EDGES[1:]): share[f"({lo:.2f}, {hi:.2f}]"] = round(sum(1 for x in d if lo < x <= hi) / N, 4)
        share["over 5.00"] = round(sum(1 for x in d if x > 5) / N, 4)
        cnt = lambda lo, hi: sum(1 for x in d if lo < x <= hi)
        cliff = {f"{c:.2f}": (round(cnt(c - 0.25, c) / cnt(c, c + 0.25), 3) if cnt(c, c + 0.25) else None) for c in BOUNDS}
        best = max((v, k) for k, v in cliff.items() if v is not None)
        out["groups"][name] = {"cells": ncell[name], "loans_at_or_above_floor": N, "loans_below_floor": below[name], "distance_half_at_or_below": pc(0.5), "distance_three_quarters_at_or_below": pc(0.75),
                               "distance_nine_tenths_at_or_below": pc(0.9), "share": share, "cliff_index": cliff, "largest_cliff_at": best[1], "largest_cliff_index": best[0]}
    return out


def selftest():
    import random
    rnd = random.Random(11); rows = []
    for cell in range(60):                       # each cell: one lowest rate, most loans up to 2.00 points above it, a thin tail beyond
        base = rnd.choice([7.49, 8.99, 10.24, 12.49]); key = ("S%d" % (cell % 3), "2025-%02d" % (6 + cell % 6), "used", 500 + 20 * (cell // 6), "61-72" if cell % 2 else "up to 60", "90-110")
        for i in range(120): rows.append(key + (round(base + (0 if i < 20 else rnd.uniform(0.01, 2.0) if rnd.random() < 0.85 else rnd.uniform(2.01, 4.0)), 3),))
    rows += [("S9", "2025-07", "new", 700, "61-72", "up to 90", 5.0)] * 10       # a cell too small to use
    t = tabulate(rows); a = t["groups"]["all terms"]
    ch = [t["cells_in_all"] == 61, a["cells"] == 60, a["largest_cliff_at"] == "2.00", a["share"]["at the floor"] > 0.1, a["loans_at_or_above_floor"] + a["loans_below_floor"] == 60 * 120,
          set(t["groups"]) == {"all terms", "terms up to 60 months", "terms over 60 months"}, t["shelves_with_a_cell"] == 3, abs(sum(a["share"].values()) - 1) < 0.01, a["loans_below_floor"] == 0]
    print("auto rate steps selftest:", sum(ch), "of", len(ch), "| largest cliff at", a["largest_cliff_at"], a["largest_cliff_index"]); sys.exit(0 if all(ch) else 1)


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
    r = {"id": "frc:data:auto-rate-steps", "generated": dt.date.today().isoformat(), "window": f"loans originated from {since} on", "base_file_sha256": base_sha, "files_in_definition": len(fl), "files_handled": nf,
         "files_left_out": [l for l in log if "left out" in l], "loans_read_into_cells": len(rows), "min_loans_per_cell": MIN_CELL, "definition": "docstring of scripts/auto_rate_steps.py at the commit that registered it",
         "order": "no shelf, trust or lender figure"}
    r.update(tabulate(rows))
    r["does_not_establish"] = ["that a distance is an amount added by a dealer, or anything a dealer or a lender did", "that loans in one cell are alike: income, the car and the exact score, term and value all differ and are in the distance",
                               "anything about loans that were not sold into these securities", "what anyone will be offered"]
    r["log"] = log; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); a = r["groups"].get("all terms", {}); print("wrote", out, "cells", a.get("cells"), "loans", a.get("loans_at_or_above_floor"), "largest cliff at", a.get("largest_cliff_at"), a.get("largest_cliff_index"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3])
    elif a[:1] == ["--combine"]: combine(a[1], a[2])
    else: sys.exit(__doc__)
