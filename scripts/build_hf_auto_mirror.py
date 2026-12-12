#!/usr/bin/env python3
"""Hugging Face mirror of the car loan rate records: data/hf-mirrors/us-car-loan-rates-by-credit-score/

Built only from data/auto-offer-distribution.json, data/auto-state-excess.json and (when present) data/auto-rate-series.json;
every row carries the sha256 of the record it came from. A push of the folder publishes it (.github/workflows/hf-mirror-push.yml).
    python3 scripts/build_hf_auto_mirror.py          --check compares
"""
import csv, io, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "hf-mirrors", "us-car-loan-rates-by-credit-score")


def load(name):
    p = os.path.join(ROOT, "data", name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def table(rows, head):
    b = io.StringIO(); w = csv.writer(b, lineterminator="\n"); w.writerow(head); w.writerows(rows); return b.getvalue()


def files():
    snap = load("auto-offer-distribution.json"); ser = load("auto-rate-series.json"); out = {}
    P = [str(p) for p in range(5, 100, 5)]
    rows = []
    for k, c in sorted(snap["all_bureau_score_shelves"].items()):
        nu, band = k.split("|"); rows.append([nu, band, c["n"]] + [c["percentiles"][p] for p in P] + [snap["sha256"]])
    out["rates_by_score_now.csv"] = table(rows, ["new_used", "score_band", "loans"] + [f"p{p}" for p in P] + ["record_sha256"])
    if ser:
        rows = []
        for k, months in ser["series"].items():
            nu, band = k.split("|")
            for m, c in months.items():
                rows.append([m, nu, band, c["n"], c["trusts"], c["shelves"], c["median_score"] if c["median_score"] is not None else ""] + [c["percentiles"][p] for p in ("10", "25", "50", "75", "90")] + [str(c["provisional"]).lower(), ser["sha256"]])
        rows.sort()
        out["rates_by_score_monthly.csv"] = table(rows, ["origination_month", "new_used", "score_band", "loans", "trusts", "shelves", "median_score", "p10", "p25", "p50", "p75", "p90", "provisional", "record_sha256"])
    A = snap["all_bureau_score_shelves"]; total = sum(A[k]["n"] for k in ("new|all scores", "used|all scores") if k in A)
    out["README.md"] = f"""---
license: cc-by-4.0
language: [en]
pretty_name: US car loan rates by credit score (loan-level SEC filings)
tags: [finance, auto-loans, interest-rates, credit-score, sec-edgar, abs]
---
# US car loan rates by credit score, from loan-level SEC filings

Contract interest rates on US car loans that were sold into asset-backed securities, read loan by loan from the asset files
(form ABS-EE, exhibit EX-102) that issuers file with the SEC. Not a survey and not advertised rates.

- `rates_by_score_now.csv`: loans originated in the 18 months before the run, by new/used and credit score band; percentiles
  5 to 95 of the original interest rate. {total:,} loans; record generated {snap['generated']}.
""" + ("""- `rates_by_score_monthly.csv`: the same figure by month of origination since 2016, from every auto loan trust's first
  filing (the pool as sold, before early payoffs). Months marked provisional are still filling as later trusts are sold.
""" if ser else "") + """
Rules (fixed before each first run, in the source repository): subvented (manufacturer-paid) loans are left out; score bands
are used only where the issuer describes its score as a credit bureau score; a cell needs at least 100 (snapshot) or 300
(monthly) loans; percentiles are nearest rank. Every row carries the sha256 of the sealed record it came from.

What this does not establish: anything about loans that were not securitized; that the mix of issuers is constant over time;
what anyone will be offered; why a loan carries its rate.

Source and definitions: https://github.com/financeratecalc/financeratecalc.github.io (scripts/auto_offer_distribution.py,
scripts/auto_rate_series.py). Human-readable page: https://financeratecalc.com/auto-loan-rates-by-credit-score.html.
Cite as: FinanceRateCalc, US car loan rates by credit score from loan-level SEC filings, with the record's sha256.
FinanceRateCalc takes no money from lenders or dealers.
"""
    return out


def main():
    want = files()
    if "--check" in sys.argv:
        bad = [n for n, t in want.items() if not os.path.exists(os.path.join(OUT, n)) or open(os.path.join(OUT, n), encoding="utf-8").read() != t]
        print("hf auto mirror:", "matches" if not bad else "differs: " + ", ".join(bad)); sys.exit(1 if bad else 0)
    os.makedirs(OUT, exist_ok=True)
    for n, t in want.items(): open(os.path.join(OUT, n), "w", encoding="utf-8").write(t)
    print("wrote", sorted(want))


if __name__ == "__main__":
    main()
