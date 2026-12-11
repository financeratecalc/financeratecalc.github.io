#!/usr/bin/env python3
"""auto-loan-rates-by-credit-score.html: rates on car loans actually written, by credit score band, from SEC loan-level files.

Every number is read from data/auto-offer-distribution.json (built by scripts/auto_offer_distribution.py). --check compares.
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "auto-loan-rates-by-credit-score.html")
BANDS = ["720 and over", "660-719", "620-659", "580-619", "under 580"]


def pmt(P, apr, n):
    r = apr / 1200; return P * r / (1 - (1 + r) ** -n)


def page():
    d = json.load(open(os.path.join(ROOT, "data", "auto-offer-distribution.json"), encoding="utf-8")); A = d["all_bureau_score_shelves"]
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}table{border-collapse:collapse;width:100%;margin:12px 0}td,th{border-bottom:1px solid rgba(255,255,255,.12);padding:7px 8px;text-align:right;font-size:14px}td:first-child,th:first-child{text-align:left}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    loans = sum(s["loans_kept"] for s in d["shelves"]); nshelf = len(d["shelves"]); bureau = sum(1 for s in d["shelves"] if s["score_reads_as_bureau"])
    def table(nu):
        rows = ""
        for b in BANDS:
            c = A.get(f"{nu}|{b}")
            if not c: continue
            q = c["percentiles"]; rows += f"<tr><td>{b}</td><td>{q['10']:.2f}%</td><td>{q['25']:.2f}%</td><td><b>{q['50']:.2f}%</b></td><td>{q['75']:.2f}%</td><td>{q['90']:.2f}%</td><td>{c['n']:,}</td></tr>"
        return f"<table><thead><tr><th>Credit score</th><th>One in ten at or below</th><th>A quarter at or below</th><th>Half at or below</th><th>Three quarters at or below</th><th>Nine in ten at or below</th><th>Loans</th></tr></thead><tbody>{rows}</tbody></table>"
    u = A["used|660-719"]["percentiles"]; lo, hi = u["25"], u["75"]; P, n = 25000, 72; gap = (pmt(P, hi, n) - pmt(P, lo, n))
    t = A["used|720 and over"]["percentiles"]
    title = "Car loan rates by credit score: what lenders actually wrote"
    desc = f"Rates on {loans:,} car loans written since {d['window'].split('from ')[1].split(' ')[0]}, by credit score band and new or used, read from the loan-level files auto lenders file with the SEC. Not a survey and not advertised rates."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | FinanceRateCalc</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="https://financeratecalc.com/auto-loan-rates-by-credit-score.html">
{style}</head><body>{nav}
<main style="max-width:920px;margin:0 auto;padding:24px 18px">
<h1>{title}</h1>
<p>Most tables of car loan rates by credit score come from surveys or from advertised rates. These come from the contracts themselves: {loans:,} loans that {nshelf} issuers of auto loan securities reported to the SEC, loan by loan, {d["window"]}. Loans with a manufacturer-paid low rate are left out. Built {d["generated"]}.</p>
<h2>Used vehicles</h2>{table("used")}
<h2>New vehicles</h2>{table("new")}
<h2>What stands out</h2>
<ul><li>The score sets the level, not the rate. Among used-car borrowers with scores of 660 to 719, a quarter were written at {lo:.2f}% or less and a quarter at {hi:.2f}% or more. On ${P:,} over {n} months that is ${gap:,.0f} a month, ${gap * n:,.0f} over the loan.</li>
<li>A good score does not guarantee a good rate. Half of used-car borrowers with scores of 720 and over were written at {t["50"]:.2f}% or less; one in ten was written at {t["90"]:.2f}% or more.</li></ul>
<p>To place a rate you were offered among one lender's own loans: <a href="/where-does-my-car-loan-sit.html">where does my car loan rate sit?</a></p>
<h2>What these figures are not</h2>
<ul>{"".join(f"<li>{x[0].upper() + x[1:]}.</li>" for x in d["does_not_establish"])}
<li>A market average. These are loans sold into securities by {nshelf} issuers; score bands use the {bureau} that report a credit bureau score. Banks and credit unions that keep their loans are not here.</li>
<li>APR disclosures. The figure is the contract rate reported to investors.</li></ul>
<p class="small">Source: SEC EDGAR, form ABS-EE asset files; <a href="/data/auto-offer-distribution.json">the data file</a> names every filing read with its sha256 and is sealed. Percentiles are nearest rank. Definition <a href="/provenance/auto-offer-distribution/README.md">registered before the run</a>. FinanceRateCalc takes no money from lenders or dealers.</p>
</main></body></html>
'''


def main():
    h = page()
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h
        print("auto rates page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__":
    main()
