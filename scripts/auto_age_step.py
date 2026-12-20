#!/usr/bin/env python3
"""One model year older: does the rate step up where the statute's class changes, and only there?

Definition, fixed before this reading was run. Known when it was written: data/auto-addon-tables.json (in Texas and Florida the
upper line of each age class sits on the statute's add-on converted to an annual rate) and data/auto-line-ltv.json. The
statutes as read on 2026-12-20: Florida allows $11 per $100 a year on a used car up to two model years old, $15 up to four,
$17 beyond; Texas $10, $12.50, $15 at the same ages. So within one state, the same lenders and the same months, a car one
model year older falls in a class with a higher ceiling. Not known: any figure by single year of age.

  files, loans   those of scripts/auto_state_ceilings.py (same files, checksums, filter, used cars), with a four-digit model
                 year; age = year of origination minus model year, 0 to 10; loan-to-value as in scripts/auto_line_ltv.py.
  groups         TX, FL, and "comparison": the 27 states whose upper line is 29.99% (COMPARISON below). CT and MD are
                 tabulated the same way and reported without an expectation (their statutes, as read, step at age 2 to 3).
  per cell       group, age and 20-point score bin from 500 to 619, with at least 100 loans: loans, median rate, median
                 loan-to-value.
  a step         for a group and a boundary (age a to a+1): over the six score bins that have both cells in that group and in
                 the comparison group, the mean, weighted by the group's loans at age a+1, of (median at a+1 minus median at
                 a). The step "against comparison" is the group's step minus the comparison group's step over the same bins
                 with the same weights.
  order          no figure for a shelf, a trust or a lender.

Expectations written before the run, each reported either way:
  E1 (rate)  the rate step against comparison is at least +0.75 points at each of: Texas age 4 to 5, Florida age 4 to 5,
             Florida age 2 to 3.
  E2 (placebo) at Florida age 3 to 4 and Texas age 3 to 4, where the class does not change, the rate step against comparison
             is between -0.5 and +0.5.
  E3 (loan size) at Florida age 2 to 3, the largest change of ceiling, the loan-to-value step against comparison is -1.0
             points or lower (a looser ceiling, less of the price of risk carried in the amount lent).

What it cannot establish: that a ceiling caused a step; cars of different ages differ and lenders treat them differently
everywhere, which is why each step is set against the same step in the comparison states. The age classes follow the
statutes as read (model year against year of sale). No loan is shown to be inside or outside a law.

    python3 scripts/auto_age_step.py --shard K N out.json   --combine DIR data/auto-age-step.json   --selftest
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
TREATED = ("TX", "FL", "CT", "MD"); MIN_CELL = 100; BINS = (500, 520, 540, 560, 580, 600)
E1 = (("TX", 4), ("FL", 4), ("FL", 2)); E2 = (("FL", 3), ("TX", 3)); E3 = ("FL", 2)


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
        st = g.get("obligorGeographicLocation", "").upper(); grp = st if st in TREATED else ("comparison" if st in COMPARISON else None)
        if not grp: c["other_state"] += 1; continue
        my = g.get("vehicleModelYear", "")
        if not re.match(r"^(19|20)\d{2}$", my): c["no_model_year"] += 1; continue
        age = int(m.group(2)) - int(my); ltv = round(P / v * 100, 1)
        if not (0 <= age <= 10): c["age_outside_0_10"] += 1; continue
        if ltv > 250: c["ltv_over_250"] += 1; continue
        if not (500 <= sc < 620): c["score_outside_500_619"] += 1; continue
        rows.append((grp, age, int(sc // 20 * 20), round(rate * 100, 2), ltv)); c["kept"] += 1
    return rows, c


def tabulate(rows):
    """rows: (shelf, group, age, score bin, rate, ltv)."""
    med = statistics.median; by = defaultdict(list)
    for sh, grp, age, b, r, l in rows: by[(grp, age, b)].append((r, l))
    cell = {k: {"loans": len(v), "rate": med(x[0] for x in v), "ltv": med(x[1] for x in v)} for k, v in by.items() if len(v) >= MIN_CELL}
    out = {"loans": len(rows), "by_age": [], "steps": []}
    for grp in TREATED + ("comparison",):
        for age in range(0, 11):
            v = [x for b in BINS for x in by.get((grp, age, b), [])]
            if len(v) >= MIN_CELL: out["by_age"].append({"group": grp, "age": age, "loans": len(v), "median_rate": round(med(x[0] for x in v), 2), "median_ltv": round(med(x[1] for x in v), 1)})

    def step(grp, a):
        bs = [b for b in BINS if all((g2, x, b) in cell for g2 in (grp, "comparison") for x in (a, a + 1))]; w = sum(cell[(grp, a + 1, b)]["loans"] for b in bs)
        if not w: return None
        f = lambda g2, key: sum((cell[(g2, a + 1, b)][key] - cell[(g2, a, b)][key]) * cell[(grp, a + 1, b)]["loans"] for b in bs) / w
        return {"group": grp, "from_age": a, "to_age": a + 1, "score_bins_used": len(bs), "loans_at_older_age": w, "rate_step": round(f(grp, "rate"), 2), "rate_step_comparison": round(f("comparison", "rate"), 2),
                "rate_step_against_comparison": round(f(grp, "rate") - f("comparison", "rate"), 2), "ltv_step": round(f(grp, "ltv"), 2), "ltv_step_comparison": round(f("comparison", "ltv"), 2),
                "ltv_step_against_comparison": round(f(grp, "ltv") - f("comparison", "ltv"), 2)}
    S2 = {}
    for grp in TREATED:
        for a in range(0, 8):
            s = step(grp, a)
            if s: out["steps"].append(s); S2[(grp, a)] = s
    g = lambda k, key: S2[k][key] if k in S2 else None
    e1 = [{"group": k[0], "from_age": k[1], "rate_step_against_comparison": g(k, "rate_step_against_comparison"), "held": g(k, "rate_step_against_comparison") is not None and g(k, "rate_step_against_comparison") >= 0.75} for k in E1]
    e2 = [{"group": k[0], "from_age": k[1], "rate_step_against_comparison": g(k, "rate_step_against_comparison"), "held": g(k, "rate_step_against_comparison") is not None and -0.5 <= g(k, "rate_step_against_comparison") <= 0.5} for k in E2]
    l3 = g(E3, "ltv_step_against_comparison")
    out["expectations"] = {"E1_rate": {"cells": e1, "held": all(x["held"] for x in e1)}, "E2_placebo": {"cells": e2, "held": all(x["held"] for x in e2)}, "E3_loan_size": {"group": E3[0], "from_age": E3[1], "ltv_step_against_comparison": l3, "held": l3 is not None and l3 <= -1.0}}
    return out


def selftest():
    import random
    rnd = random.Random(11); rows = []
    for grp in ("TX", "FL", "comparison"):
        for age in range(0, 8):
            for b in BINS:
                for i in range(150):
                    r = 15 + 0.3 * age; l = 120 - 0.5 * age
                    if grp == "TX" and age >= 5: r += 2
                    if grp == "FL" and age >= 5: r += 2
                    if grp == "FL" and age >= 3: r += 3; l -= 4
                    rows.append(("S", grp, age, b, round(r + rnd.gauss(0, 0.2), 2), round(l + rnd.gauss(0, 0.5), 1)))
    t = tabulate(rows); s = {(x["group"], x["from_age"]): x for x in t["steps"]}; e = t["expectations"]
    ch = [1.7 < s[("TX", 4)]["rate_step_against_comparison"] < 2.3, 2.7 < s[("FL", 2)]["rate_step_against_comparison"] < 3.3, abs(s[("TX", 3)]["rate_step_against_comparison"]) < 0.3, e["E1_rate"]["held"], e["E2_placebo"]["held"], e["E3_loan_size"]["held"],
          -4.5 < s[("FL", 2)]["ltv_step_against_comparison"] < -3.5, s[("FL", 2)]["score_bins_used"] == 6, len([x for x in t["by_age"] if x["group"] == "comparison"]) == 8]
    t2 = tabulate([r for r in rows if not (r[1] == "FL" and r[2] >= 3)] + [(a, b, c, d, e2 - 3, f + 4) for a, b, c, d, e2, f in rows if b == "FL" and c >= 3])
    ch.append(t2["expectations"]["E1_rate"]["held"] is False and t2["expectations"]["E3_loan_size"]["held"] is False)
    print("auto age step selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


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
    r = {"id": "frc:data:auto-age-step", "generated": dt.date.today().isoformat(), "window": f"loans originated from {since} on", "base_file_sha256": base_sha, "files_in_definition": len(fl), "files_handled": nf,
         "files_left_out": [l for l in log if "left out" in l], 
         "definition": "docstring of scripts/auto_age_step.py at the commit that registered it", "order": "no shelf, trust or lender figure"}
    r.update(tabulate(rows))
    r["does_not_establish"] = ["that a ceiling caused a step: cars of different ages differ everywhere, which is why each step is set against the comparison states", "anything about loans that were not sold into these securities", "what anyone will be offered"]
    r["log"] = log; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, r.get("loans"), len(r.get("steps", [])), r.get("expectations"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3])
    elif a[:1] == ["--combine"]: combine(a[1], a[2])
    else: sys.exit(__doc__)
