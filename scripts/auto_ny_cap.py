#!/usr/bin/env python3
"""New York's pending car loan cap: how many loans are above it, under each of two readings; and do loans thin out under a cap?

Definition, fixed before this reading was run. New York sets no ceiling on dealer-arranged car loans (Personal Property Law
303). Bill S5213/A8423 (in committee, 2025-2026 session) would write "sixteen dollars per one hundred dollars per annum" into
subdivision 1. Its sponsor memo says 16% a year. Two readings are measured:
  simple   16.00% a year.
  add-on   $16 per $100 of the original amount for each year of the term, the way Texas, Florida and Georgia statutes with the
           same form of words work; its annual percentage rate depends on the term (about 26.1% at 60 months, 25.5% at 72).
Known when this was written: used cars in New York, all scores together: 41.5% above 16% and 15.0% above 24%
(data/auto-state-ceilings.json); counts of loans by age of car in the states read before (scores 500 to 619 together). Not known:
any New York figure by score, for new cars, in dollars, or by term; any count by age in a narrower score band.

  files    the trusts and first filings of scripts/auto_new_years.py.
  part A   New York borrowers, new and used, not subvented, originated from 2025-01, score 300 to 850, positive amount, term
           (12 to 96 months) and vehicle value. Score bands: under 540, 540-599, 600-659, 660-719, 720 and over. Extra interest: total of level payments at
           the loan's rate minus the same at 16%, if the loan runs to term.
  part B   used, not subvented, scores 500 to 539, from 2019-01. For a state and boundary where the ceiling rises: loans at the
           older age over loans at the younger, divided by the same ratio in 19 states (OTHERS of auto_law_moves less Arkansas),
           summed over origination years as a Mantel-Haenszel ratio. Boundaries: PA, FL, MS, LA, IA two to three; MN three to
           four; TX four to five; NC four to five before 2023-10 and three to four after.
  order    no figure for a shelf, a trust or a lender.

Expectations written before the run, each reported either way:
  N1  in New York, at least 85% of loans to scores under 600 are above 16%.
  N2  at scores of 720 and over, at most 10% are.
  N3  under the add-on reading at most 15% of all the New York loans are above the ceiling, less than half the share above 16%.
  N4  part B: the ratio is at least 1.25 in Pennsylvania (ceiling 18% to 21%), and between 0.80 and 1.20 in at least five of the
      other eight boundaries.
What it cannot establish: how a court would read the bill; what lenders would do under it; that a missing loan was refused, since
only loans sold into these securities are seen; which of these loans the bill would reach (banks may lend under other law).

    python3 scripts/auto_ny_cap.py --list L | --shard K N L OUT | --combine DIR L OUT | --selftest
"""
import datetime as dt, glob, hashlib, json, os, re, statistics, sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_new_years as N, auto_offer_twins as T, auto_law_moves as V
REF = tuple(s for s in V.OTHERS if s != "AR"); BND = (("PA", 2, ""), ("FL", 2, ""), ("MS", 2, ""), ("LA", 2, ""), ("IA", 2, ""), ("MN", 3, ""), ("TX", 4, ""), ("NC", 4, "before"), ("NC", 3, "after"))
BANDS = ((300, 540, "under 540"), (540, 600, "540 to 599"), (600, 660, "600 to 659"), (660, 720, "660 to 719"), (720, 851, "720 and over")); _m = {}


def addon_apr(n, a=16.0):
    if n not in _m:
        p = (100 + a * n / 12) / n; lo, hi = 0.0, 0.2
        for _ in range(60):
            m = (lo + hi) / 2
            if p * (1 - (1 + m) ** -n) / m > 100: lo = m
            else: hi = m
        _m[n] = lo * 1200
    return _m[n]


def total(P, r, n): i = r / 1200; return n * (P * i / (1 - (1 + i) ** -n)) if i else P


def read(stream):
    rows = []; c = Counter()
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        g = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear(); c["loans_read"] += 1
        m = re.match(r"^(\d{2})/(\d{4})$", g.get("originationDate", ""))
        if not m or int(m.group(2)) < 2019 or g.get("subvented", "0") != "0": continue
        mo = f"{m.group(2)}-{m.group(1)}"; st = g.get("obligorGeographicLocation", "").upper(); sc = T._f(g.get("obligorCreditScore")); nu = g.get("vehicleNewUsedCode", "")
        if sc is None or nu not in ("1", "2"): continue
        r, P, n, v = (T._f(g.get(k)) for k in ("originalInterestRatePercentage", "originalLoanAmount", "originalLoanTerm", "vehicleValueAmount"))
        if r is None or not P or not n or not v or P <= 0 or v <= 0: continue
        if st == "NY" and mo >= "2025-01" and 300 <= sc <= 850 and 12 <= n <= 96: rows.append(("A", nu, int(sc), round(r * 100, 2), round(P), int(n))); c["kept"] += 1
        my = g.get("vehicleModelYear", "")
        if nu == "2" and 500 <= sc < 540 and re.match(r"^(19|20)\d{2}$", my) and (st in REF or st in {b[0] for b in BND}):
            a = int(mo[:4]) - int(my)
            if 0 <= a <= 7: rows.append(("B", st, V.stratum(mo), a)); c["kept"] += 1
    return rows, c


def tabulate(rows):
    A = [r[1:] for r in rows if r[0] == "A"]; Bc = Counter(tuple(r[1:]) for r in rows if r[0] == "B"); pct = lambda k, n: round(100 * k / n, 1) if n else None

    def cut(v):
        ab = [x for x in v if x[2] > 16.0]; ad = [x for x in v if x[2] > addon_apr(x[4]) + 0.005]; ex = [total(x[3], x[2], x[4]) - total(x[3], 16.0, x[4]) for x in ab]
        return {"loans": len(v), "median_rate": round(statistics.median(x[2] for x in v), 2) if v else None, "share_above_16_pct": pct(len(ab), len(v)), "share_above_add_on_reading_pct": pct(len(ad), len(v)), "median_extra_interest_usd_of_loans_above_16": round(statistics.median(ex)) if ex else None, "total_extra_interest_usd": round(sum(ex))}
    ny = {"all": cut(A), "new": cut([x for x in A if x[0] == "1"]), "used": cut([x for x in A if x[0] == "2"]), "bands": [{"band": n, **cut([x for x in A if lo <= x[1] < hi])} for lo, hi, n in BANDS], "under_600": cut([x for x in A if x[1] < 600])}
    ref = Counter(); [ref.update({(s, a): k}) for (st, s, a), k in Bc.items() if st in REF]; strata = sorted({k[1] for k in Bc}); vol = []
    for st, a, w in BND:
        num = den = 0; o = y = 0
        for s in strata:
            if (w == "before" and s > "2023a") or (w == "after" and s < "2023b"): continue
            s1, s0, r1, r0 = Bc[(st, s, a + 1)], Bc[(st, s, a)], ref[(s, a + 1)], ref[(s, a)]; t = s1 + s0 + r1 + r0
            if t: num += s1 * r0 / t; den += s0 * r1 / t; o += s1; y += s0
        vol.append({"state": st, "from_age": a, "period": w, "loans_younger": y, "loans_older": o, "ratio_against_19_states": round(num / den, 2) if den else None})
    rat = [x["ratio_against_19_states"] for x in vol]; a, hi = ny["all"], ny["bands"][-1]; near = sum(1 for x in rat[1:] if x is not None and 0.8 <= x <= 1.2)
    return {"new_york": ny, "volume": vol, "expectations": {"N1_low_scores": {"share_pct": ny["under_600"]["share_above_16_pct"], "held": (ny["under_600"]["share_above_16_pct"] or 0) >= 85}, "N2_high_scores": {"share_pct": hi["share_above_16_pct"], "held": hi["share_above_16_pct"] is not None and hi["share_above_16_pct"] <= 10},
            "N3_add_on_reading": {"share_pct": a["share_above_add_on_reading_pct"], "share_above_16_pct": a["share_above_16_pct"], "held": a["loans"] > 0 and a["share_above_add_on_reading_pct"] <= 15 and a["share_above_add_on_reading_pct"] < a["share_above_16_pct"] / 2},
            "N4_volume": {"pennsylvania": rat[0], "others_between_0_8_and_1_2": near, "held": rat[0] is not None and rat[0] >= 1.25 and near >= 5}}}


def selftest():
    rows = [("A", "2", 550, 22.0, 15000, 72)] * 90 + [("A", "2", 550, 15.0, 15000, 72)] * 10 + [("A", "1", 780, 7.0, 30000, 72)] * 100 + [("A", "2", 520, 28.0, 10000, 60)] * 10
    for st in REF[:3] + tuple({b[0] for b in BND}):
        for s in ("2021", "2024"):
            for a in range(8): rows += [("B", st, s, a)] * (200 if st == "PA" and a >= 3 else 100)
    t = tabulate(rows); e = t["expectations"]; ch = [abs(addon_apr(60) - 26.1) < .06, abs(total(10000, 12, 12) - 10661.85) < .1, t["new_york"]["all"]["share_above_16_pct"] == 47.6, t["volume"][0]["ratio_against_19_states"] == 2.0, t["volume"][1]["ratio_against_19_states"] == 1.0, len(REF) == 19] + [x["held"] for x in e.values()]
    print("auto ny cap selftest:", sum(ch), "of", len(ch), "" if all(ch) else (ch, e)); sys.exit(0 if all(ch) else 1)


def combine(d, lst, out):
    rows = []; log = []
    for f in sorted(glob.glob(os.path.join(d, "partial-*.json"))): x = json.load(open(f)); rows += [tuple(r) for r in x["rows"]]; log += x["log"]
    L = json.load(open(lst)); r = {"id": "frc:data:auto-ny-cap", "generated": dt.date.today().isoformat(), "trusts_in_definition": len(L["trusts"]), "trusts_read": sum(1 for l in log if "sha256" in l), "definition": "docstring of scripts/auto_ny_cap.py at the commit that registered it", "order": "no shelf, trust or lender figure"}
    r.update(tabulate(rows)); r["files"] = [l for l in log if "sha256" in l]; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    json.dump(r, open(out, "w"), indent=1); print("wrote", out, r["trusts_read"], json.dumps(r["expectations"]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--list"]: N.make_list(a[1])
    elif a[:1] == ["--shard"]: N.read = read; N.shard(int(a[1]), int(a[2]), a[3], a[4])
    elif a[:1] == ["--combine"]: combine(a[1], a[2], a[3])
    else: sys.exit(__doc__)
