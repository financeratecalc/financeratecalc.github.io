#!/usr/bin/env python3
"""Seven New Years: does the same car cost more to finance in Texas and Florida every time the calendar year turns?

Definition, fixed before this reading was run. Known when it was written: data/auto-new-year.json, one New Year (2026): used
cars of model year 2023, borrowers scoring 500 to 619, three months before against three months after, rose against the
comparison states by 1.69 points in Florida and 0.96 in Texas. Not known: any figure for an earlier New Year.

  trusts    EDGAR form index, every quarter from 2019 QTR1 to the quarter of the run; form ABS-EE; trusts of the shelves in
            data/auto-offer-distribution.json whose score reads as a bureau score (same name rules as
            scripts/auto_offer_distribution.py), series years 2019 to 2026. Each trust is read once, from its earliest ABS-EE
            filing that holds an XML asset file (the pool as first reported); if that filing has none, the next, up to three.
  loans     used, not subvented (the file's flag is 0), a rate, a numeric credit score from 500 to 619, positive amount, term
            and vehicle value, a four-digit model year, borrower state TX, FL or one of the 27 comparison states (COMPARISON,
            the states whose upper line was 29.99 percent in data/auto-state-ceilings.json).
  New Years Y = 2020 to 2026. Before: originated October to December of Y-1. After: January to March of Y.
  cohorts   "two to three": model year Y-3 (the class changes in both statutes as read). "three to four": model year Y-4 (no
            change). "one to two": model year Y-2 (no change). "four to five": model year Y-5 (the class changes).
  the change for a New Year, cohort and state: median rate after minus median rate before, minus the same difference in the
            comparison states. A cell (group, cohort, period) needs 100 loans. The December-to-January change is tabulated
            the same way where each month has 50 loans, and is not part of the expectations.
  order     no figure for a shelf, a trust or a lender.

Expectations written before the run, each reported either way:
  E1  "two to three": in each of Texas and Florida the change is above zero in at least six of the seven New Years (a New
      Year without enough loans counts as not above zero), and its mean over the New Years that have a figure is at least 1.0.
  E2  "three to four": in each state the mean change over the New Years that have a figure is between -0.75 and +0.75.

What it cannot establish: that a statute caused a change. The statutes were read as they stand on 2026-12-20; their wording
in earlier years was not checked. Trusts of the same shelf in earlier years may describe their score differently. Loans that
left a pool before its first report are not in it. No loan is shown to be inside or outside a law.

    python3 scripts/auto_new_years.py --list list.json | --shard K N list.json out.json | --combine DIR LIST out.json | --selftest
"""
import datetime as dt, glob, hashlib, json, os, re, statistics, sys, tempfile, time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_offer_distribution as A
import auto_offer_twins as T
from auto_realized_return import fetch_retry
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMPARISON = {"AL", "AR", "AZ", "CA", "DE", "GA", "IA", "IL", "KS", "LA", "MN", "MO", "MS", "NC", "NJ", "NM", "NV", "NY", "OR", "PA", "SC", "TN", "UT", "VA", "WA", "WI", "WV"}
YEARS = tuple(range(2020, 2027)); COHORTS = (("one to two", 2), ("two to three", 3), ("three to four", 4), ("four to five", 5)); MIN_CELL, MIN_MONTH = 100, 50


def period(month):
    """'YYYY-MM' -> (New Year, 'before' or 'after') or None."""
    y, m = int(month[:4]), int(month[5:])
    if m >= 10: return (y + 1, "before")
    if m <= 3: return (y, "after")
    return None


def make_list(out):
    shelves = {s["shelf"] for s in json.load(open(os.path.join(ROOT, "data", "auto-offer-distribution.json"), encoding="utf-8"))["shelves"] if s["score_reads_as_bureau"]}
    today = dt.date.today(); log = []; by = defaultdict(list); tmp = os.path.join(tempfile.mkdtemp(), "form.idx")
    for y in range(2019, today.year + 1):
        for q in range(1, 5):
            if (y, q) > (today.year, (today.month - 1) // 3 + 1): continue
            try:
                fetch_retry(f"https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{q}/form.idx", to_file=tmp); k = 0
                with open(tmp, encoding="latin-1") as f:
                    for l in f:
                        if not l.startswith("ABS-EE"): continue
                        for x in A.parse_form_idx(l):
                            if not A.AUTO.search(x["name"]) or A.LEASE.search(x["name"]): continue
                            sh = A.shelf_of(x["name"])
                            if sh and sh[0] in shelves and 2019 <= sh[1] <= 2026: by[sh].append(x); k += 1
                log.append(f"{y} QTR{q}: {k} filings of these shelves")
            except Exception as e:
                log.append(f"{y} QTR{q}: {str(e)[:120]}")
            print(log[-1], flush=True)
    trusts = [{"shelf": sh[0], "series_year": sh[1], "series": sh[2], "trust": sorted(v, key=lambda x: x["date"])[0]["name"], "filings": [{"cik": x["cik"], "date": x["date"], "file": x["file"]} for x in sorted(v, key=lambda x: x["date"])[:3]]} for sh, v in by.items()]
    trusts.sort(key=lambda t: (t["shelf"], t["series_year"], t["series"]))
    json.dump({"shelves": sorted(shelves), "trusts": trusts, "log": log}, open(out, "w", encoding="utf-8")); print("trusts", len(trusts))


def read(stream):
    rows = []; c = Counter()
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        g = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear(); c["loans_read"] += 1
        m = re.match(r"^(\d{2})/(\d{4})$", g.get("originationDate", ""))
        if not m: c["no_origination_date"] += 1; continue
        month = f"{m.group(2)}-{m.group(1)}"; pr = period(month)
        if not pr or pr[0] not in YEARS: c["outside_the_windows"] += 1; continue
        if g.get("subvented", "0") != "0": c["subvented"] += 1; continue
        rate = T._f(g.get("originalInterestRatePercentage")); sc = T._f(g.get("obligorCreditScore"))
        P, n, v = T._f(g.get("originalLoanAmount")), T._f(g.get("originalLoanTerm")), T._f(g.get("vehicleValueAmount"))
        if rate is None or sc is None or not P or not n or not v or P <= 0 or n <= 0 or v <= 0: c["missing_a_field"] += 1; continue
        if g.get("vehicleNewUsedCode", "") != "2": c["not_used"] += 1; continue
        if not (500 <= sc < 620): c["score_outside_500_619"] += 1; continue
        st = g.get("obligorGeographicLocation", "").upper(); grp = st if st in ("TX", "FL") else ("comparison" if st in COMPARISON else None)
        if not grp: c["other_state"] += 1; continue
        my = g.get("vehicleModelYear", "")
        if not re.match(r"^(19|20)\d{2}$", my): c["no_model_year"] += 1; continue
        age = pr[0] - int(my)
        if not (2 <= age <= 5): c["cohort_not_tabulated"] += 1; continue
        rows.append((grp, month, int(my), round(rate * 100, 2))); c["kept"] += 1
    return rows, c


def tabulate(rows):
    """rows: (group, month, model year, rate)."""
    med = statistics.median; per = defaultdict(list); mon = defaultdict(list)
    for grp, month, my, r in rows:
        y, p = period(month); per[(grp, y, y - my, p)].append(r); mon[(grp, y, y - my, month)].append(r)
    out = {"loans": len(rows), "changes": [], "summary": []}
    for name, age in COHORTS:
        for st in ("TX", "FL"):
            vals = []
            for y in YEARS:
                ks = [(g2, y, age, p) for g2 in (st, "comparison") for p in ("before", "after")]; x = {"cohort": name, "state": st, "new_year": y, "model_year": y - age}
                if all(len(per.get(k, [])) >= MIN_CELL for k in ks):
                    b, a, cb, ca = med(per[ks[0]]), med(per[ks[1]]), med(per[ks[2]]), med(per[ks[3]])
                    x.update({"loans_before": len(per[ks[0]]), "loans_after": len(per[ks[1]]), "median_before": round(b, 2), "median_after": round(a, 2), "comparison_before": round(cb, 2), "comparison_after": round(ca, 2), "change_against_comparison": round((a - b) - (ca - cb), 2)})
                    vals.append(x["change_against_comparison"])
                else:
                    x.update({"loans_before": len(per.get(ks[0], [])), "loans_after": len(per.get(ks[1], [])), "change_against_comparison": None})
                dk, jk = f"{y - 1}-12", f"{y}-01"; ms = [(g2, y, age, mm) for g2 in (st, "comparison") for mm in (dk, jk)]
                if all(len(mon.get(k, [])) >= MIN_MONTH for k in ms):
                    x.update({"december": round(med(mon[ms[0]]), 2), "january": round(med(mon[ms[1]]), 2), "december_comparison": round(med(mon[ms[2]]), 2), "january_comparison": round(med(mon[ms[3]]), 2),
                              "december_to_january_against_comparison": round((med(mon[ms[1]]) - med(mon[ms[0]])) - (med(mon[ms[3]]) - med(mon[ms[2]])), 2)})
                out["changes"].append(x)
            out["summary"].append({"cohort": name, "state": st, "new_years_with_a_figure": len(vals), "above_zero": sum(1 for v in vals if v > 0), "mean": round(sum(vals) / len(vals), 2) if vals else None, "lowest": min(vals) if vals else None, "highest": max(vals) if vals else None})
    S = {(x["cohort"], x["state"]): x for x in out["summary"]}
    e1 = [{"state": st, "above_zero": S[("two to three", st)]["above_zero"], "of": len(YEARS), "mean": S[("two to three", st)]["mean"], "held": S[("two to three", st)]["above_zero"] >= 6 and S[("two to three", st)]["mean"] is not None and S[("two to three", st)]["mean"] >= 1.0} for st in ("TX", "FL")]
    e2 = [{"state": st, "mean": S[("three to four", st)]["mean"], "held": S[("three to four", st)]["mean"] is not None and -0.75 <= S[("three to four", st)]["mean"] <= 0.75} for st in ("TX", "FL")]
    out["expectations"] = {"E1_two_to_three": {"cells": e1, "held": all(x["held"] for x in e1)}, "E2_three_to_four": {"cells": e2, "held": all(x["held"] for x in e2)}}
    return out


def selftest():
    import random
    rnd = random.Random(13); rows = []
    for y in YEARS:
        for grp in ("TX", "FL", "comparison"):
            for age in (2, 3, 4, 5):
                for month in [f"{y - 1}-{m:02d}" for m in (10, 11, 12)] + [f"{y}-{m:02d}" for m in (1, 2, 3)]:
                    for i in range(55):
                        after = month.startswith(str(y)); r = 20 + (0.3 if after else 0)
                        if grp != "comparison" and (age == 2 or (age == 3 and not after)): r -= 2.5
                        rows.append((grp, month, y - age, round(r + rnd.gauss(0, 0.2), 2)))
    t = tabulate(rows); S = {(x["cohort"], x["state"]): x for x in t["summary"]}
    ch = [period("2021-11") == (2022, "before"), period("2022-02") == (2022, "after"), period("2022-06") is None, S[("two to three", "FL")]["above_zero"] == 7, 2.2 < S[("two to three", "TX")]["mean"] < 2.8,
          abs(S[("three to four", "TX")]["mean"]) < 0.3, t["expectations"]["E1_two_to_three"]["held"], t["expectations"]["E2_three_to_four"]["held"], len(t["changes"]) == 56,
          all("december_to_january_against_comparison" in x for x in t["changes"])]
    t2 = tabulate([r for r in rows if not (r[0] == "FL" and period(r[1])[0] in (2021, 2022))]); ch.append(t2["expectations"]["E1_two_to_three"]["held"] is False)
    print("auto new years selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


def shard(k, n, lst, out):
    time.sleep(20 * k); L = json.load(open(lst, encoding="utf-8"))["trusts"]; mine = [t for i, t in enumerate(L) if i % n == k]; rows = []; log = []; tmp = os.path.join(tempfile.mkdtemp(), "a.xml")
    for t in mine:
        e = None
        for f in t["filings"]:
            try:
                acc = f["file"].split("/")[-1].replace(".txt", ""); base = f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{acc.replace('-', '')}"
                items = json.loads(fetch_retry(base + "/index.json"))["directory"]["item"]; xs = sorted([i for i in items if i["name"].lower().endswith(".xml")], key=lambda i: -int(i.get("size") or 0))
                if not xs: e = "no xml in the filing of " + f["date"]; continue
                url = base + "/" + xs[0]["name"]; sha = fetch_retry(url, to_file=tmp); r, c = read(open(tmp, "rb")); rows += r
                log.append({"trust": t["trust"], "filed": f["date"], "file": url, "sha256": sha, "loans_read": c["loans_read"], "kept": c["kept"]}); e = None; break
            except Exception as ex:
                e = str(ex)[:150]
        if e: log.append({"trust": t["trust"], "left_out": e})
        print(json.dumps(log[-1])[:300], flush=True)
    json.dump({"shard": [k, n], "trusts": len(mine), "rows": rows, "log": log}, open(out, "w", encoding="utf-8")); print("shard", k, n, "rows", len(rows))


def combine(d, lst, out):
    rows = []; log = []
    for f in sorted(glob.glob(os.path.join(d, "partial-*.json"))):
        x = json.load(open(f, encoding="utf-8")); rows += [tuple(r) for r in x["rows"]]; log += x["log"]
    L = json.load(open(lst, encoding="utf-8"))
    r = {"id": "frc:data:auto-new-years", "generated": dt.date.today().isoformat(), "trusts_in_definition": len(L["trusts"]), "trusts_read": sum(1 for l in log if "sha256" in l), "trusts_left_out": [l for l in log if "left_out" in l],
         "trusts_not_reported_by_a_shard": len(L["trusts"]) - len(log), "shelves": L["shelves"], "definition": "docstring of scripts/auto_new_years.py at the commit that registered it", "order": "no shelf, trust or lender figure"}
    r.update(tabulate(rows))
    r["does_not_establish"] = ["that a statute caused a change", "the wording of the statutes in earlier years, which was not checked", "that any loan is inside or outside a law"]
    r["files"] = [l for l in log if "sha256" in l]; r["index_log"] = L["log"]
    r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, r["loans"], r["trusts_read"], "of", r["trusts_in_definition"], json.dumps(r["expectations"])); print(json.dumps(r["summary"]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--list"]: make_list(a[1])
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3], a[4])
    elif a[:1] == ["--combine"]: combine(a[1], a[2], a[3])
    else: sys.exit(__doc__)
