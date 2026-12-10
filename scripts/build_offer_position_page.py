#!/usr/bin/env python3
"""where-does-my-offer-sit.html: a written FHA offer placed among the loans one lender actually closed in 2025.

Reads data/offer-distribution-2025.json (built by scripts/offer_distribution.py from the CFPB HMDA file). The page loads
that file in the reader's browser; nothing the reader types leaves the page. Every number printed in the page text is
taken from the data file here. The position function is kept in one place (JS below) and tested by
scripts/check_offer_position.mjs.   --check compares the written page with a fresh build.
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "where-does-my-offer-sit.html"); DATA = os.path.join(ROOT, "data", "offer-distribution-2025.json")
JS = r'''// offer-position:begin
function offerPosition(cell, value) {
  // cell: {n, percentiles:{"5":..,"95":..}}; returns the bracket of percentiles the value falls in. No interpolation.
  if (!cell || !isFinite(value)) return null;
  var ps = Object.keys(cell.percentiles).map(Number).sort(function (a, b) { return a - b; }), lo = null, hi = null;
  for (var i = 0; i < ps.length; i++) { if (cell.percentiles[ps[i]] < value) lo = ps[i]; }      // strictly below the value
  for (var j = ps.length - 1; j >= 0; j--) { if (cell.percentiles[ps[j]] >= value) hi = ps[j]; }  // at or above the value
  return { n: cell.n, below_at_least: lo === null ? 0 : lo, at_or_below_at_most: hi === null ? 100 : hi, median: cell.percentiles["50"], p25: cell.percentiles["25"], p75: cell.percentiles["75"] };
}
function positionSentence(p, what, who, unit) {
  if (!p) return "Not enough reported loans for this figure.";
  var f = function (v) { return unit === "usd" ? "$" + Math.round(v).toLocaleString("en-US") : (Math.round(v * 100) / 100).toFixed(2) + (unit === "pp" ? " points" : "%"); };
  var below = p.below_at_least === 0 ? "Fewer than 5%" : "At least " + p.below_at_least + "%";
  var above = p.at_or_below_at_most === 100 ? "fewer than 5%" : "at least " + (100 - p.at_or_below_at_most) + "%";
  return "Your " + what + ": " + below.toLowerCase().replace(/^./, function (m) { return m.toUpperCase(); }) + " of " + who + " carried a lower figure, and " + above + " carried the same or a higher one (" + p.n.toLocaleString("en-US") + " loans). Half of them were at or below " + f(p.median) + "; a quarter at or below " + f(p.p25) + "; three quarters at or below " + f(p.p75) + ".";
}
function offerLetter(x) {
  // x: lender, purpose, orig, origPos, spread, spreadPos, aporWeek, url. A paragraph is written only for a figure that at least half of
  // the lender's loans came in under; if neither does, no letter is written. States the record; asks a question; judges nothing.
  var usd = function (v) { return "$" + Math.round(v).toLocaleString("en-US"); }, pts = function (v) { return (Math.round(v * 100) / 100).toFixed(2); };
  var paras = [], asks = [];
  if (x.origPos && x.origPos.below_at_least >= 50) {
    paras.push("My Loan Estimate shows origination charges of " + usd(x.orig) + ". In the loans " + x.lender + " reported under the Home Mortgage Disclosure Act for 2025, half of its FHA " + x.purpose + " borrowers paid origination charges of " + usd(x.origPos.median) + " or less, and three quarters paid " + usd(x.origPos.p75) + " or less (" + x.origPos.n.toLocaleString("en-US") + " loans).");
    asks.push("which of the charges in section A can be reduced");
  }
  if (x.spreadPos && x.spreadPos.below_at_least >= 50) {
    paras.push("The APR on my estimate is " + pts(x.spread) + " percentage points above the FFIEC average prime offer rate" + (x.aporWeek ? " for the week of " + x.aporWeek : "") + ". Half of the FHA " + x.purpose + " loans " + x.lender + " closed in 2025 were " + pts(x.spreadPos.median) + " points or less above that rate, and three quarters were " + pts(x.spreadPos.p75) + " points or less above it (" + x.spreadPos.n.toLocaleString("en-US") + " loans).");
    asks.push("whether the rate can be improved");
  }
  if (!paras.length) return null;
  return "Subject: Request to review the terms on my Loan Estimate\n\nHello,\n\nI have a Loan Estimate from " + x.lender + " for an FHA " + x.purpose + " loan.\n\n" + paras.join("\n\n") +
    "\n\nI understand that these figures do not take account of credit score, down payment or points, and that my loan may differ from the typical one. I would be grateful if you could tell me " + asks.join(" and ") + ", or what explains the difference.\n\nThe figures come from the public federal record and can be checked here: " + x.url + "\n\nThank you,\n";
}
function aporLookup(table, date, term) {
  // table: data/ffiec-apor-fixed.json. The latest week on or before the date; nothing more than 13 days past the last week.
  if (!table || !/^\d{4}-\d{2}-\d{2}$/.test(date || "") || !term) return null;
  var ks = Object.keys(table.weeks).filter(function (k) { return k <= date; }).sort();
  if (!ks.length || (Date.parse(date) - Date.parse(table.last_week)) / 864e5 > 13) return null;
  var w = ks[ks.length - 1], v = table.weeks[w][String(term)];
  return v == null ? null : { week: w, rate_pct: v };
}
// offer-position:end'''
PAGE_JS = r'''
var D = null, byKey = {}, APOR = null;
function $(i) { return document.getElementById(i); }
function label(L) { return (L.name || "Lender") + " (" + L.lei + ")"; }
function show() {
  if (!D) return;
  var L = byKey[$("lender").value.trim().toLowerCase()], purpose = $("purpose").value, out = [];
  var orig = parseFloat($("orig").value), amount = parseFloat($("amount").value), apr = parseFloat($("apr").value), apor = parseFloat($("apor").value), spreadIn = parseFloat($("spread").value);
  var found = aporLookup(APOR, $("lock").value, parseInt($("term").value, 10));
  $("aporNote").textContent = found ? "FFIEC average prime offer rate for the week of " + found.week + ", " + $("term").value + "-year fixed: " + found.rate_pct.toFixed(2) + "% (used unless you enter one below)." : ($("lock").value ? "No FFIEC rate for that date and term in the table; enter it below." : "");
  if (!isFinite(apor) && found) apor = found.rate_pct;
  var spread = isFinite(spreadIn) ? spreadIn : (isFinite(apr) && isFinite(apor) ? apr - apor : NaN);
  var groups = [["all FHA " + purpose + " loans in the 2025 record", D.national[purpose]]];
  if (L) groups.unshift([label(L) + "'s 2025 FHA " + purpose + " loans", L.cells[purpose]]);
  else if ($("lender").value.trim()) out.push("<p class=small>No lender with that name has at least " + D.min_values_per_cell + " reported loans in this cell. Pick one from the list.</p>");
  groups.forEach(function (g) {
    var c = g[1] || {}, rows = [];
    if (isFinite(spread)) rows.push(positionSentence(offerPosition(c.rate_spread_pp, spread), "rate spread of " + spread.toFixed(2) + " points", g[0], "pp"));
    if (isFinite(orig)) rows.push(positionSentence(offerPosition(c.origination_charges_usd, orig), "origination charge of $" + Math.round(orig).toLocaleString("en-US"), g[0], "usd"));
    if (isFinite(orig) && isFinite(amount) && amount > 0) rows.push(positionSentence(offerPosition(c.origination_pct, orig / amount * 100), "origination charge of " + (orig / amount * 100).toFixed(2) + "% of the loan", g[0], "pct"));
    if (rows.length) out.push("<h3>" + g[0].replace(/^./, function (m) { return m.toUpperCase(); }) + "</h3><ul><li>" + rows.join("</li><li>") + "</li></ul>");
  });
  var letter = null;
  if (L && L.cells[purpose]) {
    var qs = new URLSearchParams({ lei: L.lei, purpose: purpose }); if (isFinite(orig)) qs.set("orig", orig); if (isFinite(spread)) qs.set("spread", Math.round(spread * 1000) / 1000);
    letter = offerLetter({ lender: L.name || "your company", purpose: purpose, orig: orig, origPos: isFinite(orig) ? offerPosition(L.cells[purpose].origination_charges_usd, orig) : null, spread: spread,
      spreadPos: isFinite(spread) ? offerPosition(L.cells[purpose].rate_spread_pp, spread) : null, aporWeek: found && !isFinite(parseFloat($("apor").value)) && !isFinite(spreadIn) ? found.week : null, url: "https://financeratecalc.com/where-does-my-offer-sit.html?" + qs.toString() });
  }
  $("letterBox").style.display = letter ? "block" : "none"; if (letter) $("letter").value = letter;
  $("out").innerHTML = out.join("") || "<p class=small>Enter an origination charge, or an APR with the average prime offer rate, to see a position.</p>";
}
fetch("/data/ffiec-apor-fixed.json").then(function (r) { return r.json(); }).then(function (t) { APOR = t; show(); }).catch(function () {});
fetch("/data/offer-distribution-2025.json").then(function (r) { return r.json(); }).then(function (d) {
  D = d; var dl = $("lenders");
  d.lenders.forEach(function (L) { var o = document.createElement("option"); o.value = label(L); dl.appendChild(o); byKey[label(L).toLowerCase()] = L; byKey[L.lei.toLowerCase()] = L; });
  var q = new URLSearchParams(location.search);
  ["purpose", "orig", "amount", "apr", "apor", "spread", "lock", "term"].forEach(function (k) { if (q.get(k)) $(k).value = q.get(k); });
  if (q.get("lei") && byKey[q.get("lei").toLowerCase()]) $("lender").value = label(byKey[q.get("lei").toLowerCase()]);
  show();
}).catch(function () { $("out").innerHTML = "<p class=small>The data file could not be loaded.</p>"; });
["lender", "purpose", "orig", "amount", "apr", "apor", "spread", "lock", "term"].forEach(function (k) { $(k).addEventListener("input", show); $(k).addEventListener("change", show); });
// Examples typed into the empty boxes, so a reader sees what goes where. A box the reader has touched is left alone.
var EX = { lender: ["Rocket Mortgage", "start typing a lender's name"], orig: ["2400", "5950"], amount: ["285000", "340000"], apr: ["6.85", "7.10"], apor: ["6.30", "6.45"], spread: ["0.55"] };
function typeExamples() {
  var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  Object.keys(EX).forEach(function (k, idx) {
    var el = $(k), list = EX[k], i = 0, n = 0, dir = 1, touched = false;
    el.addEventListener("focus", function () { touched = true; el.placeholder = "e.g. " + list[0]; });
    if (still) { el.placeholder = list[0]; setInterval(function () { if (touched) return; i = (i + 1) % (list.length + 1); el.placeholder = i < list.length ? list[i] : ""; }, 2600); return; }
    function tick() {
      if (touched) return;
      var w = list[i]; n += dir; el.placeholder = w.slice(0, n);
      var wait = dir > 0 ? 90 : 40;
      if (n >= w.length) { dir = -1; wait = 1800; } else if (n <= 0) { dir = 1; i = (i + 1) % list.length; wait = 500; }
      setTimeout(tick, wait);
    }
    setTimeout(tick, 400 * idx);                                // boxes start one after another
  });
}
typeExamples();
$("copy").addEventListener("click", function () { var t = $("letter"); t.select(); try { (navigator.clipboard ? navigator.clipboard.writeText(t.value) : Promise.reject()).then(function () { $("copied").textContent = "Copied."; }, function () { document.execCommand("copy"); $("copied").textContent = "Copied."; }); } catch (e) { document.execCommand("copy"); $("copied").textContent = "Copied."; } });
'''
usd = lambda v: f"${v:,.0f}"


def page():
    d = json.load(open(DATA, encoding="utf-8"))
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}table{border-collapse:collapse;width:100%;margin:12px 0}td,th{border-bottom:1px solid rgba(255,255,255,.12);padding:7px 8px;text-align:left;font-size:14px}label{display:block;margin:10px 0 4px;font-size:14px}input,select{width:100%;max-width:520px;padding:9px;border-radius:6px;border:1px solid rgba(255,255,255,.25);background:rgba(255,255,255,.06);color:inherit;font-size:15px}input::placeholder{color:#b9b4a6;opacity:1}input::-webkit-input-placeholder{color:#b9b4a6;opacity:1}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    P = d["national"]["purchase"]; q = lambda f, p: P[f]["percentiles"][p]
    n_l = len(d["lenders"]); n_loans = d["rows_in_universe"]
    meds = sorted(L["cells"]["purchase"]["origination_charges_usd"]["percentiles"]["50"] for L in d["lenders"] if "origination_charges_usd" in L["cells"].get("purchase", {}))
    lo_med, hi_med = meds[max(0, round(0.1 * len(meds)) - 1)], meds[round(0.9 * len(meds)) - 1]
    rows = "".join(f"<tr><td>{lab}</td><td>{fmt(q(f, '25'))}</td><td>{fmt(q(f, '50'))}</td><td>{fmt(q(f, '75'))}</td><td>{P[f]['n']:,}</td></tr>" for lab, f, fmt in (
        ("Rate spread (APR minus the average prime offer rate), points", "rate_spread_pp", lambda v: f"{v:.2f}"), ("Origination charges", "origination_charges_usd", usd),
        ("Origination charges, % of the loan", "origination_pct", lambda v: f"{v:.2f}%"), ("Total loan costs", "total_loan_costs_usd", usd)))
    W = json.load(open(os.path.join(ROOT, "data", "within-lender-spread-2025.json"), encoding="utf-8")); A = W["all"]
    bn = lambda v: f"${v / 1e9:.2f} billion"
    spread_html = (f"<h2>One lender, one product, different charges</h2><p>FHA borrowers paid {bn(A['charges_usd'])} in origination charges on {A['loans']:,} loans in 2025. {bn(A['above_median_usd'])} of it is the part that lies above "
                   f"each lender's own middle charge for the same kind of loan: {A['loans_above_median']:,} loans, on average ${A['above_median_usd'] / A['loans_above_median']:,.0f} above what half of that lender's other borrowers paid. "
                   f"Above each lender's own three-quarter mark the figure is ${A['above_p75_usd'] / 1e6:,.0f} million on {A['loans_above_p75']:,} loans.</p>"
                   f"<p class=\"small\">This measures how much one lender's charges differ between its own borrowers. It is not an overcharge: origination charges include points bought to lower the rate, and loan size, credit and channel are not controlled. "
                   f"No lender-level figure is published. Definition <a href=\"/provenance/within-lender-spread/README.md\">registered before the run</a>; data: <a href=\"/data/within-lender-spread-2025.json\">within-lender-spread-2025.json</a>.</p>")
    title = "Where does my FHA offer sit among the loans this lender actually closed?"
    desc = f"Enter the origination charge and APR on a written FHA offer and see where they fall among the loans that lender closed in 2025: {n_loans:,} originated FHA loans from the federal HMDA record, {n_l} lenders. No ranking, no advice."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | FinanceRateCalc</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="https://financeratecalc.com/where-does-my-offer-sit.html">
{style}</head><body>{nav}
<main style="max-width:920px;margin:0 auto;padding:24px 18px">
<h1>{title}</h1>
<p>An advertisement states a lender's best terms. The federal record states what each borrower's loan closed at. This page takes the figures on your written offer and shows where they fall among the FHA loans that same lender closed in 2025: {n_loans:,} originated loans, {n_l} lenders. What you type stays in your browser.</p>
<label for="lender">Lender (start typing the name)</label><input id="lender" list="lenders" autocomplete="off"><datalist id="lenders"></datalist>
<label for="purpose">Loan purpose</label><select id="purpose"><option value="purchase">Home purchase</option><option value="refinance">Refinance</option></select>
<label for="orig">Origination charges on the offer, USD (Loan Estimate, section A)</label><input id="orig" inputmode="decimal">
<label for="amount">Loan amount, USD (optional; gives the charge as a percent of the loan)</label><input id="amount" inputmode="decimal">
<label for="apr">APR on the offer, percent</label><input id="apr" inputmode="decimal">
<label for="lock">Date the rate was set or quoted</label><input id="lock" type="date">
<label for="term">Loan term</label><select id="term"><option value="30">30 years, fixed</option><option value="25">25 years, fixed</option><option value="20">20 years, fixed</option><option value="15">15 years, fixed</option><option value="10">10 years, fixed</option></select>
<p class="small" id="aporNote"></p>
<label for="apor">Average prime offer rate, percent: only if you want to enter it yourself (<a href="https://ffiec.cfpb.gov/tools/rate-spread">FFIEC rate spread tool and tables</a>)</label><input id="apor" inputmode="decimal">
<label for="spread">Or enter the rate spread directly, points</label><input id="spread" inputmode="decimal">
<div id="out" style="margin-top:18px"></div>
<div id="letterBox" style="display:none;margin-top:18px"><h2>Ask the lender about it</h2>
<p>At least half of this lender's 2025 borrowers came in under a figure on your offer. The note below states what the record shows and asks the lender to explain or reduce it. It is yours to edit and send; nothing is sent from this page.</p>
<textarea id="letter" rows="14" style="width:100%;padding:10px;border-radius:6px;border:1px solid rgba(255,255,255,.25);background:rgba(255,255,255,.06);color:inherit;font-size:14px"></textarea>
<p><button id="copy" type="button" style="padding:9px 16px;border-radius:6px;border:1px solid rgba(255,255,255,.4);background:transparent;color:inherit;font-size:15px;cursor:pointer">Copy the note</button> <span class="small" id="copied"></span></p>
<p class="small">A lender may have a good reason for a higher figure, and may say no. Other lenders' Loan Estimates remain the strongest thing to bring to that conversation.</p></div>
<h2>All FHA home purchase loans closed in 2025</h2>
<table><thead><tr><th>Figure</th><th>A quarter of loans at or below</th><th>Half at or below</th><th>Three quarters at or below</th><th>Loans reporting it</th></tr></thead><tbody>{rows}</tbody></table>
<p>Lenders differ as much as borrowers do: the middle origination charge on a purchase loan was {usd(lo_med)} or less at one lender in ten and {usd(hi_med)} or more at one in ten.</p>
{spread_html}
<h2>What a position does not tell you</h2>
<ul>{"".join(f"<li>{x[0].upper() + x[1:]}.</li>" for x in d["does_not_establish"])}
<li>Whether a low rate was paid for elsewhere. A lender tied to a home builder can close loans well below the market rate; the price of the house is not in this record.</li>
<li>Anything about loans other than FHA, or about 2026. These are 2025 loans as each lender reported them.</li></ul>
<p class="small">Positions are brackets between published percentiles (5 to 95 in steps of 5), not interpolated. Lenders appear with at least {d["min_values_per_cell"]} reported loans in a cell and are listed in no order. Definitions were <a href="/provenance/offer-distribution/README.md">registered before the first run</a>. Data: <a href="/data/offer-distribution-2025.json">offer-distribution-2025.json</a>, sealed, built from the CFPB HMDA file with sha256 {d["input"]["sha256"][:16]}… by <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/scripts/offer_distribution.py">scripts/offer_distribution.py</a>. FinanceRateCalc takes no money from lenders. This page is arithmetic on a public record, not advice on which loan to take.</p>
</main><script>{JS}{PAGE_JS}</script></body></html>
'''


WORKER = os.path.join(ROOT, "worker", "index.js")
def worker_with_js():
    w = open(WORKER, encoding="utf-8").read(); a, b = "// offer-position:begin", "// offer-position:end"
    if a not in w: sys.exit("worker has no offer-position markers")
    return w[:w.index(a)] + JS + w[w.index(b) + len(b):]


def main():
    h = page()
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h and open(WORKER, encoding="utf-8").read() == worker_with_js()
        print("offer position page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    nw = worker_with_js(); open(WORKER, "w", encoding="utf-8").write(nw)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__":
    main()
