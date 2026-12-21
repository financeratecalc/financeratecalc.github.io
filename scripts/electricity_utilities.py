#!/usr/bin/env python3
"""Same state, different grid, different kind of utility: household electricity prices across June 2025, utility by utility.

Definition, fixed before this reading was run. Known when it was written: data/electricity-load-growth.json (by state: the
household price rose 12.2% at the median in eight PJM states and 6.2% elsewhere across June 2025); news reports of May 2025
that both grid operators serving Illinois (PJM in the north, MISO in the centre and south) set much higher capacity prices
from 1 June 2025 and that the announced summer increase was larger for Ameren Illinois than for Commonwealth Edison; and the
layout of EIA's file by respondent with the names of the utilities in six states (no figure was read). Not known: any
utility's sales, revenue or price.

  source    U.S. Energy Information Administration, form EIA-861M, sales to ultimate customers by respondent
            (sales_ult_cust_2024.xlsx, sales_ult_cust_2025.xlsx, sales_ult_cust_2026.xlsx), sheet of the states. One download
            each, the site's User-Agent with a contact address, no key.
  price     residential revenue divided by residential sales over a span, cents per kWh. This is bundled service: in states
            with retail choice it covers the households that buy their supply through the utility.
  spans     before: June 2024 to May 2025. After: June 2025 to May 2026. A utility needs all 24 months.
  QA        Illinois, a retail-choice state on two grids: Commonwealth Edison Co (PJM) and Ameren Illinois Company (MISO).
            Percent change of the price for each.
  QB        utilities that own their plants and sit inside PJM, against utilities of the same kind in the same state outside
            it. Indiana: Indiana Michigan Power Co against Duke Energy Indiana, Northern Indiana Pub Serv Co, AES Indiana,
            Southern Indiana Gas & Elec Co. Kentucky: Kentucky Power Co and Duke Energy Kentucky against Kentucky Utilities Co
            and Louisville Gas & Electric Co. North Carolina: Virginia Electric & Power Co against Duke Energy Carolinas and
            Duke Energy Progress. Michigan: Indiana Michigan Power Co against Consumers Energy Co and DTE Electric Company.
            Per state: the percent change of the price of each side (revenue and sales summed over the side's utilities), and
            the difference, PJM side minus the other.
  QC        reported without an expectation: the six Ohio distribution utilities (retail choice, all in PJM).
  QD        from data/external/state-electricity.json (by state): the household price of June to September 2026 against June
            to September 2025, median percent change in the eight PJM states of scripts/electricity_load_growth.py and in the
            other 41. PJM's capacity price rose again from 1 June 2026, by about a fifth.
  which utility is on which grid is this definition's own statement, from general knowledge of the grids' footprints.

Expectations written before the run, each reported either way:
  EA  both Illinois utilities' prices rise by at least 8%, and Ameren Illinois's rise is the larger.
  EB  in at least three of the four states of QB the difference lies between -5 and +5 points (a utility that owns its plants
      does not pass an auction price through, so being inside PJM makes no difference of its own).
  ED  in QD the PJM states' median change is at least 1.5 points above the others'.

What it cannot establish: a cause. Utilities differ in fuel, storms and rate cases; a year-on-year change of a utility's
price moves with weather and with its own tariff calendar. The households on bundled service in a retail-choice state are
not all households.

    python3 scripts/electricity_utilities.py --fetch data/external/utility-electricity.json
    python3 scripts/electricity_utilities.py --tabulate data/external/utility-electricity.json data/external/state-electricity.json data/electricity-utilities.json
    python3 scripts/electricity_utilities.py --selftest
"""
import datetime as dt, hashlib, io, json, os, statistics, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from electricity_load_growth import months_between, PJM, LEFT_OUT, UA
URLS = {2024: "https://www.eia.gov/electricity/data/eia861m/archive/xls/sales_ult_cust_2024.xlsx", 2025: "https://www.eia.gov/electricity/data/eia861m/archive/xls/sales_ult_cust_2025.xlsx", 2026: "https://www.eia.gov/electricity/data/eia861m/xls/sales_ult_cust_2026.xlsx"}
BEFORE, AFTER = months_between("2024-06", "2025-05"), months_between("2025-06", "2026-05")
QA = (("IL", 4110, "Commonwealth Edison Co", "PJM"), ("IL", 56697, "Ameren Illinois Company", "MISO"))
QB = {"IN": ([9324], [15470, 13756, 9273, 17633]), "KY": ([22053, 19446], [10171, 11249]), "NC": ([19876], [5416, 3046]), "MI": ([9324], [4254, 5109])}
QC = (("OH", 14006), ("OH", 13998), ("OH", 3755), ("OH", 18997), ("OH", 4922), ("OH", 3542))
KEEP = {(a, b) for a, b, *_ in QA} | {(st, u) for st, (p, o) in QB.items() for u in p + o} | set(QC)


def parse_rows(rows):
    """rows of the states sheet -> {(state, utility number): {"name": ..., "months": {"YYYY-MM": [residential revenue, residential sales]}}}."""
    low = lambda r: [str(c).strip().lower() if c is not None else "" for c in r]
    hi = next((i for i, r in enumerate(rows[:10]) if r and low(r)[:2] == ["year", "month"]), None)
    if hi is None: raise RuntimeError("no header row starting Year, Month")
    h = low(rows[hi]); ui = next(i for i, c in enumerate(h) if c.startswith("utility number")); ni = next(i for i, c in enumerate(h) if c.startswith("utility name")); si = h.index("state")
    sec, fld = low(rows[hi - 2]), low(rows[hi - 1]); ri = next(i for i, c in enumerate(sec) if c == "residential")
    if fld[ri] != "revenue" or fld[ri + 1] != "sales": raise RuntimeError(f"residential block is not revenue, sales: {fld[ri:ri + 3]}")
    out = {}
    for r in rows[hi + 1:]:
        try: y, m, u = int(r[0]), int(r[1]), int(r[ui]); v = [float(r[ri]), float(r[ri + 1])]
        except (TypeError, ValueError, IndexError): continue
        st = str(r[si]).strip().upper()
        out.setdefault((st, u), {"name": str(r[ni]).strip(), "months": {}})["months"][f"{y}-{m:02d}"] = v
    return out


def fetch(out):
    import openpyxl
    U = {}; dl = []
    for y, url in sorted(URLS.items()):
        b = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=300).read(); wb = openpyxl.load_workbook(io.BytesIO(b), read_only=True, data_only=True)
        ws = next(w for w in wb.worksheets if "states" in w.title.lower()); d = parse_rows([list(r) for r in ws.iter_rows(values_only=True)]); k = 0
        for key, v in d.items():
            if key in KEEP: U.setdefault(f"{key[0]}|{key[1]}", {"name": v["name"], "months": {}})["months"].update(v["months"]); k += 1
        dl.append({"year": y, "url": url, "sha256": hashlib.sha256(b).hexdigest(), "sheet": ws.title, "respondents_in_file": len(d), "kept": k}); print(dl[-1])
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    json.dump({"id": "frc:data:utility-electricity", "generated": dt.date.today().isoformat(), "source": "U.S. Energy Information Administration, form EIA-861M, sales to ultimate customers by respondent; residential revenue (thousand dollars) and sales (megawatt-hours), bundled service",
               "downloads": dl, "values": "[residential revenue, residential sales]", "utilities": {k: {"name": v["name"], "months": dict(sorted(v["months"].items()))} for k, v in sorted(U.items())}}, open(out, "w", encoding="utf-8"))
    print("wrote", out, len(U), "of", len(KEEP), "utilities; missing:", sorted(f"{a}|{b}" for a, b in KEEP if f"{a}|{b}" not in U))


def side(U, st, ids, months):
    rev = sal = 0.0
    for u in ids:
        d = U.get(f"{st}|{u}")
        if not d or any(m not in d["months"] for m in months): return None
        rev += sum(d["months"][m][0] for m in months); sal += sum(d["months"][m][1] for m in months)
    return rev / sal * 100 if sal else None


def change(U, st, ids):
    b, a = side(U, st, ids, BEFORE), side(U, st, ids, AFTER)
    return None if b is None or a is None else {"price_before": round(b, 2), "price_after": round(a, 2), "change_pct": round((a / b - 1) * 100, 2)}


def tabulate(U, S):
    med = statistics.median; name = lambda st, u: U.get(f"{st}|{u}", {}).get("name", str(u)); qa = []
    for st, u, nm, grid in QA:
        c = change(U, st, [u]); qa.append({"utility": name(st, u), "grid": grid, **(c or {"change_pct": None})})
    qb = []
    for st, (p, o) in QB.items():
        cp, co = change(U, st, p), change(U, st, o)
        qb.append({"state": st, "inside_pjm": [name(st, u) for u in p], "outside": [name(st, u) for u in o], "change_inside_pct": cp["change_pct"] if cp else None, "change_outside_pct": co["change_pct"] if co else None,
                   "difference": round(cp["change_pct"] - co["change_pct"], 2) if cp and co else None})
    qc = [{"utility": name(st, u), **(change(U, st, [u]) or {"change_pct": None})} for st, u in QC]
    S = {k: v for k, v in S.items() if k not in LEFT_OUT and len(k) == 2}; a_m, b_m = months_between("2026-06", "2026-09"), months_between("2025-06", "2025-09"); qd = []
    for st, d in sorted(S.items()):
        if any(m not in d for m in a_m + b_m): continue
        pa = sum(d[m][0] for m in a_m) / sum(d[m][1] for m in a_m); pb = sum(d[m][0] for m in b_m) / sum(d[m][1] for m in b_m); qd.append({"state": st, "pjm": st in PJM, "change_pct": round((pa / pb - 1) * 100, 2)})
    mp = med(x["change_pct"] for x in qd if x["pjm"]) if any(x["pjm"] for x in qd) else None; mo = med(x["change_pct"] for x in qd if not x["pjm"]) if any(not x["pjm"] for x in qd) else None
    ca = [x["change_pct"] for x in qa]; diffs = [x["difference"] for x in qb if x["difference"] is not None]
    return {"before_span": [BEFORE[0], BEFORE[-1]], "after_span": [AFTER[0], AFTER[-1]], "qa_illinois": qa, "qb_same_state": qb, "qc_ohio": qc, "qd_states": qd, "qd_spans": [[b_m[0], b_m[-1]], [a_m[0], a_m[-1]]],
            "qd_median_pjm": round(mp, 2) if mp is not None else None, "qd_median_others": round(mo, 2) if mo is not None else None,
            "expectations": {"EA_illinois": {"held": None not in ca and min(ca) >= 8 and ca[1] > ca[0]}, "EB_same_state": {"states_with_a_figure": len(diffs), "within_5_points": sum(1 for v in diffs if -5 <= v <= 5), "held": sum(1 for v in diffs if -5 <= v <= 5) >= 3},
                             "ED_june_2026": {"difference": round(mp - mo, 2) if mp is not None and mo is not None else None, "held": mp is not None and mo is not None and mp - mo >= 1.5}}}


def selftest():
    rows = [["UTILITY CHARATERISTICS", None, None, None, None, None, None, "RESIDENTIAL", None, None, "COMMERCIAL"], [None] * 7 + ["Revenue", "Sales", "Customers", "Revenue"], ["Year", "Month", "Utility Number", "Utility Name", "State", "Ownership", "Data Status", "Thousands Dollars", "Megawatthours", "Count", "x"],
            [2025, 6, 4110, "Commonwealth Edison Co", "IL", "Investor Owned", "Final", 150.0, 1000.0, 9, 1], ["2025", "7", "0", "State Adjustment 2025", "IL", "", "Final", "1", "2", "3", "4"]]
    d = parse_rows(rows); ok1 = d[("IL", 4110)]["months"] == {"2025-06": [150.0, 1000.0]} and d[("IL", 0)]["name"].startswith("State Adjustment")
    U = {}
    for st, u in KEEP:
        up = 1.15 if st == "IL" and u == 4110 else 1.25 if st == "IL" else 1.04 if (st in QB and u in QB[st][0]) else 1.03
        U[f"{st}|{u}"] = {"name": f"U{u}", "months": {m: [100.0 * (up if m in AFTER else 1.0), 1000.0] for m in BEFORE + AFTER}}
    S = {st: {m: [100.0 * (1.06 if (m >= "2026-06" and st in PJM) else 1.02 if m >= "2026-06" else 1.0), 1000.0, 1.0] for m in months_between("2025-06", "2026-09")} for st in sorted(PJM) + ["TX", "CA", "FL", "AK"]}
    t = tabulate(U, S); e = t["expectations"]; del U["KY|10171"]; t2 = tabulate(U, S)
    ok = [ok1, e["EA_illinois"]["held"], e["EB_same_state"]["held"] and e["EB_same_state"]["within_5_points"] == 4, e["ED_june_2026"]["held"] and abs(e["ED_june_2026"]["difference"] - 4.0) < 0.05, len(t["qd_states"]) == 11, t["qa_illinois"][1]["change_pct"] == 25.0,
          t2["expectations"]["EB_same_state"]["states_with_a_figure"] == 3, len(KEEP) == 23]
    print("electricity utilities selftest:", sum(ok), "of", len(ok)); sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--fetch"]: fetch(a[1])
    elif a[:1] == ["--tabulate"]:
        F = json.load(open(a[1], encoding="utf-8")); S = json.load(open(a[2], encoding="utf-8"))
        r = {"id": "frc:data:electricity-utilities", "generated": dt.date.today().isoformat(), "sources": {"by_respondent": F["downloads"], "by_state": {"url": S["url"], "sha256": S["sha256"]}}, "definition": "docstring of scripts/electricity_utilities.py at the commit that registered it"}
        r.update(tabulate(F["utilities"], S["states"])); r["does_not_establish"] = ["a cause", "anything about households that buy supply from another seller", "which grid a utility is on: that is the definition's own statement"]
        r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":")).encode()).hexdigest(); json.dump(r, open(a[3], "w", encoding="utf-8"), indent=1); print("wrote", a[3], json.dumps(r["expectations"]))
    else: sys.exit(__doc__)
