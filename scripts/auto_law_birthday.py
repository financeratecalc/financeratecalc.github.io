#!/usr/bin/env python3
"""The age the statute names: do car loan rates step up at a different age in Mississippi than in Minnesota?

Definition, fixed before this reading was run. Two states whose statutes set the ceiling by the age of the car (year of sale
minus model year) were found on 2026-12-23, after the Texas and Florida readings:
  Mississippi  Code 63-19-43, as printed in the state regulator's rate charts for 2025 and 2026: used cars up to two years
               21% a year, up to four years 26.75%, older 28.75%. The class changes at age 2 to 3 and at 4 to 5.
  Minnesota    Statutes 53C.09, as read in the 2007 edition (the 2005 to 2025 editions were seen only in extracts): up to one
               year 18%, two or three years 19.75%, older 23.25%. The class changes at age 1 to 2 and at 3 to 4. The section
               itself says a seller may proceed under section 47.59 instead, so the ceiling may not bind at all.
Both states had been placed among the 27 comparison states of auto_age_step, auto_new_year and auto_new_years, as states
without a known line. That was an error of this site's; part C measures what it changed.
Known when this was written: for both states, all ages together, that rates run up to 29.99% (data/auto-state-ceilings.json),
so neither ceiling binds every loan; the Texas and Florida results. Not known: any figure by age for either state.

  files, loans   the trusts, first filings and loan filter of scripts/auto_new_years.py (used, not subvented, score 500 to 619),
                 with every month of origination from 2019-01; age 0 to 7. Comparison: the 27 states less MS and MN.
  A cell         group, origination year, 40-point score band and age; it is used with at least 30 loans in the state and 100 in
                 the comparison.
  B step         for a state and boundary a to a+1: over the year-and-band strata with all four cells, the mean of (median at
                 a+1 minus median at a) less the same in the comparison, weighted by the state's loans at a+1. The share step is
                 the same with the share of loans above 21.00% in place of the median.
  C correction   the seven New Years of auto_new_years for Texas and Florida, two to three, recomputed with the 25 states.
  order          no figure for a shelf, a trust or a lender.

Expectations written before the run, each reported either way:
  E1  Mississippi, age 2 to 3: the rate step is at least +0.75 points.
  E2  Mississippi, age 3 to 4 (no change of class): the rate step is between -0.75 and +0.75.
  E3  Mississippi, age 2 to 3: the share of loans above 21.00% steps up by at least 10 percentage points.
  E4  Minnesota: the rate step at age 3 to 4 is larger than at age 2 to 3, the reverse of Mississippi.
  E5  with the corrected comparison, Texas and Florida stay above zero in at least six of seven New Years, mean at least 1.0.

What it cannot establish: that a statute caused a step, or that any loan is inside or outside a law (banks may lend under
their home state's law, and both statutes have alternatives).

    python3 scripts/auto_law_birthday.py --list L | --shard K N L OUT | --combine DIR L OUT | --selftest
"""
import datetime as dt, glob, hashlib, json, os, re, statistics, sys, tempfile, time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_new_years as N
import auto_offer_twins as T
from auto_realized_return import fetch_retry
STATES = ("MS", "MN", "TX", "FL"); COMP = N.COMPARISON - {"MS", "MN"}


def read(stream):
    rows = []; c = Counter()
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        g = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear(); c["loans_read"] += 1
        m = re.match(r"^(\d{2})/(\d{4})$", g.get("originationDate", "")); my = g.get("vehicleModelYear", "")
        if not m or int(m.group(2)) < 2019 or g.get("subvented", "0") != "0" or g.get("vehicleNewUsedCode", "") != "2" or not re.match(r"^(19|20)\d{2}$", my): continue
        st = g.get("obligorGeographicLocation", "").upper(); grp = st if st in STATES else ("comparison" if st in COMP else None)
        sc = T._f(g.get("obligorCreditScore")); age = int(m.group(2)) - int(my)
        if not grp or sc is None or not (500 <= sc < 620) or not (0 <= age <= 7): continue
        r, P, n, v = (T._f(g.get(k)) for k in ("originalInterestRatePercentage", "originalLoanAmount", "originalLoanTerm", "vehicleValueAmount"))
        if r is None or not P or not n or not v or P <= 0 or n <= 0 or v <= 0: continue
        rows.append((grp, f"{m.group(2)}-{m.group(1)}", age, int((sc - 500) // 40), round(r * 100, 2))); c["kept"] += 1
    return rows, c


def tabulate(rows):
    med = statistics.median; cell = defaultdict(list); byage = defaultdict(list)
    for g, mo, a, b, r in rows: cell[(g, mo[:4], b, a)].append(r); byage[(g, a)].append(r)
    above = lambda v: 100 * sum(1 for x in v if x > 21.0) / len(v)
    st8 = {k: (len(v), med(v), above(v)) for k, v in cell.items()}; strata = sorted({(k[1], k[2]) for k in cell}); steps = []
    for g in STATES:
        for a in range(0, 7):
            use = [(y, b) for y, b in strata if all(st8.get((g, y, b, x), (0,))[0] >= 30 and st8.get(("comparison", y, b, x), (0,))[0] >= 100 for x in (a, a + 1))]
            w = sum(st8[(g, y, b, a + 1)][0] for y, b in use)
            if not w: continue
            f = lambda i: sum(((st8[(g, y, b, a + 1)][i] - st8[(g, y, b, a)][i]) - (st8[("comparison", y, b, a + 1)][i] - st8[("comparison", y, b, a)][i])) * st8[(g, y, b, a + 1)][0] for y, b in use) / w
            steps.append({"state": g, "from_age": a, "to_age": a + 1, "strata": len(use), "loans_at_older_age": w, "rate_step_against_comparison": round(f(1), 2), "share_above_21_step_against_comparison": round(f(2), 1)})
    ages = [{"group": g, "age": a, "loans": len(v), "median_rate": round(med(v), 2), "share_above_21": round(above(v), 1)} for (g, a), v in sorted(byage.items()) if len(v) >= 100]
    S = {(s["state"], s["from_age"]): s for s in steps}; q = lambda s, a, k="rate_step_against_comparison": S[(s, a)][k] if (s, a) in S else None
    ny = N.tabulate([(g, mo, int(mo[:4]) - a, r) for g, mo, a, b, r in rows if g not in ("MS", "MN") and N.period(mo) and N.period(mo)[0] in N.YEARS and 2 <= N.period(mo)[0] - (int(mo[:4]) - a) <= 5])
    m2, m3, s2, n2, n3 = q("MS", 2), q("MS", 3), q("MS", 2, "share_above_21_step_against_comparison"), q("MN", 2), q("MN", 3); ok = lambda *v: all(x is not None for x in v)
    return {"loans": len(rows), "loans_by_group": dict(Counter(r[0] for r in rows)), "by_age": ages, "steps": steps, "new_years_corrected": {"summary": ny["summary"], "changes": ny["changes"]},
            "expectations": {"E1_ms_two_to_three": {"step": m2, "held": ok(m2) and m2 >= 0.75}, "E2_ms_three_to_four": {"step": m3, "held": ok(m3) and -0.75 <= m3 <= 0.75}, "E3_ms_share_above_21": {"step": s2, "held": ok(s2) and s2 >= 10},
                             "E4_mn_reverse": {"two_to_three": n2, "three_to_four": n3, "held": ok(n2, n3) and n3 > n2}, "E5_corrected_new_years": ny["expectations"]["E1_two_to_three"]}}


def selftest():
    import random
    rnd = random.Random(3); rows = []
    for y in range(2019, 2027):
        for mth in range(1, 13):
            for g in STATES + ("comparison",):
                for a in range(0, 7):
                    for i in range(12 if g in ("MS", "MN") else 60):
                        r = 22 + 0.2 * a
                        if (g in ("MS", "TX", "FL") and a <= 2) or (g == "MN" and a <= 3): r -= 3
                        rows.append((g, f"{y}-{mth:02d}", a, i % 3, round(r + rnd.gauss(0, .2), 2)))
    t = tabulate(rows); e = t["expectations"]; S = {(s["state"], s["from_age"]): s["rate_step_against_comparison"] for s in t["steps"]}
    ch = [2.8 < S[("MS", 2)] < 3.2, abs(S[("MS", 3)]) < .2, 2.8 < S[("MN", 3)] < 3.2, abs(S[("MN", 2)]) < .2, "MS" not in COMP, len(COMP) == 25] + [x["held"] for x in e.values()]
    ch.append(not tabulate([(g, m, a, b, 22.0 if g == "MS" else r) for g, m, a, b, r in rows])["expectations"]["E1_ms_two_to_three"]["held"])
    print("auto law birthday selftest:", sum(ch), "of", len(ch), e if not all(ch) else ""); sys.exit(0 if all(ch) else 1)


def combine(d, lst, out):
    rows = []; log = []
    for f in sorted(glob.glob(os.path.join(d, "partial-*.json"))):
        x = json.load(open(f, encoding="utf-8")); rows += [tuple(r) for r in x["rows"]]; log += x["log"]
    L = json.load(open(lst, encoding="utf-8"))
    r = {"id": "frc:data:auto-law-birthday", "generated": dt.date.today().isoformat(), "trusts_in_definition": len(L["trusts"]), "trusts_read": sum(1 for l in log if "sha256" in l), "trusts_left_out": [l for l in log if "left_out" in l],
         "definition": "docstring of scripts/auto_law_birthday.py at the commit that registered it", "order": "no shelf, trust or lender figure"}
    r.update(tabulate(rows)); r["does_not_establish"] = ["that a statute caused a step", "that any loan is inside or outside a law"]; r["files"] = [l for l in log if "sha256" in l]
    r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, r["loans"], r["trusts_read"], "of", r["trusts_in_definition"], json.dumps(r["expectations"]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--list"]: N.make_list(a[1])
    elif a[:1] == ["--shard"]: N.read = read; N.shard(int(a[1]), int(a[2]), a[3], a[4])
    elif a[:1] == ["--combine"]: combine(a[1], a[2], a[3])
    else: sys.exit(__doc__)
