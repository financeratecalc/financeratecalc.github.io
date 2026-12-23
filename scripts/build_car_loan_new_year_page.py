#!/usr/bin/env python3
"""car-loan-new-year.html: the same model year, month by month across New Year, in Texas, Florida and the comparison states.

Built from data/auto-new-year.json (registered reading). One line chart for model year 2023 (two years old before 1 January
2026, three after), a table of every model year's change, the registered expectations as they came out, a worked example
whose loan amount and length are named assumptions, and the forecast registered for 1 January 2027. No figure for a lender.
--check compares the page with what this script would write.
"""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "car-loan-new-year.html")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import car_loan_meta as M
NAME = {"TX": "Texas", "FL": "Florida", "comparison": "Comparison states"}; COL = {"FL": "#257de0", "TX": "#f47230", "comparison": "#00b894"}
MON = {"10": "Oct", "11": "Nov", "12": "Dec", "01": "Jan", "02": "Feb", "03": "Mar"}; EX_AMOUNT, EX_TERM = 25000, 72


def pay(P, apr, n):
    r = apr / 1200; return P * r / (1 - (1 + r) ** -n)


def chart(d, my):
    ms = sorted({m["month"] for m in d["months"]}); S = {g: {m["month"]: m for m in d["months"] if m["group"] == g and m["model_year"] == my} for g in NAME}
    vals = [x["median_rate"] for g in S for x in S[g].values()]; lo, hi = int(min(vals)) - 1, int(max(vals)) + 2; W, H, L, R, T, B = 760, 340, 46, 215, 16, 40
    X = lambda i: L + i * (W - L - R) / (len(ms) - 1); Y = lambda v: T + (hi - v) * (H - T - B) / (hi - lo); o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Median rate by month of the loan, model year {my} used cars, borrowers scoring 500 to 619; the table below gives the same figures." style="width:100%;max-width:{W}px;height:auto;font-family:inherit">']
    for v in range(lo, hi + 1, 2 if hi - lo > 6 else 1): o.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#e3e7ee"/><text x="{L - 8}" y="{Y(v) + 4:.1f}" text-anchor="end" font-size="12" fill="#5b6676">{v}%</text>')
    k = ms.index("2026-01"); xm = (X(k - 1) + X(k)) / 2; o.append(f'<line x1="{xm:.1f}" x2="{xm:.1f}" y1="{T}" y2="{H - B}" stroke="#0e1b2c" stroke-dasharray="4 4"/><text x="{xm:.1f}" y="{T + 10}" text-anchor="middle" font-size="12" fill="#0e1b2c" paint-order="stroke" stroke="#fff" stroke-width="4">1 January</text>')
    for i, m in enumerate(ms): o.append(f'<text x="{X(i):.1f}" y="{H - B + 18}" text-anchor="middle" font-size="12" fill="#5b6676">{MON[m[5:]]} {m[:4]}</text>')
    ends = []
    for g in ("comparison", "TX", "FL"):
        pts = [(X(i), Y(S[g][m]["median_rate"]), S[g][m]) for i, m in enumerate(ms) if m in S[g]]
        o.append(f'<polyline fill="none" stroke="{COL[g]}" stroke-width="2" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y, _ in pts) + '"/>')
        for (x, y, c), m in zip(pts, [m for m in ms if m in S[g]]): o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{COL[g]}" stroke="#fff" stroke-width="2"><title>{NAME[g]}, {MON[m[5:]]} {m[:4]}: {c["median_rate"]:.2f}% ({c["loans"]:,} loans)</title></circle>')
        ends.append([pts[-1][1], g, pts[-1][2]["median_rate"]])
    ends.sort()
    for i in range(1, len(ends)):
        if ends[i][0] - ends[i - 1][0] < 15: ends[i][0] = ends[i - 1][0] + 15
    for y, g, v in ends: o.append(f'<rect x="{W - R + 10}" y="{y - 5:.1f}" width="10" height="10" rx="2" fill="{COL[g]}"/><text x="{W - R + 25}" y="{y + 4:.1f}" font-size="12.5" fill="#0e1b2c">{NAME[g]} {v:.2f}%</text>')
    return "".join(o) + "</svg>", ms, S


def page():
    d = json.load(open(os.path.join(ROOT, "data", "auto-new-year.json"), encoding="utf-8")); n = lambda v: f"{v:,}"; e = html.escape
    svg, ms, S = chart(d, 2023); dec, jan = "2025-12", "2026-01"; g = lambda grp, m: S[grp][m]["median_rate"]
    X = d["expectations"]; CH = {(c["group"], c["model_year"]): c for c in d["changes"]}; hold = lambda v: "held" if v else "did not hold"
    mrows = "".join(f"<tr><td>{MON[m[5:]]} {m[:4]}</td>" + "".join(f"<td>{S[grp][m]['median_rate']:.2f}%</td><td>{n(S[grp][m]['loans'])}</td>" for grp in ("FL", "TX", "comparison")) + "</tr>" for m in ms)
    what = {2021: "four to five (class changes)", 2022: "three to four (same class)", 2023: "two to three (class changes)", 2024: "one to two (same class)"}
    crows = "".join(f"<tr><td>{NAME[grp]}</td><td>{my}</td><td style=\"text-align:left\">{what[my]}</td><td>{CH[(grp, my)]['median_before']:.2f}%</td><td>{CH[(grp, my)]['median_after']:.2f}%</td><td>{CH[(grp, my)]['change']:+.2f}</td><td>{CH[(grp, my)]['change_comparison']:+.2f}</td><td><b>{CH[(grp, my)]['change_against_comparison']:+.2f}</b></td></tr>"
                    for grp in ("FL", "TX") for my in (2024, 2023, 2022, 2021) if (grp, my) in CH)
    p0, p1 = pay(EX_AMOUNT, g("FL", dec), EX_TERM), pay(EX_AMOUNT, g("FL", jan), EX_TERM); extra = (p1 - p0) * EX_TERM
    e1, e2 = X["E1_new_year"]["cells"], X["E2_other_years"]["cells"]; now24 = {grp: CH[(grp, 2024)]["median_after"] for grp in ("FL", "TX") if (grp, 2024) in CH}
    Y7 = json.load(open(os.path.join(ROOT, "data", "auto-new-years.json"), encoding="utf-8")); C7 = {(c["cohort"], c["state"], c["new_year"]): c for c in Y7["changes"]}; S7 = {(x["cohort"], x["state"]): x for x in Y7["summary"]}; X7 = Y7["expectations"]
    yrs = sorted({c["new_year"] for c in Y7["changes"]}); cell = lambda st, y: C7[("two to three", st, y)]
    f7 = lambda c: (f"<td>{c['median_before']:.2f}%</td><td>{c['median_after']:.2f}%</td><td><b>{c['change_against_comparison']:+.2f}</b></td>" if c["change_against_comparison"] is not None else "<td></td><td></td><td>too few loans</td>")
    yrows = "".join(f"<tr><td>1 January {y}</td><td>{y - 3}</td>{f7(cell('FL', y))}{f7(cell('TX', y))}</tr>" for y in yrs)
    prow = "".join(f"<tr><td style=\"text-align:left\">{nm}</td><td>{'yes' if chg else 'no'}</td>" + "".join(f"<td>{S7[(nm, st)]['above_zero']} of {S7[(nm, st)]['new_years_with_a_figure']}</td><td>{S7[(nm, st)]['mean']:+.2f}</td>" for st in ("FL", "TX")) + "</tr>" for nm, chg in (("one to two", 0), ("two to three", 1), ("three to four", 0), ("four to five", 1)))
    e71 = {c["state"]: c for c in X7["E1_two_to_three"]["cells"]}; e72 = {c["state"]: c for c in X7["E2_three_to_four"]["cells"]}
    seven = (f"<h2>Seven New Years</h2><p>One New Year could be chance. So the files were read back to 2019: {n(Y7['trusts_read'])} pools of the same lenders' programmes, each as first reported to the SEC, {n(Y7['loans'])} used-car loans to borrowers scoring 500 to 619. For every 1 January from {yrs[0]} to {yrs[-1]}, the cars that passed from two years to three were followed from the three months before to the three months after, against the same cars in the comparison states.</p>"
             f"<p>It was written down first that the rate would rise against the comparison states in at least six of the seven New Years in each state, by at least one point on average. The expectation {hold(X7['E1_two_to_three']['held'])}: Florida {e71['FL']['above_zero']} of {e71['FL']['of']}, average {e71['FL']['mean']:+.2f} points; Texas {e71['TX']['above_zero']} of {e71['TX']['of']}, average {e71['TX']['mean']:+.2f}.</p>"
             f'<div class="scroll"><table><tr><th>New Year</th><th>Model year passing two to three</th><th>Florida, Oct to Dec</th><th>Florida, Jan to Mar</th><th>Against comparison</th><th>Texas, Oct to Dec</th><th>Texas, Jan to Mar</th><th>Against comparison</th></tr>{yrows}</table></div>'
             f"<p>The same was done for the cars that did not change class and for those passing four years to five. The second expectation, that cars passing three to four would move with the comparison states within 0.75 points on average, {hold(X7['E2_three_to_four']['held'])} (Florida {e72['FL']['mean']:+.2f}, Texas {e72['TX']['mean']:+.2f}), though the change was below zero in every one of the seven years in both states.</p>"
             f'<div class="scroll"><table><tr><th style="text-align:left">Car passes from</th><th>Statute class changes?</th><th>Florida: New Years above zero</th><th>Florida: average</th><th>Texas: New Years above zero</th><th>Texas: average</th></tr>{prow}</table></div>'
             f'<p class="small">The figure for 1 January 2026 here differs from the one in the chart above because the pools differ: this reading takes every pool of 2019 to 2026 as first reported, the chart takes the latest files of the most recent pools. Both are published as they came out. The statutes were read as they stand on 2026-12-20; their wording in earlier years was not checked. Registered before the run: <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-new-years/README.md">definition and result</a>. Data: <a href="/data/auto-new-years.json">auto-new-years.json</a>, which names every file read.</p>')
    title = "The New Year's Day step: the same car, a month later"
    desc = (f"Used cars of model year 2023, borrowers scoring 500 to 619: the median rate went from {g('FL', dec):.2f}% in December 2025 to {g('FL', jan):.2f}% in January 2026 in Florida and from {g('TX', dec):.2f}% to {g('TX', jan):.2f}% in Texas, "
            f"against {g('comparison', dec):.2f}% to {g('comparison', jan):.2f}% in 27 other states. The same step appears at each of seven New Years, 2020 to 2026. From SEC loan-level files.")
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://financeratecalc.com/car-loan-new-year.html">
<style>
:root{{--ink:#0e1b2c;--soft:#5b6676;--line:#cfd6e0;--bg:#eef1f6}}
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:var(--bg);line-height:1.5}}
header{{background:var(--ink);color:#fff;padding:14px 18px}}header a{{color:#fff;text-decoration:none;font-weight:700}}
main{{max-width:900px;margin:0 auto;padding:18px}}h1{{font-size:28px;line-height:1.2;margin:8px 0 8px}}h2{{font-size:19px;margin:26px 0 6px}}p{{max-width:70ch}}
.card{{background:#fff;border-radius:12px;padding:16px;margin:14px 0}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;margin:8px 0 14px;font-size:14px}}th,td{{padding:6px 14px 6px 0;border-bottom:1px solid var(--line);text-align:right;vertical-align:bottom}}th:first-child,td:first-child{{text-align:left}}
.small{{font-size:12.5px;color:var(--soft)}}a{{color:#1d4f9c}}@media (max-width:720px){{h1{{font-size:23px}}}}
</style></head><body>
<header><a href="/">FinanceRateCalc</a></header>
<main>
<h1>The New Year's Day step: the same car, a month later</h1>
<p>Texas and Florida set the ceiling on a car loan's finance charge by the age of the car, counted as the year of the sale minus the model year. A 2023 model sold in December 2025 is two years old. The same car sold in January 2026 is three, and falls in a class with a higher ceiling.</p>
<p>Among used-car loans to borrowers with credit scores of 500 to 619, the median rate on 2023 models went from <b>{g("FL", dec):.2f}% in December to {g("FL", jan):.2f}% in January</b> in Florida and from <b>{g("TX", dec):.2f}% to {g("TX", jan):.2f}%</b> in Texas. In 27 states whose loans run up to 29.99%, it went from {g("comparison", dec):.2f}% to {g("comparison", jan):.2f}%.</p>
<div class="card">{svg}<p class="small" style="margin:6px 0 0">Median rate by month the loan was written. Used cars of model year 2023, credit scores 500 to 619. Hold the pointer on a dot for the figure and the number of loans.</p></div>
<div class="scroll"><table><tr><th>Month</th><th>Florida</th><th>loans</th><th>Texas</th><th>loans</th><th>Comparison</th><th>loans</th></tr>{mrows}</table></div>
{seven}
<h2>What that is in money</h2>
<p>An example, not a figure from the files: on ${n(EX_AMOUNT)} over {EX_TERM} months, {g("FL", dec):.2f}% is ${p0:,.0f} a month and {g("FL", jan):.2f}% is ${p1:,.0f}, a difference of ${extra:,.0f} over the life of the loan. The amount and the length are assumptions chosen for the example; the two rates are the Florida medians above.</p>
<h2>Every model year, three months before against three months after</h2>
<div class="scroll"><table><tr><th>State</th><th>Model year</th><th style="text-align:left">Age at New Year 2026</th><th>Median, Oct to Dec 2025</th><th>Median, Jan to Mar 2026</th><th>Change</th><th>Same cars, comparison states</th><th>Against comparison</th></tr>{crows}</table></div>
<p>Two expectations were written down before the files were read. The first, that 2023 models would rise against the comparison states by at least 1.5 points in Florida and 1.0 in Texas, {hold(X["E1_new_year"]["held"])}: {"; ".join(f"{NAME[c['group']]} {c['change_against_comparison']:+.2f} ({hold(c['held'])})" for c in e1)}. The second, that 2022 and 2024 models would move with the comparison states (within 0.75 points), {hold(X["E2_other_years"]["held"])}: {"; ".join(f"{NAME[c['group']]} {c['model_year']}: {c['change_against_comparison']:+.2f}" for c in e2)}. The 2024 models, still in the lowest class, stayed where they were in both states while the same cars rose elsewhere.</p>
<h2>The next one: 1 January 2027</h2>
<p>On 1 January 2027 the 2024 models pass two years. In the first three months of 2026 their median rate for these borrowers was {now24.get("FL", 0):.2f}% in Florida and {now24.get("TX", 0):.2f}% in Texas. A forecast was registered on 20 December 2026, before that date: the median on 2024 models will rise from December 2026 to January 2027 by at least one point more in each of the two states than in the comparison states. It can be read when the files covering those months are filed with the SEC, and it will be reported here either way. It would be the eighth New Year in a row.</p>
<p><b>Correction, 23 December 2026.</b> Two of the comparison states on this page, Mississippi and Minnesota, also set the ceiling by the age of the car and should not have been among them. The figures stand as they came out; without the two states the seven-year averages are slightly larger. The recomputed figures, and the same step found in those two states: <a href="/car-loan-age-line.html">four states, four statutes</a>.</p>
<h2>What this page cannot tell you</h2>
<ul><li>That the statute is the cause. Rates move from month to month for many reasons; that is why the comparison states are shown beside the two.</li>
<li>That any loan is inside or outside a law. Banks may lend under the law of their home state, and the files do not say which rule a loan was written under.</li>
<li>What you will be offered. These are loans that were sold into securities, to borrowers in one range of credit scores.</li></ul>
<p>The statutes and the lines they leave in the files: <a href="/car-loan-rates-where-they-stop-by-state.html">where car loan rates stop, state by state</a>. To take the record to a dealer: <a href="/car-loan-sheet.html">the car loan sheet</a>.</p>
<p class="small">Source: asset-level files (form ABS-EE) filed with the SEC by issuers of auto loan securities; {d["files_handled"]} of {d["files_in_definition"]} files read; {n(d["loans"])} loans in this reading. Statutes as read on 2026-12-20: Texas Finance Code 348.104, Florida Statutes 520.08 (<a href="/data/auto-state-statutes.json">reading record</a>). The measure, the expectations and the forecast were <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-new-year/README.md">registered before the reading was run</a>. Data: <a href="/data/auto-new-year.json">auto-new-year.json</a>, sha256 {d["sha256"][:12]}…. This page loads no analytics. Data CC BY 4.0. No lender funds this work.</p>
</main></body></html>
'''


def main():
    h = __import__("reading_receipts").add(M.inject(page()), "car-loan-new-year.html")
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h
        print("car loan new year page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__":
    main()
