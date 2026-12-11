#!/usr/bin/env python3
"""Probe: the CFPB Terms of Credit Card Plans file (newest period). Exploratory: writes sheet names, column names, row count,
issuer count, the columns that mention APR, tier or credit score, and value counts for the tier columns.

    python3 scripts/tccp_probe.py provenance/tccp-probe/report.json        --selftest
"""
import hashlib, io, json, sys, urllib.request
from collections import Counter
URLS = ["https://files.consumerfinance.gov/f/documents/cfpb_tccp-data_2025-12-31.xlsx", "https://files.consumerfinance.gov/f/documents/cfpb_tccp-data_2025-06-30.xlsx"]


def summarise(wb):
    out = {"sheets": wb.sheetnames, "by_sheet": {}}
    for ws in wb.worksheets:
        rows = ws.iter_rows(values_only=True); head = None; skipped = 0
        for r in rows:
            if r and sum(1 for c in r if c not in (None, "")) >= 5: head = [str(c).strip() if c is not None else "" for c in r]; break
            skipped += 1
        if not head: continue
        data = [r for r in rows]
        cols = {h: i for i, h in enumerate(head) if h}
        apr = [h for h in cols if any(k in h.lower() for k in ("apr", "tier", "credit", "score", "rate"))]
        vals = {}
        for h in apr:
            c = Counter(str(r[cols[h]]) for r in data if cols[h] < len(r) and r[cols[h]] not in (None, ""))
            vals[h] = {"filled": sum(c.values()), "top": c.most_common(8)}
        inst = next((h for h in cols if "institution" in h.lower()), None)
        out["by_sheet"][ws.title] = {"rows_before_header": skipped, "rows": len(data), "columns": head, "issuers": len({r[cols[inst]] for r in data if inst and cols[inst] < len(r)}) if inst else None,
                                     "apr_tier_columns": vals, "first_row": dict(zip(head, [str(x)[:60] for x in data[0]])) if data else None}
    return out


def selftest():
    import openpyxl
    wb = openpyxl.Workbook(); ws = wb.active; ws.append(["Report"]); ws.append(["Institution Name", "Card Name", "Purchase APR", "Targeted Credit Tiers", "Annual Fee"])
    ws.append(["Bank A", "Card 1", 22.9, "Credit score of 720 or greater", 0]); ws.append(["Bank B", "Card 2", 28.9, "Credit score of 619 or less", 95])
    s = summarise(wb)["by_sheet"]["Sheet"]
    ch = [s["rows"] == 2, s["issuers"] == 2, "Targeted Credit Tiers" in s["apr_tier_columns"], s["rows_before_header"] == 1]
    print("tccp probe selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    import openpyxl
    rep = {"id": "frc:probe:tccp", "files": []}
    for u in URLS:
        try:
            raw = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "FinanceRateCalc research"}), timeout=300).read()
            e = {"url": u, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}; e.update(summarise(openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)))
        except Exception as ex:
            e = {"url": u, "error": str(ex)[:300]}
        rep["files"].append(e); print(u, e.get("bytes"), e.get("error"))
    json.dump(rep, open(sys.argv[1], "w"), indent=1, default=str)
