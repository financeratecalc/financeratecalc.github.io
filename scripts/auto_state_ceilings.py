#!/usr/bin/env python3
"""Where the rates stop, state by state: the rate each state's filed car loans pile up on and how few lie above it.

Definition, fixed before this reading was run. Known when it was written: data/auto-state-ceilings.json (no used-car loan above
30%; loans lie along lines at 18%, 21%, 24%, 25% and just under 30%; the files did not say why). Not known: any figure by state.

  files, loans   those of scripts/auto_rate_steps.py (same files, checksums, filter), further needing the borrower's state as
                 a two-letter code. Used cars only.
  per state      with at least 2,000 loans: the loans; the number of issuer shelves; the highest rate and the rate 99% of
                 loans are at or below; the "upper line": the highest exact rate (to two decimals) that by itself holds at
                 least 0.5% of the state's loans; the loans at exactly that rate, on how many shelves; the share of the state's
                 loans above it; and the count of loans in each quarter-point rate bin (as in auto_state_ceilings.py).
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way, from my recollection that Arkansas limits consumer loan rates to 17%
a year (to be checked against a legal source when the result is written up, whatever the result): in Arkansas no used-car
loan in the files carries a rate above 17.00%, and Arkansas has at least 2,000 loans.

What it cannot establish: what the law of any state is. An upper line can be a legal ceiling, a ceiling in a lender's own
policy, or a common rate sheet; the files show where loans stop, not why. The state is the borrower's, as filed. Loans that
banks and credit unions kept are not in the files.

    python3 scripts/auto_state_ceilings.py --shard K N out.json   --combine DIR data/auto-state-ceilings.json   --selftest
"""
import datetime as dt, glob, hashlib, json, os, re, statistics, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_state_excess as S
import auto_offer_twins as T
from auto_realized_return import fetch_retry
import math
RATE_STEP, RATE_BINS, MIN_STATE, LINE_SHARE = 0.25, 144, 2000, 0.005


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
        if not re.match(r"^[A-Z]{2}$", st): c["no_state"] += 1; continue
        rows.append((st, round(rate * 100, 2))); c["kept"] += 1
    return rows, c


def rate_bin(r): return 0 if r <= 0 else min(RATE_BINS, int(math.ceil(round(r / RATE_STEP, 6))))


def tabulate(rows):
    """rows: (shelf, state, rate)."""
    by = defaultdict(list)
    for sh, st, r in rows: by[st].append((r, sh))
    out = {"rate_step": RATE_STEP, "rate_bins": RATE_BINS, "loans": len(rows), "states_read": len(by), "states": {}}
    for st in sorted(by):
        v = by[st]; n = len(v)
        if n < MIN_STATE: continue
        rates = sorted(x[0] for x in v); ex = Counter(rates); line = max((r for r, k in ex.items() if k / n >= LINE_SHARE), default=None); bins = Counter(rate_bin(r) for r in rates)
        out["states"][st] = {"loans": n, "shelves": len({x[1] for x in v}), "highest_rate": rates[-1], "rate_99_percent_at_or_below": rates[max(0, math.ceil(0.99 * n) - 1)], "upper_line": line,
                             "loans_at_upper_line": ex[line] if line is not None else 0, "shelves_at_upper_line": len({x[1] for x in v if x[0] == line}) if line is not None else 0,
                             "share_above_upper_line": round(sum(1 for r in rates if line is not None and r > line) / n, 4), "bins": sorted([b, k] for b, k in bins.items())}
    ar = by.get("AR", [])
    out["expectation"] = {"arkansas_loans": len(ar), "arkansas_highest_rate": max((x[0] for x in ar), default=None), "arkansas_loans_above_17": sum(1 for x in ar if x[0] > 17.0),
                          "held": len(ar) >= MIN_STATE and all(x[0] <= 17.0 for x in ar)}
    return out


def selftest():
    import random
    rnd = random.Random(8); rows = []
    for i in range(3000): rows.append(("S%d" % rnd.randrange(4), "AR", 17.0 if rnd.random() < 0.3 else round(rnd.uniform(4, 16.9), 2)))
    for i in range(3000): rows.append(("S%d" % rnd.randrange(4), "TX", 24.99 if rnd.random() < 0.1 else round(rnd.uniform(4, 29), 2)))
    rows += [("S0", "WY", 9.0)] * 50
    t = tabulate(rows); a = t["states"]["AR"]; x = t["states"]["TX"]
    ch = [set(t["states"]) == {"AR", "TX"}, t["states_read"] == 3, a["upper_line"] == 17.0 and a["share_above_upper_line"] == 0 and a["highest_rate"] == 17.0, t["expectation"]["held"] is True,
          x["upper_line"] == 24.99 and 0.05 < x["share_above_upper_line"] < 0.2, sum(k for b, k in a["bins"]) == 3000, a["shelves_at_upper_line"] == 4]
    print("auto state ceilings selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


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
    r = {"id": "frc:data:auto-state-ceilings", "generated": dt.date.today().isoformat(), "window": f"loans originated from {since} on", "base_file_sha256": base_sha, "files_in_definition": len(fl), "files_handled": nf,
         "files_left_out": [l for l in log if "left out" in l], "loans_read_into_cells": len(rows), 
         "definition": "docstring of scripts/auto_state_ceilings.py at the commit that registered it", "order": "no shelf, trust or lender figure"}
    r.update(tabulate(rows))
    r["does_not_establish"] = ["what the law of any state is: the files show where loans stop, not why", "anything about loans that were not sold into these securities", "what anyone will be offered"]
    r["log"] = log; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, r.get("loans"), len(r.get("states", {})), r.get("expectation"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3])
    elif a[:1] == ["--combine"]: combine(a[1], a[2])
    else: sys.exit(__doc__)
