#!/usr/bin/env python3
"""car-loan-price-of-a-state-line.html from data/auto-state-border.json. --check compares."""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE = "car-loan-price-of-a-state-line.html"; OUT = os.path.join(ROOT, FILE)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import car_loan_meta as M
from build_car_loan_state_lines_page import NAMES
NAMES = {**NAMES, "DC": "District of Columbia"}


def page():
    d = json.load(open(os.path.join(ROOT, "data", "auto-state-border.json"), encoding="utf-8")); e = html.escape; Lo, Hi = d["pairs"]["low"], d["pairs"]["high"]; X = d["expectations"]; N = lambda s: e(NAMES[s]); hold = lambda k: "held" if X[k]["held"] else "did not hold"
    HI = {frozenset((x["higher"], x["lower"])): x for x in Hi}; t = Lo[0]; big = sum(x["gap"] >= 3 for x in Lo); th = HI.get(frozenset((t["higher"], t["lower"]))); lim = d["example"]
    def hg(x):
        h = HI.get(frozenset((x["higher"], x["lower"])))
        return "too few loans" if not h else f'{h["gap"] if h["higher"] == x["higher"] else -h["gap"]:+.2f}'.replace("-0.00", "0.00").replace("+0.00", "0.00")
    rows = "".join(f'<tr><td>{N(x["higher"])}</td><td>{x["rate_higher"]:.2f}%</td><td>{N(x["lower"])}</td><td>{x["rate_lower"]:.2f}%</td><td>{x["gap"]:.2f} ± {1.96 * x["se"]:.2f}</td><td>${x["more_interest_usd"]:,}</td><td>{hg(x)}</td></tr>' for x in Lo)
    ny = next(x for x in Lo if {x["higher"], x["lower"]} == {"NY", "CT"}); nyh = HI[frozenset(("NY", "CT"))]
    title = f"The price of a state line: with a low score, a matched car loan costs ${t['more_interest_usd']:,} more in {NAMES[t['higher']]} than in {NAMES[t['lower']]}"; desc = f"Used-car loans matched on lender pool, credit score, age and value of the car, term and loan size, on two sides of a state border. For scores of 500 to 619 the widest gap is {t['gap']} points; for scores of 720 and over the borders almost vanish."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://financeratecalc.com/{FILE}">
<style>
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#0e1b2c;background:#eef1f6;line-height:1.5}}
header{{background:#0e1b2c;padding:14px 18px}}header a{{color:#fff;text-decoration:none;font-weight:700}}main{{max-width:900px;margin:0 auto;padding:18px}}h1{{font-size:28px;line-height:1.2}}h2{{font-size:19px;margin:26px 0 6px}}p,li{{max-width:70ch}}
.two{{display:grid;grid-template-columns:1fr 1fr;background:#fff;border-radius:12px;overflow:hidden;max-width:640px}}.two div{{padding:16px}}.two div+div{{border-left:3px dashed #0e1b2c}}.two b{{display:block;font-size:30px;line-height:1.2}}
.scroll{{overflow-x:auto;background:#fff;border-radius:12px;padding:6px 14px}}table{{border-collapse:collapse;font-size:14px}}th,td{{padding:7px 14px 7px 0;border-bottom:1px solid #cfd6e0;text-align:left;vertical-align:top}}tr:last-child td{{border-bottom:0}}.small{{font-size:12.5px;color:#5b6676}}a{{color:#1d4f9c}}
</style></head><body><header><a href="/">FinanceRateCalc</a></header>
<main><h1>{e(title)}</h1>
<div class="two"><div>{N(t["higher"])}<b>{t["rate_higher"]:.2f}%</b>{t["loans_higher"]:,} loans</div><div>{N(t["lower"])}<b>{t["rate_lower"]:.2f}%</b>{t["loans_lower"]:,} loans</div></div>
<p>These are average rates on used-car loans that match on seven things and differ in the state: the same loan pool, the same quarter, the same 20-point band of credit score, the same age of car, and the same bands of car value, loan size and term. Scores are 500 to 619. On ${lim["loan_usd"]:,} over {lim["months"]} months the difference is ${t["more_a_month_usd"]:.0f} a month and ${t["more_interest_usd"]:,} in all, if every payment is made on schedule.</p>
<h2>With a good score, the line almost disappears</h2>
<p>Take New York and Connecticut. For scores under 620 the gap is {ny["gap"]:.2f} points. For scores of 720 and over it is {nyh["gap"]:.2f}. Across the {X["P2_high_scores"]["pairs"]} borders with enough loans, the middle gap for high scores is {X["P2_high_scores"]["median_gap"]} points. State ceilings sit far above the rates such borrowers pay, so there is nothing for them to hold down.</p>
<h2>Every border with enough loans</h2>
<p>{big} of {len(Lo)} pairs differ by 3 points or more. The state with the higher rate is on the left.</p>
<div class="scroll"><table><tr><th>Higher side</th><th>Rate</th><th>Lower side</th><th>Rate</th><th>Gap in points, 95% range</th><th>More interest on ${lim["loan_usd"]:,}</th><th>Same border, scores 720 and over</th></tr>{rows}</table></div>
<h2>Does the law line up with the gap?</h2>
<p>Among the borders where both statutes have been read and the ceilings differ by 3 points or more, the side with the higher ceiling has the higher rate in {X["P3_ceiling_side"]["right"]} of {X["P3_ceiling_side"]["of"]}. That fits a ceiling at work. It does not prove one, and it does not show that borrowers on the lower side are better off.</p>
<h2>What this page cannot tell you</h2><ul><li>Who never got a loan. A lender that cannot charge more may turn away the riskiest applicants on that side, and they are not in the files.</li>
<li>Whether the car cost more. <a href="https://www.fdic.gov/media/168356">Melzer and Schroeder (2015)</a>, on earlier data, found that where a ceiling binds, dealers finance more of the sales and lend more against the value of the car. They read this as the cost moving into the price.</li>
<li>Whether you would save by buying across the border. The state here is where the borrower lives, and a contract follows its own law.</li><li>Income, the make of the car, the dealer and fees. They are not in the match.</li><li>Loans that were not sold into securities filed with the SEC.</li></ul>
<h2>What was written down first</h2><ul><li>The widest gap for low scores is at least 4 points: {hold("P1_widest_low")} ({X["P1_widest_low"]["gap"]}).</li><li>For high scores the middle gap is at most 0.5 points: {hold("P2_high_scores")} ({X["P2_high_scores"]["median_gap"]}).</li><li>The higher ceiling is on the higher-rate side in at least 80% of the borders tested: {hold("P3_ceiling_side")} ({X["P3_ceiling_side"]["right"]} of {X["P3_ceiling_side"]["of"]}).</li></ul>
<p class="small">Source: {d["trusts_read"]} auto loan pools' asset-level files (form ABS-EE), used cars, loans made since January 2025. The statutes: <a href="/car-loan-maximum-rate-by-state.html">ceilings by state</a>. <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-state-border/README.md">Definition registered before the run, and result</a>. Data: <a href="/data/auto-state-border.json">auto-state-border.json</a>. No figure for a lender. This page loads no analytics. Data CC BY 4.0. No lender funds this work.</p>
</main></body></html>
'''


if __name__ == "__main__":
    h = M.inject(page())
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h; print("state border page:", "ok" if ok else "STALE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", FILE, len(h))
