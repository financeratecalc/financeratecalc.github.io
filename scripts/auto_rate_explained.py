#!/usr/bin/env python3
"""How much of the difference between car loan rates goes with what the public files hold, and how much with none of it?

Definition, fixed before this reading was run. Known when it was written: data/auto-rate-steps.json, data/auto-rate-vehicle.json
and data/auto-rate-explained.json (three readings of the spread inside narrow cells). Not known: any figure here.

  files, loans   those of scripts/auto_rate_steps.py (same files, checksums, filter), further needing a model year.
  steps          the loans are grouped more finely at each step, in this order, fixed beforehand:
                   1 new or used
                   2 + credit score, in 20-point bins
                   3 + term band (up to 60, 61-72, 73 and over)
                   4 + band of amount financed against the car's value
                   5 + issuer shelf
                   6 + month the loan was written
                   7 + the car: age band and value band of scripts/auto_rate_vehicle.py
                   8 + second signer (true, false, not filed)
                   9 + the borrower's state as filed
  measure        after each step, the share of the variance of the rate that remains inside the groups:
                 (sum of squares inside groups / (loans - groups)) / (total sum of squares / (loans - 1)).
                 Dividing by loans less groups keeps small groups from making the share fall by arithmetic alone; a group of
                 one loan adds nothing to either count. Also given: the number of groups, the share of loans in groups of
                 one, and the standard deviation that remains, in points.
  figures        for all loans, and for used and new separately (step 1 is then empty). No other cut.
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: for used cars at least a quarter of the variance remains after step 9.

What it cannot establish: what the remaining share is. Income, work history, the rest of the credit file, the dealer, the day
and any bargaining are all in it and cannot be told apart. It is not a measure of unfairness. The order of the steps decides
how much each step is credited with; only the share remaining after the last step does not depend on the order. Loans that
were not sold into these securities are not covered.

    python3 scripts/auto_rate_explained.py --shard K N out.json   --combine DIR data/auto-rate-explained.json   --selftest
"""
import datetime as dt, glob, hashlib, json, os, re, statistics, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_state_excess as S
import auto_offer_twins as T
from auto_realized_return import fetch_retry
import math
from auto_rate_vehicle import age_band, value_band
STEPS = ["new or used", "credit score, 20-point bins", "term band", "amount financed against value", "issuer shelf", "month written", "the car: age and value", "second signer", "state"]
KEYS = [(0,), (0, 1), (0, 1, 2), (0, 1, 2, 3), (0, 1, 2, 3, 4), (0, 1, 2, 3, 4, 5), (0, 1, 2, 3, 4, 5, 6, 7), (0, 1, 2, 3, 4, 5, 6, 7, 8), (0, 1, 2, 3, 4, 5, 6, 7, 8, 9)]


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
        my = g.get("vehicleModelYear", "")
        if not re.match(r"^(19|20)\d{2}$", my): c["no_model_year"] += 1; continue
        co = g.get("coObligorIndicator", "").lower(); co = co if co in ("true", "false") else "not filed"
        # order of fields after the shelf (added by the shard): nu, score, term, ltv, [shelf], month, age, value, signer, state, rate
        rows.append((nu, int(sc // 20 * 20), S.term_band(int(n)), S.ltv_band(P / v * 100), month, age_band(int(m.group(2)) - int(my)), value_band(v), co, g.get("obligorGeographicLocation", "") or "not filed", round(rate * 100, 3))); c["kept"] += 1
    return rows, c


def ladder(rows):
    """rows: (nu, score, term, ltv, shelf, month, age, value, signer, state, rate)."""
    N = len(rows)
    if N < 2: return None
    mean = sum(r[10] for r in rows) / N; tot = sum((r[10] - mean) ** 2 for r in rows) / (N - 1); out = {"loans": N, "standard_deviation_points": round(math.sqrt(tot), 2), "steps": []}
    for name, key in zip(STEPS, KEYS):
        g = defaultdict(lambda: [0, 0.0, 0.0])
        for r in rows:
            a = g[tuple(r[i] for i in key)]; a[0] += 1; a[1] += r[10]; a[2] += r[10] * r[10]
        ss = sum(a[2] - a[1] * a[1] / a[0] for a in g.values()); G = len(g); rem = (ss / (N - G)) / tot if N > G and tot else None
        out["steps"].append({"step": name, "groups": G, "share_of_loans_in_groups_of_one": round(sum(1 for a in g.values() if a[0] == 1) / N, 4),
                             "share_of_variance_remaining": round(rem, 4) if rem is not None else None, "standard_deviation_remaining_points": round(math.sqrt(max(ss, 0) / (N - G)), 2) if N > G else None})
    return out


def tabulate(rows):
    return {"all": ladder(rows), "used": ladder([r for r in rows if r[0] == "used"]), "new": ladder([r for r in rows if r[0] == "new"])}


def selftest():
    import random
    rnd = random.Random(3); rows = []
    for i in range(20000):                      # rate = score effect + shelf effect + noise of sd 2; nothing else matters
        sc = rnd.choice([600, 640, 680, 720]); sh = rnd.choice(["A", "B"])
        rows.append(("used", sc, "61-72", "90-110", sh, rnd.choice(["2025-07", "2025-08"]), rnd.choice(["1-2", "3-5"]), "15,000-25,000", rnd.choice(["true", "false"]), rnd.choice(["TX", "CA", "FL"]),
                     round(20 - (sc - 600) / 20 + (2 if sh == "B" else 0) + rnd.gauss(0, 2), 3)))
    t = tabulate(rows); u = t["used"]["steps"]; rem = [x["share_of_variance_remaining"] for x in u]
    true_rem = 4 / (4 + 5 + 1)                  # noise 4, score variance 5, shelf variance 1
    ch = [t["new"] is None, abs(rem[0] - 1) < 0.001, abs(rem[1] - 0.5) < 0.03, abs(rem[4] - true_rem) < 0.03, abs(rem[8] - true_rem) < 0.03, u[8]["groups"] == 4 * 2 * 2 * 2 * 2 * 3,
          abs(u[8]["standard_deviation_remaining_points"] - 2) < 0.06, t["all"]["loans"] == 20000, len(u) == 9]
    print("auto rate explained selftest:", sum(ch), "of", len(ch), rem); sys.exit(0 if all(ch) else 1)


def shard(k, n, out):
    import time; time.sleep(30 * k)
    fl, since, _ = T.files(); mine = [f for i, f in enumerate(fl) if i % n == k]; rows = []; log = []; tmp = os.path.join(tempfile.mkdtemp(), "a.xml")
    for f in mine:
        try:
            sha = fetch_retry(f["file"], to_file=tmp)
            if sha != f["sha256"]: log.append(f"{f['trust']}: checksum differs from the one recorded, left out"); print(log[-1], flush=True); continue
            r, c = read(open(tmp, "rb"), since); rows += [x[:4] + (f["shelf"],) + x[4:] for x in r]; log.append(f"{f['trust']} sha256 {sha} kept {c['kept']} of {c['loans_read']}")
        except Exception as e:
            log.append(f"{f['trust']}: error {str(e)[:150]}, left out")
        print(log[-1], flush=True)
    json.dump({"shard": [k, n], "files": len(mine), "rows": rows, "log": log}, open(out, "w", encoding="utf-8")); print("shard", k, n, "rows", len(rows))


def combine(d, out):
    rows = []; log = []; nf = 0
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        x = json.load(open(f, encoding="utf-8")); rows += [tuple(r) for r in x["rows"]]; log += x["log"]; nf += x["files"]
    fl, since, base_sha = T.files()
    r = {"id": "frc:data:auto-rate-explained", "generated": dt.date.today().isoformat(), "window": f"loans originated from {since} on", "base_file_sha256": base_sha, "files_in_definition": len(fl), "files_handled": nf,
         "files_left_out": [l for l in log if "left out" in l], "loans_read_into_cells": len(rows), 
         "definition": "docstring of scripts/auto_rate_explained.py at the commit that registered it", "order": "no shelf, trust or lender figure"}
    r.update(tabulate(rows))
    r["does_not_establish"] = ["what the remaining share is: income, work history, the rest of the credit file, the dealer and any bargaining are all in it", "that the remaining share is unfair", "how much any one step matters by itself: the order of the steps decides that", "anything about loans that were not sold into these securities", "what anyone will be offered"]
    r["log"] = log; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, {k: (v["loans"], v["steps"][-1]["share_of_variance_remaining"]) for k, v in r.items() if k in ("all", "used", "new") and v})


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3])
    elif a[:1] == ["--combine"]: combine(a[1], a[2])
    else: sys.exit(__doc__)
