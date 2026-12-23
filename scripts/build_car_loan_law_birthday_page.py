#!/usr/bin/env python3
"""car-loan-age-line.html from data/auto-law-birthday.json: the share of loans above 21% by age of the car, four states. --check compares."""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE = "car-loan-age-line.html"; OUT = os.path.join(ROOT, FILE)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import car_loan_meta as M, reading_receipts as RR
P = [("FL", "Florida", 2, "Statutes 520.08: $11 per $100 a year up to two years, then $15"), ("MS", "Mississippi", 2, "Code 63-19-43: 21% up to two years, then 26.75%"),
     ("MN", "Minnesota", 3, "Statutes 53C.09: 19.75% at two or three years, then 23.25%"), ("TX", "Texas", 4, "Finance Code 348.104: $12.50 per $100 a year up to four years, then $15")]


def panel(g, name, cut, A):
    W, H, L, R, T, B = 340, 230, 34, 12, 14, 30; X = lambda a: L + a * (W - L - R) / 7; Y = lambda v: H - B - v * (H - T - B) / 80
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{name}: share of loans above 21 percent by age of car" style="width:100%;height:auto;font-family:system-ui,sans-serif">']
    for v in (0, 20, 40, 60, 80): o.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#e3e7ee"/><text x="{L - 5}" y="{Y(v) + 4:.1f}" text-anchor="end" font-size="11" fill="#5b6676">{v}%</text>')
    o.append(f'<line x1="{X(cut + .5):.1f}" x2="{X(cut + .5):.1f}" y1="{T}" y2="{H - B}" stroke="#0e1b2c" stroke-dasharray="3 3"/>')
    for k, c in (("comparison", "#9aa4b2"), (g, "#257de0")):
        pts = [(a, A[(k, a)]) for a in range(8) if (k, a) in A]; o.append('<polyline fill="none" stroke="%s" stroke-width="2" points="%s"/>' % (c, " ".join(f"{X(a):.1f},{Y(x['share_above_21']):.1f}" for a, x in pts)))
        o += [f'<circle cx="{X(a):.1f}" cy="{Y(x["share_above_21"]):.1f}" r="4" fill="{c}" stroke="#fff" stroke-width="2"><title>{name if k == g else "25 comparison states"}, age {a}: {x["share_above_21"]}% of {x["loans"]:,} loans</title></circle>' for a, x in pts]
    o += [f'<text x="{X(a):.1f}" y="{H - 12}" text-anchor="middle" font-size="11" fill="#5b6676">{a}</text>' for a in range(8)]
    return "".join(o) + "</svg>"


def page():
    d = json.load(open(os.path.join(ROOT, "data", "auto-law-birthday.json"), encoding="utf-8")); e = html.escape; A = {(x["group"], x["age"]): x for x in d["by_age"]}; X = d["expectations"]; s = lambda g, a: A[(g, a)]["share_above_21"]
    cards = "".join(f'<div class="card"><h3>{n}: {s(g, c)}% to {s(g, c + 1)}%</h3><p class="small">{e(t)}</p>{panel(g, n, c, A)}</div>' for g, n, c, t in P)
    tb = "".join(f"<tr><td>{a}</td>" + "".join(f'<td>{str(A[(g, a)]["share_above_21"]) + "%" if (g, a) in A else ""}</td>' for g in ("FL", "MS", "MN", "TX", "comparison")) + "</tr>" for a in range(8))
    title = "Four states, four statutes, and the age at which car loans jump above 21%"; desc = f"In {d['loans']:,} used-car loans to borrowers scoring 500 to 619, the share above 21% jumps at the age of car where each state's statutory ceiling passes 21%: two to three in Florida and Mississippi, three to four in Minnesota, four to five in Texas."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://financeratecalc.com/{FILE}">
<style>
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#0e1b2c;background:#eef1f6;line-height:1.5}}
header{{background:#0e1b2c;padding:14px 18px}}header a{{color:#fff;text-decoration:none;font-weight:700}}main{{max-width:900px;margin:0 auto;padding:18px}}h1{{font-size:28px;line-height:1.2}}h2{{font-size:19px;margin:26px 0 6px}}h3{{font-size:17px;margin:0}}p,li{{max-width:70ch}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:14px}}.card{{background:#fff;border-radius:12px;padding:14px}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;font-size:14px}}th,td{{padding:7px 16px 7px 0;border-bottom:1px solid #cfd6e0;text-align:left}}.small{{font-size:12.5px;color:#5b6676;margin:4px 0}}a{{color:#1d4f9c}}
</style></head><body><header><a href="/">FinanceRateCalc</a></header>
<main><h1>{e(title)}</h1>
<p>Some states cap the finance charge on a car loan by the age of the car. Each picks its own ages. In the loan files the share of loans above 21% jumps at the age where each statute's ceiling passes 21%, and at no other age. In {25} states without a known line of this kind it moves gradually.</p>
<div class="grid">{cards}</div>
<p class="small">Blue: the state. Grey: 25 comparison states. Across: age of the car in years (year of the loan minus model year). Up: share of loans with a rate above 21%. Dashed line: where the statute's ceiling passes 21% (some of these statutes change class at other ages too). Used cars, credit scores 500 to 619.</p>
<h2>What was predicted, and what was not</h2>
<p>Florida and Texas had been read before. Mississippi and Minnesota had not been looked at by age. Before the files were opened, the statutes were used to write down where their steps should be. In Mississippi the median rate would step up at two to three by at least 0.75 points more than elsewhere (held: {X["E1_ms_two_to_three"]["step"]:+.2f}) and stay within 0.75 at three to four (held: {X["E2_ms_three_to_four"]["step"]:+.2f}), and the share above 21% would step up by at least ten points (held: {X["E3_ms_share_above_21"]["step"]:+.1f}). In Minnesota the larger step in the median would come a year later (held: {X["E4_mn_reverse"]["three_to_four"]:+.2f} against {X["E4_mn_reverse"]["two_to_three"]:+.2f}, a small difference). The jumps in the share for Minnesota, Florida and Texas were noticed in the result, not predicted.</p>
<h2>1 January 2027</h2>
<p>Age is counted in calendar years, so cars change class together on New Year's Day. Registered on 23 December 2026: from the last quarter of 2026 to the first of 2027, the share of loans above 21% will rise, beyond the same model year in the comparison states, by at least 25 points for 2024 models in Mississippi, 20 for 2024 models in Florida, 25 for 2022 models in Texas and 15 for 2023 models in Minnesota. It will be reported here either way when the loans are filed.</p>
<h2>The figures</h2><div class="scroll"><table><tr><th>Age of car</th><th>Florida</th><th>Mississippi</th><th>Minnesota</th><th>Texas</th><th>25 other states</th></tr>{tb}</table></div>
<h2>A correction</h2>
<p>Earlier readings on this site counted Mississippi and Minnesota among the comparison states, although their statutes have age classes too. Without them the <a href="/car-loan-new-year.html">seven-New-Years result</a> is slightly larger, not smaller: Texas {X["E5_corrected_new_years"]["cells"][0]["mean"]:+.2f} instead of +1.14 on average, Florida {X["E5_corrected_new_years"]["cells"][1]["mean"]:+.2f} instead of +1.67, each still above zero in seven of seven.</p>
<p>Later the same day five more of the 25 comparison states were found to have age classes in their statutes (North Carolina, Iowa, Louisiana, Pennsylvania, Georgia). The grey lines and the averages above still include them: <a href="/car-loan-law-moved.html">what those states show</a>.</p>
<p>The ceilings themselves, for 20 states: <a href="/car-loan-maximum-rate-by-state.html">maximum car loan rate by state and age of car</a>.</p>
<h2>What this page cannot tell you</h2><ul><li>That the statute is the cause. The match in four states at three different ages is strong evidence of a link, and it is still an association.</li>
<li>That any loan is inside or outside a law. In every one of the four states some loans to younger cars are above 21%; banks may lend under their home state's law, and the statutes have alternatives.</li>
<li>What you will be offered. These are loans sold into securities. Minnesota has {d["loans_by_group"]["MN"]:,} loans here, the fewest of the four. Its statute was read in full in the 2007 edition and in extracts of later ones; Mississippi's classes were read in its regulator's 2025 and 2026 rate charts.</li></ul>
<p class="small">Source: {d["trusts_read"]} auto loan pools' asset-level files (form ABS-EE) filed with the SEC, loans originated from January 2019. <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-law-birthday/README.md">Definition registered before the run, result and forecast</a>. Data: <a href="/data/auto-law-birthday.json">auto-law-birthday.json</a>. <a href="/written-before-the-data.html">Every expectation, held or not</a>. This page loads no analytics. Data CC BY 4.0. No lender funds this work.</p>
</main></body></html>
'''


if __name__ == "__main__":
    h = RR.add(M.inject(page()), FILE)
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h; print("car loan age line page:", "ok" if ok else "STALE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", FILE, len(h))
