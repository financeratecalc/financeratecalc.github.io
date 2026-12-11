#!/usr/bin/env python3
"""check-a-loan-offer.html: one entry to the three checks a person with an offer in hand can run. Figures are read from the data files.  --check compares."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "check-a-loan-offer.html")
FILES = [("FHA", "offer-distribution-2025.json"), ("conventional", "offer-distribution-2025-conventional.json"), ("VA", "offer-distribution-2025-va.json"), ("USDA", "offer-distribution-2025-usda.json")]


def page():
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}table{border-collapse:collapse;width:100%;margin:12px 0}td,th{border-bottom:1px solid rgba(255,255,255,.12);padding:7px 8px;text-align:left;font-size:14px}.step{border:1px solid rgba(255,255,255,.18);border-radius:10px;padding:16px 18px;margin:14px 0}.step h2{margin:0 0 6px}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    rows = ""; loans = lenders = 0
    for prog, fn in FILES:
        fp = os.path.join(ROOT, "data", fn)
        if not os.path.exists(fp): continue
        d = json.load(open(fp, encoding="utf-8")); P = d["national"]["purchase"]; q = lambda f, p: P[f]["percentiles"][p]
        loans += d["rows_in_universe"]; lenders += len(d["lenders"])
        rows += f"<tr><td>{prog}</td><td>{d['rows_in_universe']:,}</td><td>{len(d['lenders']):,}</td><td>${q('origination_charges_usd', '25'):,.0f}</td><td>${q('origination_charges_usd', '50'):,.0f}</td><td>${q('origination_charges_usd', '75'):,.0f}</td></tr>"
    W = json.load(open(os.path.join(ROOT, "data", "within-lender-spread-2025.json"), encoding="utf-8"))["all"]
    title = "Check a loan offer: the real rate, the full cost, and what this lender's other borrowers got"
    desc = f"Checks for an offer in hand: the yearly rate behind a payment plan, the full cost of a loan after fees and inflation, where a car loan rate sits among the loans that lender wrote, and where a mortgage offer sits among {loans:,} loans closed in 2025. Nothing you enter leaves your browser."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | FinanceRateCalc</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="https://financeratecalc.com/check-a-loan-offer.html">
{style}</head><body>{nav}
<main style="max-width:920px;margin:0 auto;padding:24px 18px">
<h1>Check a loan offer</h1>
<p>An offer is written to sound as good as it can. These four checks put it back into plain figures. Each runs in your browser; nothing you enter is sent anywhere, and no account is needed.</p>
<div class="step"><h2>1. The plan states payments and no rate</h2><p>"Twelve payments, the first one today." "One fixed fee, no interest." "Factor rate 1.30." Enter the plan and see the yearly rate behind it.</p><p><a href="/what-rate-is-this-payment-plan.html">What rate is this payment plan?</a></p></div>
<div class="step"><h2>2. The rate is stated; what does the loan cost?</h2><p>The rate once the fee and the monthly charge are counted, the same rate after inflation, the cost in hours of work, and the return your money would need for borrowing to pay. Official figures arrive with their source.</p><p><a href="/true-cost-of-a-loan.html">The true cost of a loan</a></p></div>
<div class="step"><h2>3. It is a mortgage offer; what did this lender's other borrowers get?</h2><p>Choose your Loan Estimate PDF or type two figures. The page places your origination charge and rate among the loans that same lender closed in 2025 and, if most of them came in lower, writes a note you can send to the lender.</p><p><a href="/where-does-my-offer-sit.html">Where does my offer sit?</a></p></div>
<div class="step"><h2>4. It is a car loan; what did this lender write for people with your score?</h2><p>Enter the rate, your credit score and new or used. The page places the rate among the loans that lender sold into securities, from the loan-level files it files with the SEC, and writes a note asking what was approved before any dealer addition.</p><p><a href="/where-does-my-car-loan-sit.html">Where does my car loan rate sit?</a></p></div>
<h2>What stands behind step 3</h2>
<table><thead><tr><th>Loan type</th><th>Loans closed in 2025</th><th>Lenders</th><th colspan="3">Origination charges on a home purchase: a quarter, half, three quarters of loans at or below</th></tr></thead><tbody>{rows}</tbody></table>
<p>Within one lender and one kind of loan the charge varies widely. For FHA loans alone, ${W["above_median_usd"] / 1e9:.2f} billion of the ${W["charges_usd"] / 1e9:.2f} billion paid in origination charges in 2025 lies above each lender's own middle charge. That is a measure of how much one lender's charges differ between its own borrowers, not of overcharging: the charges include points bought to lower the rate.</p>
<p class="small">Source: the federal Home Mortgage Disclosure Act record for 2025, read by published code; each data file is sealed and names the file it was built from. FinanceRateCalc takes no money from lenders. None of this says which loan to take.</p>
</main></body></html>
'''


def main():
    h = page()
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h
        print("loan offer hub:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__":
    main()
