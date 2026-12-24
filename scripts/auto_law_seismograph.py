#!/usr/bin/env python3
"""Can loan files show that a state changed its law, without reading the law or the news? An alarm for sudden moves of a ceiling.

Definition, fixed before this reading was run. The files are the trusts and first filings of scripts/auto_new_years.py. Used cars,
not subvented, score 300 to 659, loans originated from 2019-01, all states and the District of Columbia, counted by state, quarter
of origination, age of the car (year of the loan minus model year, 0 to 7) and rate in half-point steps.
For each state, age and line L (10% to 29.5%), and each quarter q with four quarters on both sides:
  share    of loans above L in the four quarters from q, and in the four before it; at least 100 loans on each side.
  jump     the change of that share minus the change of the same share in all other states together (at least 1,000 loans a side).
  sudden   the same difference between q and the quarter before it alone, at least 30 loans in each.
  wall     before q (a ceiling lifted) or from q (a ceiling set or lowered): the step ending at L holds at least 30 loans, no fewer
           than the step below it, and at least five times the step above it (an empty step counts as one).
  alarm    jump of 20 points or more, up with the wall before or down with the wall after, and sudden of 10 points or more in the
           same direction. A state's alarms are ranked by the size of the jump; the largest names its quarter.
Known when this was written: North Carolina changed its ceilings on 1 October 2023 and the loans show it (data/auto-law-moves.json).
No other change of a state's dealer car loan ceiling since 2019 is known to the writer.

Expectations written before the run, each reported either way:
  S1  North Carolina alarms, and its largest alarm names the fourth quarter of 2023 or the quarter next to it.
  S2  at most 8 of the 51 alarm.
  S3  of the alarmed states other than North Carolina, at least half turn out, when looked up after the run, to have changed a
      limit on dealer-arranged car loans that took effect within two quarters of the alarm.
What it cannot establish: that a law caused a move. A large lender entering a state, or changing its own policy, can do the same,
and only loans sold into securities filed with the SEC are seen. No figure for a shelf, a trust or a lender.

    python3 scripts/auto_law_seismograph.py --list L | --shard K N L OUT | --combine DIR L OUT | --selftest
"""
import datetime as dt, glob, hashlib, json, os, re, sys
import xml.etree.ElementTree as ET
from collections import Counter
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_new_years as N, auto_offer_twins as T
from auto_cap_rehearsal import ST, bin_of
QS = [f"{y}Q{q}" for y in range(2019, 2027) for q in range(1, 5)]; QI = {q: i for i, q in enumerate(QS)}; SI = {s: i for i, s in enumerate(ST)}; B = 82


def read(stream):
    cells = Counter(); c = Counter()
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        g = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear(); c["loans_read"] += 1
        m = re.match(r"^(\d{2})/(\d{4})$", g.get("originationDate", "")); my = g.get("vehicleModelYear", ""); st = g.get("obligorGeographicLocation", "").upper()
        if not m or not re.match(r"^(19|20)\d{2}$", my) or st not in SI or g.get("subvented", "0") != "0" or g.get("vehicleNewUsedCode", "") != "2": continue
        q = f"{m.group(2)}Q{(int(m.group(1)) + 2) // 3}"; a = int(m.group(2)) - int(my); sc = T._f(g.get("obligorCreditScore")); r = T._f(g.get("originalInterestRatePercentage"))
        if q not in QI or not 0 <= a <= 7 or sc is None or r is None or not 300 <= sc < 660: continue
        cells[(st, q, a, bin_of(round(r * 100, 2)))] += 1; c["kept"] += 1
    return [(*k, v) for k, v in cells.items()], c


def tabulate(rows):
    H = np.zeros((len(ST), len(QS), 8, B), dtype=np.int64)
    for st, q, a, b, v in rows: H[SI[st], QI[q], a, b] += v
    AB = H[..., ::-1].cumsum(-1)[..., ::-1]; AB = np.concatenate([AB[..., 1:], np.zeros_like(AB[..., :1])], -1); tot = H.sum(-1)   # AB[..., i]: loans above i/2 percent
    al = []; tested = set()
    for s in range(len(ST)):
        oH, oA = H.sum(0) - H[s], AB.sum(0) - AB[s]
        for a in range(8):
            for q in range(4, len(QS) - 3):
                n0, n1, o0, o1 = tot[s, q - 4:q, a].sum(), tot[s, q:q + 4, a].sum(), oH[q - 4:q, a].sum(), oH[q:q + 4, a].sum()
                if min(n0, n1) < 100 or min(o0, o1) < 1000: continue
                tested.add(ST[s]); m0, m1 = tot[s, q - 1, a], tot[s, q, a]; p0, p1 = oH[q - 1, a].sum(), oH[q, a].sum()
                if min(m0, m1) < 30 or min(p0, p1) < 1: continue
                h0, h1 = H[s, q - 4:q, a].sum(0), H[s, q:q + 4, a].sum(0)
                for i in range(20, 60):
                    f = lambda x, n: 100 * x / n
                    j = f(AB[s, q:q + 4, a, i].sum(), n1) - f(AB[s, q - 4:q, a, i].sum(), n0) - f(oA[q:q + 4, a, i].sum(), o1) + f(oA[q - 4:q, a, i].sum(), o0)
                    if abs(j) < 20: continue
                    w = h0 if j > 0 else h1; k = f(AB[s, q, a, i], m1) - f(AB[s, q - 1, a, i], m0) - f(oA[q, a, i], p1) + f(oA[q - 1, a, i], p0)
                    if w[i] >= 30 and w[i] >= w[i - 1] and w[i] >= 5 * max(w[i + 1], 1) and k * j > 0 and abs(k) >= 10:
                        al.append({"state": ST[s], "quarter": QS[q], "age": a, "line": i / 2, "jump": round(j, 1), "sudden": round(k, 1), "share_before": round(f(AB[s, q - 4:q, a, i].sum(), n0), 1), "share_after": round(f(AB[s, q:q + 4, a, i].sum(), n1), 1), "loans_before": int(n0), "loans_after": int(n1)})
    al.sort(key=lambda x: -abs(x["jump"])); top = {}
    for x in al: top.setdefault(x["state"], {"largest": x, "alarms": 0})["alarms"] += 1
    nc = top.get("NC"); ok = bool(nc) and nc["largest"]["quarter"] in ("2023Q3", "2023Q4", "2024Q1")
    return {"loans": int(H.sum()), "states_tested": sorted(tested), "states_alarmed": top, "alarms": al[:200], "alarms_total": len(al),
            "expectations": {"S1_north_carolina": {"quarter": nc["largest"]["quarter"] if nc else None, "held": ok}, "S2_few_alarms": {"states": len(top), "held": len(top) <= 8}, "S3_laws_found": {"held": None, "note": "looked up after the run"}}}


def selftest():
    rows = []
    for st in ST[:12] + ["NC"]:
        for q in QS[8:28]:
            late = st == "NC" and q >= "2023Q4"; rows += [(st, q, 4, 46, 0 if late else 60), (st, q, 4, 45, 20), (st, q, 4, 54, 70 if late else 2)] if st == "NC" else [(st, q, 4, 46, 60), (st, q, 4, 54, 60)]
    t = tabulate([r for r in rows if r[4]]); x = t["states_alarmed"].get("NC", {}).get("largest", {}); ch = [set(t["states_alarmed"]) == {"NC"}, x.get("quarter") == "2023Q4", x.get("line") == 23.0, t["expectations"]["S1_north_carolina"]["held"]]
    print("auto law seismograph selftest:", sum(ch), "of", len(ch), "" if all(ch) else (ch, x)); sys.exit(0 if all(ch) else 1)


def combine(d, lst, out):
    rows = []; log = []
    for f in sorted(glob.glob(os.path.join(d, "partial-*.json"))): x = json.load(open(f)); rows += x["rows"]; log += x["log"]
    L = json.load(open(lst)); r = {"id": "frc:data:auto-law-seismograph", "generated": dt.date.today().isoformat(), "trusts_in_definition": len(L["trusts"]), "trusts_read": sum(1 for l in log if "sha256" in l), "definition": "docstring of scripts/auto_law_seismograph.py at the commit that registered it", "order": "no shelf, trust or lender figure"}
    r.update(tabulate(rows)); r["files"] = [l for l in log if "sha256" in l]; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    json.dump(r, open(out, "w"), indent=1); print("wrote", out, r["trusts_read"], r["loans"], json.dumps(r["expectations"]), {k: v["largest"] for k, v in r["states_alarmed"].items()})


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--list"]: N.make_list(a[1])
    elif a[:1] == ["--shard"]: N.read = read; N.shard(int(a[1]), int(a[2]), a[3], a[4])
    elif a[:1] == ["--combine"]: combine(a[1], a[2], a[3])
    else: sys.exit(__doc__)
