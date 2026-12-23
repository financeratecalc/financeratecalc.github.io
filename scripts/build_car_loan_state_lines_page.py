#!/usr/bin/env python3
"""car-loan-rates-where-they-stop-by-state.html: for each state, where its filed used-car loans stop.

Built from data/auto-state-ceilings.json (registered reading). One strip per state: the share of the state's loans in each
quarter-point rate bin (one hue, logarithmic), with a tick at the state's upper line, the highest exact rate that by itself
holds at least 0.5% of the state's loans. States are ordered by that line, then by name. The text counts the states whose
upper line is the most common one and lists the others with their lines; every figure is taken from the file. The registered
expectation about Arkansas is reported as it came out, with the legal text it rested on and the reason the files cannot show
whether any loan is outside a limit. No figure for a lender. --check compares the page with what this script would write.
"""
import html, json, os, re, sys
from collections import Counter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "car-loan-rates-where-they-stop-by-state.html")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
NAMES = {"AL": "Alabama", "AR": "Arkansas", "AZ": "Arizona", "CA": "California", "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware", "FL": "Florida", "GA": "Georgia", "IA": "Iowa", "IL": "Illinois", "IN": "Indiana",
         "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana", "MA": "Massachusetts", "MD": "Maryland", "MI": "Michigan", "MN": "Minnesota", "MO": "Missouri", "MS": "Mississippi", "NC": "North Carolina", "NE": "Nebraska",
         "NJ": "New Jersey", "NM": "New Mexico", "NV": "Nevada", "NY": "New York", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania", "SC": "South Carolina", "TN": "Tennessee", "TX": "Texas", "UT": "Utah",
         "VA": "Virginia", "WA": "Washington", "WI": "Wisconsin", "WV": "West Virginia", "ID": "Idaho", "ME": "Maine", "MT": "Montana", "ND": "North Dakota", "NH": "New Hampshire", "RI": "Rhode Island", "SD": "South Dakota",
         "VT": "Vermont", "WY": "Wyoming", "HI": "Hawaii", "AK": "Alaska", "DC": "District of Columbia"}

JS = r'''
var S = __DATA__, $ = function (i) { return document.getElementById(i); }, cv = $("strips"), tip = $("tip"), L = { l: 118, r: 14, t: 8, b: 30 }, cw = 5, rh = 15;
function shade(t) { var c0 = [232, 238, 247], c1 = [63, 111, 181], c2 = [14, 27, 44], a = t < 0.5 ? c0 : c1, b = t < 0.5 ? c1 : c2, u = t < 0.5 ? t * 2 : (t - 0.5) * 2; return "rgb(" + [0, 1, 2].map(function (i) { return Math.round(a[i] + (b[i] - a[i]) * u); }).join(",") + ")"; }
function draw() {
  var wrap = cv.parentNode.clientWidth - 28; cw = Math.max(3, Math.min(6, Math.floor((wrap - L.l - L.r) / (S.bins + 1))));
  var W = L.l + cw * (S.bins + 1) + L.r, H = L.t + rh * S.rows.length + L.b, d = window.devicePixelRatio || 1; cv.width = W * d; cv.height = H * d; cv.style.width = W + "px"; cv.style.height = H + "px";
  var g = cv.getContext("2d"); g.setTransform(d, 0, 0, d, 0, 0); g.fillStyle = "#fff"; g.fillRect(0, 0, W, H); g.font = "12px system-ui,sans-serif"; g.textBaseline = "middle";
  S.rows.forEach(function (r, i) { var y = L.t + i * rh, mx = 0; r.b.forEach(function (x) { if (x[1] > mx) mx = x[1]; });
    g.fillStyle = "#0e1b2c"; g.textAlign = "right"; g.fillText(r.name, L.l - 8, y + rh / 2);
    r.b.forEach(function (x) { g.fillStyle = shade(Math.log(1 + x[1]) / Math.log(1 + mx)); g.fillRect(L.l + x[0] * cw, y + 1, cw, rh - 2); });
    var lx = L.l + Math.ceil(r.line / S.step - 1e-9) * cw + cw; g.fillStyle = "#c2341c"; g.fillRect(lx, y, 2, rh); });
  g.fillStyle = "#5b6676"; g.textAlign = "center"; g.textBaseline = "top";
  for (var p = 0; p <= 36; p += 4) { var x = L.l + (p / S.step + 0.5) * cw; g.fillText(p + "%", x, L.t + rh * S.rows.length + 6); }
}
cv.addEventListener("mousemove", function (e) { var r = cv.getBoundingClientRect(), i = Math.floor((e.clientY - r.top - L.t) / rh), b = Math.floor((e.clientX - r.left - L.l) / cw);
  if (i < 0 || i >= S.rows.length || b < 0 || b > S.bins) { tip.style.display = "none"; return; } var row = S.rows[i], c = 0; row.b.forEach(function (x) { if (x[0] === b) c = x[1]; });
  tip.textContent = row.name + ", rate " + (b === 0 ? "0%" : "over " + ((b - 1) * S.step).toFixed(2) + "% up to " + (b * S.step).toFixed(2) + "%") + ": " + c.toLocaleString("en-US") + (c === 1 ? " loan" : " loans") + " of " + row.n.toLocaleString("en-US");
  tip.style.display = "block"; tip.style.left = Math.min(r.width - 250, Math.max(0, e.clientX - r.left + 12)) + "px"; tip.style.top = (e.clientY - r.top + 30) + "px"; });
cv.addEventListener("mouseleave", function () { tip.style.display = "none"; }); window.addEventListener("resize", draw); draw();
'''


def page():
    d = json.load(open(os.path.join(ROOT, "data", "auto-state-ceilings.json"), encoding="utf-8")); n = lambda v: f"{v:,}"; e = html.escape
    m = re.search(r"(\d{4})-(\d{2})", d["window"]); since = f"{MONTHS[int(m.group(2)) - 1]} {m.group(1)}"
    st = d["states"]; order = sorted(st, key=lambda k: (st[k]["upper_line"], NAMES.get(k, k)))
    lines = Counter(v["upper_line"] for v in st.values()); top_line, top_n = max(lines.items(), key=lambda t: (t[1], t[0]))
    at_top = [k for k in order if st[k]["upper_line"] == top_line]; none_above = sum(1 for k in at_top if st[k]["share_above_upper_line"] == 0)
    lower = [k for k in order if st[k]["upper_line"] < top_line]
    lower_txt = "; ".join(f"{NAMES.get(k, k)} {st[k]['upper_line']:.2f}%" for k in lower)
    hi_all = max(v["highest_rate"] for v in st.values()); ex = d["expectation"]
    rows = "".join(f"<tr><td>{e(NAMES.get(k, k))}</td><td>{n(st[k]['loans'])}</td><td>{st[k]['upper_line']:.2f}%</td><td>{n(st[k]['loans_at_upper_line'])}</td><td>{st[k]['share_above_upper_line'] * 100:.2f}%</td>"
                   f"<td>{st[k]['rate_99_percent_at_or_below']:.2f}%</td><td>{st[k]['highest_rate']:.2f}%</td></tr>" for k in order)
    data = {"bins": d["rate_bins"], "step": d["rate_step"], "rows": [{"name": NAMES.get(k, k), "n": st[k]["loans"], "line": st[k]["upper_line"], "b": st[k]["bins"]} for k in order]}
    ar = (f"<h2>Arkansas, and an expectation that did not hold</h2><p>Before this reading was run it was written down that no used-car loan to an Arkansas borrower would carry more than 17%, because the state's constitution says the rate on loans and contracts "
          f"&ldquo;shall not exceed seventeen percent (17%) per annum&rdquo; (Amendment 89, section 3). The files hold {n(ex['arkansas_loans'])} used-car loans to Arkansas borrowers; {n(ex['arkansas_loans_above_17'])} of them carry more than 17%, up to {ex['arkansas_highest_rate']:.2f}%. "
          f"The expectation {'held' if ex['held'] else 'did not hold'}.</p><p><b>This is not a finding that any loan is outside the law.</b> Federal law lets a bank based in another state lend at the rates its own state allows, the files do not say which rule a loan was written under, and reading a constitution is not this page's work. What the files show is narrower: among the loans sold into these securities, the rates on Arkansas loans do not stop at 17%.</p>") if ex["arkansas_loans"] else ""
    L = json.load(open(os.path.join(ROOT, "data", "auto-state-statutes.json"), encoding="utf-8")); A = json.load(open(os.path.join(ROOT, "data", "auto-addon-tables.json"), encoding="utf-8"))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import auto_addon_tables as AT
    usd = lambda v: f"${v:.0f}" if float(v).is_integer() else f"${v:.2f}"
    same, conv, diff, lrows = [], [], [], ""
    for x in L["statutes"]:
        k = x["state"]
        if k not in st: continue
        line = st[k]["upper_line"]; verdict = "No"
        if x["kind"] == "apr" and abs(line - x["annual_rate"]) < 0.011: verdict = "Yes"; same.append(k)
        elif x["kind"] == "addon":
            hit = [(a, t) for a in x["add_on_per_100_per_year"] for t in (48, 60, 66, 72, 75) if abs(AT.predicted(a, t) - line) < 0.011]
            if hit: verdict = f"Yes, as {usd(hit[-1][0])} per $100 a year over {hit[-1][1]} months"; conv.append(k)
        if verdict == "No": diff.append(k)
        note = f' <span class="small">({e(x["limits_of_this_reading"])})</span>' if x["limits_of_this_reading"] else ""
        lrows += f"<tr><td>{e(NAMES[k])}</td><td>{line:.2f}%</td><td style=\"text-align:left\">{e(x['as_read'])}. <span class=\"small\">{e(x['citation'])}</span>{note}</td><td style=\"text-align:left\">{verdict}</td></tr>"
    nm = lambda ks: ", ".join(NAMES[k] for k in ks)
    law = (f"<h2>The lines against the statute books</h2><p>For {len(same) + len(conv) + len(diff)} states the state's own text on car finance charges was read on {L['read_on']} and set beside the line in the files. "
           f"In {len(same)} of them ({nm(same)}) the line is the statute's number to the hundredth of a point. In {len(conv)} ({nm(conv)}) the statute gives dollars per $100 a year, and the line is that figure turned into an annual rate. "
           f"In {len(diff)} ({nm(diff)}) the line is not the figure read.</p>"
           f'<div class="scroll"><table><tr><th>State</th><th>Upper line in the files</th><th style="text-align:left">The statute, as read</th><th style="text-align:left">Same number?</th></tr>{lrows}</table></div>'
           f'<p class="small">This is a reading record (<a href="/data/auto-state-statutes.json">auto-state-statutes.json</a>, which lists where each text was read), not legal advice. Statutes offer alternative ceilings, banks may lend under their home state\'s law, and texts change. A line that equals a statute\'s number does not show that every loan was written under that statute.</p>')
    G = {(g["state"], g["add_on"], g["term"]): g for g in A["groups"]}; arows = ""
    for x in L["statutes"]:
        if x["kind"] != "addon" or x["state"] not in ("TX", "FL"): continue
        for a in x["add_on_per_100_per_year"]:
            for t in (60, 72):
                g = G.get((x["state"], a, t))
                if g: arows += f"<tr><td>{e(NAMES[x['state']])}</td><td>{usd(a)}</td><td>{t} months</td><td>{g['predicted_rate']:.2f}%</td><td>{g['upper_line']:.2f}%</td><td>{n(g['loans_within_0_01_of_predicted'])}</td><td>{n(g['loans'])}</td><td>{g['share_above_predicted'] * 100:.1f}%</td></tr>"
    ec = A["expectation"]["cells"]
    addon = (f"<h2>A table from the statute book, found in the files</h2><p>Texas and Florida do not state a percentage. They state dollars of finance charge per $100 per year, by the age of the car. Turn that into an annual rate and the answer depends on the length of the loan: "
             f"{usd(ec[0]['add_on'])} per $100 is {ec[0]['predicted_rate']:.2f}% over {ec[0]['term']} months and {ec[1]['predicted_rate']:.2f}% over {ec[1]['term']}. Before the files were read again it was written down that the loans on older cars in both states would pile up on exactly those figures, term by term. "
             f"The expectation {'held' if A['expectation']['held'] else 'did not hold'} in " + ("all " if A["expectation"]["held"] else f"{sum(1 for c in ec if c['held'])} of ") + f"{len(ec)} groups tested.</p>"
             f'<div class="scroll"><table><tr><th>State</th><th>Add-on per $100 a year</th><th>Loan length</th><th>That add-on as an annual rate</th><th>Upper line in the files</th><th>Loans at that rate</th><th>Loans in the group</th><th>Share above it</th></tr>{arows}</table></div>'
             f'<p class="small">Age classes follow the statutes approximately (year of the loan minus model year). Where a group\'s line is not the converted figure, the table shows it as it is. Registered before the run: <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-addon-tables/README.md">definition and result</a>. Data: <a href="/data/auto-addon-tables.json">auto-addon-tables.json</a>.</p>')
    V = json.load(open(os.path.join(ROOT, "data", "auto-line-ltv.json"), encoding="utf-8")); vx = V["expectation"]
    vrows = "".join(f"<tr><td>{e(NAMES[x['state']])}</td><td>{x['line']:.2f}%</td><td>{x['share_at_line'] * 100:.1f}%</td><td>{x['median_ltv_at_line']:.1f}%</td><td>{x['median_ltv_2_points_below']:.1f}%</td><td>{x['median_ltv_at_line'] - x['median_ltv_2_points_below']:+.1f}</td></tr>"
                    for x in sorted(V["at_the_line"], key=lambda x: (x["line"], NAMES[x["state"]])) if x["median_ltv_at_line"] is not None and x["median_ltv_2_points_below"] is not None)
    up = [x for x in V["at_the_line"] if x["median_ltv_at_line"] is not None and x["median_ltv_2_points_below"] is not None and x["median_ltv_at_line"] - x["median_ltv_2_points_below"] >= 2]
    flat = [x for x in V["at_the_line"] if x["median_ltv_at_line"] is not None and x["median_ltv_2_points_below"] is not None and x["median_ltv_at_line"] - x["median_ltv_2_points_below"] < 2]
    ltv = (f"<h2>Where the line is low, is more lent against the same car?</h2><p>A lower rate line does not have to mean cheaper credit. A study of other data (Melzer and Schroeder, 2015) found that where a ceiling binds, the risk is priced through the sale instead, so the loan is larger against the same car. "
           f"That was tested here before looking: {n(V['loans_low_line'])} used-car loans in the eight states whose line equals their statute, against {n(V['loans_comparison'])} in the {len(at_top)} states whose line is {top_line:.2f}%, borrowers of the same credit score compared with each other. "
           f"It was written down first that the loan-to-value gap would be above zero for scores of 500 to 619 and at least one point larger than for scores of 700 and up. The expectation {'held' if vx['held'] else 'did not hold'}: {vx['low_score_gap']:+.2f} points for low scores, {vx['high_score_gap']:+.2f} for high. The gap is small.</p>"
           f"<p>Inside the eight states, among borrowers scoring 500 to 619: in {len(up)} of them ({', '.join(NAMES[x['state']] for x in sorted(up, key=lambda x: NAMES[x['state']]))}) the loans sitting on the line are at least two points larger against the car than loans two or more points below it; in {len(flat)} ({', '.join(NAMES[x['state']] for x in sorted(flat, key=lambda x: NAMES[x['state']]))}) they are not.</p>"
           f'<div class="scroll"><table><tr><th>State</th><th>Line</th><th>Share of low-score loans on the line</th><th>Median loan-to-value on the line</th><th>Median, 2 points or more below</th><th>Difference</th></tr>{vrows}</table></div>'
           f'<p class="small">Loan-to-value is the loan divided by the vehicle value each issuer files. A gap between groups of states is not the effect of a law: states differ in cars, prices, lenders and borrowers, and loans on the line go to riskier borrowers within a score band. Registered before the run: <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-line-ltv/README.md">definition and result</a>. Data: <a href="/data/auto-line-ltv.json">auto-line-ltv.json</a>.</p>')
    G2 = json.load(open(os.path.join(ROOT, "data", "auto-age-step.json"), encoding="utf-8")); X = G2["expectations"]; ST = {(x["group"], x["from_age"]): x for x in G2["steps"]}
    BA = {(x["group"], x["age"]): x for x in G2["by_age"]}; hold = lambda v: "held" if v else "did not hold"
    grows = "".join(f"<tr><td>{e(NAMES[g])}</td><td>{a} to {a + 1}</td><td>{'yes' if a in (2, 4) else 'no'}</td><td>{ST[(g, a)]['rate_step']:+.2f}</td><td>{ST[(g, a)]['rate_step_comparison']:+.2f}</td><td><b>{ST[(g, a)]['rate_step_against_comparison']:+.2f}</b></td><td>{ST[(g, a)]['ltv_step_against_comparison']:+.2f}</td></tr>"
                    for g in ("TX", "FL") for a in (1, 2, 3, 4, 5) if (g, a) in ST)
    e1 = X["E1_rate"]["cells"]; e2 = X["E2_placebo"]["cells"]; e3 = X["E3_loan_size"]
    step = (f"<h2>One model year older</h2><p>In Texas and Florida the statute's ceiling depends on the age of the car, with class changes when a car passes two model years and four. So inside one state, with the same lenders in the same months, a car one year older falls under a higher ceiling. "
            f"For borrowers scoring 500 to 619 ({n(G2['loans'])} loans), each year-to-year change in the median rate was set against the same change in the {len(at_top)} states whose line is {top_line:.2f}%.</p>"
            f"<p>Among those borrowers the median rate on a two-year-old used car is {BA[('FL', 2)]['median_rate']:.2f}% in Florida and {BA[('TX', 2)]['median_rate']:.2f}% in Texas, against {BA[('comparison', 2)]['median_rate']:.2f}% in the comparison states. On a three-year-old car it is {BA[('FL', 3)]['median_rate']:.2f}% and {BA[('TX', 3)]['median_rate']:.2f}%, against {BA[('comparison', 3)]['median_rate']:.2f}%.</p>"
            f'<div class="scroll"><table><tr><th>State</th><th>Age of car, years</th><th>Statute class changes?</th><th>Change in median rate</th><th>Same change, comparison states</th><th>Against comparison</th><th>Loan-to-value, against comparison</th></tr>{grows}</table></div>'
            f"<p>Three expectations were written down before the run. The first, a step of at least 0.75 points against comparison at each of three class changes, {hold(X['E1_rate']['held'])}: " + "; ".join(f"{NAMES[c['group']]} {c['from_age']} to {c['from_age'] + 1}: {c['rate_step_against_comparison']:+.2f} ({hold(c['held'])})" for c in e1) +
            f". The second, no step where the class does not change (within half a point), {hold(X['E2_placebo']['held'])}: " + "; ".join(f"{NAMES[c['group']]} {c['from_age']} to {c['from_age'] + 1}: {c['rate_step_against_comparison']:+.2f}" for c in e2) +
            f". The third, that the loan would shrink against the car where the ceiling loosens most (Florida, two to three years), {hold(e3['held'])}: {e3['ltv_step_against_comparison']:+.2f} points, the opposite direction.</p>"
            f'<p class="small">The Texas step at two to three years was not among the expectations and is reported as found. The comparison states have steps of their own at three to four and four to five years, which is why each change is set against them. Registered before the run: <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-age-step/README.md">definition and result</a>. Data: <a href="/data/auto-age-step.json">auto-age-step.json</a>.</p>')
    title = "Where car loan rates stop, state by state"
    desc = (f"In {none_above} of {len(st)} states read, no filed used-car loan carries more than {top_line:.2f}%. In {len(lower)} states the loans pile up on a lower line. "
            f"From {n(d['loans'])} loans in SEC filings; where loans stop, not what any state's law says.")
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://financeratecalc.com/car-loan-rates-where-they-stop-by-state.html">
<style>
:root{{--ink:#0e1b2c;--soft:#5b6676;--line:#cfd6e0;--hot:#c2341c;--bg:#eef1f6}}
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:var(--bg);line-height:1.5}}
header{{background:var(--ink);color:#fff;padding:14px 18px}}header a{{color:#fff;text-decoration:none;font-weight:700}}
main{{max-width:980px;margin:0 auto;padding:18px}}h1{{font-size:28px;line-height:1.2;margin:8px 0 8px}}h2{{font-size:19px;margin:26px 0 6px}}p{{max-width:70ch}}
.card{{background:#fff;border-radius:12px;padding:14px;position:relative;overflow-x:auto;margin:14px 0}}canvas{{display:block}}
#tip{{position:absolute;display:none;background:var(--ink);color:#fff;font-size:12.5px;padding:6px 9px;border-radius:7px;pointer-events:none;max-width:250px;z-index:2}}
.key{{display:flex;align-items:center;gap:8px;font-size:12.5px;color:var(--soft);margin-top:8px;flex-wrap:wrap}}.key i{{display:inline-block;width:120px;height:10px;border-radius:3px;background:linear-gradient(90deg,#e8eef7,#3f6fb5,#0e1b2c)}}.key b{{display:inline-block;width:3px;height:14px;background:var(--hot)}}
.scroll{{overflow-x:auto}}table{{border-collapse:collapse;margin:8px 0 14px;font-size:14px}}th,td{{padding:6px 14px 6px 0;border-bottom:1px solid var(--line);text-align:right;vertical-align:bottom}}th:first-child,td:first-child{{text-align:left}}
.small{{font-size:12.5px;color:var(--soft)}}a{{color:#1d4f9c}}@media (max-width:720px){{h1{{font-size:23px}}}}
</style></head><body>
<header><a href="/">FinanceRateCalc</a></header>
<main>
<h1>Where car loan rates stop, state by state</h1>
<p>Each strip below is one state: its used-car loans laid out by rate, darker where there are more. The red tick is the state's upper line, the highest exact rate that by itself holds at least one loan in two hundred. {n(d["loans"])} used-car loans written since {since}, from the loan files lenders give the SEC; {len(st)} states have enough loans to show.</p>
<p>In {len(at_top)} of the {len(st)} states the upper line is the same number, <b>{top_line:.2f}%</b>, and in {none_above} of them not one loan lies above it. No loan in any state shown carries more than {hi_all:.2f}%. In the other {len(lower)} states the loans pile up lower: {lower_txt}.</p>
<div class="card"><canvas id="strips" role="img" aria-label="One strip per state showing the share of its used-car loans at each rate, with a red tick at the state's upper line. The table below gives the same figures."></canvas><div id="tip"></div>
<div class="key"><span>fewer loans</span><i></i><span>more loans, within each state (steps are logarithmic).</span><b></b><span>upper line</span></div></div>
<h2>The figures</h2>
<div class="scroll"><table><tr><th>State</th><th>Used-car loans</th><th>Upper line</th><th>Loans at exactly that rate</th><th>Share of loans above it</th><th>99% of loans at or below</th><th>Highest rate</th></tr>{rows}</table></div>
{law}
{addon}
{step}
{ltv}
{ar}
<h2>What the strips cannot tell you</h2>
<ul><li>Why a line is where it is. Where a state's line equals the number in its statute, that is shown above; it is still the files and the statute agreeing, not proof of the rule any one loan was written under. The same line in many states at once points to lenders' own limits.</li>
<li>Whether any loan is outside a limit. See the note on Arkansas.</li>
<li>Anything about loans that banks and credit unions kept, or about states with fewer than 2,000 loans in the files.</li>
<li>What you will be offered. The state is the borrower's, as filed.</li></ul>
<p>The same car a month later, across 1 January: <a href="/car-loan-new-year.html">the New Year's Day step</a>.</p>
<p>The whole country on one grid: <a href="/car-loan-map.html">every filed car loan on one screen</a>. To take the record to a dealer: <a href="/car-loan-sheet.html">the car loan sheet</a>.</p>
<p class="small">Source: asset-level files (form ABS-EE) filed with the SEC by issuers of auto loan securities; {d["files_handled"]} of {d["files_in_definition"]} files read. The measure and the expectation were <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-state-ceilings/README.md">registered before the reading was run</a>. Data: <a href="/data/auto-state-ceilings.json">auto-state-ceilings.json</a>, sha256 {d["sha256"][:12]}…, which names every filing read. This page loads no analytics. Data CC BY 4.0. No lender funds this work.</p>
</main>
<script>{JS.replace("__DATA__", json.dumps(data, separators=(",", ":")))}</script></body></html>
'''

import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import car_loan_meta as M


def main():
    h = __import__("reading_receipts").add(M.inject(page()), "car-loan-rates-where-they-stop-by-state.html")
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h
        print("car loan state lines page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__":
    main()
