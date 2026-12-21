#!/usr/bin/env python3
"""Local jobs and car loans: when a state's unemployment moves against the country's, do its car loan rates move too?

Definition, fixed before this reading was run. Known when it was written: data/external/state-unemployment.json (monthly
unemployment rate by state, Bureau of Labor Statistics) and nothing from the loan files by state and month.

  trusts    the list of scripts/auto_new_years.py (same shelves, series years 2019 to 2026, each trust read once from its
            earliest ABS-EE filing with an XML asset file).
  loans     not subvented, a rate, a numeric credit score from 500 to 619, positive amount, term and vehicle value, a
            two-letter borrower state, originated 2019-01 to 2025-12. Loan-to-value above 250 percent left out of that measure.
  premium   within one shelf and month of origination: a state's mean rate minus the mean rate of all states (cells of at
            least 30 loans). A state's premium for a month is the mean of those differences over shelves, weighted by the
            state's loans, where the state has at least 200 loans that month. The same for loan-to-value. Working within a
            shelf keeps the mix of lenders from standing in for a difference between states. No shelf figure is written out.
  jobs gap  the state's unemployment rate minus the median of all states' rates that month.
  changes   twelve-month changes of the premium and of the jobs gap, for every state and month that has both.
  figures   the Spearman rank correlation between the two changes over all state-months; and the mean change of the premium
            in state-months whose jobs gap rose by one point or more, fell by one point or more, or moved less.
  order     no figure for a shelf, a trust or a lender.

Expectations written before the run, each reported either way:
  E1  the rank correlation for the rate premium lies between -0.10 and +0.10 (these lenders do not price the local job market).
  E2  the rank correlation for the loan-to-value premium lies between -0.10 and +0.10.

What it cannot establish: that lenders ignore local conditions. A correlation near zero can also come from noise in monthly
state means, and lenders can respond by refusing loans, which these files of loans made cannot show.

    python3 scripts/auto_jobs.py --shard K N list.json out.json | --combine DIR LIST out.json | --selftest
"""
import datetime as dt, glob, hashlib, json, os, re, statistics, sys, tempfile, time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_offer_twins as T
from auto_realized_return import fetch_retry
from auto_seasons import spearman
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIN_SHELF_CELL, MIN_STATE_MONTH = 30, 200


def read(stream, agg, shelf):
    c = Counter()
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        g = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear(); c["loans_read"] += 1
        m = re.match(r"^(\d{2})/(\d{4})$", g.get("originationDate", ""))
        if not m: c["no_origination_date"] += 1; continue
        y = int(m.group(2))
        if not (2019 <= y <= 2025): c["year_outside_2019_2025"] += 1; continue
        if g.get("subvented", "0") != "0": c["subvented"] += 1; continue
        rate = T._f(g.get("originalInterestRatePercentage")); sc = T._f(g.get("obligorCreditScore"))
        P, n, v = T._f(g.get("originalLoanAmount")), T._f(g.get("originalLoanTerm")), T._f(g.get("vehicleValueAmount"))
        if rate is None or sc is None or not P or not n or not v or P <= 0 or n <= 0 or v <= 0: c["missing_a_field"] += 1; continue
        if not (500 <= sc < 620): c["score_outside_500_619"] += 1; continue
        st = g.get("obligorGeographicLocation", "").upper()
        if not re.match(r"^[A-Z]{2}$", st): c["no_state"] += 1; continue
        k = f"{shelf}|{st}|{y}-{m.group(1)}"; a = agg.setdefault(k, [0, 0.0, 0, 0.0]); a[0] += 1; a[1] += rate * 100; ltv = P / v * 100; c["kept"] += 1
        if ltv <= 250: a[2] += 1; a[3] += ltv
    return c


def r3(v):
    return round(v, 3) if v is not None else None


def tabulate(agg, ur):
    by = defaultdict(dict)
    for k, a in agg.items():
        sh, st, mo = k.split("|"); by[(sh, mo)][st] = a
    dev = defaultdict(lambda: [0, 0.0, 0.0])                                  # (state, month) -> loans, weighted rate deviation, weighted ltv deviation
    for (sh, mo), S in by.items():
        n = sum(a[0] for a in S.values()); nl = sum(a[2] for a in S.values())
        if n < MIN_SHELF_CELL or not nl: continue
        mr = sum(a[1] for a in S.values()) / n; ml = sum(a[3] for a in S.values()) / nl
        for st, a in S.items():
            if a[0] < MIN_SHELF_CELL or not a[2]: continue
            d = dev[(st, mo)]; d[0] += a[0]; d[1] += (a[1] / a[0] - mr) * a[0]; d[2] += (a[3] / a[2] - ml) * a[0]
    prem = {k: (d[1] / d[0], d[2] / d[0]) for k, d in dev.items() if d[0] >= MIN_STATE_MONTH}
    months = sorted({mo for _, mo in prem}); gap = {}
    for mo in months:
        v = [ur[st][mo] for st in ur if mo in ur[st]]
        if v:
            md = statistics.median(v)
            for st in ur:
                if mo in ur[st]: gap[(st, mo)] = ur[st][mo] - md
    prev = lambda mo: f"{int(mo[:4]) - 1}{mo[4:]}"; rows = []
    for (st, mo), (pr, pl) in prem.items():
        p = prev(mo)
        if (st, p) in prem and (st, mo) in gap and (st, p) in gap: rows.append((st, mo, gap[(st, mo)] - gap[(st, p)], pr - prem[(st, p)][0], pl - prem[(st, p)][1]))
    out = {"loans": sum(a[0] for a in agg.values()), "state_months_with_a_premium": len(prem), "state_months_compared": len(rows), "states_compared": len({r[0] for r in rows})}
    if len(rows) >= 30:
        out["rank_correlation_rate"] = r3(spearman([r[2] for r in rows], [r[3] for r in rows])); out["rank_correlation_loan_to_value"] = r3(spearman([r[2] for r in rows], [r[4] for r in rows]))
    else:
        out["rank_correlation_rate"] = out["rank_correlation_loan_to_value"] = None
    grp = []
    for name, f in (("jobs gap rose by 1 point or more", lambda g: g >= 1), ("moved less than 1 point", lambda g: -1 < g < 1), ("jobs gap fell by 1 point or more", lambda g: g <= -1)):
        v = [r for r in rows if f(r[2])]; grp.append({"group": name, "state_months": len(v), "mean_change_rate_premium": round(sum(r[3] for r in v) / len(v), 3) if v else None, "mean_change_ltv_premium": round(sum(r[4] for r in v) / len(v), 3) if v else None})
    out["groups"] = grp
    by_year = defaultdict(list)
    for r in rows: by_year[r[1][:4]].append(r)
    out["by_year"] = [{"year": y, "state_months": len(v), "rank_correlation_rate": r3(spearman([r[2] for r in v], [r[3] for r in v])) if len(v) >= 30 else None} for y, v in sorted(by_year.items())]
    a, b = out["rank_correlation_rate"], out["rank_correlation_loan_to_value"]
    out["expectations"] = {"E1_rate": {"rho": a, "held": a is not None and -0.10 <= a <= 0.10}, "E2_loan_to_value": {"rho": b, "held": b is not None and -0.10 <= b <= 0.10}}
    return out


def selftest():
    import random
    rnd = random.Random(14); agg = {}; ur = {}; sts = [chr(65 + i) + chr(65 + i) for i in range(12)]
    for i, st in enumerate(sts):
        ur[st] = {}
        for y in (2019, 2020, 2021):
            for m in range(1, 13):
                mo = f"{y}-{m:02d}"; shock = (i - 5.5) * 0.5 if y == 2020 else 0.0; ur[st][mo] = 4 + shock
                for sh in ("S1", "S2"):
                    base = 18 if sh == "S1" else 12; agg[f"{sh}|{st}|{mo}"] = [300, 300 * (base + 0.4 * shock + rnd.gauss(0, 0.02)), 300, 300 * 110.0]
    t = tabulate(agg, ur); t0 = tabulate({k: [a[0], a[0] * (18 + rnd.gauss(0, 0.3)), a[2], a[3]] for k, a in agg.items()}, ur)
    ch = [t["rank_correlation_rate"] > 0.8, t["expectations"]["E1_rate"]["held"] is False, t["states_compared"] == 12, t["state_months_compared"] == 288, abs(t0["rank_correlation_rate"]) < 0.2,
          t["groups"][0]["state_months"] > 0 and t["groups"][0]["mean_change_rate_premium"] > 0]
    print("auto jobs selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


def shard(k, n, lst, out):
    time.sleep(20 * k); L = json.load(open(lst, encoding="utf-8"))["trusts"]; mine = [t for i, t in enumerate(L) if i % n == k]; agg = {}; log = []; tmp = os.path.join(tempfile.mkdtemp(), "a.xml")
    for t in mine:
        e = None
        for f in t["filings"]:
            try:
                acc = f["file"].split("/")[-1].replace(".txt", ""); base = f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{acc.replace('-', '')}"
                items = json.loads(fetch_retry(base + "/index.json"))["directory"]["item"]; xs = sorted([i for i in items if i["name"].lower().endswith(".xml")], key=lambda i: -int(i.get("size") or 0))
                if not xs: e = "no xml in the filing of " + f["date"]; continue
                url = base + "/" + xs[0]["name"]; sha = fetch_retry(url, to_file=tmp); c = read(open(tmp, "rb"), agg, t["shelf"])
                log.append({"trust": t["trust"], "filed": f["date"], "file": url, "sha256": sha, "loans_read": c["loans_read"], "kept": c["kept"]}); e = None; break
            except Exception as ex:
                e = str(ex)[:150]
        if e: log.append({"trust": t["trust"], "left_out": e})
        print(json.dumps(log[-1])[:300], flush=True)
    json.dump({"shard": [k, n], "agg": agg, "log": log}, open(out, "w", encoding="utf-8")); print("shard", k, n)


def combine(d, lst, out):
    agg = {}; log = []
    for f in sorted(glob.glob(os.path.join(d, "partial-*.json"))):
        x = json.load(open(f, encoding="utf-8")); log += x["log"]
        for key, a in x["agg"].items():
            b = agg.setdefault(key, [0, 0.0, 0, 0.0])
            for q in range(4): b[q] += a[q]
    L = json.load(open(lst, encoding="utf-8")); U = json.load(open(os.path.join(ROOT, "data", "external", "state-unemployment.json"), encoding="utf-8")); den = U["states"]
    r = {"id": "frc:data:auto-jobs", "generated": dt.date.today().isoformat(), "trusts_in_definition": len(L["trusts"]), "trusts_read": sum(1 for l in log if "sha256" in l), "trusts_left_out": [l for l in log if "left_out" in l],
         "trusts_not_reported_by_a_shard": len(L["trusts"]) - len(log), "loans_kept": sum(l.get("kept", 0) for l in log), "definition": "docstring of scripts/auto_jobs.py at the commit that registered it", "order": "no shelf, trust or lender figure"}
    r.update(tabulate(agg, den))
    r["does_not_establish"] = ["that lenders ignore local conditions: a correlation near zero can come from noise", "anything about loans that were refused", "a cause"]
    r["unemployment_source"] = {"url": U["url"], "sha256": U["sha256"], "generated": U["generated"]}; r["files"] = [l for l in log if "sha256" in l]
    r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, r["loans_kept"], r["trusts_read"], "of", r["trusts_in_definition"], json.dumps(r["expectations"]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3], a[4])
    elif a[:1] == ["--combine"]: combine(a[1], a[2], a[3])
    else: sys.exit(__doc__)
