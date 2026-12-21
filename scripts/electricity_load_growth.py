#!/usr/bin/env python3
"""Where businesses' electricity use grew fastest, did households' price rise faster? A reading of EIA's monthly state file.

Definition, fixed before this reading was run and before the file was fetched. Known when it was written: nothing from the
file. Known from reading: published work disagrees on whether load growth raises household prices; PJM's capacity price rose
steeply for the delivery year that began in June 2025.

  source    U.S. Energy Information Administration, form EIA-861M, file sales_revenue.xlsx (monthly sales and revenue by
            state and sector). One download, the site's User-Agent with a contact address, no key.
  states    the 48 contiguous states and the District of Columbia (Alaska and Hawaii are separate grids and are left out).
  measures  residential price = residential revenue divided by residential sales over a twelve-month span, cents per kWh.
            Commercial sales = megawatt-hours sold to the commercial sector over the same span (data centers are mostly in it).
  Q1 spans  base: calendar 2022. Latest: the most recent twelve complete months in the file.
  Q1        per state: percent change of commercial sales and of the residential price, base to latest. "High-growth": the
            ten states with the largest percent rise of commercial sales. Figures: the median residential price change of
            the ten and of the other 39; and the Spearman rank correlation over all 49.
  Q2 spans  before: June 2024 to May 2025. After: June 2025 to May 2026 (if the file ends earlier, the months of June 2025
            onward that it has, against the same calendar months a year before).
  Q2        "PJM states": DC, DE, MD, NJ, OH, PA, VA, WV, the states wholly or mostly inside PJM (the list is this
            definition's; states partly in PJM count as others). Figures: the median percent change of the residential
            price, before to after, in the eight and in the other 41.

Expectations written before the run, each reported either way:
  E1  the median residential price change of the ten high-growth states is not more than 2.0 percentage points above that
      of the other states.
  E2  the rank correlation in Q1 is below +0.25.
  E3  in Q2 the median change in the PJM states is at least 3.0 percentage points above that of the other states.

What it cannot establish: a cause. States differ in fuel, weather, wildfire and storm costs and in how utilities recover
them; commercial sales rise for reasons other than data centers, and some data centers are billed as industrial. A state
average hides differences between utilities.

    python3 scripts/electricity_load_growth.py --fetch data/external/state-electricity.json
    python3 scripts/electricity_load_growth.py --tabulate data/external/state-electricity.json data/electricity-load-growth.json
    python3 scripts/electricity_load_growth.py --selftest
"""
import datetime as dt, hashlib, io, json, os, statistics, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
URL = "https://www.eia.gov/electricity/data/eia861m/xls/sales_revenue.xlsx"; UA = "FinanceRateCalc/1.0 (open research; press@financeratecalc.com)"
LEFT_OUT = {"AK", "HI"}; PJM = {"DC", "DE", "MD", "NJ", "OH", "PA", "VA", "WV"}


def parse_rows(rows):
    """rows: lists of cell values of one sheet. Returns {state: {"YYYY-MM": [res_revenue, res_sales, com_sales]}} and the header found."""
    hi = next((i for i, r in enumerate(rows[:12]) if r and [str(c).strip().lower() if c is not None else "" for c in r[:3]] == ["year", "month", "state"]), None)
    if hi is None: raise RuntimeError("no header row starting Year, Month, State in the first 12 rows")
    low = lambda r: [str(c).strip().lower() if c is not None else "" for c in r]; rev = sal = []; h = low(rows[hi])
    for j in (hi, hi + 1, hi - 1):                                              # the field names sit on the header row or on the row next to it
        if 0 <= j < len(rows):
            hj = low(rows[j]); rv = [i for i, c in enumerate(hj) if c.startswith("revenue")]; sl = [i for i, c in enumerate(hj) if c.startswith("sales")]
            if len(rv) >= 2 and len(sl) >= 2 and rv[0] < sl[0] < rv[1] < sl[1]: rev, sal, h = rv, sl, hj; break
    if not rev: raise RuntimeError("unexpected columns near the header: " + " | ".join(str(low(rows[j])[:10]) for j in (hi - 1, hi, hi + 1) if 0 <= j < len(rows)))
    out = {}
    for r in rows[hi + 1:]:
        try: y, m = int(r[0]), int(r[1])
        except (TypeError, ValueError): continue
        st = str(r[2]).strip().upper() if r[2] is not None else ""
        if len(st) != 2 or not (1 <= m <= 12): continue
        try: v = [float(r[rev[0]]), float(r[sal[0]]), float(r[sal[1]])]
        except (TypeError, ValueError): continue
        out.setdefault(st, {})[f"{y}-{m:02d}"] = v
    return out, {"header_row": hi + 1, "residential_revenue_column": rev[0] + 1, "residential_sales_column": sal[0] + 1, "commercial_sales_column": sal[1] + 1, "header_cells": h[:12],
                 "sector_row_above": [str(c) if c is not None else "" for c in (rows[hi - 1] if hi else [])][:12]}


def fetch(out):
    import openpyxl
    b = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": UA}), timeout=300).read(); wb = openpyxl.load_workbook(io.BytesIO(b), read_only=True, data_only=True); best = None
    for ws in wb.worksheets:
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        try: d, hd = parse_rows(rows)
        except RuntimeError as e: print("sheet", ws.title, "skipped:", e); continue
        n = sum(len(v) for v in d.values()); print("sheet", ws.title, "states", len(d), "state-months", n, hd)
        if len(d) >= 50 and (best is None or n > best[2]): best = (d, hd, n, ws.title)
    if not best: print("no sheet parsed; nothing written"); sys.exit(1)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    json.dump({"id": "frc:data:state-electricity", "generated": dt.date.today().isoformat(), "source": "U.S. Energy Information Administration, form EIA-861M, sales_revenue.xlsx; residential revenue (thousand dollars), residential sales and commercial sales (megawatt-hours) by state and month",
               "url": URL, "sha256": hashlib.sha256(b).hexdigest(), "sheet": best[3], "columns_read": best[1], "values": "[residential revenue, residential sales, commercial sales]", "states": {k: {m: v for m, v in sorted(d.items()) if m >= "2021-01"} for k, d in sorted(best[0].items())}},
              open(out, "w", encoding="utf-8")); print("wrote", out, "sheet", best[3], "last month", max(max(v) for v in best[0].values()))


def span(d, months):
    v = [d[m] for m in months if m in d]
    return None if len(v) != len(months) else [sum(x[i] for x in v) for i in range(3)]


def months_between(a, b):
    y, m = int(a[:4]), int(a[5:]); out = []
    while f"{y}-{m:02d}" <= b:
        out.append(f"{y}-{m:02d}"); m += 1
        if m == 13: y, m = y + 1, 1
    return out


def tabulate(S):
    from auto_seasons import spearman
    S = {k: v for k, v in S.items() if k not in LEFT_OUT and len(k) == 2 and k != "US"}; med = statistics.median
    last = min(max(v) for v in S.values()); ly, lm = int(last[:4]), int(last[5:]); sy, sm = (ly - 1, lm + 1) if lm < 12 else (ly, 1)
    latest = months_between(f"{sy}-{sm:02d}", last); base = months_between("2022-01", "2022-12"); rows = []
    for st, d in sorted(S.items()):
        b, l = span(d, base), span(d, latest)
        if not b or not l or not b[1] or not l[1] or not b[2]: continue
        pb, pl = b[0] / b[1] * 100, l[0] / l[1] * 100
        rows.append({"state": st, "commercial_sales_change_pct": round((l[2] / b[2] - 1) * 100, 2), "residential_price_base": round(pb, 2), "residential_price_latest": round(pl, 2), "residential_price_change_pct": round((pl / pb - 1) * 100, 2)})
    rows.sort(key=lambda r: -r["commercial_sales_change_pct"]); top = rows[:10]; rest = rows[10:]
    for r in rows: r["high_growth"] = r in top
    rho = spearman([r["commercial_sales_change_pct"] for r in rows], [r["residential_price_change_pct"] for r in rows]) if len(rows) >= 10 else None
    mt, mr = med(r["residential_price_change_pct"] for r in top), med(r["residential_price_change_pct"] for r in rest)
    after = [m for m in months_between("2025-06", "2026-05") if m <= last]; before = [f"{int(m[:4]) - 1}{m[4:]}" for m in after]; q2 = []
    for st, d in sorted(S.items()):
        b, a = span(d, before), span(d, after)
        if not b or not a or not b[1] or not a[1]: continue
        q2.append({"state": st, "pjm": st in PJM, "residential_price_change_pct": round(((a[0] / a[1]) / (b[0] / b[1]) - 1) * 100, 2)})
    mp = med(r["residential_price_change_pct"] for r in q2 if r["pjm"]) if any(r["pjm"] for r in q2) else None; mo = med(r["residential_price_change_pct"] for r in q2 if not r["pjm"]) if q2 else None
    return {"states": len(rows), "base_span": [base[0], base[-1]], "latest_span": [latest[0], latest[-1]], "q1_states": rows, "q1_median_price_change_high_growth": round(mt, 2), "q1_median_price_change_others": round(mr, 2),
            "q1_rank_correlation": round(rho, 3) if rho is not None else None, "q2_before_span": [before[0], before[-1]], "q2_after_span": [after[0], after[-1]], "q2_states": q2,
            "q2_median_price_change_pjm": round(mp, 2) if mp is not None else None, "q2_median_price_change_others": round(mo, 2) if mo is not None else None,
            "expectations": {"E1_high_growth_not_higher": {"difference": round(mt - mr, 2), "held": mt - mr <= 2.0}, "E2_rank_correlation_below_0_25": {"rho": round(rho, 3) if rho is not None else None, "held": rho is not None and rho < 0.25},
                             "E3_pjm_at_least_3_points_higher": {"difference": round(mp - mo, 2) if mp is not None else None, "held": mp is not None and mp - mo >= 3.0}}}


def selftest():
    hdr = [[None] * 12, [None, None, None, None, "RESIDENTIAL", None, None, None, "COMMERCIAL"], ["Year", "Month", "State", "Data Status", "Revenue\nThousand Dollars", "Sales\nMegawatthours", "Customers\nCount", "Price", "Revenue", "Sales", "Customers", "Price"]]
    d, hd = parse_rows(hdr + [[2025, 1, "TX", "Final", 100.0, 1000.0, 5, 10.0, 50.0, 700.0, 3, 7.1], ["note", None, None]]); ok1 = d == {"TX": {"2025-01": [100.0, 1000.0, 700.0]}} and hd["commercial_sales_column"] == 10
    alt = [["Year", "Month", "State", "Data Status", "RESIDENTIAL", None, None, None, "COMMERCIAL"], [None, None, None, None, "Revenue", "Sales", "Customers", "Price", "Revenue", "Sales", "Customers", "Price"], [None, None, None, None, "Thousand Dollars", "Megawatthours"]]
    d2, _ = parse_rows(alt + [[2025, 1, "TX", "Final", 100.0, 1000.0, 5, 10.0, 50.0, 700.0, 3, 7.1]]); ok1 = ok1 and d2 == {"TX": {"2025-01": [100.0, 1000.0, 700.0]}}
    sts = [chr(65 + i // 26) + chr(65 + i % 26) for i in range(60)]; S = {}
    for i, st in enumerate([s for s in sts if s not in LEFT_OUT][:41] + sorted(PJM)):
        S[st] = {}
        for m in months_between("2022-01", "2026-05"):
            g = 1 + (i / 100) * (int(m[:4]) - 2022) / 3; pj = 1.08 if (st in PJM and m >= "2025-06") else 1.0
            S[st][m] = [150.0 * pj * (1 + 0.03 * (int(m[:4]) - 2022)), 1000.0, 800.0 * g]
    t = tabulate(S); e = t["expectations"]
    ok = [ok1, t["states"] == 49, t["latest_span"] == ["2025-06", "2026-05"], e["E3_pjm_at_least_3_points_higher"]["held"], 7 < t["q2_median_price_change_pjm"] - t["q2_median_price_change_others"] < 9, sum(1 for r in t["q1_states"] if r["high_growth"]) == 10,
          months_between("2025-11", "2026-02") == ["2025-11", "2025-12", "2026-01", "2026-02"], e["E1_high_growth_not_higher"]["held"] in (True, False)]
    print("electricity load growth selftest:", sum(ok), "of", len(ok)); sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--fetch"]: fetch(a[1])
    elif a[:1] == ["--tabulate"]:
        U = json.load(open(a[1], encoding="utf-8")); r = {"id": "frc:data:electricity-load-growth", "generated": dt.date.today().isoformat(), "source": {"url": U["url"], "sha256": U["sha256"], "sheet": U["sheet"], "columns_read": U["columns_read"]},
                                                         "definition": "docstring of scripts/electricity_load_growth.py at the commit that registered it"}
        r.update(tabulate(U["states"])); r["does_not_establish"] = ["a cause", "anything about a single utility", "that commercial sales growth is data centers"]
        r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":")).encode()).hexdigest(); json.dump(r, open(a[2], "w", encoding="utf-8"), indent=1); print("wrote", a[2], r["states"], json.dumps(r["expectations"]))
    else: sys.exit(__doc__)
