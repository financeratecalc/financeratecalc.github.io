#!/usr/bin/env python3
"""Rehearse a rate cap: how many filed car loans in each state are above any ceiling a bill might write.

Definition, fixed before this reading was run. The files are the trusts and first filings of scripts/auto_new_years.py. Loans
originated from 2025-01, new and used, not subvented, score 300 to 850, term 12 to 96 months, positive amount and vehicle value:
the same rules as part A of scripts/auto_ny_cap.py, for every state and the District of Columbia. Each loan is counted in one
cell (state, new or used, score band) and twice inside it:
  apr     its rate in steps of 0.5 points, so that the count above any ceiling at a half point is exact.
  add_on  the dollars per $100 of the original amount per year of the term that give the same payment, in steps of $0.50, taken
          from the rate less 0.005. This is how Texas, Florida and Georgia statutes count.
Known when this was written: New York (data/auto-ny-cap.json: 37.9% above 16%, 1.7% above $16 add-on), and used-car rates by
state without scores or terms (data/auto-state-ceilings.json).

Expectations written before the run, each reported either way:
  C1  New York comes out as in data/auto-ny-cap.json: same number of loans, both shares equal to one decimal.
  C2  at most 0.5% of all the loans are above 36% a year, the level of the federal and Illinois style limits.
  C3  among states with 5,000 loans or more, the share above 16% differs by at least 20 points between highest and lowest.
  C4  in at least 40 of the 51, the share above $16 add-on is less than a fifth of the share above 16% a year.
What it cannot establish: what would happen after a cap. Lenders may refuse, lend less, or lend at the ceiling, and dealers may
put the cost into the price of the car. Loans never sold into these securities are not seen, nor which loans a bill would reach.
Shares in states that already have a ceiling reflect it.
No figure for a shelf, a trust or a lender.

    python3 scripts/auto_cap_rehearsal.py --list L | --shard K N L OUT | --combine DIR L OUT | --selftest
"""
import datetime as dt, glob, hashlib, json, math, os, re, sys
import xml.etree.ElementTree as ET
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_new_years as N, auto_offer_twins as T
ST = "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
EDGE = (540, 600, 660, 720); LAB = ("under 540", "540 to 599", "600 to 659", "660 to 719", "720 and over"); TOP = 80   # last bin: above 39.5


def bin_of(x): return min(TOP, max(0, math.ceil(round(x / 0.5, 6))))   # k: the smallest half step the value does not exceed


def add_on(rate, n):
    i = max(rate - 0.005, 0) / 1200; return (n * (i / (1 - (1 + i) ** -n) if i else 1 / n) - 1) * 100 / (n / 12)


def read(stream):
    cells = Counter(); c = Counter()
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        g = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear(); c["loans_read"] += 1
        m = re.match(r"^(\d{2})/(\d{4})$", g.get("originationDate", ""))
        if not m or int(m.group(2)) < 2025 or g.get("subvented", "0") != "0": continue
        st = g.get("obligorGeographicLocation", "").upper(); sc = T._f(g.get("obligorCreditScore")); nu = g.get("vehicleNewUsedCode", "")
        if st not in ST or sc is None or nu not in ("1", "2"): continue
        r, P, n, v = (T._f(g.get(k)) for k in ("originalInterestRatePercentage", "originalLoanAmount", "originalLoanTerm", "vehicleValueAmount"))
        if r is None or not P or not n or not v or P <= 0 or v <= 0 or not 300 <= sc <= 850 or not 12 <= n <= 96: continue
        r = round(r * 100, 2); b = sum(int(sc) >= e for e in EDGE); cells[(st, nu, b, "a", bin_of(r))] += 1; cells[(st, nu, b, "d", bin_of(add_on(r, int(n))))] += 1; c["kept"] += 1
    return [(*k, v) for k, v in cells.items()], c


def tabulate(rows):
    C = Counter()
    for st, nu, b, k, i, v in rows: C[(st, nu, b, k, i)] += v
    S = {}
    for st in ST:
        S[st] = {("new" if nu == "1" else "used"): [{k: [C[(st, nu, b, x, i)] for i in range(TOP + 1)] for k, x in (("apr", "a"), ("add_on", "d"))} for b in range(5)] for nu in "12"}
        for g in S[st].values():
            for b in g:
                for k in b:
                    while b[k] and b[k][-1] == 0: b[k].pop()
    def share(states, kind, cap):
        h = [(i, v) for st in states for g in S[st].values() for b in g for i, v in enumerate(b[kind])]; n = sum(v for _, v in h); return n, (100 * sum(v for i, v in h if i > cap * 2) / n if n else None)
    nat, over36 = share(ST, "apr", 36); by = {st: (share([st], "apr", 16), share([st], "add_on", 16)[1]) for st in ST}; big = {st: x[0][1] for st, x in by.items() if x[0][0] >= 5000}
    lo, hi = (min(big, key=big.get), max(big, key=big.get)) if big else (None, None); fifth = [st for st, (a, d) in by.items() if a[0] and a[1] and d < a[1] / 5]
    ny = {"loans": by["NY"][0][0], "above_16_pct": round(by["NY"][0][1] or 0, 1), "above_add_on_16_pct": round(by["NY"][1] or 0, 1)}; ref = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "auto-ny-cap.json")))["new_york"]["all"]
    return {"score_bands": LAB, "step": 0.5, "loans": nat, "states": S, "summary": {st: {"loans": x[0][0], "above_16_pct": round(x[0][1], 1), "above_16_dollar_add_on_pct": round(x[1], 1)} for st, x in by.items() if x[0][0]},
            "expectations": {"C1_new_york_agrees": {**ny, "held": ny == {"loans": ref["loans"], "above_16_pct": ref["share_above_16_pct"], "above_add_on_16_pct": ref["share_above_add_on_reading_pct"]}}, "C2_few_above_36": {"share_pct": round(over36, 3) if nat else None, "held": bool(nat) and over36 <= 0.5},
                             "C3_states_differ": {"lowest": [lo, round(big[lo], 1)] if big else None, "highest": [hi, round(big[hi], 1)] if big else None, "states": len(big), "held": bool(big) and big[hi] - big[lo] >= 20}, "C4_add_on_a_fifth": {"states": len(fifth), "not_in": [s for s in ST if s not in fifth], "held": len(fifth) >= 40}}}


def selftest():
    rows = []
    for j, st in enumerate(ST): rows += [(st, "2", 0, "a", bin_of(22), 3000 + 100 * j), (st, "2", 4, "a", bin_of(7), 9000), (st, "2", 0, "d", bin_of(add_on(22, 72)), 3000 + 100 * j), (st, "2", 4, "d", bin_of(add_on(7, 72)), 9000)]
    t = tabulate(rows); e = t["expectations"]
    ch = [bin_of(16.0) == 32, bin_of(16.01) == 33, bin_of(15.99) == 32, abs(add_on(26.1, 60) - 16) < .06, t["summary"]["AL"] == {"loans": 12000, "above_16_pct": 25.0, "above_16_dollar_add_on_pct": 0.0}, len(ST) == 51, not e["C1_new_york_agrees"]["held"], e["C2_few_above_36"]["held"], e["C3_states_differ"]["held"], e["C4_add_on_a_fifth"]["held"]]
    x = "<d><assets><originationDate>03/2025</originationDate><subvented>0</subvented><obligorGeographicLocation>NY</obligorGeographicLocation><obligorCreditScore>540</obligorCreditScore><vehicleNewUsedCode>2</vehicleNewUsedCode><originalInterestRatePercentage>0.1601</originalInterestRatePercentage><originalLoanAmount>9000</originalLoanAmount><originalLoanTerm>60</originalLoanTerm><vehicleValueAmount>9000</vehicleValueAmount></assets></d>"
    import io; r, c = read(io.BytesIO(x.encode())); ch.append(("NY", "2", 1, "a", 33, 1) in r and len(r) == 2)
    print("auto cap rehearsal selftest:", sum(ch), "of", len(ch), "" if all(ch) else ch); sys.exit(0 if all(ch) else 1)


def combine(d, lst, out):
    rows = []; log = []
    for f in sorted(glob.glob(os.path.join(d, "partial-*.json"))): x = json.load(open(f)); rows += x["rows"]; log += x["log"]
    L = json.load(open(lst)); r = {"id": "frc:data:auto-cap-rehearsal", "generated": dt.date.today().isoformat(), "trusts_in_definition": len(L["trusts"]), "trusts_read": sum(1 for l in log if "sha256" in l), "definition": "docstring of scripts/auto_cap_rehearsal.py at the commit that registered it", "order": "no shelf, trust or lender figure"}
    r.update(tabulate(rows)); r["files"] = [l for l in log if "sha256" in l]; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    json.dump(r, open(out, "w"), separators=(",", ":")); print("wrote", out, r["trusts_read"], r["loans"], json.dumps(r["expectations"]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--list"]: N.make_list(a[1])
    elif a[:1] == ["--shard"]: N.read = read; N.shard(int(a[1]), int(a[2]), a[3], a[4])
    elif a[:1] == ["--combine"]: combine(a[1], a[2], a[3])
    else: sys.exit(__doc__)
