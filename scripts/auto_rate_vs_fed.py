#!/usr/bin/env python3
"""Our car loan rate series beside the Federal Reserve's bank new-car loan rates (G.19, via FRED).

Fed series: RIFLPBCIANM72NM, finance rate on consumer installment loans at commercial banks, new autos,
72-month term; reported for February, May, August and November. Ours: data/auto-rate-series.json, new vehicles,
the middle rate of loans originated in the same month, firm months only. Different populations (all bank new-car loans
versus securitized loans of every lender type), so the comparison is of direction and level, not a test of equality.
The Fed values are read from the stored receipt provenance/auto-rate-vs-fed/fred-RIFLPBCIANM72NM.txt (FRED cannot be reached
from this workspace's shell; the receipt says how and when it was read). Refresh the receipt, then run:
    python3 scripts/auto_rate_vs_fed.py data/auto-rate-vs-fed.json
"""
import csv, hashlib, io, json, math, os, sys, time, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="
SERIES = {"RIFLPBCIANM72NM": "bank new-car rate, 72-month term"}
OURS = ["new|720 and over", "new|660-719", "new|all scores", "used|720 and over"]


def fred(sid):
    p = os.path.join(ROOT, "provenance", "auto-rate-vs-fed", f"fred-{sid}.txt"); raw = open(p, "rb").read(); rows = {}
    for line in raw.decode().splitlines():
        if line[:1].isdigit():
            d, v = line.split()[:2]; rows[d[:7]] = float(v)
    return rows, hashlib.sha256(raw).hexdigest()


def corr(a, b):
    n = len(a); ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a)); sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb) if sa and sb else None


def main(out):
    ser = json.load(open(os.path.join(ROOT, "data", "auto-rate-series.json"))); S = ser["series"]
    doc = {"id": "frc:data:auto-rate-vs-fed", "generated": ser["generated"], "ours": "data/auto-rate-series.json", "ours_sha256": ser["sha256"],
           "note": "Different populations: the Fed rate covers new-car loans at commercial banks; ours covers securitized loans from every lender type, by score band. Read as direction and level, not equality.",
           "fed": {}, "pairs": {}}
    for sid, label in SERIES.items():
        rows, h = fred(sid); doc["fed"][sid] = {"label": label, "source": FRED + sid, "receipt": f"provenance/auto-rate-vs-fed/fred-{sid}.txt", "sha256_of_receipt": h, "observations": rows}
        for k in OURS:
            pairs = [(m, S[k][m]["percentiles"]["50"], v) for m, v in sorted(rows.items()) if m >= "2017-01" and m in S.get(k, {}) and not S[k][m]["provisional"]]
            if len(pairs) < 8: continue
            a = [p[1] for p in pairs]; b = [p[2] for p in pairs]
            first, last = pairs[0], pairs[-1]
            doc["pairs"][f"{k} vs {sid}"] = {"months": len(pairs), "correlation": round(corr(a, b), 3), "mean_gap_points": round(sum(x - y for x, y in zip(a, b)) / len(a), 2),
                                            "first": {"month": first[0], "ours": first[1], "fed": first[2]}, "last": {"month": last[0], "ours": last[1], "fed": last[2]},
                                            "change_ours": round(last[1] - first[1], 2), "change_fed": round(last[2] - first[2], 2), "rows": pairs}
    doc["sha256"] = hashlib.sha256(json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    json.dump(doc, open(out, "w"), indent=1); print(json.dumps({k: {x: v[x] for x in ("months", "correlation", "mean_gap_points", "change_ours", "change_fed")} for k, v in doc["pairs"].items()}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
