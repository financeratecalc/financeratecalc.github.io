#!/usr/bin/env python3
"""The gap in dollars: what households in eight PJM states paid above the rest of the country's trend, from June 2025.

Definition, fixed before this reading was run. Known when it was written: data/electricity-load-growth.json and
data/electricity-utilities.json (in percent: the household price rose about 12% in eight PJM states and 6% elsewhere across
June 2025, and again more than elsewhere in summer 2026). Not known: any figure in dollars, any count of customers.

  source    U.S. Energy Information Administration, form EIA-861M, sales_revenue.xlsx, the states' monthly sheet: residential
            revenue (thousand dollars), sales (megawatt-hours) and customers. One download, no key.
  states    "PJM states": DC, DE, MD, NJ, OH, PA, VA, WV. "Others": the other 41 contiguous states.
  months    every month from June 2025 to the last month in the file.
  base      for a month up to May 2026, the same calendar month one year earlier; for a later month, two years earlier. Every
            base month therefore lies in June 2024 to May 2025, before PJM's higher capacity price took effect.
  trend     for a month: the median, over the 41 other states, of the household price that month divided by the price in its
            base month (price = revenue divided by sales).
  the gap   for a PJM state and month: (its price minus its base-month price times the trend) times its sales that month. In
            words, what its households paid above what they would have paid had the state's price moved as the median other
            state's did. Summed over months and states. Per household: the gap divided by the number of residential customers.

Expectations written before the run, each reported either way:
  E1  over the first twelve months (June 2025 to May 2026) the gap summed over the eight states lies between 1.5 and 5.0
      billion dollars. (An order-of-magnitude check made before the run from the percentages already known and a rough
      revenue of forty-odd billion dollars a year: about 2.4 billion.)
  E2  the gap over those twelve months is above zero in at least six of the eight states.

What it cannot establish: that the capacity auction, or data centers, caused the gap. It is an accounting of a difference
from a trend: other things moved prices in these states (fuel, storms, rate cases, state bill credits), and the median other
state is not a control group. A different trend (a mean, a weighted mean, a regional one) gives a different figure.

    python3 scripts/electricity_excess.py --fetch data/external/state-electricity-customers.json
    python3 scripts/electricity_excess.py --tabulate data/external/state-electricity-customers.json data/electricity-excess.json
    python3 scripts/electricity_excess.py --selftest
"""
import datetime as dt, hashlib, io, json, os, statistics, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from electricity_load_growth import months_between, PJM, LEFT_OUT, UA, URL


def parse_rows(rows):
    low = lambda r: [str(c).strip().lower() if c is not None else "" for c in r]
    hi = next((i for i, r in enumerate(rows[:12]) if r and low(r)[:3] == ["year", "month", "state"]), None)
    if hi is None: raise RuntimeError("no header row starting Year, Month, State")
    col = None
    for j in (hi, hi + 1, hi - 1):
        if 0 <= j < len(rows):
            h = low(rows[j]); rv = [i for i, c in enumerate(h) if c.startswith("revenue")]
            if rv and h[rv[0] + 1].startswith("sales") and h[rv[0] + 2].startswith("customers"): col = rv[0]; break
    if col is None: raise RuntimeError("residential block is not revenue, sales, customers")
    out = {}
    for r in rows[hi + 1:]:
        try: y, m = int(r[0]), int(r[1]); v = [float(r[col]), float(r[col + 1]), float(r[col + 2])]
        except (TypeError, ValueError, IndexError): continue
        st = str(r[2]).strip().upper() if r[2] is not None else ""
        if len(st) == 2 and 1 <= m <= 12 and y >= 2024: out.setdefault(st, {})[f"{y}-{m:02d}"] = v
    return out


def fetch(out):
    import openpyxl
    b = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": UA}), timeout=300).read(); wb = openpyxl.load_workbook(io.BytesIO(b), read_only=True, data_only=True); best = None
    for ws in wb.worksheets:
        try: d = parse_rows([list(r) for r in ws.iter_rows(values_only=True)])
        except RuntimeError as e: print("sheet", ws.title, "skipped:", e); continue
        if len(d) >= 50 and (best is None or len(d) > len(best[0])): best = (d, ws.title)
    if not best: print("no sheet parsed"); sys.exit(1)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    json.dump({"id": "frc:data:state-electricity-customers", "generated": dt.date.today().isoformat(), "source": "U.S. Energy Information Administration, form EIA-861M, sales_revenue.xlsx; residential revenue (thousand dollars), sales (megawatt-hours), customers, by state and month from 2024",
               "url": URL, "sha256": hashlib.sha256(b).hexdigest(), "sheet": best[1], "values": "[residential revenue, residential sales, residential customers]", "states": {k: dict(sorted(v.items())) for k, v in sorted(best[0].items())}}, open(out, "w", encoding="utf-8"))
    print("wrote", out, "sheet", best[1], "states", len(best[0]), "last month", max(max(v) for v in best[0].values()))


def base_of(m):
    y, mm = int(m[:4]), m[4:]
    return f"{y - 1}{mm}" if m <= "2026-05" else f"{y - 2}{mm}"


def tabulate(S):
    S = {k: v for k, v in S.items() if k not in LEFT_OUT and len(k) == 2 and k != "US"}; last = min(max(v) for v in S.values()); months = months_between("2025-06", last); price = lambda d, m: d[m][0] / d[m][1] * 100
    others = [k for k in S if k not in PJM]; trend = {}; by_state = {st: {"first_twelve_months_usd": 0.0, "all_months_usd": 0.0, "household_months": 0.0} for st in sorted(PJM) if st in S}; monthly = []
    for m in months:
        b = base_of(m); r = [price(S[k], m) / price(S[k], b) for k in others if m in S[k] and b in S[k]]; trend[m] = statistics.median(r); tot = 0.0
        for st in by_state:
            d = S[st]
            if m not in d or b not in d: continue
            gap = (price(d, m) - price(d, b) * trend[m]) / 100 * d[m][1] * 1000          # cents per kWh to dollars per kWh, megawatt-hours to kilowatt-hours
            by_state[st]["all_months_usd"] += gap; by_state[st]["household_months"] += d[m][2]; tot += gap
            if m <= "2026-05": by_state[st]["first_twelve_months_usd"] += gap
        monthly.append({"month": m, "trend_other_states_pct": round((trend[m] - 1) * 100, 2), "gap_usd_million": round(tot / 1e6, 1)})
    rows = [{"state": st, "first_twelve_months_usd_million": round(v["first_twelve_months_usd"] / 1e6, 1), "all_months_usd_million": round(v["all_months_usd"] / 1e6, 1),
             "per_household_per_month_usd": round(v["all_months_usd"] / v["household_months"], 2) if v["household_months"] else None} for st, v in by_state.items()]
    f12 = sum(v["first_twelve_months_usd"] for v in by_state.values()); allm = sum(v["all_months_usd"] for v in by_state.values()); hm = sum(v["household_months"] for v in by_state.values())
    return {"months": [months[0], months[-1]], "months_counted": len(months), "others": len(others), "states": rows, "monthly": monthly, "first_twelve_months_usd_billion": round(f12 / 1e9, 3), "all_months_usd_billion": round(allm / 1e9, 3),
            "per_household_per_month_usd": round(allm / hm, 2) if hm else None, "households_latest_month": round(sum(S[st][last][2] for st in by_state)),
            "expectations": {"E1_first_twelve_months_between_1_5_and_5": {"usd_billion": round(f12 / 1e9, 3), "held": 1.5 <= f12 / 1e9 <= 5.0}, "E2_above_zero_in_six_of_eight": {"states_above_zero": sum(1 for r in rows if r["first_twelve_months_usd_million"] > 0), "held": sum(1 for r in rows if r["first_twelve_months_usd_million"] > 0) >= 6}}}


def selftest():
    S = {}
    for st in sorted(PJM) + [f"X{i}" for i in range(9)] + ["AK"]:
        S[st] = {m: [150000.0 * (1.10 if (st in PJM and m >= "2025-06") else 1.04 if m >= "2025-06" else 1.0), 1000000.0, 500000.0] for m in months_between("2024-06", "2026-09")}
    t = tabulate(S); one = (15.0 * 1.10 - 15.0 * 1.04) / 100 * 1e9
    ok = [t["months_counted"] == 16, abs(t["first_twelve_months_usd_billion"] - one * 12 * 8 / 1e9) < 1e-3, abs(t["per_household_per_month_usd"] - one / 500000) < 0.01, t["expectations"]["E2_above_zero_in_six_of_eight"]["held"], base_of("2026-07") == "2024-07" and base_of("2026-05") == "2025-05",
          t["others"] == 9, abs(t["monthly"][0]["trend_other_states_pct"] - 4.0) < 0.01]
    print("electricity excess selftest:", sum(ok), "of", len(ok)); sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--fetch"]: fetch(a[1])
    elif a[:1] == ["--tabulate"]:
        U = json.load(open(a[1], encoding="utf-8")); r = {"id": "frc:data:electricity-excess", "generated": dt.date.today().isoformat(), "source": {"url": U["url"], "sha256": U["sha256"], "sheet": U["sheet"]}, "definition": "docstring of scripts/electricity_excess.py at the commit that registered it"}
        r.update(tabulate(U["states"])); r["does_not_establish"] = ["a cause", "that the median other state is a control group", "a figure that would survive a different choice of trend"]
        r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":")).encode()).hexdigest(); json.dump(r, open(a[2], "w", encoding="utf-8"), indent=1); print("wrote", a[2], json.dumps(r["expectations"]))
    else: sys.exit(__doc__)
