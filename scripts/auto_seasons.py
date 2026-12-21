#!/usr/bin/env python3
"""Tax-refund season and a state cross-section: three questions put to the loan files of 2019 to 2026.

Definition, fixed before this reading was run. Known when it was written: nothing from these files by calendar month, and no
share of low-score loans by state.

  trusts    the list of scripts/auto_new_years.py (same shelves, series years 2019 to 2026, each trust read once from its
            earliest ABS-EE filing with an XML asset file).
  loans     not subvented (the file's flag is 0), a rate, a numeric credit score from 300 to 850, positive amount, term and
            vehicle value. New and used together unless stated.
  bands     low: score 500 to 619. middle: 620 to 719. high: 720 to 850.
  seasons   years of origination 2020 to 2025. "Refund season": originated in February, March or April.
  Q1        for each year and band, the share of that band's loans of the year that were originated in refund season;
            and, pooled over the six years as the mean of the yearly shares, the share originated in each calendar month.
  Q2        loan-to-value (loan amount over vehicle value, percent, to the whole point, values above 250 left out): for each
            year and band, the median in refund season minus the median in the other nine months.
  Q3        used-car loans originated in 2025: for each borrower state with at least 2,000 such loans, the share with a
            score under 620. Set beside the state's 2025 FHA denial rate as published on this site (api/state/<code>.json,
            from the Home Mortgage Disclosure Act data), by Spearman rank correlation.
  order     no figure for a shelf, a trust or a lender.

Expectations written before the run, each reported either way:
  E1  the low band's refund-season share exceeds the high band's in at least five of the six years, by at least 2.0 points
      on average.
  E2  the low band's loan-to-value difference (refund season minus other months) is lower than the high band's by at least
      1.0 point on average over the six years (more money down in refund season among low scores).
  E3  the rank correlation in Q3 is at least +0.30.

What it cannot establish: market volumes. These are loans sold into securities, and when a loan was pooled depends on each
issuer's calendar; shares within a band and year are used for that reason. A correlation across states is not a cause, and
which lenders sell loans from which states shapes the low-score share.

    python3 scripts/auto_seasons.py --shard K N list.json out.json | --combine DIR LIST out.json | --selftest
"""
import datetime as dt, glob, hashlib, json, os, re, sys, tempfile, time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_offer_twins as T
from auto_realized_return import fetch_retry
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YEARS = tuple(range(2020, 2026)); SEASON = (2, 3, 4); MIN_STATE = 2000


def band(sc):
    return "low" if 500 <= sc < 620 else "middle" if 620 <= sc < 720 else "high" if 720 <= sc <= 850 else None


def read(stream, agg):
    c = Counter()
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        g = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear(); c["loans_read"] += 1
        m = re.match(r"^(\d{2})/(\d{4})$", g.get("originationDate", ""))
        if not m: c["no_origination_date"] += 1; continue
        y, mo = int(m.group(2)), int(m.group(1))
        if y not in YEARS: c["year_outside_2020_2025"] += 1; continue
        if g.get("subvented", "0") != "0": c["subvented"] += 1; continue
        rate = T._f(g.get("originalInterestRatePercentage")); sc = T._f(g.get("obligorCreditScore"))
        P, n, v = T._f(g.get("originalLoanAmount")), T._f(g.get("originalLoanTerm")), T._f(g.get("vehicleValueAmount"))
        if rate is None or sc is None or not (300 <= sc <= 850) or not P or not n or not v or P <= 0 or n <= 0 or v <= 0: c["missing_a_field"] += 1; continue
        c["kept"] += 1; b = band(sc)
        if b:
            agg["month"][f"{y}|{mo}|{b}"] += 1; ltv = P / v * 100
            if ltv <= 250: agg["ltv"][f"{y}|{1 if mo in SEASON else 0}|{b}|{int(round(ltv))}"] += 1
        if y == 2025 and g.get("vehicleNewUsedCode", "") == "2":
            st = g.get("obligorGeographicLocation", "").upper()
            if re.match(r"^[A-Z]{2}$", st): agg["state"][f"{st}|all"] += 1; agg["state"][f"{st}|low"] += 1 if sc < 620 else 0
    return c


def hist_median(h):
    n = sum(h.values()); k = 0
    for v in sorted(h):
        k += h[v]
        if k * 2 >= n: return v


def spearman(xs, ys):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]: j += 1
            for q in range(i, j + 1): r[o[q]] = (i + j) / 2 + 1
            i = j + 1
        return r
    a, b = rank(xs), rank(ys); n = len(a); ma, mb = sum(a) / n, sum(b) / n
    cov = sum((p - ma) * (q - mb) for p, q in zip(a, b)); va = sum((p - ma) ** 2 for p in a); vb = sum((q - mb) ** 2 for q in b)
    return cov / (va * vb) ** 0.5 if va and vb else None


def tabulate(agg, denial):
    mon = defaultdict(int)
    for k, v in agg["month"].items():
        y, mo, b = k.split("|"); mon[(int(y), int(mo), b)] += v
    out = {"loans_in_bands": sum(mon.values()), "by_year": [], "by_month": []}
    tot = lambda y, b: sum(mon[(y, mo, b)] for mo in range(1, 13)); sh = lambda y, b: sum(mon[(y, mo, b)] for mo in SEASON) / tot(y, b) * 100 if tot(y, b) else None
    H = defaultdict(Counter)
    for k, v in agg["ltv"].items():
        y, s, b, l = k.split("|"); H[(int(y), int(s), b)][int(l)] += v
    d1, d2 = [], []
    for y in YEARS:
        x = {"year": y}
        for b in ("low", "middle", "high"):
            x[f"loans_{b}"] = tot(y, b); x[f"refund_season_share_{b}"] = round(sh(y, b), 2) if sh(y, b) is not None else None
            a, o = hist_median(H[(y, 1, b)]) if H[(y, 1, b)] else None, hist_median(H[(y, 0, b)]) if H[(y, 0, b)] else None
            x[f"ltv_season_{b}"], x[f"ltv_other_{b}"] = a, o
        if x["refund_season_share_low"] is not None and x["refund_season_share_high"] is not None: x["share_gap_low_minus_high"] = round(x["refund_season_share_low"] - x["refund_season_share_high"], 2); d1.append(x["share_gap_low_minus_high"])
        if None not in (x["ltv_season_low"], x["ltv_other_low"], x["ltv_season_high"], x["ltv_other_high"]): x["ltv_gap_low_minus_high"] = (x["ltv_season_low"] - x["ltv_other_low"]) - (x["ltv_season_high"] - x["ltv_other_high"]); d2.append(x["ltv_gap_low_minus_high"])
        out["by_year"].append(x)
    for mo in range(1, 13):
        x = {"month": mo}
        for b in ("low", "middle", "high"):
            v = [mon[(y, mo, b)] / tot(y, b) * 100 for y in YEARS if tot(y, b)]; x[f"share_{b}"] = round(sum(v) / len(v), 2) if v else None
        out["by_month"].append(x)
    S = defaultdict(lambda: [0, 0])
    for k, v in agg["state"].items():
        st, w = k.split("|"); S[st][0 if w == "all" else 1] += v
    rows = [{"state": st, "used_loans_2025": a, "share_under_620": round(lo / a * 100, 2), "fha_denial_rate_2025": denial[st]} for st, (a, lo) in sorted(S.items()) if a >= MIN_STATE and st in denial]
    rho = spearman([r["share_under_620"] for r in rows], [r["fha_denial_rate_2025"] for r in rows]) if len(rows) >= 10 else None
    out["states"] = rows; out["states_rank_correlation"] = round(rho, 3) if rho is not None else None
    m1 = round(sum(d1) / len(d1), 2) if d1 else None; m2 = round(sum(d2) / len(d2), 2) if d2 else None
    out["expectations"] = {"E1_refund_season_share": {"years_above_zero": sum(1 for v in d1 if v > 0), "of": len(YEARS), "mean_gap": m1, "held": len(d1) == len(YEARS) and sum(1 for v in d1 if v > 0) >= 5 and m1 >= 2.0},
                           "E2_loan_to_value": {"mean_gap": m2, "held": m2 is not None and m2 <= -1.0}, "E3_state_rank_correlation": {"states": len(rows), "rho": out["states_rank_correlation"], "held": rho is not None and rho >= 0.30}}
    return out


def selftest():
    agg = {"month": Counter(), "ltv": Counter(), "state": Counter()}
    for y in YEARS:
        for mo in range(1, 13):
            agg["month"][f"{y}|{mo}|low"] += 140 if mo in SEASON else 80; agg["month"][f"{y}|{mo}|high"] += 100; agg["month"][f"{y}|{mo}|middle"] += 100
            for b, l in (("low", 110 if mo in SEASON else 115), ("high", 95)): agg["ltv"][f"{y}|{1 if mo in SEASON else 0}|{b}|{l}"] += 50
    den = {}
    for i, st in enumerate(("AA", "BB", "CC", "DD", "EE", "FF", "GG", "HH", "II", "JJ", "KK")): agg["state"][f"{st}|all"] = 3000; agg["state"][f"{st}|low"] = 300 + 100 * i; den[st] = 10 + i
    agg["state"]["ZZ|all"] = 50; den["ZZ"] = 1
    t = tabulate(agg, den); e = t["expectations"]
    ch = [e["E1_refund_season_share"]["held"], 11 < e["E1_refund_season_share"]["mean_gap"] < 13, e["E2_loan_to_value"]["mean_gap"] == -5, e["E2_loan_to_value"]["held"], t["states_rank_correlation"] == 1.0, len(t["states"]) == 11,
          abs(sum(x["share_low"] for x in t["by_month"]) - 100) < 0.1, band(619) == "low" and band(620) == "middle" and band(499) is None, abs(spearman([1, 2, 3, 4], [4, 3, 2, 1]) + 1) < 1e-9, hist_median(Counter({1: 1, 5: 3})) == 5]
    print("auto seasons selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


def shard(k, n, lst, out):
    time.sleep(20 * k); L = json.load(open(lst, encoding="utf-8"))["trusts"]; mine = [t for i, t in enumerate(L) if i % n == k]; agg = {"month": Counter(), "ltv": Counter(), "state": Counter()}; log = []; tmp = os.path.join(tempfile.mkdtemp(), "a.xml")
    for t in mine:
        e = None
        for f in t["filings"]:
            try:
                acc = f["file"].split("/")[-1].replace(".txt", ""); base = f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{acc.replace('-', '')}"
                items = json.loads(fetch_retry(base + "/index.json"))["directory"]["item"]; xs = sorted([i for i in items if i["name"].lower().endswith(".xml")], key=lambda i: -int(i.get("size") or 0))
                if not xs: e = "no xml in the filing of " + f["date"]; continue
                url = base + "/" + xs[0]["name"]; sha = fetch_retry(url, to_file=tmp); part = {"month": Counter(), "ltv": Counter(), "state": Counter()}; c = read(open(tmp, "rb"), part)
                for key in agg: agg[key] += part[key]
                log.append({"trust": t["trust"], "filed": f["date"], "file": url, "sha256": sha, "loans_read": c["loans_read"], "kept": c["kept"]}); e = None; break
            except Exception as ex:
                e = str(ex)[:150]
        if e: log.append({"trust": t["trust"], "left_out": e})
        print(json.dumps(log[-1])[:300], flush=True)
    json.dump({"shard": [k, n], "agg": {a: dict(b) for a, b in agg.items()}, "log": log}, open(out, "w", encoding="utf-8")); print("shard", k, n)


def combine(d, lst, out):
    agg = {"month": Counter(), "ltv": Counter(), "state": Counter()}; log = []
    for f in sorted(glob.glob(os.path.join(d, "partial-*.json"))):
        x = json.load(open(f, encoding="utf-8")); log += x["log"]
        for key in agg: agg[key].update(x["agg"][key])
    L = json.load(open(lst, encoding="utf-8")); den = {}
    for f in glob.glob(os.path.join(ROOT, "api", "state", "*.json")):
        s = json.load(open(f, encoding="utf-8")); den[s["state"]] = s["denial_rate_pct"]
    r = {"id": "frc:data:auto-seasons", "generated": dt.date.today().isoformat(), "trusts_in_definition": len(L["trusts"]), "trusts_read": sum(1 for l in log if "sha256" in l), "trusts_left_out": [l for l in log if "left_out" in l],
         "trusts_not_reported_by_a_shard": len(L["trusts"]) - len(log), "loans_kept": sum(l.get("kept", 0) for l in log), "definition": "docstring of scripts/auto_seasons.py at the commit that registered it", "order": "no shelf, trust or lender figure"}
    r.update(tabulate(agg, den))
    r["does_not_establish"] = ["market volumes: these are loans sold into securities", "a cause behind a correlation across states", "that the low-score share of a state is its market's share: it depends on which lenders sell loans from that state"]
    r["files"] = [l for l in log if "sha256" in l]
    r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, r["loans_kept"], r["trusts_read"], "of", r["trusts_in_definition"], json.dumps(r["expectations"]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3], a[4])
    elif a[:1] == ["--combine"]: combine(a[1], a[2], a[3])
    else: sys.exit(__doc__)
