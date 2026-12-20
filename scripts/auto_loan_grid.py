#!/usr/bin/env python3
"""Every filed car loan on one grid: how many loans sit at each credit score and each rate.

Definition, fixed before this reading was run. Known when it was written: the percentile tables of the offer distribution and
its finer cut, and the readings registered on 19 and 20 December 2026. Not known: the grid, or which exact rates are most common.

  files, loans   those of scripts/auto_rate_steps.py (same files, checksums, filter).
  grid           credit score in 5-point bins from 300 to 850; rate in quarter-point bins from 0 up to 36 (a rate of 36 or more
                 goes in the last bin; bin k holds rates above 0.25(k-1) up to 0.25k, bin 0 holds exactly zero).
  slices         new or used, by term band (up to 60, 61-72, 73 and over) and by band of amount financed against the car's
                 value (up to 90, 90-110, 110-130, over 130): 24 slices. Each slice is a list of [score bin, rate bin, loans]
                 for the bins that hold at least one loan.
  common rates   for used and for new cars: the 40 most common exact rates (to two decimals) with the number of loans at each
                 and the number of issuer shelves on which that rate appears at all.
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: among used-car loans with a rate above 15%, the single most common
exact rate ends in .99 or .00 and appears on at least five shelves.

What it cannot establish: why loans pile up at a rate. A legal ceiling in a state, one lender's rate sheet and a dealer's
habit all put many loans on one number, and the files do not say which. The grid shows loans that were written and sold into
securities; it is not a map of what anyone will be offered.

    python3 scripts/auto_loan_grid.py --shard K N out.json   --combine DIR data/auto-loan-grid.json   --selftest
"""
import datetime as dt, glob, hashlib, json, os, re, statistics, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_state_excess as S
import auto_offer_twins as T
from auto_realized_return import fetch_retry
import math
SCORE0, SCORE_STEP, RATE_STEP, RATE_BINS = 300, 5, 0.25, 144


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
        rows.append((nu, S.term_band(int(n)), S.ltv_band(P / v * 100), int(sc), round(rate * 100, 2))); c["kept"] += 1
    return rows, c


def rate_bin(r): return 0 if r <= 0 else min(RATE_BINS, int(math.ceil(round(r / RATE_STEP, 6))))
def score_bin(s): return min((850 - SCORE0) // SCORE_STEP, (s - SCORE0) // SCORE_STEP)


def tabulate(rows):
    """rows: (shelf, nu, term band, ltv band, score, rate)."""
    sl = defaultdict(Counter); exact = {"used": Counter(), "new": Counter()}; shelves = {"used": defaultdict(set), "new": defaultdict(set)}; tot = Counter()
    for sh, nu, tb, lb, sc, r in rows:
        sl[f"{nu}|{tb}|{lb}"][(score_bin(sc), rate_bin(r))] += 1; exact[nu][r] += 1; shelves[nu][r].add(sh); tot[nu] += 1
    out = {"score_from": SCORE0, "score_step": SCORE_STEP, "rate_step": RATE_STEP, "rate_bins": RATE_BINS, "loans": dict(tot),
           "slices": {k: sorted([a, b, n] for (a, b), n in v.items()) for k, v in sorted(sl.items())},
           "common_rates": {nu: [{"rate": r, "loans": n, "shelves": len(shelves[nu][r])} for r, n in sorted(exact[nu].items(), key=lambda t: (-t[1], t[0]))[:40]] for nu in ("used", "new") if exact[nu]}}
    hi = [(n, r) for r, n in exact["used"].items() if r > 15]
    if hi:
        n, r = max(hi); cents = round(r * 100) % 100
        out["expectation"] = {"most_common_used_rate_above_15": r, "loans": n, "shelves": len(shelves["used"][r]), "held": cents in (0, 99) and len(shelves["used"][r]) >= 5}
    return out


def selftest():
    import random
    rnd = random.Random(2); rows = []
    for i in range(20000):
        sh = "S%d" % rnd.randrange(6); r = 17.99 if rnd.random() < 0.2 else round(rnd.uniform(4, 30), 2)
        rows.append((sh, "used", "61-72", "90-110", rnd.randrange(450, 851), r))
    rows += [("S0", "new", "up to 60", "up to 90", 850, 0.0), ("S0", "new", "up to 60", "up to 90", 300, 40.0)]
    t = tabulate(rows); n = t["slices"]["new|up to 60|up to 90"]
    ch = [t["expectation"]["most_common_used_rate_above_15"] == 17.99 and t["expectation"]["held"] and t["expectation"]["shelves"] == 6, sum(x[2] for x in t["slices"]["used|61-72|90-110"]) == 20000,
          sorted(n) == [[0, 144, 1], [110, 0, 1]], rate_bin(0.25) == 1 and rate_bin(0.26) == 2 and rate_bin(17.99) == 72 and rate_bin(18.0) == 72 and rate_bin(18.01) == 73, t["loans"] == {"used": 20000, "new": 2},
          t["common_rates"]["used"][0]["rate"] == 17.99 and len(t["common_rates"]["used"]) == 40]
    print("auto loan grid selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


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
    r = {"id": "frc:data:auto-loan-grid", "generated": dt.date.today().isoformat(), "window": f"loans originated from {since} on", "base_file_sha256": base_sha, "files_in_definition": len(fl), "files_handled": nf,
         "files_left_out": [l for l in log if "left out" in l], "loans_read_into_cells": len(rows), 
         "definition": "docstring of scripts/auto_loan_grid.py at the commit that registered it", "order": "no shelf, trust or lender figure"}
    r.update(tabulate(rows))
    r["does_not_establish"] = ["why loans pile up at a rate: a state ceiling, a rate sheet and a dealer's habit all do it and the files do not say which", "anything about loans that were not sold into these securities", "what anyone will be offered"]
    r["log"] = log; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, r.get("loans"), r.get("expectation"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3])
    elif a[:1] == ["--combine"]: combine(a[1], a[2])
    else: sys.exit(__doc__)
