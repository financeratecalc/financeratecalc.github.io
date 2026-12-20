#!/usr/bin/env python3
"""New Year's Day: when the calendar year turns, does the same car cost more to finance in Texas and Florida?

Definition, fixed before this reading was run. Known when it was written: data/auto-age-step.json (borrowers scoring 500 to
619 carry a median rate about 2.7 points lower on cars up to two model years old in Texas and Florida than in the comparison
states, and the difference is gone at three) and the statutes as read on 2026-12-20, which class a used car by its model
year against the year of the sale. If the class follows the calendar, a 2023 model sold in December 2025 is two years old and
the same car sold in January 2026 is three. Not known: any figure by month of origination.

  files, loans   those of scripts/auto_state_ceilings.py (same files, checksums, filter, used cars), credit score 500 to 619,
                 model years 2021 to 2024, originated from 2025-10 to 2026-03.
  groups         TX, FL, and "comparison": the 27 states whose upper line is 29.99% (COMPARISON below).
  before, after  before: originated 2025-10, 2025-11 or 2025-12. after: 2026-01, 2026-02 or 2026-03.
  per cell       group, model year and period with at least 100 loans: loans and median rate. Also loans and median rate for
                 each single month with at least 50 loans.
  the change     for a group and model year: median rate after minus median rate before. "Against comparison": the group's
                 change minus the comparison group's change for the same model year.
  order          no figure for a shelf, a trust or a lender.

Expectations written before the run, each reported either way:
  E1  model year 2023 (two years old before, three after): the change against comparison is at least +1.5 points in Florida
      and at least +1.0 in Texas.
  E2  model years 2022 and 2024 (no class change at this New Year): the change against comparison is between -0.75 and
      +0.75 in both states.
Model year 2021 (four years old before, five after, the second class change) is reported without an expectation.

What it cannot establish: that a statute caused a change; rates move from month to month for many reasons, which is why each
change is set against the same cars in the comparison states. The month of origination is as filed. No loan is shown to be
inside or outside a law.

    python3 scripts/auto_new_year.py --shard K N out.json   --combine DIR data/auto-new-year.json   --selftest
"""
import datetime as dt, glob, hashlib, json, os, re, statistics, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_state_excess as S
import auto_offer_twins as T
from auto_realized_return import fetch_retry
import math


COMPARISON = {"AL", "AR", "AZ", "CA", "DE", "GA", "IA", "IL", "KS", "LA", "MN", "MO", "MS", "NC", "NJ", "NM", "NV", "NY", "OR", "PA", "SC", "TN", "UT", "VA", "WA", "WI", "WV"}
GROUPS = ("TX", "FL", "comparison"); YEARS = (2021, 2022, 2023, 2024); BEFORE = ("2025-10", "2025-11", "2025-12"); AFTER = ("2026-01", "2026-02", "2026-03"); MIN_CELL, MIN_MONTH = 100, 50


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
        if nu != "used": c["new_left_out"] += 1; continue
        st = g.get("obligorGeographicLocation", "").upper(); grp = st if st in ("TX", "FL") else ("comparison" if st in COMPARISON else None)
        if not grp: c["other_state"] += 1; continue
        if not (500 <= sc < 620): c["score_outside_500_619"] += 1; continue
        my = g.get("vehicleModelYear", "")
        if not re.match(r"^20\d{2}$", my) or int(my) not in YEARS: c["model_year_outside_2021_2024"] += 1; continue
        if month not in BEFORE and month not in AFTER: c["month_outside_2025_10_to_2026_03"] += 1; continue
        rows.append((grp, int(my), month, round(rate * 100, 2))); c["kept"] += 1
    return rows, c


def tabulate(rows):
    """rows: (shelf, group, model year, month, rate)."""
    med = statistics.median; per = defaultdict(list); mon = defaultdict(list)
    for sh, grp, my, month, r in rows: per[(grp, my, "before" if month in BEFORE else "after")].append(r); mon[(grp, my, month)].append(r)
    out = {"loans": len(rows), "cells": [], "months": [], "changes": []}
    for grp in GROUPS:
        for my in YEARS:
            for p in ("before", "after"):
                v = per.get((grp, my, p), [])
                if len(v) >= MIN_CELL: out["cells"].append({"group": grp, "model_year": my, "period": p, "loans": len(v), "median_rate": round(med(v), 2)})
            for month in BEFORE + AFTER:
                v = mon.get((grp, my, month), [])
                if len(v) >= MIN_MONTH: out["months"].append({"group": grp, "model_year": my, "month": month, "loans": len(v), "median_rate": round(med(v), 2)})
    C = {(x["group"], x["model_year"], x["period"]): x for x in out["cells"]}; ch = {}
    for grp in ("TX", "FL"):
        for my in YEARS:
            ks = [(g2, my, p) for g2 in (grp, "comparison") for p in ("before", "after")]
            if not all(q in C for q in ks): continue
            own = C[(grp, my, "after")]["median_rate"] - C[(grp, my, "before")]["median_rate"]; cmp_ = C[("comparison", my, "after")]["median_rate"] - C[("comparison", my, "before")]["median_rate"]
            x = {"group": grp, "model_year": my, "loans_before": C[(grp, my, "before")]["loans"], "loans_after": C[(grp, my, "after")]["loans"], "median_before": C[(grp, my, "before")]["median_rate"], "median_after": C[(grp, my, "after")]["median_rate"],
                 "change": round(own, 2), "change_comparison": round(cmp_, 2), "change_against_comparison": round(own - cmp_, 2)}
            out["changes"].append(x); ch[(grp, my)] = x["change_against_comparison"]
    e1 = [{"group": g2, "model_year": 2023, "at_least": lim, "change_against_comparison": ch.get((g2, 2023)), "held": ch.get((g2, 2023)) is not None and ch[(g2, 2023)] >= lim} for g2, lim in (("FL", 1.5), ("TX", 1.0))]
    e2 = [{"group": g2, "model_year": my, "change_against_comparison": ch.get((g2, my)), "held": ch.get((g2, my)) is not None and -0.75 <= ch[(g2, my)] <= 0.75} for g2 in ("TX", "FL") for my in (2022, 2024)]
    out["expectations"] = {"E1_new_year": {"cells": e1, "held": all(x["held"] for x in e1)}, "E2_other_years": {"cells": e2, "held": all(x["held"] for x in e2)}}
    return out


def selftest():
    import random
    rnd = random.Random(12); rows = []
    for grp in GROUPS:
        for my in YEARS:
            for month in BEFORE + AFTER:
                for i in range(60):
                    r = 20 + (0.2 if month in AFTER else 0)
                    if grp in ("TX", "FL") and my >= 2023 and not (my == 2023 and month in AFTER): r -= 2.5
                    rows.append(("S", grp, my, month, round(r + rnd.gauss(0, 0.2), 2)))
    t = tabulate(rows); c = {(x["group"], x["model_year"]): x for x in t["changes"]}
    ch = [2.2 < c[("FL", 2023)]["change_against_comparison"] < 2.8, abs(c[("TX", 2022)]["change_against_comparison"]) < 0.3, abs(c[("TX", 2024)]["change_against_comparison"]) < 0.3, t["expectations"]["E1_new_year"]["held"], t["expectations"]["E2_other_years"]["held"],
          len(t["cells"]) == 24, len(t["months"]) == 72, c[("FL", 2023)]["loans_before"] == 180]
    t2 = tabulate([r for r in rows if r[2] in BEFORE] + [(a, b, c2, d, e - (2.5 if b != "comparison" and c2 == 2023 else 0)) for a, b, c2, d, e in rows if d in AFTER])
    ch.append(t2["expectations"]["E1_new_year"]["held"] is False)
    print("auto new year selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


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
    r = {"id": "frc:data:auto-new-year", "generated": dt.date.today().isoformat(), "window": f"loans originated from {since} on", "base_file_sha256": base_sha, "files_in_definition": len(fl), "files_handled": nf,
         "files_left_out": [l for l in log if "left out" in l], 
         "definition": "docstring of scripts/auto_new_year.py at the commit that registered it", "order": "no shelf, trust or lender figure"}
    r.update(tabulate(rows))
    r["does_not_establish"] = ["that a statute caused a change: rates move from month to month for many reasons, which is why each change is set against the comparison states", "anything about loans that were not sold into these securities", "what anyone will be offered"]
    r["log"] = log; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, r.get("loans"), len(r.get("changes", [])), r.get("expectations"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3])
    elif a[:1] == ["--combine"]: combine(a[1], a[2])
    else: sys.exit(__doc__)
