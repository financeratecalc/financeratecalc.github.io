#!/usr/bin/env python3
"""car-loan-law-moved.html from data/auto-law-moves.json: North Carolina before and after 1 October 2023, and the other states read. --check compares."""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE = "car-loan-law-moved.html"; OUT = os.path.join(ROOT, FILE)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import car_loan_meta as M, reading_receipts as RR
from build_car_loan_state_lines_page import NAMES


def chart(series, top, label):
    W, H, L, R, T, B = 640, 300, 40, 150, 14, 34; X = lambda a: L + a * (W - L - R) / 7; Y = lambda v: H - B - v * (H - T - B) / top
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{html.escape(label)}" style="width:100%;height:auto;font-family:system-ui,sans-serif">']
    for v in range(0, top + 1, 20): o.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#e3e7ee"/><text x="{L - 6}" y="{Y(v) + 4:.1f}" text-anchor="end" font-size="12" fill="#5b6676">{v}%</text>')
    for a in range(8): o.append(f'<text x="{X(a):.1f}" y="{H - 14}" text-anchor="middle" font-size="12" fill="#5b6676">{a}</text>')
    for name, c, d in series:
        o.append('<polyline fill="none" stroke="%s" stroke-width="2" points="%s"/>' % (c, " ".join(f"{X(x['age']):.1f},{Y(x['share_above']):.1f}" for x in d)))
        o += [f'<circle cx="{X(x["age"]):.1f}" cy="{Y(x["share_above"]):.1f}" r="4.5" fill="{c}" stroke="#fff" stroke-width="2"><title>{html.escape(name)}, age {x["age"]}: {x["share_above"]}% of {x["loans"]:,} loans</title></circle>' for x in d]
        o.append(f'<text x="{X(d[-1]["age"]) + 12:.1f}" y="{Y(d[-1]["share_above"]) + 4:.1f}" font-size="13" fill="#0e1b2c">{html.escape(name)}</text>')
    return "".join(o) + "</svg>"


def page():
    d = json.load(open(os.path.join(ROOT, "data", "auto-law-moves.json"), encoding="utf-8")); e = html.escape; T = d["tables"]; X = d["expectations"]; s = lambda n, a, k="by_age": next(x["share_above"] for x in T[n][k] if x["age"] == a); hold = lambda k: "held" if X[k]["held"] else "did not hold"
    bef, aft = T["NC before"], T["NC after"]; ar = X["E7_no_step_elsewhere"]["at_or_above_15"]; rest = max(abs(x["step"]) for x in d["scan_of_other_states"] if x not in ar)
    tb = "".join(f"<tr><td>{a}</td><td>{s('NC before', a)}%</td><td>{s('NC before', a, 'others_by_age')}%</td><td>{s('NC after', a)}%</td><td>{s('NC after', a, 'others_by_age')}%</td></tr>" for a in range(8))
    rows = "".join(f"<tr><td>{n}</td><td class='w'>{t}</td><td>{T[k]['threshold']:g}%</td><td>{s(k, 2)}%</td><td>{s(k, 3)}%</td><td>{T[k]['steps'][2]['step']:+.1f}</td></tr>" for n, k, t in (("Iowa", "IA", "Code 322.19: 24% a year up to two years, 27% older"), ("Louisiana", "LA", "R.S. 6:969.10: 24% up to two years, 27% up to four, 33% older"), ("Pennsylvania", "PA", "12 Pa.C.S. 6243(e): 18% up to two years, 21% older"), ("Georgia", "GA", "Code 10-1-33: classes by age, but any written charge is allowed above $5,000 financed")))
    assert len(ar) == 1; q = ar[0]
    title = "North Carolina moved a line in its car loan law. The loans moved with it."; desc = f"Before 1 October 2023, {s('NC before', 4)}% of North Carolina loans on four-year-old used cars were above 23%; after the statute's age classes changed, {s('NC after', 4)}%. The break moved from age five to age four, as written down before the files were read."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://financeratecalc.com/{FILE}">
<style>
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#0e1b2c;background:#eef1f6;line-height:1.5}}
header{{background:#0e1b2c;padding:14px 18px}}header a{{color:#fff;text-decoration:none;font-weight:700}}main{{max-width:900px;margin:0 auto;padding:18px}}h1{{font-size:28px;line-height:1.2}}h2{{font-size:19px;margin:26px 0 6px}}p,li{{max-width:70ch}}
.card{{background:#fff;border-radius:12px;padding:14px}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;font-size:14px}}th,td{{padding:7px 16px 7px 0;border-bottom:1px solid #cfd6e0;text-align:left;vertical-align:top}}td.w{{min-width:220px}}.small{{font-size:12.5px;color:#5b6676}}a{{color:#1d4f9c}}
</style></head><body><header><a href="/">FinanceRateCalc</a></header>
<main><h1>{e(title)}</h1>
<p>North Carolina caps the finance charge on a car loan by the age of the car. Until 30 September 2023 a rate above 23% was open only for cars five model years old and older. A law that took effect on 1 October 2023 opened it for four-year-old cars too. The Governor vetoed that bill on 19 June 2023 and the General Assembly overrode the veto on 27 June.</p>
<p>Among used-car loans to borrowers with credit scores of 500 to 619, the share above 23% on four-year-old cars was {s('NC before', 4)}% before that date and {s('NC after', 4)}% after it. In 20 other states it went from {s('NC before', 4, 'others_by_age')}% to {s('NC after', 4, 'others_by_age')}%, because rates rose everywhere in those years. On three-year-old cars, where the ceiling is still below 23%, North Carolina stayed at {s('NC after', 3)}%.</p>
<div class="card">{chart([("Before", "#257de0", bef["by_age"]), ("After", "#f47230", aft["by_age"])], 80, "North Carolina: share of loans above 23 percent by age of car, before and after 1 October 2023")}<p class="small">North Carolina, share of loans with a rate above 23%, by age of the car in years. Before: loans of January 2019 to September 2023. After: October 2023 on. Hold the pointer on a dot for the figure.</p></div>
<p>This was written down before the files were read: the break would sit between four and five before the change ({hold("E1_nc_before")}: {X["E1_nc_before"]["four_to_five"]:+.1f} points against other states, and {X["E1_nc_before"]["three_to_four"]:+.1f} a year earlier) and between three and four after it ({hold("E2_nc_after")}: {X["E2_nc_after"]["three_to_four"]:+.1f}, and {X["E2_nc_after"]["four_to_five"]:+.1f} a year later).</p>
<div class="scroll"><table><tr><th>Age of car</th><th>North Carolina, before</th><th>20 other states, same months</th><th>North Carolina, after</th><th>20 other states, same months</th></tr>{tb}</table></div>
<h2>Three more states, and one where nothing should happen</h2>
<p>Iowa, Louisiana and Pennsylvania also name an age. In each, a step of at least 15 points between two and three years was written down first ({sum(X[k]["held"] for k in ("E3_iowa", "E4_louisiana", "E5_pennsylvania"))} of 3 held). Georgia names ages too, but lets buyer and seller agree any charge in writing above $5,000. The expectation there was no mark at all, within ten points of zero ({hold("E6_georgia_no_mark")}).</p>
<div class="scroll"><table><tr><th>State</th><th>Statute as read</th><th>Share above</th><th>Age two</th><th>Age three</th><th>Step against 20 others, points</th></tr>{rows}</table></div>
<h2>The one that failed</h2>
<p>For the 20 states where no age class had been found, the expectation was no step of 15 points anywhere. It {hold("E7_no_step_elsewhere")}. In 19 of them, over every boundary tested, the largest step is {rest:.1f} points. In {NAMES[q["state"]]} the share above 21% jumps by {q["step"]:.1f} points between {q["from_age"]} and {q["from_age"] + 1} years. No rule that would explain it has been found here. {NAMES[q["state"]]}'s constitution was read as a flat 17%, which says nothing about age.</p>
<h2>1 January 2027</h2>
<p>Registered on 23 December 2026, for loans of the first quarter of 2027 against the last of 2026 and against the 20 states: the share above 23% on 2023 models in North Carolina rises by at least 25 points; on 2022 models, already in the open class, it stays within 10. The share above 18% on 2024 models in Pennsylvania rises by at least 20.</p>
<h2>A second correction</h2>
<p>North Carolina, Iowa, Louisiana, Pennsylvania and Georgia were among the comparison states in this site's earlier car loan readings, including the <a href="/car-loan-age-line.html">four-state page</a> and the <a href="/car-loan-new-year.html">New Year's Day page</a>. The first four have steps of their own, so the comparison was not clean. Those figures stand as published and have not yet been recomputed with the 20 states.</p>
<p>The ceilings themselves, for 24 states: <a href="/car-loan-maximum-rate-by-state.html">maximum car loan rate by state and age of car</a>.</p>
<h2>What this page cannot tell you</h2><ul><li>That the law alone caused the change. Lenders changed other things after October 2023. A break that sits at one age before a law and at the next age after it is hard to explain without the law, and it is still not an experiment.</li>
<li>That any loan is inside or outside a law. Some loans sit above these figures at every age; banks may lend under their home state's law.</li>
<li>What the other 20 states' statutes say. They were not read one by one.</li><li>What you will be offered. These are loans that were sold into securities.</li></ul>
<p class="small">Source: {d["trusts_read"]} auto loan pools' asset-level files (form ABS-EE) filed with the SEC; {d["loans_by_state"]["NC"]:,} North Carolina loans, {d["loans"]:,} in 25 states. North Carolina: General Statutes 25A-15(c) and Session Law 2023-60. <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-law-moves/README.md">Definition registered before the run, result and forecast</a>. Data: <a href="/data/auto-law-moves.json">auto-law-moves.json</a>. This page loads no analytics. Data CC BY 4.0. No lender funds this work.</p>
</main></body></html>
'''


if __name__ == "__main__":
    h = RR.add(M.inject(page()), FILE)
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h; print("car loan law moved page:", "ok" if ok else "STALE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", FILE, len(h))
