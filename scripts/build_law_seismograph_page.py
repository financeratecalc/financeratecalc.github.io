#!/usr/bin/env python3
"""car-loan-law-seismograph.html from data/auto-law-seismograph.json and data/auto-law-seismograph-lookup.json. --check compares."""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE = "car-loan-law-seismograph.html"; OUT = os.path.join(ROOT, FILE)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import car_loan_meta as M
from build_car_loan_state_lines_page import NAMES
J = lambda f: json.load(open(os.path.join(ROOT, "data", f), encoding="utf-8")); qn = lambda q: f"{ {'1': 'first', '2': 'second', '3': 'third', '4': 'fourth'}[q[-1]]} quarter of {q[:4]}"


def page():
    d = J("auto-law-seismograph.json"); L = {x["state"]: x for x in J("auto-law-seismograph-lookup.json")["states"]}; e = html.escape; A = d["states_alarmed"]; X = d["expectations"]; assert set(A) == set(L)
    T = {s: v["largest"] for s, v in A.items()}; n, m = T["NC"], T["MO"]
    rows = "".join(f'<tr><td>{e(NAMES[s])}</td><td>{qn(x["quarter"])}</td><td>{x["age"]}</td><td>{x["line"]:g}%</td><td>{x["share_before"]:.1f}%</td><td>{x["share_after"]:.1f}%</td><td>{x["jump"]:+.1f} points</td><td>{"<b>Yes.</b> " if L[s]["law"] else "None found. "}{e(L[s]["text"])} <a href="{e(L[s]["source"])}">Source</a></td></tr>' for s, x in T.items())
    title = "A seismograph for car loan law: four states jumped, one had changed its law"; desc = f"An alarm run blind on {d['loans']:,} used-car loans since 2019 flagged {len(A)} of {len(d['states_tested'])} states. It named the exact quarter of North Carolina's 2023 law. In the other three no change of law was found."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://financeratecalc.com/{FILE}">
<style>
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#0e1b2c;background:#eef1f6;line-height:1.5}}
header{{background:#0e1b2c;padding:14px 18px}}header a{{color:#fff;text-decoration:none;font-weight:700}}main{{max-width:900px;margin:0 auto;padding:18px}}h1{{font-size:28px;line-height:1.2}}h2{{font-size:19px;margin:26px 0 6px}}p,li{{max-width:70ch}}
.scroll{{overflow-x:auto;background:#fff;border-radius:12px;padding:6px 14px}}table{{border-collapse:collapse;font-size:14px}}th,td{{padding:8px 16px 8px 0;border-bottom:1px solid #cfd6e0;text-align:left;vertical-align:top}}td:last-child{{min-width:220px}}tr:last-child td{{border-bottom:0}}.small{{font-size:12.5px;color:#5b6676}}a{{color:#1d4f9c}}
</style></head><body><header><a href="/">FinanceRateCalc</a></header>
<main><h1>{e(title)}</h1>
<p>When a state raises or lowers its ceiling on car loan rates, loans piled up under the old line should jump to the new one. This alarm looks for such jumps in {d["loans"]:,} used-car loans made since 2019, with no knowledge of any statute. It could test {len(d["states_tested"])} jurisdictions and flagged {len(A)}.</p>
<div class="scroll"><table><tr><th>State</th><th>Quarter of the jump</th><th>Age of car, years</th><th>Line</th><th>Loans above it, year before</th><th>Year after</th><th>Against other states</th><th>Did the law change?</th></tr>{rows}</table></div>
<p>In North Carolina the alarm named the {qn(n["quarter"])}, the quarter the new law took effect. The share of two-year-old cars financed above {n["line"]:g}% went from {n["share_before"]:.1f}% to {n["share_after"]:.1f}%.</p>
<h2>Lines that no law had drawn</h2>
<p>Missouri and Kansas let the parties agree any rate. Loans there stopped near 26% all the same, until early 2023, when that line gave way. In Missouri the share of seven-year-old cars financed above {m["line"]:g}% went from {m["share_before"]:.1f}% to {m["share_after"]:.1f}%. With no change of law found, a change of policy at one or more lenders is a likely reading, but the files do not prove it.</p>
<h2>What was written down first</h2><ul>
<li>North Carolina alarms, and its largest jump falls in the right quarter or next to it: {"held" if X["S1_north_carolina"]["held"] else "did not hold"}. The change was already known, so this tests the instrument.</li>
<li>At most 8 states alarm: {"held" if X["S2_few_alarms"]["held"] else "did not hold"} ({X["S2_few_alarms"]["states"]}).</li>
<li>At least half of the other alarmed states turn out to have changed a limit within two quarters: did not hold (none of three).</li></ul>
<p>So an alarm says that something moved, not that a law did. It is a reason to look, not an answer.</p>
<h2>What this page cannot tell you</h2><ul><li>That no law changed in the three states. A search found none; a rule or an order could have been missed.</li><li>Which lender moved. No lender is named or ranked here.</li><li>Anything about small changes, or states with few loans. The alarm needs a jump of 20 points and hundreds of loans.</li><li>Anything about loans never sold into securities filed with the SEC.</li></ul>
<p class="small"><a href="/car-loan-law-moved.html">North Carolina's change in detail</a>. <a href="/car-loan-rates-stop-at-30.html">Where rates stop today</a>. <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-law-seismograph/README.md">Rule and expectations registered before the run, and result</a>. Data: <a href="/data/auto-law-seismograph.json">auto-law-seismograph.json</a>, <a href="/data/auto-law-seismograph-lookup.json">law look-up</a>. This page loads no analytics. Data CC BY 4.0. No lender funds this work.</p>
</main></body></html>
'''


if __name__ == "__main__":
    h = M.inject(page())
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h; print("law seismograph page:", "ok" if ok else "STALE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", FILE, len(h))
