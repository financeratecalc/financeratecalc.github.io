#!/usr/bin/env python3
"""Probe: can the SBA 7(a) loan file (data.sba.gov, public domain, quarterly) be read into rate distributions by lender?

Exploratory, not a published figure. Finds the newest "7(a) (FY2020-Present)" file through the catalogue's API, streams it,
and writes the column names, a count by approval year, and (if the file carries an interest rate) raw percentiles of the
rate by year, by loan size band and for the lenders with the most loans. Units are reported as found.

    python3 scripts/sba_probe.py provenance/sba-probe/report.json        --selftest
"""
import csv, io, json, math, re, sys, time, urllib.request
from collections import Counter, defaultdict
UA = "FinanceRateCalc/1.0 (open research; press@financeratecalc.com)"
PCT = [5, 10, 25, 50, 75, 90, 95]


def pct(v):
    v = sorted(v); n = len(v)
    return {str(p): round(v[max(0, math.ceil(p / 100 * n) - 1)], 3) for p in PCT}


def size_band(a):
    return "up to $150k" if a <= 150000 else "$150k-$350k" if a <= 350000 else "$350k-$1m" if a <= 1000000 else "over $1m"


def analyse(rows, header):
    low = [h.strip().lower() for h in header]
    def col(*keys):
        for k in keys:
            for i, h in enumerate(low):
                if k in h: return i
        return None
    C = {"rate": col("initialinterestrate", "interestrate", "interest rate"), "fixvar": col("fixedorvariable", "fixed or variable"), "lender": col("bankname", "lendername", "bank name"), "amount": col("grossapproval", "gross approval"),
         "year": col("approvalfiscalyear", "approvalfy", "approval fiscal"), "term": col("terminmonths", "term in months"), "naics": col("naicscode", "naics code"), "state": col("borrstate", "borrower state", "projectstate"), "sub": col("subprogram", "subpgm")}
    years = Counter(); by = defaultdict(list); lenders = Counter(); lrate = defaultdict(list); fv = Counter(); subs = Counter(); n = 0; sample = None
    for r in rows:
        n += 1
        if sample is None: sample = dict(zip(header, r))
        g = lambda k: (r[C[k]].strip() if C[k] is not None and C[k] < len(r) else "")
        y = g("year"); years[y] += 1; lenders[g("lender")] += 1; fv[g("fixvar")] += 1; subs[g("sub")] += 1
        try: rate = float(g("rate"))
        except ValueError: continue
        try: amt = float(g("amount").replace(",", "").replace("$", ""))
        except ValueError: amt = None
        if y >= "2025":
            by[f"FY{y} | all"].append(rate)
            if amt is not None: by[f"FY{y} | {size_band(amt)} | {g('fixvar') or '?'}"].append(rate)
            lrate[g("lender")].append(rate)
    top = [l for l, _ in Counter({l: len(v) for l, v in lrate.items()}).most_common(12)]
    return {"rows": n, "columns": header, "columns_used": {k: (header[v] if v is not None else None) for k, v in C.items()}, "by_fiscal_year": dict(sorted(years.items())), "fixed_or_variable": dict(fv.most_common(6)), "subprograms": dict(subs.most_common(12)),
            "lenders_with_loans": len(lenders), "lenders_with_100_rated_loans_since_FY2025": sum(1 for v in lrate.values() if len(v) >= 100), "sample_first_row": sample,
            "rate_raw": {k: {"n": len(v), "percentiles": pct(v)} for k, v in sorted(by.items()) if len(v) >= 50},
            "rate_raw_largest_lenders_since_FY2025": {l: {"n": len(lrate[l]), "percentiles": pct(lrate[l])} for l in top}}


def selftest():
    h = ["AsOfDate", "Program", "BorrName", "BankName", "GrossApproval", "ApprovalFiscalYear", "InitialInterestRate", "FixedOrVariableInterestInd", "TermInMonths", "NaicsCode", "BorrState", "Subprogram"]
    rows = [["", "7A", "X", "Bank A" if i % 2 else "Bank B", str(100000 + i * 5000), "2026", f"{10 + (i % 40) / 10:.2f}", "V", "120", "722511", "TX", "Guaranty"] for i in range(400)] + [["", "7A", "X", "Bank A", "1", "2021", "", "F", "", "", "", ""]]
    r = analyse(rows, h)
    ch = [r["rows"] == 401, r["columns_used"]["rate"] == "InitialInterestRate", r["by_fiscal_year"] == {"2021": 1, "2026": 400}, r["rate_raw"]["FY2026 | all"]["n"] == 400, r["lenders_with_100_rated_loans_since_FY2025"] == 2, size_band(150000) == "up to $150k" and size_band(2e6) == "over $1m"]
    print("sba probe selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


def main(out):
    get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=600)
    rep = {"id": "frc:probe:sba-7a", "status": "exploratory probe, not a published figure"}
    try:
        pk = None; tried = []
        for u in ("https://data.sba.gov/api/3/action/package_show?id=7-a-504-foia", "https://data.sba.gov/api/3/action/package_show?id=0ff8e8e9-b967-4f4e-987c-6ac78c575087", "https://data.sba.gov/en/api/3/action/package_show?id=7-a-504-foia", "https://web.data.sba.gov/api/3/action/package_show?id=7-a-504-foia"):
            try: pk = json.loads(get(u).read())["result"]; tried.append(u + " ok"); break
            except Exception as e: tried.append(u + " " + repr(e)[:60])
        rep["catalogue_calls"] = tried
        if pk:
            res = [x for x in pk["resources"] if re.search(r"7\(a\).*FY2020", x.get("name", ""), re.I) and x.get("format", "").lower() == "csv"]
            rep["resources_seen"] = [{"name": x.get("name"), "url": x.get("url"), "last_modified": x.get("last_modified")} for x in pk["resources"]]
            x = sorted(res, key=lambda z: z.get("last_modified") or "")[-1]
        else:
            links = []
            for u in ("https://data.sba.gov/dataset/7-a-504-foia", "https://data.sba.gov/en/dataset/7-a-504-foia", "https://data.sba.gov/en/dataset/7-a-504-foia/resource/d67d3ccb-2002-4134-a288-481b51cd3479"):
                try:
                    html = get(u).read().decode("utf-8", "ignore"); found = re.findall(r'href="([^"]+\.csv[^"]*)"', html); links += found; tried.append(f"{u} ok, {len(found)} csv links, {len(html)} chars")
                except Exception as e: tried.append(u + " " + repr(e)[:60])
            rep["csv_links_seen"] = sorted(set(links))[:40]
            cand = [l for l in links if re.search(r"7a.*2020|2020.*present", l, re.I)]
            if not cand: raise RuntimeError("no link to the FY2020-Present file found on the catalogue pages")
            url = cand[-1]; url = url if url.startswith("http") else "https://data.sba.gov" + url
            x = {"name": "7(a) FY2020-Present (link on the catalogue page)", "url": url}
        rep["file"] = {"name": x["name"], "url": x["url"], "last_modified": x.get("last_modified")}
        raw = get(x["url"]).read(); rep["file"]["bytes"] = len(raw)
        import hashlib; rep["file"]["sha256"] = hashlib.sha256(raw).hexdigest()
        rd = csv.reader(io.StringIO(raw.decode("utf-8", "ignore"))); header = next(rd); rep.update(analyse(rd, header))
    except Exception as e:
        rep["error"] = repr(e)[:400]
    json.dump(rep, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print({k: rep.get(k) for k in ("error", "rows", "columns_used", "lenders_with_100_rated_loans_since_FY2025")})


if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    main(sys.argv[1])
