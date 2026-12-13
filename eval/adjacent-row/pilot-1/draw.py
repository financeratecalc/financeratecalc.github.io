#!/usr/bin/env python3
"""Adjacent-row pilot 1: draw the 40 cells. Usage: draw.py <fha-application-outcomes-2025.csv> > questions.json"""
import csv, sys, json, hashlib
COLS = {"denied_n": "the number of FHA applications denied",
        "originated_n": "the number of FHA loans originated",
        "withdrawn_n": "the number of FHA applications withdrawn",
        "denial_rate_denied_over_decisioned_pct": "the FHA denial rate (denied over decisioned, percent)"}
raw = open(sys.argv[1], "rb").read()
rows = [r for r in csv.DictReader(raw.decode("utf-8").splitlines()) if r["scope"] == "lender"]
names = [r["lender"] for r in rows]
assert all(names.count(n) == 1 for n in names if n), "a lender name occurs twice"
qs, seen, i = [], set(), 0
while len(qs) < 40:
    h = hashlib.sha256(f"adjacent-row-pilot-1|{i}".encode()).hexdigest(); i += 1
    r, c = int(h[:8], 16) % len(rows), list(COLS)[int(h[8:16], 16) % len(COLS)]
    if (r, c) in seen or not rows[r]["lender"]: continue      # rows without a name cannot be asked for by name
    seen.add((r, c)); qs.append({"n": len(qs) + 1, "row": r, "lender": rows[r]["lender"], "column": c, "asks_for": COLS[c]})
json.dump({"table_sha256": hashlib.sha256(raw).hexdigest(), "lender_rows": len(rows), "questions": qs}, sys.stdout, indent=1)
