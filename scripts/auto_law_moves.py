#!/usr/bin/env python3
"""A statute moved the age. Did the loans move with it? And four more states read from their statutes first.

Definition, fixed before this reading was run. Statutes read on 2026-12-23; age is the year of the loan minus the model year:
  North Carolina  G.S. 25A-15(c). Contracts before 1 October 2023: 18% at one and two years, 20% at three, 22% at four, 29% at
                  five and older. From that date (S.L. 2023-60): 20% at one to three, 26% at four and five, 30% at six and
                  older. So a rate above 23% was open from age five before, and is open from age four after.
  Iowa            Code 322.19: 2% a month up to two years, 2.25% a month older (24% and 27% a year).
  Louisiana       R.S. 6:969.10: 24% up to two years, 27% up to four, 33% older.
  Pennsylvania    12 Pa.C.S. 6243(e): 18% up to two years, 21% older.
  Georgia         Code 10-1-33: $13, $15 and $17 per $100 a year by the same ages, but subsection (d) lets buyer and seller agree
                  any charge in writing above $5,000 financed. The classes should therefore leave no mark.
All five had been among this site's comparison states. The other 20 (OTHERS) were not read statute by statute: a published
50-state table and searches named no age class for them. The last expectation is a check on that.
Known when this was written: data/auto-law-birthday.json (the 25 states together by age; MS, MN, TX, FL by age), and that in
each of these states, all ages together, rates run up to 29.99%. Not known: any figure by age for any of the 25 states alone,
or for North Carolina before and after the change.

  files, loans   as in scripts/auto_law_birthday.py (scores 500 to 619, used, not subvented, from 2019-01, age 0 to 7), all 27.
  a step         for a state, a threshold and a boundary a to a+1: over strata of year (2023 split at 1 October) and 40-point
                 score band with at least 30 loans in the state and 100 in the 20 other states at both ages, the change in the
                 share of loans above the threshold less the same change in the 20 states, weighted by the state's loans at a+1.
  order          no figure for a shelf, a trust or a lender.

Expectations written before the run, each reported either way:
  E1  North Carolina before October 2023, above 23%: the step at four to five is at least 20 points, and at least 15 more than
      the step at three to four.
  E2  North Carolina from October 2023, above 23%: the step at three to four is at least 20 points, and at least 15 more than
      the step at four to five. (The break has moved one year.)
  E3  Iowa, above 24%: the step at two to three is at least 15 points.
  E4  Louisiana, above 24%: the step at two to three is at least 15 points.
  E5  Pennsylvania, above 18%: the step at two to three is at least 15 points.
  E6  Georgia, above 22.5%: the steps at two to three and at four to five are both within 10 points of zero.
  E7  none of the 20 other states has a step of 15 points or more, up or down, above 21%, at any boundary from one to two up
      to six to seven (each against the other 19; boundaries with at least 500 loans at a+1).

What it cannot establish: that a statute caused a step, or that any loan is inside or outside a law. Lenders changed other
things in October 2023 too. A state missing from E7's exceptions is not shown to have no age class.

    python3 scripts/auto_law_moves.py --list L | --shard K N L OUT | --combine DIR L OUT | --selftest
"""
import datetime as dt, glob, hashlib, json, os, sys
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_new_years as N, auto_law_birthday as B
READ = ("NC", "IA", "LA", "PA", "GA"); OTHERS = tuple(sorted(N.COMPARISON - {"MS", "MN"} - set(READ))); BOUNDS = range(0, 7)


def stratum(mo): return mo[:4] if mo[:4] != "2023" else ("2023a" if mo < "2023-10" else "2023b")


def tabulate(rows):
    cell = defaultdict(list)
    for g, mo, a, b, r in rows:
        if g in READ or g in OTHERS: cell[(g, stratum(mo), b, a)].append(r)
    strata = sorted({(k[1], k[2]) for k in cell}); memo = {}

    def cnt(g, s, b, a, t):
        k = (g, s, b, a, t)
        if k not in memo: v = cell.get((g, s, b, a), []); memo[k] = (len(v), sum(1 for x in v if x > t))
        return memo[k]

    def ref(s, b, a, t, skip): x = [cnt(o, s, b, a, t) for o in OTHERS if o != skip]; return sum(i[0] for i in x), sum(i[1] for i in x)

    def step(g, t, a, when=lambda s: True):
        num = w = 0
        for s, b in strata:
            if not when(s): continue
            y0, y1 = cnt(g, s, b, a, t), cnt(g, s, b, a + 1, t)
            if min(y0[0], y1[0]) < 30: continue
            c0, c1 = ref(s, b, a, t, g), ref(s, b, a + 1, t, g)
            if min(c0[0], c1[0]) < 100: continue
            num += y1[0] * 100 * ((y1[1] / y1[0] - y0[1] / y0[0]) - (c1[1] / c1[0] - c0[1] / c0[0])); w += y1[0]
        return (round(num / w, 1), w) if w else (None, 0)

    def ages(g, t, when=lambda s: True):
        o = []
        for a in range(8):
            x = [cnt(q, s, b, a, t) for q in (OTHERS if g == "20 other states" else (g,)) for s, b in strata if when(s)]; n = sum(i[0] for i in x)
            if n >= 100: o.append({"age": a, "loans": n, "share_above": round(100 * sum(i[1] for i in x) / n, 1)})
        return o
    pre, post = (lambda s: s <= "2023a"), (lambda s: s >= "2023b"); T = {}
    for name, g, t, w in (("NC before", "NC", 23.0, pre), ("NC after", "NC", 23.0, post), ("IA", "IA", 24.0, lambda s: True), ("LA", "LA", 24.0, lambda s: True), ("PA", "PA", 18.0, lambda s: True), ("GA", "GA", 22.5, lambda s: True)):
        T[name] = {"state": g, "threshold": t, "by_age": ages(g, t, w), "others_by_age": ages("20 other states", t, w), "steps": [{"from_age": a, "step": step(g, t, a, w)[0], "loans_at_older_age": step(g, t, a, w)[1]} for a in BOUNDS]}
    q = lambda n, a: T[n]["steps"][a]["step"]; ok = lambda *v: all(x is not None for x in v)
    scan = []
    for g in OTHERS:
        for a in range(1, 7):
            v, w = step(g, 21.0, a)
            if v is not None and w >= 500: scan.append({"state": g, "from_age": a, "step": v, "loans_at_older_age": w})
    big = [x for x in scan if abs(x["step"]) >= 15]; b3, b4, a3, a4 = q("NC before", 3), q("NC before", 4), q("NC after", 3), q("NC after", 4)
    one = lambda n, a: {"step": q(n, a), "held": ok(q(n, a)) and q(n, a) >= 15}
    return {"loans": len(rows), "loans_by_state": dict(sorted(Counter(r[0] for r in rows).items())), "tables": T, "scan_of_other_states": scan,
            "expectations": {"E1_nc_before": {"three_to_four": b3, "four_to_five": b4, "held": ok(b3, b4) and b4 >= 20 and b4 - b3 >= 15}, "E2_nc_after": {"three_to_four": a3, "four_to_five": a4, "held": ok(a3, a4) and a3 >= 20 and a3 - a4 >= 15},
                             "E3_iowa": one("IA", 2), "E4_louisiana": one("LA", 2), "E5_pennsylvania": one("PA", 2),
                             "E6_georgia_no_mark": {"two_to_three": q("GA", 2), "four_to_five": q("GA", 4), "held": ok(q("GA", 2), q("GA", 4)) and abs(q("GA", 2)) < 10 and abs(q("GA", 4)) < 10},
                             "E7_no_step_elsewhere": {"states_scanned": len({x["state"] for x in scan}), "boundaries_scanned": len(scan), "at_or_above_15": big, "held": bool(scan) and not big}}}


def selftest():
    import random
    rnd = random.Random(5); rows = []
    for g in READ + OTHERS:
        for y in range(2019, 2027):
            for m in (2, 5, 11):
                mo = f"{y}-{m:02d}"
                for a in range(8):
                    for i in range(60):
                        r = rnd.uniform(12, 29)
                        cut = {"NC": (23, 4 if mo >= "2023-10" else 5), "IA": (24, 3), "LA": (24, 3), "PA": (18, 3)}.get(g)
                        if cut and a < cut[1]: r = min(r, cut[0])
                        rows.append((g, mo, a, i % 3, r))
    e = tabulate(rows)["expectations"]; bad = tabulate([(g, mo, a, b, min(r, 20) if g == "UT" and a < 4 else r) for g, mo, a, b, r in rows])["expectations"]["E7_no_step_elsewhere"]
    same = tabulate([(g, "2021-02" if False else mo, a, b, min(r, 23) if g == "NC" and a < 5 else r) for g, mo, a, b, r in rows])["expectations"]["E2_nc_after"]
    ch = [x["held"] for x in e.values()] + [len(OTHERS) == 20, not bad["held"] and {x["state"] for x in bad["at_or_above_15"]} == {"UT"}, not same["held"], stratum("2023-09") == "2023a" and stratum("2023-10") == "2023b"]
    print("auto law moves selftest:", sum(ch), "of", len(ch), "" if all(ch) else e); sys.exit(0 if all(ch) else 1)


def combine(d, lst, out):
    rows = []; log = []
    for f in sorted(glob.glob(os.path.join(d, "partial-*.json"))):
        x = json.load(open(f, encoding="utf-8")); rows += [tuple(r) for r in x["rows"]]; log += x["log"]
    L = json.load(open(lst, encoding="utf-8"))
    r = {"id": "frc:data:auto-law-moves", "generated": dt.date.today().isoformat(), "trusts_in_definition": len(L["trusts"]), "trusts_read": sum(1 for l in log if "sha256" in l), "trusts_left_out": [l for l in log if "left_out" in l],
         "definition": "docstring of scripts/auto_law_moves.py at the commit that registered it", "order": "no shelf, trust or lender figure", "others": list(OTHERS)}
    r.update(tabulate(rows)); r["does_not_establish"] = ["that a statute caused a step", "that any loan is inside or outside a law", "that a state without a step has no age class"]; r["files"] = [l for l in log if "sha256" in l]
    r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, r["loans"], r["trusts_read"], "of", r["trusts_in_definition"], json.dumps(r["expectations"]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--list"]: N.make_list(a[1])
    elif a[:1] == ["--shard"]: B.STATES = READ + OTHERS; N.read = B.read; N.shard(int(a[1]), int(a[2]), a[3], a[4])
    elif a[:1] == ["--combine"]: combine(a[1], a[2], a[3])
    else: sys.exit(__doc__)
