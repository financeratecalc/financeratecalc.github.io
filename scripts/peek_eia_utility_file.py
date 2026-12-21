#!/usr/bin/env python3
"""Print the layout of EIA's monthly sales file by respondent, and the names of the utilities it lists in six states.

No sales, revenue or price figure is printed or kept: this is run before a reading is registered, to learn whether the file
has utility rows and how they are named. One download, the site's User-Agent with a contact address.
"""
import io, sys, urllib.request
import openpyxl
UA = "FinanceRateCalc/1.0 (open research; press@financeratecalc.com)"; URL = sys.argv[1]
b = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": UA}), timeout=300).read(); wb = openpyxl.load_workbook(io.BytesIO(b), read_only=True, data_only=True)
for ws in wb.worksheets:
    rows = [list(r) for _, r in zip(range(200000), ws.iter_rows(values_only=True))]; print("SHEET", ws.title, "rows", len(rows))
    for r in rows[:4]: print("  header:", [str(c)[:22] if c is not None else "" for c in r[:14]])
    hi = next((i for i, r in enumerate(rows[:8]) if r and any(str(c).strip().lower() == "state" for c in r if c is not None)), None)
    if hi is None: continue
    h = [str(c).strip().lower() if c is not None else "" for c in rows[hi]]; si = h.index("state"); ni = next((i for i, c in enumerate(h) if "name" in c), None); idi = next((i for i, c in enumerate(h) if "number" in c or c.endswith("id")), None); mi = next((i for i, c in enumerate(h) if c == "month"), None)
    if ni is None: print("  no name column"); continue
    for st in ("IL", "IN", "KY", "NC", "MI", "OH"):
        names = sorted({(str(r[ni]), str(r[idi]) if idi is not None else "") for r in rows[hi + 1:] if len(r) > si and r[si] == st})
        print("  ", st, len(names), "respondents:", "; ".join(f"{a} [{c}]" for a, c in names)[:1500])
    if mi is not None: print("  months present:", sorted({str(r[mi]) for r in rows[hi + 1:] if len(r) > mi and r[mi] is not None})[:14])
