#!/usr/bin/env python3
"""car-loan-ceiling-1-january-2027.html: the model years whose ceiling changes on 1 January 2027, by state, computed from
data/car-loan-ceilings.json (scripts/build_car_loan_ceilings.py). Age is the year of the sale minus the model year, so a car
moves up one year on New Year's Day whatever the month it was built. --check compares."""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE = "car-loan-ceiling-1-january-2027.html"; OUT = os.path.join(ROOT, FILE); YEAR = 2026; TERM = 72; LOAN = 20000
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import car_loan_meta as M
from build_car_loan_ceilings import rate


def pay(r): i = r / 1200; return LOAN * i / (1 - (1 + i) ** -TERM)


def moves():
    S = json.load(open(os.path.join(ROOT, "data", "car-loan-ceilings.json"), encoding="utf-8"))["states"]; out = []
    for k, s in S.items():
        for a, b in zip(s["classes"], s["classes"][1:]):
            if k == "GA": continue   # classes apply only up to $5,000 financed
            x, y = rate(a, TERM), rate(b, TERM); out.append({"k": k, "name": s["name"], "my": YEAR - a["max_age"], "from": x, "to": y, "sa": "*" if "add_on" in a else "", "sb": "*" if "add_on" in b else "", "pay": pay(y) - pay(x), "cite": s["citation"], "src": s["source"]})
    return sorted(out, key=lambda m: (m["name"], -m["my"]))


def page():
    e = html.escape; R = moves(); n = len({m["k"] for m in R}); top = max(R, key=lambda m: m["to"] - m["from"]); Y = YEAR + 1; assert all(m["to"] > m["from"] for m in R)
    Q = json.load(open(os.path.join(ROOT, "data", "new-year-asked.json"), encoding="utf-8")); ans = Q["pairs"] - Q["outcomes"]["missing"]; nc = sum(a == "NO CAP" for x in Q["rows"] for a in x["answers"]); assert Q["outcomes"]["moved"] == 0
    tr = "".join(f'<tr><td>{e(m["name"])}</td><td><b>{m["my"]}</b></td><td>{m["from"]:g}%{m["sa"]}</td><td>{m["to"]:g}%{m["sb"]}</td><td>${m["pay"]:.0f}</td><td><a href="{e(m["src"])}">{e(m["cite"])}</a></td></tr>' for m in R)
    title = f"On 1 January {Y} the maximum car loan rate goes up for some model years in {n} states"; desc = f"Statutes in {n} states set the ceiling on a dealer-arranged used-car loan by the age of the car in calendar years. The same car can fall in a higher class on New Year's Day. The model years that change on 1 January {Y}, state by state."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://financeratecalc.com/{FILE}">
<style>
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#0e1b2c;background:#eef1f6;line-height:1.5}}
header{{background:#0e1b2c;padding:14px 18px}}header a{{color:#fff;text-decoration:none;font-weight:700}}main{{max-width:900px;margin:0 auto;padding:18px}}h1{{font-size:28px;line-height:1.2}}h2{{font-size:19px;margin:26px 0 6px}}p,li{{max-width:70ch}}
.scroll{{overflow-x:auto;background:#fff;border-radius:12px;padding:6px 14px}}table{{border-collapse:collapse;font-size:14px}}th,td{{padding:8px 16px 8px 0;border-bottom:1px solid #cfd6e0;text-align:left;vertical-align:top}}tr:last-child td{{border-bottom:0}}.small{{font-size:12.5px;color:#5b6676}}a{{color:#1d4f9c}}
</style></head><body><header><a href="/">FinanceRateCalc</a></header>
<main><h1>{e(title)}</h1>
<p>Some states cap the interest on a car loan arranged by a dealer, and set the cap by the age of the car. Age here is the year of the sale minus the model year, so every car gets a year older on 1 January. For the model years below, a sale on 31 December {YEAR} and a sale the next day fall in different classes. In {e(top["name"])} the ceiling on a {top["my"]} model goes from {top["from"]:g}% to {top["to"]:g}%.</p>
<div class="scroll"><table><tr><th>State</th><th>Model year</th><th>Ceiling in {YEAR}</th><th>Ceiling from 1 January {Y}</th><th>Difference a month at the ceiling, ${LOAN:,} over {TERM} months</th><th>Statute</th></tr>{tr}</table></div>
<p class="small">* The statute states dollars per $100 a year; shown as an annual percentage rate over {TERM} months. Other terms give slightly different figures: <a href="/car-loan-maximum-rate-by-state.html">look up any state, model year and term</a>. A clock for each car: <a href="/car-loan-midnight.html">midnight on New Year's Eve</a>.</p>
<h2>Who this concerns</h2>
<p>Mostly buyers with low credit scores, because their loans are the ones written near the ceiling. A buyer who is offered 9% is not affected by a ceiling moving from 21% to 27%. A ceiling is also not an offer: a dealer or lender may charge less, before or after the date.</p>
<h2>Does it show in actual loans?</h2>
<p>It has. In the loan files lenders submit to the SEC, the rates on such cars rose more than elsewhere across <a href="/car-loan-new-year.html">seven New Years in Texas and Florida</a>, among borrowers scoring 500 to 619. Forecasts for this New Year in six states were <a href="/written-before-the-data.html">registered before the date</a> and will be reported either way.</p>
<h2>Does a language model notice the date?</h2>
<p>Asked from memory about the cars in this table, once with a contract signed on 31 December and once on 1 January, {e(Q["run"]["model"])} never gave a higher number for January. Of {ans} pairs answered, {Q["outcomes"]["same"]} got the same answer on both dates. {nc} of {2 * ans} replies said the state has no cap. One maker's model, one reply per question, no search: <a href="https://github.com/financeratecalc/financeratecalc.github.io/tree/main/provenance/new-year-asked">questions and every reply</a>.</p>
<h2>What this page cannot tell you</h2><ul><li>Whether to buy now. The price of the car, its condition and the rate you are offered matter more than a ceiling, and a better loan from a bank or credit union matters more than the date.</li>
<li>That a given contract is lawful. Banks may lend under their home state's law and some statutes offer alternatives. This is a reading of statutes, not legal advice.</li><li>Anything about states not listed. Many have one ceiling for every age, or none, and some were not read. Georgia names ages too, but only up to $5,000 financed, so it is left out.</li></ul>
<p class="small">Computed from <a href="/data/car-loan-ceilings.json">car-loan-ceilings.json</a>, read on 23 December 2026; each statute's limits are on the <a href="/car-loan-maximum-rate-by-state.html">state table</a>. This page loads no analytics. Data CC BY 4.0. No lender funds this work.</p>
</main></body></html>
'''


if __name__ == "__main__":
    h = M.inject(page())
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h; print("ceiling new year page:", "ok" if ok else "STALE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", FILE, len(h)); [print(m["name"], m["my"], m["from"], m["to"], round(m["pay"])) for m in moves()]
