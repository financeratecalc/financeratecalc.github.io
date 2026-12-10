#!/usr/bin/env python3
"""What borrowers actually got: rate spread and loan costs of originated FHA loans, by lender, 2025.

A lender's advertisement states its best terms. The HMDA record states what each borrower's loan closed at. This script
streams the CFPB HMDA extract once and writes, for the nation and for every lender with enough loans, the distribution of

    rate_spread_pp          the loan's APR minus the average prime offer rate for a comparable loan on the lock date
                            (percentage points; the record's own field, so it can be compared across dates)
    origination_charges_usd the borrower-paid origination charges on the closing disclosure
    total_loan_costs_usd    total loan costs on the closing disclosure
    origination_pct         origination charges as a percent of the loan amount

Universe, fixed before the first run: FHA forward loans (loan_type 2), reverse mortgages excluded, originated
(action_taken 1), first lien (lien_status 1); two cells per lender: home purchase (loan_purpose 1) and refinance
(loan_purpose 31 or 32). A field that is blank, NA or Exempt is left out of that field's distribution and counted.
A cell is published only with at least MIN_CELL values of the field. Percentiles 5 to 95 in steps of 5, nearest-rank.

No ranking field is written; lenders are in LEI order. Nothing here says why a loan closed where it did: credit score,
down payment, points bought and the day the rate was locked all move these figures and are not in the public record.
A position within one lender's distribution is a description of that lender's 2025 loans, not a judgement of an offer.

Other programs (registered 2026-12-11, before their first run): --loan-type 1 (conventional), 3 (VA) or 4 (USDA) applies the same
definition to that program's file, and additionally leaves out open-end lines of credit and loans made primarily for a business
or commercial purpose where the file has those columns. The FHA run (loan_type 2) is unchanged by this.

    python3 scripts/offer_distribution.py <hmda_2025_fha.csv> data/offer-distribution-2025.json [--sha256 H --url U] [--loan-type N]
    python3 scripts/offer_distribution.py --selftest
"""
import csv, datetime as dt, glob, hashlib, io, json, math, os, sys, tempfile
from collections import defaultdict
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIN_CELL = 100
PCTS = list(range(5, 100, 5))
FIELDS = ("rate_spread_pp", "origination_charges_usd", "total_loan_costs_usd", "origination_pct")
PURPOSE = {"1": "purchase", "31": "refinance", "32": "refinance"}


def num(s):
    s = (s or "").strip().strip('"')
    if not s or s.upper() in ("NA", "EXEMPT", "N/A"):
        return None
    try:
        v = float(s)
    except ValueError:
        return None
    return v if math.isfinite(v) else None


def pctiles(vals):
    v = sorted(vals); n = len(v)
    return {str(p): round(v[max(0, math.ceil(p / 100 * n) - 1)], 3) for p in PCTS}


PROGRAM = {"1": "conventional", "2": "FHA", "3": "VA", "4": "USDA"}


def run(path, sha=None, url=None, ltype="2"):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        head = f.readline()
    cols = []
    for sep in [",", "|", "\t", ";"]:
        cols = [c.strip().strip('"').lower() for c in head.split(sep)]
        if len(cols) > 8:
            break
    def find(*names):
        for n in names:
            if n in cols:
                return cols.index(n)
        return None
    IX = {"action": find("action_taken"), "ltype": find("loan_type"), "lei": find("lei", "legal_entity_identifier"), "rev": find("reverse_mortgage"),
          "purpose": find("loan_purpose"), "lien": find("lien_status"), "amount": find("loan_amount"), "spread": find("rate_spread"),
          "orig": find("origination_charges"), "costs": find("total_loan_costs")}
    OPT = {"openend": find("open_end_line_of_credit"), "biz": find("business_or_commercial_purpose")} if ltype != "2" else {}
    missing = [k for k, v in IX.items() if v is None]
    if missing:
        sys.exit(f"columns not found: {missing}; header: {cols[:30]}")
    data = defaultdict(lambda: defaultdict(list))      # (lei, purpose) -> field -> values
    left = defaultdict(lambda: defaultdict(int))        # (lei, purpose) -> field -> not reported
    rows = used = 0
    with open(path, "r", encoding="utf-8", errors="ignore", newline="") as f:
        rd = csv.reader(f, delimiter=sep); next(rd)
        for r in rd:
            rows += 1
            if len(r) <= max(IX.values()):
                continue
            if any(i is not None and len(r) > i and r[i].strip() == "1" for i in OPT.values()):
                continue
            if r[IX["ltype"]].strip() != ltype or r[IX["action"]].strip() != "1" or r[IX["rev"]].strip() == "1" or r[IX["lien"]].strip() != "1":
                continue
            p = PURPOSE.get(r[IX["purpose"]].strip())
            if not p:
                continue
            used += 1
            amt = num(r[IX["amount"]]); sp = num(r[IX["spread"]]); og = num(r[IX["orig"]]); tc = num(r[IX["costs"]])
            vals = {"rate_spread_pp": sp, "origination_charges_usd": og, "total_loan_costs_usd": tc,
                    "origination_pct": (og / amt * 100 if og is not None and amt else None)}
            for key in ((r[IX["lei"]].strip(), p), ("_national", p)):
                for k, v in vals.items():
                    if v is None:
                        left[key][k] += 1
                    else:
                        data[key][k].append(v)
    names = {}
    for fn in glob.glob(os.path.join(ROOT, "api", "lender", "*.json")):
        try:
            L = json.load(open(fn, encoding="utf-8"))
        except Exception:
            continue
        if L.get("lei"):
            names[L["lei"]] = L.get("lender")
    try:
        for lei, nm in (json.load(open(os.path.join(ROOT, "data", "lei-names.json"), encoding="utf-8")).get("names") or {}).items():
            names.setdefault(lei, nm.get("legal_name") if isinstance(nm, dict) else nm)
    except Exception:
        pass
    def cell(key):
        out = {}
        for k in FIELDS:
            v = data[key][k]
            if len(v) >= MIN_CELL:
                out[k] = {"n": len(v), "not_reported": left[key][k], "percentiles": pctiles(v)}
        return out
    lenders = []
    for lei in sorted({k[0] for k in data if k[0] != "_national"}):
        cells = {p: cell((lei, p)) for p in ("purchase", "refinance")}
        cells = {p: c for p, c in cells.items() if c}
        if cells:
            lenders.append({"lei": lei, "name": names.get(lei), "cells": cells})
    prog = PROGRAM[ltype]
    d = {"id": "frc:data:offer-distribution-2025" + ("" if ltype == "2" else "-" + prog.lower()), "program": prog, "generated": dt.date.today().isoformat(),
         "universe": f"{prog} loans (loan_type {ltype}), 2025 HMDA, reverse mortgages excluded, originated (action_taken 1), first lien; purchase = loan_purpose 1, refinance = 31 or 32" + ("" if ltype == "2" else "; open-end lines of credit and business-purpose loans excluded"),
         "fields": {"rate_spread_pp": "APR minus the average prime offer rate for a comparable loan, percentage points, as reported", "origination_charges_usd": "borrower-paid origination charges, USD, as reported",
                    "total_loan_costs_usd": "total loan costs, USD, as reported", "origination_pct": "origination charges / loan amount x 100 (loan amount is reported at the midpoint of a $10,000 band)"},
         "percentile_method": "nearest rank, percentiles 5 to 95 in steps of 5", "min_values_per_cell": MIN_CELL, "order": "LEI; no ranking field",
         "does_not_establish": ["why any loan closed at its rate or cost: credit score, down payment, points and lock date are not in the public record", "what any lender will offer anyone",
                                "that an offer above a lender's median is unfair or below it is a good one", "any comparison of one lender with another on like borrowers"],
         "input": {"url": url, "sha256": sha}, "rows_read": rows, "rows_in_universe": used,
         "national": {p: cell(("_national", p)) for p in ("purchase", "refinance")}, "lenders": lenders}
    d["sha256"] = hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    return d


def selftest():
    head = "lei,loan_type,action_taken,reverse_mortgage,loan_purpose,lien_status,loan_amount,rate_spread,origination_charges,total_loan_costs,x,y\n"
    b = io.StringIO(); b.write(head)
    for i in range(1, 201):                                            # 200 purchase loans, lender A: spread 0.01..2.00
        b.write(f"A,2,1,2,1,1,200000,{i/100:.2f},{1000+i*10},{5000+i},,\n")
    for i in range(150):                                               # refinance, lender A, spread not reported
        b.write(f"A,2,1,2,31,1,100000,NA,2000,6000,,\n")
    b.write("A,2,3,2,1,1,200000,9,9,9,,\n")                            # denied: out
    b.write("A,1,1,2,1,1,200000,9,9,9,,\n")                            # conventional: out
    b.write("A,2,1,1,1,1,200000,9,9,9,,\n")                            # reverse: out
    b.write("A,2,1,2,1,2,200000,9,9,9,,\n")                            # second lien: out
    b.write("A,2,1,2,2,1,200000,9,9,9,,\n")                            # home improvement: out
    for i in range(50):
        b.write(f"B,2,1,2,1,1,200000,1,1,1,,\n")                       # lender B under the cell minimum
    p = os.path.join(tempfile.mkdtemp(), "t.csv"); open(p, "w").write(b.getvalue())
    d = run(p)
    A = [L for L in d["lenders"] if L["lei"] == "A"][0]["cells"]
    checks = [d["rows_in_universe"] == 400, [L["lei"] for L in d["lenders"]] == ["A"],
              A["purchase"]["rate_spread_pp"]["n"] == 200, A["purchase"]["rate_spread_pp"]["percentiles"]["50"] == 1.0, A["purchase"]["rate_spread_pp"]["percentiles"]["5"] == 0.1,
              A["purchase"]["rate_spread_pp"]["percentiles"]["95"] == 1.9, A["purchase"]["origination_charges_usd"]["percentiles"]["50"] == 2000.0,
              A["purchase"]["origination_pct"]["percentiles"]["50"] == 1.0, "rate_spread_pp" not in A["refinance"], A["refinance"]["origination_charges_usd"]["n"] == 150,
              d["national"]["purchase"]["rate_spread_pp"]["n"] == 250, "rank" not in json.dumps(d).lower().replace("nearest rank", "").replace("ranking field", "")]
    b2 = io.StringIO(); b2.write("lei,loan_type,action_taken,reverse_mortgage,loan_purpose,lien_status,loan_amount,rate_spread,origination_charges,total_loan_costs,open_end_line_of_credit,business_or_commercial_purpose\n")
    for i in range(120): b2.write(f"A,1,1,2,1,1,200000,0.5,1000,5000,2,2\n")
    for i in range(30): b2.write(f"A,1,1,2,1,1,200000,9,9,9,1,2\n")          # open-end: out
    for i in range(30): b2.write(f"A,1,1,2,1,1,200000,9,9,9,2,1\n")          # business purpose: out
    for i in range(30): b2.write(f"A,2,1,2,1,1,200000,9,9,9,2,2\n")          # FHA row in a conventional run: out
    p2 = os.path.join(tempfile.mkdtemp(), "c.csv"); open(p2, "w").write(b2.getvalue()); c = run(p2, ltype="1")
    checks += [c["rows_in_universe"] == 120, c["program"] == "conventional", c["id"].endswith("-conventional"), d["id"] == "frc:data:offer-distribution-2025", d["program"] == "FHA",
               c["lenders"][0]["cells"]["purchase"]["rate_spread_pp"]["percentiles"]["50"] == 0.5]
    print("offer distribution selftest:", sum(checks), "of", len(checks)); sys.exit(0 if all(checks) else 1)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    a = sys.argv[3:]
    g = lambda k: a[a.index(k) + 1] if k in a else None
    d = run(sys.argv[1], g("--sha256"), g("--url"), g("--loan-type") or "2")
    json.dump(d, open(sys.argv[2], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("wrote", sys.argv[2], "lenders", len(d["lenders"]), "rows in universe", d["rows_in_universe"])
