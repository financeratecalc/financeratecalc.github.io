#!/usr/bin/env python3
"""One lender, one product, different charges: how far origination charges run above each lender's own middle, FHA 2025.

Definition, fixed before the first run. Universe and cells are those of scripts/offer_distribution.py (FHA forward, originated,
first lien, reverse excluded; purchase and refinance cells per lender; a cell needs at least 100 reported origination charges).
For each cell: m = the cell's median origination charge (nearest rank) and q = its 75th percentile. Then

    above_median_usd   = sum over the cell's loans of max(0, charge - m)
    above_p75_usd      = sum over the cell's loans of max(0, charge - q)
    loans_above_median = loans with charge > m           loans_above_p75 = loans with charge > q

and the national totals are the sums over all published cells. By construction about half of a cell's loans lie above its
median; the dollar figure says how far, not how many. It is a measure of how much one lender's charges differ between its own
borrowers. It is not an overcharge: points bought to lower the rate, loan size, credit and channel all move the charge and
are not controlled here. No lender-level figure is written.

    python3 scripts/within_lender_spread.py <hmda_2025_fha.csv> data/within-lender-spread-2025.json [--sha256 H --url U]
    python3 scripts/within_lender_spread.py --selftest
"""
import csv, datetime as dt, hashlib, io, json, math, os, sys, tempfile
from collections import defaultdict
MIN_CELL = 100
PURPOSE = {"1": "purchase", "31": "refinance", "32": "refinance"}


def num(s):
    s = (s or "").strip().strip('"')
    if not s or s.upper() in ("NA", "EXEMPT", "N/A"): return None
    try: v = float(s)
    except ValueError: return None
    return v if math.isfinite(v) else None


def run(path, sha=None, url=None):
    with open(path, "r", encoding="utf-8", errors="ignore") as f: head = f.readline()
    for sep in [",", "|", "\t", ";"]:
        cols = [c.strip().strip('"').lower() for c in head.split(sep)]
        if len(cols) > 8: break
    ix = lambda *n: next((cols.index(x) for x in n if x in cols), None)
    IX = {"action": ix("action_taken"), "ltype": ix("loan_type"), "lei": ix("lei", "legal_entity_identifier"), "rev": ix("reverse_mortgage"), "purpose": ix("loan_purpose"), "lien": ix("lien_status"), "orig": ix("origination_charges")}
    if any(v is None for v in IX.values()): sys.exit(f"columns not found: {[k for k, v in IX.items() if v is None]}")
    cells = defaultdict(list)
    with open(path, "r", encoding="utf-8", errors="ignore", newline="") as f:
        rd = csv.reader(f, delimiter=sep); next(rd)
        for r in rd:
            if len(r) <= max(IX.values()): continue
            if r[IX["ltype"]].strip() != "2" or r[IX["action"]].strip() != "1" or r[IX["rev"]].strip() == "1" or r[IX["lien"]].strip() != "1": continue
            p = PURPOSE.get(r[IX["purpose"]].strip()); v = num(r[IX["orig"]])
            if p and v is not None: cells[(r[IX["lei"]].strip(), p)].append(v)
    tot = {p: dict(cells=0, loans=0, charges_usd=0.0, above_median_usd=0.0, above_p75_usd=0.0, loans_above_median=0, loans_above_p75=0) for p in ("purchase", "refinance")}
    for (lei, p), v in cells.items():
        if len(v) < MIN_CELL: continue
        v.sort(); n = len(v); m = v[max(0, math.ceil(0.5 * n) - 1)]; q = v[max(0, math.ceil(0.75 * n) - 1)]; t = tot[p]
        t["cells"] += 1; t["loans"] += n; t["charges_usd"] += sum(v)
        t["above_median_usd"] += sum(x - m for x in v if x > m); t["above_p75_usd"] += sum(x - q for x in v if x > q)
        t["loans_above_median"] += sum(1 for x in v if x > m); t["loans_above_p75"] += sum(1 for x in v if x > q)
    for t in tot.values():
        for k in ("charges_usd", "above_median_usd", "above_p75_usd"): t[k] = round(t[k])
    allp = {k: sum(t[k] for t in tot.values()) for k in tot["purchase"]}
    d = {"id": "frc:data:within-lender-spread-2025", "generated": dt.date.today().isoformat(), "definition": "see scripts/within_lender_spread.py at the commit that registered it",
         "universe": "FHA forward loans, 2025 HMDA, originated, first lien, reverse mortgages excluded; lender x purpose cells with at least 100 reported origination charges",
         "by_purpose": tot, "all": allp, "input": {"url": url, "sha256": sha},
         "does_not_establish": ["an overcharge: points bought to lower the rate, loan size, credit and channel move the charge and are not controlled", "anything about a named lender: no lender-level figure is written",
                                "what any borrower could have paid instead", "a comparison between lenders"]}
    d["sha256"] = hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    return d


def selftest():
    b = io.StringIO(); b.write("lei,loan_type,action_taken,reverse_mortgage,loan_purpose,lien_status,origination_charges,a,b,c\n")
    for i in range(1, 101): b.write(f"A,2,1,2,1,1,{i*100},,,\n")           # 100..10000; median (nearest rank) 5000, p75 7500
    for i in range(99): b.write(f"B,2,1,2,1,1,5000,,,\n")                    # under the cell minimum: left out
    for i in range(100): b.write(f"C,2,1,2,31,1,2000,,,\n")                  # no spread at all
    b.write("A,2,3,2,1,1,999999,,,\n"); b.write("A,2,1,2,1,1,NA,,,\n")
    p = os.path.join(tempfile.mkdtemp(), "t.csv"); open(p, "w").write(b.getvalue()); d = run(p)
    P, R = d["by_purpose"]["purchase"], d["by_purpose"]["refinance"]
    ch = [P["cells"] == 1, P["loans"] == 100, P["above_median_usd"] == sum(i * 100 - 5000 for i in range(51, 101)), P["loans_above_median"] == 50, P["above_p75_usd"] == sum(i * 100 - 7500 for i in range(76, 101)),
          P["loans_above_p75"] == 25, R["cells"] == 1 and R["above_median_usd"] == 0, d["all"]["loans"] == 200, "lenders" not in d]
    print("within-lender spread selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    if len(sys.argv) < 3: sys.exit(__doc__)
    a = sys.argv[3:]; g = lambda k: a[a.index(k) + 1] if k in a else None
    d = run(sys.argv[1], g("--sha256"), g("--url")); json.dump(d, open(sys.argv[2], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("wrote", sys.argv[2], json.dumps(d["all"]))
