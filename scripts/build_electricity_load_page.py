#!/usr/bin/env python3
"""household-electricity-prices-and-load-growth.html: where businesses' electricity use grew, and where households' price rose.

Built from data/electricity-load-growth.json (registered reading of EIA form 861M). One scatter of the 49 states (change of
commercial sales against change of the residential price, PJM states marked), the PJM comparison across June 2025, the three
expectations as they came out, and the limits. Every figure is taken from the file. --check compares the page with what this
script would write.
"""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "household-electricity-prices-and-load-growth.html")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import car_loan_meta as M
from build_car_loan_state_lines_page import NAMES
PJM = {"DC", "DE", "MD", "NJ", "OH", "PA", "VA", "WV"}; C_PJM, C_OTHER = "#f47230", "#257de0"; MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
mname = lambda m: f"{MON[int(m[5:]) - 1]} {m[:4]}"


def scatter(rows):
    W, H, L, R, T, B = 760, 440, 74, 20, 38, 46; xs = [r["commercial_sales_change_pct"] for r in rows]; ys = [r["residential_price_change_pct"] for r in rows]
    x0, x1 = min(-5, int(min(xs) // 10 * 10)), int(max(xs) // 10 * 10 + 10); y0, y1 = min(-5, int(min(ys) // 10 * 10)), int(max(ys) // 10 * 10 + 10)
    X = lambda v: L + (v - x0) * (W - L - R) / (x1 - x0); Y = lambda v: T + (y1 - v) * (H - T - B) / (y1 - y0)
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Each dot is a state: change in electricity sold to businesses against change in the household price, 2022 to the latest twelve months. The table below gives the same figures." style="width:100%;max-width:{W}px;height:auto;font-family:inherit">']
    for v in range(y0, y1 + 1, 10): o.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#e3e7ee"/><text x="{L - 8}" y="{Y(v) + 4:.1f}" text-anchor="end" font-size="12" fill="#5b6676">{v:+d}%</text>')
    for v in range(x0 - x0 % 10, x1 + 1, 10): o.append(f'<text x="{X(v):.1f}" y="{H - B + 18}" text-anchor="middle" font-size="12" fill="#5b6676">{v:+d}%</text>')
    o.append(f'<text x="{(L + W - R) / 2:.0f}" y="{H - 6}" text-anchor="middle" font-size="12.5" fill="#0e1b2c">Change in electricity sold to businesses</text><text x="14" y="{(T + H - B) / 2:.0f}" text-anchor="middle" font-size="12.5" fill="#0e1b2c" transform="rotate(-90 14 {(T + H - B) / 2:.0f})">Change in household price</text>')
    lab = sorted(rows, key=lambda r: -r["residential_price_change_pct"])[:5] + sorted(rows, key=lambda r: -r["commercial_sales_change_pct"])[:4]
    for r in sorted(rows, key=lambda r: r["state"] in PJM):
        c = C_PJM if r["state"] in PJM else C_OTHER; x, y = X(r["commercial_sales_change_pct"]), Y(r["residential_price_change_pct"])
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{c}" stroke="#fff" stroke-width="2"><title>{NAMES.get(r["state"], r["state"])}: business sales {r["commercial_sales_change_pct"]:+.1f}%, household price {r["residential_price_change_pct"]:+.1f}%</title></circle>')
        if r in lab: o.append(f'<text x="{x + 8:.1f}" y="{y + 4:.1f}" font-size="11.5" fill="#0e1b2c" paint-order="stroke" stroke="#fff" stroke-width="3">{r["state"]}</text>')
    o.append(f'<circle cx="{L + 6}" cy="12" r="5" fill="{C_PJM}"/><text x="{L + 16}" y="16" font-size="12.5" fill="#0e1b2c">States inside the PJM grid</text><circle cx="{L + 206}" cy="12" r="5" fill="{C_OTHER}"/><text x="{L + 216}" y="16" font-size="12.5" fill="#0e1b2c">Other states</text>')
    return "".join(o) + "</svg>"


def page():
    d = json.load(open(os.path.join(ROOT, "data", "electricity-load-growth.json"), encoding="utf-8")); e = html.escape; X = d["expectations"]; hold = lambda v: "held" if v else "did not hold"; rows = d["q1_states"]
    top = [r for r in rows if r["high_growth"]]; flat = sorted([r for r in rows if r["commercial_sales_change_pct"] < 2 and r["residential_price_change_pct"] >= 25], key=lambda r: -r["residential_price_change_pct"])
    q2 = sorted(d["q2_states"], key=lambda r: -r["residential_price_change_pct"]); nm = lambda s: NAMES.get(s, s)
    r1 = "".join(f"<tr><td>{e(nm(r['state']))}{' *' if r['state'] in PJM else ''}</td><td>{r['commercial_sales_change_pct']:+.1f}%</td><td>{r['residential_price_base']:.2f}</td><td>{r['residential_price_latest']:.2f}</td><td>{r['residential_price_change_pct']:+.1f}%</td></tr>" for r in rows)
    r2 = "".join(f"<tr><td>{e(nm(r['state']))}</td><td>{r['residential_price_change_pct']:+.1f}%</td></tr>" for r in q2 if r["pjm"])
    flat_txt = ", ".join(f"{nm(r['state'])} ({r['commercial_sales_change_pct']:+.1f}% and {r['residential_price_change_pct']:+.1f}%)" for r in flat)
    Uu = json.load(open(os.path.join(ROOT, "data", "electricity-utilities.json"), encoding="utf-8")); XU = Uu["expectations"]; qa = Uu["qa_illinois"]; qb = Uu["qb_same_state"]; qc = [x for x in Uu["qc_ohio"] if x["change_pct"] is not None]
    ra = "".join(f"<tr><td>{e(x['utility'])}</td><td>{x['grid']}</td><td>{x['price_before']:.2f}</td><td>{x['price_after']:.2f}</td><td>{x['change_pct']:+.1f}%</td></tr>" for x in qa)
    rb = "".join(f"<tr><td>{e(nm(x['state']))}</td><td style=\"text-align:left\">{e(', '.join(x['inside_pjm']))}</td><td>{x['change_inside_pct']:+.1f}%</td><td style=\"text-align:left\">{e(', '.join(x['outside']))}</td><td>{x['change_outside_pct']:+.1f}%</td><td><b>{x['difference']:+.1f}</b></td></tr>" for x in qb if x["difference"] is not None)
    above = sum(1 for x in qb if x["difference"] is not None and x["difference"] > 2); oc = sorted(x["change_pct"] for x in qc)
    util = (f"<h2>Utility by utility: it is how the household's power is bought</h2><p>The state figures leave a question open: is it being inside PJM that moved the price, or something narrower? EIA also publishes the same figures for each large utility. Three groups were read, with expectations written down first.</p>"
            f"<p><b>Illinois, one state on two grids.</b> Both grid operators serving Illinois set much higher capacity prices from 1 June 2025, and in Illinois households' supply is bought at those prices. Both utilities' household prices rose: {e(qa[0]['utility'])} by {qa[0]['change_pct']:.1f}% and {e(qa[1]['utility'])} by {qa[1]['change_pct']:.1f}%.</p>"
            f'<div class="scroll"><table><tr><th>Utility</th><th>Grid</th><th>Price, {mname(Uu["before_span"][0])} to {mname(Uu["before_span"][1])}</th><th>Price, {mname(Uu["after_span"][0])} to {mname(Uu["after_span"][1])}</th><th>Change</th></tr>{ra}</table></div>'
            f"<p><b>Utilities that own their plants.</b> In four states a utility inside PJM that owns its power plants can be set beside utilities of the same kind in the same state outside PJM. If being inside PJM were what raised the price, the PJM side would have risen more. In {above} of the {len([x for x in qb if x['difference'] is not None])} states did it rise more than two points above the other side; in two it rose about ten points less.</p>"
            f'<div class="scroll"><table><tr><th>State</th><th style="text-align:left">Inside PJM</th><th>Change</th><th style="text-align:left">Outside PJM</th><th>Change</th><th>Difference</th></tr>{rb}</table></div>'
            f"<p><b>Ohio</b>, where households' supply is bought at auction and every large utility is in PJM: the six utilities' prices rose by between {oc[0]:.1f}% and {oc[-1]:.1f}%.</p>"
            f"<p>Read together: the price moved where households' supply is bought at the grid's auction price, on either grid, and did not move with PJM membership where the utility owns its plants.</p>"
            f"<p>What was written down first, and how it came out. That both Illinois prices would rise at least 8% and Ameren's by more: {hold(XU['EA_illinois']['held'])}; both rose more than 8%, but the larger rise was Commonwealth Edison's. That in at least three of the four states the two sides would be within five points of each other: {hold(XU['EB_same_state']['held'])}; they were in {XU['EB_same_state']['within_5_points']}, and where they were not, the PJM side was the lower. "
            f"That in the second year of high PJM prices, June to September 2026 against the same months of 2025, the eight PJM states would again rise at least 1.5 points more than the others: {hold(XU['ED_june_2026']['held'])} ({Uu['qd_median_pjm']:.1f}% against {Uu['qd_median_others']:.1f}% at the median).</p>"
            f'<p class="small">Bundled service only: in a state with retail choice these are the households that buy supply through the utility. Which grid a utility is on is this page\'s own statement. Two forecasts for the years from June 2026 and June 2027 are on the record with the definition. Registered before the run: <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/electricity-utilities/README.md">definition, forecasts and result</a>. Data: <a href="/data/electricity-utilities.json">electricity-utilities.json</a>.</p>')
    G = json.load(open(os.path.join(ROOT, "data", "electricity-excess.json"), encoding="utf-8")); XG = G["expectations"]; n = lambda v: f"{v:,}"
    rg = "".join(f"<tr><td>{e(nm(x['state']))}</td><td>{x['first_twelve_months_usd_million']:+,.0f}</td><td>{x['all_months_usd_million']:+,.0f}</td><td>{x['per_household_per_month_usd']:+.2f}</td></tr>" for x in sorted(G["states"], key=lambda x: -x["all_months_usd_million"]))
    money = (f"<h2>The gap in dollars</h2><p>Put as money: from {mname(G['months'][0])} to {mname(G['months'][1])}, households in the eight PJM states paid about <b>${G['all_months_usd_billion']:.1f} billion</b> more for electricity than they would have if each state's price had moved as the median other state's did. "
             f"That is about <b>${G['per_household_per_month_usd']:.0f} a month</b> for each of {G['households_latest_month'] / 1e6:.1f} million households, {G['months_counted']} months running. In the first twelve months alone the gap was ${G['first_twelve_months_usd_billion']:.1f} billion.</p>"
             f'<div class="scroll"><table><tr><th>State</th><th>First twelve months, million dollars</th><th>All {G["months_counted"]} months, million dollars</th><th>Per household per month, dollars</th></tr>{rg}</table></div>'
             f"<p>This is an accounting of a difference from a trend, not a finding of cause. For each month, each state's price a year or two earlier (before June 2025) is carried forward by the median change of the 41 other states, and the difference from what households were actually charged is multiplied by what they used. Other things moved prices in these states too, and a different trend would give a different figure; in two of the eight states the gap is small or below zero. "
             f"Written down before the run: that the first twelve months would come to between 1.5 and 5.0 billion dollars ({hold(XG['E1_first_twelve_months_between_1_5_and_5']['held'])}: {XG['E1_first_twelve_months_between_1_5_and_5']['usd_billion']:.2f}) and that the gap would be above zero in at least six of the eight states ({hold(XG['E2_above_zero_in_six_of_eight']['held'])}: {XG['E2_above_zero_in_six_of_eight']['states_above_zero']}).</p>"
             f'<p class="small">Registered before the run: <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/electricity-excess/README.md">definition and result</a>. Data: <a href="/data/electricity-excess.json">electricity-excess.json</a>, month by month.</p>')
    title = "Household electricity prices: where the load grew and where the bill grew"
    desc = (f"From 2022 to {mname(d['latest_span'][1])}, household electricity prices rose {d['q1_median_price_change_high_growth']:.1f}% in the ten states where business electricity use grew fastest and {d['q1_median_price_change_others']:.1f}% in the others. "
            f"Across June 2025 they rose {d['q2_median_price_change_pjm']:.1f}% in eight PJM states and {d['q2_median_price_change_others']:.1f}% elsewhere. From EIA form 861M, with expectations registered first.")
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://financeratecalc.com/household-electricity-prices-and-load-growth.html">
<style>
:root{{--ink:#0e1b2c;--soft:#5b6676;--line:#cfd6e0;--bg:#eef1f6}}
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:var(--bg);line-height:1.5}}
header{{background:var(--ink);color:#fff;padding:14px 18px}}header a{{color:#fff;text-decoration:none;font-weight:700}}
main{{max-width:900px;margin:0 auto;padding:18px}}h1{{font-size:28px;line-height:1.2;margin:8px 0 8px}}h2{{font-size:19px;margin:26px 0 6px}}p{{max-width:70ch}}
.card{{background:#fff;border-radius:12px;padding:16px;margin:14px 0}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;margin:8px 0 14px;font-size:14px}}th,td{{padding:6px 14px 6px 0;border-bottom:1px solid var(--line);text-align:right;vertical-align:bottom}}th:first-child,td:first-child{{text-align:left}}
.small{{font-size:12.5px;color:var(--soft)}}a{{color:#1d4f9c}}details summary{{cursor:pointer}}@media (max-width:720px){{h1{{font-size:23px}}}}
</style></head><body>
<header><a href="/">FinanceRateCalc</a></header>
<main>
<h1>Household electricity prices: where the load grew and where the bill grew</h1>
<p>Data centers are counted among business customers in the government's electricity statistics. If their demand is what raises household bills, the states where businesses' electricity use grew fastest should be the states where households' price rose most. The Energy Information Administration publishes both, by state and month. This page sets them side by side for the 48 contiguous states and the District of Columbia, from {mname(d["base_span"][0])[-4:]} to the twelve months ending {mname(d["latest_span"][1])}.</p>
<p><b>They are not the same states.</b> In the ten states where electricity sold to businesses grew most, the household price rose by {d["q1_median_price_change_high_growth"]:.1f}% at the median; in the other {len(rows) - 10} it rose by {d["q1_median_price_change_others"]:.1f}%. Across all {len(rows)}, the rank correlation between the two is {d["q1_rank_correlation"]:+.2f}: if anything, prices rose less where business use grew more. Some of the largest household increases are in states where business use did not grow at all: {flat_txt}.</p>
<div class="card">{scatter(rows)}<p class="small" style="margin:6px 0 0">Each dot is a state. Change from calendar 2022 to the twelve months ending {mname(d["latest_span"][1])}. Hold the pointer on a dot for the figures.</p></div>
<h2>Where the bill did move: one grid, one date</h2>
<p>Eight of those states lie wholly or mostly inside PJM, the grid operator whose price for standby capacity rose steeply for the year that began in June 2025; PJM has said that nearly all of the growth in its demand forecast comes from data centers. Comparing the twelve months from {mname(d["q2_after_span"][0])} with the twelve before, the household price rose by {d["q2_median_price_change_pjm"]:.1f}% at the median in those eight and by {d["q2_median_price_change_others"]:.1f}% in the other {len(q2) - 8} states.</p>
<div class="scroll"><table><tr><th>PJM state</th><th>Household price, {mname(d["q2_after_span"][0])} to {mname(d["q2_after_span"][1])} against the year before</th></tr>{r2}</table></div>
<p>Read together: the price moved with the grid a state belongs to, not with how much its own businesses' use grew. A state can carry the cost of demand that was built somewhere else on the same grid. The next section narrows that.</p>
{money}
{util}
<h2>What was written down first</h2>
<p>Three expectations were committed before the file was fetched. That the ten high-growth states would not be more than two points above the rest: {hold(X["E1_high_growth_not_higher"]["held"])} (difference {X["E1_high_growth_not_higher"]["difference"]:+.2f}). That the rank correlation would be below +0.25: {hold(X["E2_rank_correlation_below_0_25"]["held"])} ({X["E2_rank_correlation_below_0_25"]["rho"]:+.2f}). That the PJM states would rise at least three points more than the others across June 2025: {hold(X["E3_pjm_at_least_3_points_higher"]["held"])} (difference {X["E3_pjm_at_least_3_points_higher"]["difference"]:+.2f}).</p>
<details><summary>All {len(rows)} states</summary><div class="scroll"><table><tr><th>State (* inside PJM)</th><th>Electricity sold to businesses</th><th>Household price 2022, cents per kWh</th><th>Household price, latest twelve months</th><th>Change</th></tr>{r1}</table></div></details>
<h2>What this page cannot tell you</h2>
<ul><li>A cause. States differ in fuel, weather, storm and wildfire costs and in how utilities recover them. The PJM comparison is eight states against {len(q2) - 8}, across one date.</li>
<li>That growth in business electricity use is data centers. It is the sector they are mostly counted in; some are billed as industrial, and businesses' use rises for other reasons.</li>
<li>Anything about one utility or one bill. A state average hides differences between utilities, and the PJM list is this page's own: states partly inside PJM are counted with the others.</li></ul>
<p class="small">Source: U.S. Energy Information Administration, form EIA-861M, monthly sales and revenue by state and sector (<a href="{e(d["source"]["url"])}">sales_revenue.xlsx</a>, sha256 {d["source"]["sha256"][:12]}…). Household price is residential revenue divided by residential sales over twelve months. Alaska and Hawaii are left out as separate grids. The measure and the expectations were <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/electricity-load-growth/README.md">registered before the file was fetched</a>. Data: <a href="/data/electricity-load-growth.json">electricity-load-growth.json</a>. This page loads no analytics. Data CC BY 4.0. No utility, grid operator or data center company funds this work.</p>
</main></body></html>
'''


def main():
    h = __import__("reading_receipts").add(M.inject(page()), "household-electricity-prices-and-load-growth.html")
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h
        print("electricity load page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__":
    main()
