#!/usr/bin/env python3
"""Statute tables in the loan files: do rates in Texas, Florida and Kentucky pile up on the add-on tables of their statutes?

Definition, fixed before this reading was run. Known when it was written: data/auto-state-ceilings.json (the upper line of
used-car loans is 24.68% in Texas, 26.81% in Florida, 25.00% in Kentucky), and the statute texts read on 2026-12-20: Texas
Finance Code 348.104, Florida Statutes 520.08 and Kentucky Revised Statutes 190.110 each set a maximum finance charge in
dollars per $100 per year ("add-on") by the age of the car. Converted to an annual percentage rate for equal monthly payments,
$15 over 60 months is 24.68% and $17 over 72 months is 26.81%. Not known: any figure by term or by age of car.

  files, loans   those of scripts/auto_state_ceilings.py (same files, checksums, filter, used cars), borrower state TX, FL or
                 KY, further needing a four-digit model year. Age = year of origination minus model year.
  add-on used    TX: age 0-2 $10, age 3-4 $12.50, age 5+ $15. FL: age 0-2 $11, age 3-4 $15, age 5+ $17.
                 KY: age 0 or less $11, age 1-2 $13, age 3+ $15.
  predicted      for an add-on a and a term of n months: the monthly rate r at which n equal payments of (100 + a*n/12)/n
                 have present value 100, times 1200, to two decimals.
  per group      state, add-on class and original term in months, with at least 200 loans: the loans; the predicted rate; the
                 loans within 0.01 of it; the group's upper line (the highest exact rate holding at least 0.5% of the group
                 and at least 5 loans); the share of loans more than 0.01 above the predicted rate; the highest rate.
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: in each of four groups (Texas age 5+ at 60 and at 72 months,
Florida age 5+ at 60 and at 72 months) the group has at least 200 loans and its upper line is within 0.01 of the predicted
rate (24.68, 24.10, 27.50, 26.81).

What it cannot establish: that any loan is inside or outside a law. Banks may lend under the law of their home state, the
files do not say which rule a loan was written under, and a loan above a predicted rate is not shown to be unlawful. The
age classes here are an approximation of the statutes' wording (model year against year of sale).

    python3 scripts/auto_addon_tables.py --shard K N out.json   --combine DIR data/auto-addon-tables.json   --selftest
"""
import datetime as dt, glob, hashlib, json, os, re, statistics, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_state_excess as S
import auto_offer_twins as T
from auto_realized_return import fetch_retry
import math


ADDON = {"TX": ((2, 10.0), (4, 12.5), (999, 15.0)), "FL": ((2, 11.0), (4, 15.0), (999, 17.0)), "KY": ((0, 11.0), (2, 13.0), (999, 15.0))}
MIN_GROUP, LINE_SHARE, TOL = 200, 0.005, 0.0101
EXPECT = (("TX", 15.0, 60), ("TX", 15.0, 72), ("FL", 17.0, 60), ("FL", 17.0, 72))


def addon_for(st, age):
    for top, a in ADDON[st]:
        if age <= top: return a


def predicted(a, n):
    pay = (100.0 + a * n / 12.0) / n; lo, hi = 0.0, 1.0
    for _ in range(200):
        r = (lo + hi) / 2
        if pay * (1 - (1 + r) ** -n) / r > 100.0: lo = r
        else: hi = r
    return round(r * 1200, 2)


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
        st = g.get("obligorGeographicLocation", "").upper()
        if st not in ADDON: c["other_state"] += 1; continue
        my = g.get("vehicleModelYear", "")
        if not re.match(r"^(19|20)\d{2}$", my): c["no_model_year"] += 1; continue
        rows.append((st, int(m.group(2)) - int(my), int(round(n)), round(rate * 100, 2))); c["kept"] += 1
    return rows, c


def tabulate(rows):
    """rows: (shelf, state, age, term, rate)."""
    by = defaultdict(list)
    for sh, st, age, n, r in rows: by[(st, addon_for(st, age), n)].append(r)
    out = {"loans": len(rows), "groups": []}
    for (st, a, n) in sorted(by):
        v = sorted(by[(st, a, n)]); k = len(v)
        if k < MIN_GROUP: continue
        p = predicted(a, n); ex = Counter(v); line = max((r for r, q in ex.items() if q / k >= LINE_SHARE and q >= 5), default=None)
        out["groups"].append({"state": st, "add_on": a, "term": n, "loans": k, "predicted_rate": p, "loans_within_0_01_of_predicted": sum(1 for r in v if abs(r - p) < TOL), "upper_line": line,
                              "loans_at_upper_line": ex[line] if line is not None else 0, "share_above_predicted": round(sum(1 for r in v if r > p + TOL) / k, 4), "highest_rate": v[-1]})
    g = {(x["state"], x["add_on"], x["term"]): x for x in out["groups"]}; cells = []
    for key in EXPECT:
        x = g.get(key); cells.append({"state": key[0], "add_on": key[1], "term": key[2], "predicted_rate": predicted(key[1], key[2]), "loans": x["loans"] if x else 0, "upper_line": x["upper_line"] if x else None,
                                       "held": bool(x and x["upper_line"] is not None and abs(x["upper_line"] - x["predicted_rate"]) < TOL)})
    out["expectation"] = {"cells": cells, "held": all(c["held"] for c in cells)}
    return out


def selftest():
    import random
    rnd = random.Random(9); rows = []
    for st, a, age in (("TX", 15.0, 7), ("FL", 17.0, 9)):
        for n in (60, 72):
            p = predicted(a, n)
            for i in range(400): rows.append(("S%d" % rnd.randrange(3), st, age, n, p if rnd.random() < 0.1 else round(rnd.uniform(5, p - 0.5), 2)))
    rows += [("S0", "TX", 1, 72, 9.0)] * 250 + [("S0", "KY", 5, 60, 12.0)] * 50
    t = tabulate(rows); g = {(x["state"], x["add_on"], x["term"]): x for x in t["groups"]}
    ch = [predicted(15, 60) == 24.68, predicted(17, 72) == 26.81, predicted(15, 72) == 24.1, predicted(17, 60) == 27.5, t["expectation"]["held"] is True, len(t["groups"]) == 5,
          g[("TX", 10.0, 72)]["upper_line"] == 9.0, g[("TX", 15.0, 60)]["share_above_predicted"] == 0, addon_for("KY", 0) == 11.0 and addon_for("KY", 3) == 15.0 and addon_for("FL", 4) == 15.0]
    rows2 = [r if not (r[1] == "FL" and r[3] == 60 and r[4] == 27.5) else r[:4] + (29.99,) for r in rows]
    ch.append(tabulate(rows2)["expectation"]["held"] is False)
    print("auto addon tables selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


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
    r = {"id": "frc:data:auto-addon-tables", "generated": dt.date.today().isoformat(), "window": f"loans originated from {since} on", "base_file_sha256": base_sha, "files_in_definition": len(fl), "files_handled": nf,
         "files_left_out": [l for l in log if "left out" in l], 
         "definition": "docstring of scripts/auto_addon_tables.py at the commit that registered it", "order": "no shelf, trust or lender figure"}
    r.update(tabulate(rows))
    r["does_not_establish"] = ["that any loan is inside or outside a law: the files do not say which rule a loan was written under", "anything about loans that were not sold into these securities", "what anyone will be offered"]
    r["log"] = log; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, r.get("loans"), len(r.get("groups", [])), r.get("expectation"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3])
    elif a[:1] == ["--combine"]: combine(a[1], a[2])
    else: sys.exit(__doc__)
