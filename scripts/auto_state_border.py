#!/usr/bin/env python3
"""The price of a state line: used-car loans that match on everything filed but the state, on two sides of a border.

Definition, fixed before this reading was run. The files are the trusts and first filings of scripts/auto_new_years.py. Used
cars, not subvented, originated from 2025-01, term 12 to 96 months, positive amount and vehicle value. Two groups: low scores
(500 to 619) and high scores (720 to 850). Every pair of states that share a land or river border (corner points left out).
  match    same loan pool, quarter, 20-point score band, age of the car in years (year of the loan minus model year, 0 to 12),
           term band (up to 60, 61 to 72, over 72 months), amount against value (up to 100, 120, 140, over 140 percent) and
           value of the car (under 15,000, under 22,500, 22,500 dollars and over).
  gap      in each matching cell with loans on both sides, the mean rate of one side minus the other, weighted by
           nA x nB / (nA + nB) and averaged. Standard error from the pooled variance inside cells over the sum of weights.
  dollars  the difference in the level payment and in total interest on 20,000 dollars over 72 months at the two sides' mean rates.
  shown    pairs with at least 200 matched loans on each side. No figure for a shelf, a trust or a lender.
Known when this was written: rates by state and score without matching (data/auto-state-excess.json), where rates stop by state
(data/auto-rate-walls.json), the statutes in data/car-loan-ceilings.json. Not known: any matched gap between two states.

Expectations written before the run, each reported either way:
  P1  low scores: the widest gap among the pairs shown is at least 4 points.
  P2  high scores: the median of the absolute gaps among the pairs shown is at most 0.5 points.
  P3  low scores: where both statutes have been read and the ceilings for a three-year-old car over 72 months differ by 3 points
      or more (no ceiling counted as 30, where filed rates stop), the side with the higher ceiling has the higher rate in at
      least 80% of the pairs shown.
What it cannot establish: that the state line causes the gap. Income, the dealer, the price paid for the car and fees are not in
the match, and a lender that will not go above a ceiling may leave the riskiest borrowers out on that side, or let the dealer put
the cost into the price. The state is the borrower's as filed, not the distance to the border.

    python3 scripts/auto_state_border.py --list L | --shard K N L OUT | --combine DIR L OUT | --selftest
"""
import datetime as dt, glob, hashlib, json, os, re, statistics, sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_new_years as N, auto_offer_twins as T
ADJ = {"AL": "FL GA MS TN", "AZ": "CA NM NV UT", "AR": "LA MO MS OK TN TX", "CA": "NV OR", "CO": "KS NE NM OK UT WY", "CT": "MA NY RI", "DE": "MD NJ PA", "DC": "MD VA", "FL": "GA", "GA": "NC SC TN", "ID": "MT NV OR UT WA WY", "IL": "IA IN KY MO WI", "IN": "KY MI OH", "IA": "MN MO NE SD WI", "KS": "MO NE OK", "KY": "MO OH TN VA WV", "LA": "MS TX", "ME": "NH", "MD": "PA VA WV", "MA": "NH NY RI VT", "MI": "OH WI", "MN": "ND SD WI", "MS": "TN", "MO": "NE OK TN", "MT": "ND SD WY", "NE": "SD WY", "NV": "OR UT", "NH": "VT", "NJ": "NY PA", "NM": "OK TX", "NY": "PA VT", "NC": "SC TN VA", "ND": "SD", "OH": "PA WV", "OK": "TX", "OR": "WA", "PA": "WV", "SD": "WY", "TN": "VA", "UT": "WY", "VA": "WV"}
PAIRS = [(a, b) for a, v in ADJ.items() for b in v.split()]; ST = {s for p in PAIRS for s in p}; GROUPS = ("low", "high"); LOAN, TERM, MIN = 20000, 72, 200


def total(r): i = r / 1200; return TERM * LOAN * i / (1 - (1 + i) ** -TERM)


def pairs_of(cells):
    """cells: key -> state -> [n, sum, sum of squares]; key[0] is the group. One loan pool at a time."""
    out = defaultdict(lambda: [0.0] * 6); ss = defaultdict(lambda: [0.0, 0])
    for key, by in cells.items():
        for n, s, q in by.values(): ss[key[0]][0] += q - s * s / n; ss[key[0]][1] += n - 1
        for a, b in PAIRS:
            if a in by and b in by:
                (na, sa, _), (nb, sb, _) = by[a], by[b]; w = na * nb / (na + nb); o = out[(key[0], a, b)]
                for i, v in enumerate((w, w * sa / na, w * sb / nb, na, nb, 1)): o[i] += v
    return [("p", *k, *v) for k, v in out.items()] + [("s", g, *v) for g, v in ss.items()]


def read(stream):
    cells = defaultdict(dict); c = Counter()
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        g = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear(); c["loans_read"] += 1
        m = re.match(r"^(\d{2})/(\d{4})$", g.get("originationDate", "")); my = g.get("vehicleModelYear", ""); st = g.get("obligorGeographicLocation", "").upper()
        if not m or int(m.group(2)) < 2025 or g.get("subvented", "0") != "0" or g.get("vehicleNewUsedCode", "") != "2" or st not in ST or not re.match(r"^(19|20)\d{2}$", my): continue
        sc, r, P, n, v = (T._f(g.get(k)) for k in ("obligorCreditScore", "originalInterestRatePercentage", "originalLoanAmount", "originalLoanTerm", "vehicleValueAmount")); a = int(m.group(2)) - int(my)
        if sc is None or r is None or not P or not n or not v or P <= 0 or v <= 0 or not 12 <= n <= 96 or not 0 <= a <= 12: continue
        grp = "low" if 500 <= sc < 620 else "high" if 720 <= sc <= 850 else None
        if not grp: continue
        l = 100 * P / v; key = (grp, m.group(2), (int(m.group(1)) + 2) // 3, int(sc) // 20, a, (n > 60) + (n > 72), (l > 100) + (l > 120) + (l > 140), (v >= 15000) + (v >= 22500))
        x = cells[key].setdefault(st, [0, 0.0, 0.0]); r *= 100; x[0] += 1; x[1] += r; x[2] += r * r; c["kept"] += 1
    return pairs_of(cells), c


def ceilings():
    from build_car_loan_ceilings import rate
    S = json.load(open(os.path.join(N.ROOT, "data", "car-loan-ceilings.json"), encoding="utf-8"))["states"]; out = {}
    for k, s in S.items():
        cl = next((x for x in s["classes"] if x["max_age"] is None or x["max_age"] >= 3), None); v = rate(cl, TERM) if cl and k != "GA" else None; out[k] = min(30.0, v) if v else 30.0
    return out


def tabulate(rows, ceil):
    A = defaultdict(lambda: [0.0] * 6); S = defaultdict(lambda: [0.0, 0])
    for r in rows:
        t = A[tuple(r[1:4])] if r[0] == "p" else S[r[1]]
        for i, v in enumerate(r[4:] if r[0] == "p" else r[2:]): t[i] += v
    res = {}
    for g in GROUPS:
        L = []; s2 = S[g][0] / S[g][1] if S[g][1] else 0
        for (gg, a, b), (w, ma, mb, na, nb, k) in A.items():
            if gg != g or min(na, nb) < MIN: continue
            ra, rb = ma / w, mb / w; (hi, rh, nh), (lo, rl, nl) = sorted(((a, ra, na), (b, rb, nb)), key=lambda x: -x[1]); d = total(rh) - total(rl)
            L.append({"higher": hi, "lower": lo, "rate_higher": round(rh, 2), "rate_lower": round(rl, 2), "gap": round(rh - rl, 2), "se": round((s2 / w) ** 0.5, 2), "loans_higher": int(nh), "loans_lower": int(nl), "more_interest_usd": round(d), "more_a_month_usd": round(d / TERM, 2)})
        res[g] = sorted(L, key=lambda x: -x["gap"])
    lo, hi = res["low"], res["high"]; T3 = [(ceil[x["higher"]] > ceil[x["lower"]]) for x in lo if x["higher"] in ceil and x["lower"] in ceil and abs(ceil[x["higher"]] - ceil[x["lower"]]) >= 3]
    med = round(statistics.median(x["gap"] for x in hi), 2) if hi else None; sh = 100 * sum(T3) / len(T3) if T3 else None
    return {"pairs": res, "expectations": {"P1_widest_low": {"pair": [lo[0]["higher"], lo[0]["lower"]] if lo else None, "gap": lo[0]["gap"] if lo else None, "held": bool(lo) and lo[0]["gap"] >= 4}, "P2_high_scores": {"median_gap": med, "pairs": len(hi), "held": med is not None and med <= 0.5}, "P3_ceiling_side": {"right": sum(T3), "of": len(T3), "held": sh is not None and sh >= 80}}}


def selftest():
    C = {("low", 1): {"TX": [100, 2300.0, 53000.0], "AR": [300, 5100.0, 86800.0]}, ("low", 2): {"TX": [150, 3300.0, 72700.0], "OH": [5, 100.0, 2000.0]}, ("high", 1): {"TX": [250, 1750.0, 12300.0], "LA": [250, 1775.0, 12650.0]}}
    t = tabulate(pairs_of(C) + pairs_of({("low", 1): {"AR": [200, 3400.0, 57900.0], "TX": [200, 4600.0, 105900.0]}}), {"TX": 26.0, "AR": 17.0}); x = t["pairs"]["low"][0]
    ch = [(x["higher"], x["lower"], x["gap"], x["loans_higher"], x["loans_lower"]) == ("TX", "AR", 6.0, 300, 500), len(t["pairs"]["low"]) == 1, t["pairs"]["high"][0]["gap"] == 0.1, all(e["held"] for e in t["expectations"].values()), len(PAIRS) == len({frozenset(p) for p in PAIRS}), abs(total(0.0001) / LOAN - 1) < .01, len(ST) == 49, ceilings()["NY"] == 30.0, ceilings()["TX"] > ceilings()["PA"] - 9]
    print("auto state border selftest:", sum(ch), "of", len(ch), "" if all(ch) else (ch, x, len(ST), len(PAIRS))); print(len(PAIRS), "pairs", {k: round(v, 1) for k, v in ceilings().items()}); sys.exit(0 if all(ch) else 1)


def combine(d, lst, out):
    rows = []; log = []
    for f in sorted(glob.glob(os.path.join(d, "partial-*.json"))): x = json.load(open(f)); rows += x["rows"]; log += x["log"]
    L = json.load(open(lst)); r = {"id": "frc:data:auto-state-border", "generated": dt.date.today().isoformat(), "trusts_in_definition": len(L["trusts"]), "trusts_read": sum(1 for l in log if "sha256" in l), "loans_in_groups": sum(l.get("kept", 0) for l in log), "definition": "docstring of scripts/auto_state_border.py at the commit that registered it", "order": "no shelf, trust or lender figure", "example": {"loan_usd": LOAN, "months": TERM}}
    r.update(tabulate(rows, ceilings())); r["files"] = [l for l in log if "sha256" in l]; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    json.dump(r, open(out, "w"), indent=1); print("wrote", out, r["trusts_read"], json.dumps(r["expectations"]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--list"]: N.make_list(a[1])
    elif a[:1] == ["--shard"]: N.read = read; N.shard(int(a[1]), int(a[2]), a[3], a[4])
    elif a[:1] == ["--combine"]: combine(a[1], a[2], a[3])
    else: sys.exit(__doc__)
