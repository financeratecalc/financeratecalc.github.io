#!/usr/bin/env python3
"""Where a state's rate line binds, is more lent against the same car? Loan-to-value in states with a low line and without.

Definition, fixed before this reading was run. Known when it was written: data/auto-state-ceilings.json and
data/auto-state-statutes.json (in eight states the upper line of used-car loans equals the figure in the state's statute:
CT 19%, CO MA OK 21%, MD 24%, IN MI OH 25%), and a published finding from other data (Melzer and Schroeder, "Loan Contracting
in the Presence of Usury Limits: Evidence from Automobile Lending", 2015 draft): where a ceiling binds, dealers price risk
through the sale price, so the loan is larger against the same car. Not known: any loan-to-value figure by state.

  files, loans   those of scripts/auto_state_ceilings.py (same files, checksums, filter, used cars).
  groups         "low line": the eight states above. "comparison": the 27 states whose upper line is 29.99%
                 (listed in COMPARISON below). Other states are left out.
  loan-to-value  original loan amount divided by the vehicle value as filed, in percent; loans above 250% left out.
  by score bin   20-point bins from 500 to 839: loans and median loan-to-value in each group, and the gap (low line minus
                 comparison). A bin needs 300 loans in each group.
  low, high      "low scores": bins 500 to 619. "high scores": bins 700 to 839. The gap for each is the mean of its bins'
                 gaps weighted by the low-line group's loans.
  at the line    in each low-line state, among loans with scores 500 to 619: the share within 0.01 of the state's line; the
                 median loan-to-value of loans at the line and of loans at least 2 points below it.
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: the low-score gap is above zero and at least 1.0 percentage point
larger than the high-score gap.

What it cannot establish: why. States differ in cars, prices, lenders and borrowers; a gap is a difference between groups of
states, not the effect of a law. The vehicle value is whatever each issuer files (invoice, book or price), and issuers differ.

    python3 scripts/auto_line_ltv.py --shard K N out.json   --combine DIR data/auto-line-ltv.json   --selftest
"""
import datetime as dt, glob, hashlib, json, os, re, statistics, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_state_excess as S
import auto_offer_twins as T
from auto_realized_return import fetch_retry
import math


LINE = {"CT": 19.0, "CO": 21.0, "MA": 21.0, "OK": 21.0, "MD": 24.0, "IN": 25.0, "MI": 25.0, "OH": 25.0}
COMPARISON = {"AL", "AR", "AZ", "CA", "DE", "GA", "IA", "IL", "KS", "LA", "MN", "MO", "MS", "NC", "NJ", "NM", "NV", "NY", "OR", "PA", "SC", "TN", "UT", "VA", "WA", "WI", "WV"}
MIN_BIN, TOL = 300, 0.0101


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
        if st not in LINE and st not in COMPARISON: c["other_state"] += 1; continue
        ltv = round(P / v * 100, 1)
        if ltv > 250: c["ltv_over_250"] += 1; continue
        if not (500 <= sc < 840): c["score_outside_bins"] += 1; continue
        rows.append((st, int(sc // 20 * 20), round(rate * 100, 2), ltv)); c["kept"] += 1
    return rows, c


def tabulate(rows):
    """rows: (shelf, state, score bin, rate, ltv)."""
    med = statistics.median; g = {"low_line": defaultdict(list), "comparison": defaultdict(list)}
    rows = [x for x in rows if x[1] in LINE or x[1] in COMPARISON]
    for sh, st, b, r, l in rows: g["low_line" if st in LINE else "comparison"][b].append(l)
    out = {"loans": len(rows), "loans_low_line": sum(len(v) for v in g["low_line"].values()), "loans_comparison": sum(len(v) for v in g["comparison"].values()), "bins": []}
    for b in range(500, 840, 20):
        a, c = g["low_line"].get(b, []), g["comparison"].get(b, [])
        if len(a) < MIN_BIN or len(c) < MIN_BIN: continue
        out["bins"].append({"score_from": b, "score_to": b + 19, "loans_low_line": len(a), "loans_comparison": len(c), "median_ltv_low_line": round(med(a), 1), "median_ltv_comparison": round(med(c), 1), "gap": round(med(a) - med(c), 1)})

    def pooled(lo, hi):
        bs = [x for x in out["bins"] if lo <= x["score_from"] < hi]; w = sum(x["loans_low_line"] for x in bs)
        return round(sum(x["gap"] * x["loans_low_line"] for x in bs) / w, 2) if w else None
    lg, hg = pooled(500, 620), pooled(700, 840)
    out["low_score_gap"], out["high_score_gap"] = lg, hg
    out["expectation"] = {"low_score_gap": lg, "high_score_gap": hg, "held": bool(lg is not None and hg is not None and lg > 0 and lg - hg >= 1.0)}
    out["at_the_line"] = []
    for st in sorted(LINE):
        v = [(r, l) for sh, s2, b, r, l in rows if s2 == st and b < 620]; at = [l for r, l in v if abs(r - LINE[st]) < TOL]; below = [l for r, l in v if r <= LINE[st] - 2]
        out["at_the_line"].append({"state": st, "line": LINE[st], "low_score_loans": len(v), "share_at_line": round(len(at) / len(v), 4) if v else None, "loans_at_line": len(at), "median_ltv_at_line": round(med(at), 1) if len(at) >= 30 else None,
                                   "loans_2_points_below": len(below), "median_ltv_2_points_below": round(med(below), 1) if len(below) >= 30 else None})
    return out


def selftest():
    import random
    rnd = random.Random(10); rows = []
    for b in range(500, 840, 20):
        for i in range(400):
            rows.append(("S1", "OH", b, 25.0 if (b < 620 and rnd.random() < 0.4) else 12.0, round(rnd.gauss(125 if b < 620 else 100, 5), 1)))
            rows.append(("S2", "CA", b, 20.0, round(rnd.gauss(115 if b < 620 else 100, 5), 1)))
    rows += [("S1", "WY", 500, 9.0, 90.0)] * 10
    t = tabulate(rows); oh = [x for x in t["at_the_line"] if x["state"] == "OH"][0]
    ch = [len(t["bins"]) == 17, 8 < t["low_score_gap"] < 12, abs(t["high_score_gap"]) < 1.5, t["expectation"]["held"] is True, 0.3 < oh["share_at_line"] < 0.5, oh["median_ltv_at_line"] is not None,
          t["loans_low_line"] == 6800 and t["loans_comparison"] == 6800]
    t2 = tabulate([r[:4] + (100.0,) for r in rows]); ch.append(t2["expectation"]["held"] is False)
    print("auto line ltv selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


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
    r = {"id": "frc:data:auto-line-ltv", "generated": dt.date.today().isoformat(), "window": f"loans originated from {since} on", "base_file_sha256": base_sha, "files_in_definition": len(fl), "files_handled": nf,
         "files_left_out": [l for l in log if "left out" in l], 
         "definition": "docstring of scripts/auto_line_ltv.py at the commit that registered it", "order": "no shelf, trust or lender figure"}
    r.update(tabulate(rows))
    r["does_not_establish"] = ["why: a gap is a difference between groups of states, not the effect of a law", "anything about loans that were not sold into these securities", "what anyone will be offered"]
    r["log"] = log; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, r.get("loans"), len(r.get("bins", [])), r.get("expectation"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3])
    elif a[:1] == ["--combine"]: combine(a[1], a[2])
    else: sys.exit(__doc__)
