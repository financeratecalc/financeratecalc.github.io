#!/usr/bin/env python3
"""car-loan-map.html: every filed car loan on one screen, by credit score and rate, with the visitor's quote placed on it.

Built from data/auto-loan-grid.json (registered reading). The picture is a grid of 5-point score bins by quarter-point rate
bins; the darker a cell, the more loans it holds (one hue, logarithmic steps). The visitor can narrow it by new or used, term
and amount financed against the car's value, and type a rate and a score to see the quote on the grid and the share of loans
within 20 score points that carry a lower rate, given as a bracket because the bins are a quarter point wide. The five most
common exact rates of the vehicle type shown are marked at the right edge. Every figure in the text is taken from the file.
The page says what the grid cannot tell: why loans pile up at a rate, or what anyone will be offered. Nothing typed is sent
anywhere and the page loads no analytics. --check compares the page with what this script would write.
"""
import html, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "car-loan-map.html")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

JS = r'''
var G = null, $ = function (i) { return document.getElementById(i); }, cv = $("map"), tip = $("tip"), L = { l: 46, r: 132, t: 10, b: 34 }, cellW = 6, cellH = 3, cur = null;
function num(v) { var x = parseFloat(String(v).replace(/[%,\s]/g, "")); return isFinite(x) ? x : null; }
function view() {
  var nu = $("nu").value, tb = $("term").value, lb = $("ltv").value, SB = (850 - G.score_from) / G.score_step + 1, RB = G.rate_bins + 1, a = new Uint32Array(SB * RB), n = 0;
  Object.keys(G.slices).forEach(function (k) { var p = k.split("|"); if (p[0] !== nu || (tb && p[1] !== tb) || (lb && p[2] !== lb)) return; G.slices[k].forEach(function (c) { a[c[1] * SB + c[0]] += c[2]; n += c[2]; }); });
  return { a: a, n: n, SB: SB, RB: RB, nu: nu };
}
function shade(t) { var c0 = [232, 238, 247], c1 = [63, 111, 181], c2 = [14, 27, 44], a = t < 0.5 ? c0 : c1, b = t < 0.5 ? c1 : c2, u = t < 0.5 ? t * 2 : (t - 0.5) * 2; return "rgb(" + [0, 1, 2].map(function (i) { return Math.round(a[i] + (b[i] - a[i]) * u); }).join(",") + ")"; }
function draw() {
  if (!G) return; var v = view(); cur = v; var wrap = cv.parentNode.clientWidth; cellW = Math.max(3, Math.floor((wrap - L.l - L.r) / v.SB)); cellH = cellW >= 6 ? 3 : 2.5;
  var W = L.l + cellW * v.SB + L.r, H = L.t + cellH * v.RB + L.b, d = window.devicePixelRatio || 1; cv.width = W * d; cv.height = H * d; cv.style.width = W + "px"; cv.style.height = H + "px";
  var g = cv.getContext("2d"); g.setTransform(d, 0, 0, d, 0, 0); g.fillStyle = "#fff"; g.fillRect(0, 0, W, H);
  var mx = 0, i; for (i = 0; i < v.a.length; i++) if (v.a[i] > mx) mx = v.a[i];
  for (var rb = 0; rb < v.RB; rb++) for (var sb = 0; sb < v.SB; sb++) { var c = v.a[rb * v.SB + sb]; if (!c) continue; g.fillStyle = shade(Math.log(1 + c) / Math.log(1 + mx)); g.fillRect(L.l + sb * cellW, L.t + (v.RB - 1 - rb) * cellH, cellW, Math.ceil(cellH)); }
  g.strokeStyle = "#cfd6e0"; g.lineWidth = 1; g.strokeRect(L.l - 0.5, L.t - 0.5, cellW * v.SB + 1, cellH * v.RB + 1);
  g.fillStyle = "#5b6676"; g.font = "12px system-ui,sans-serif"; g.textAlign = "right"; g.textBaseline = "middle";
  for (var r = 0; r <= 36; r += 4) { var y = L.t + (v.RB - 1 - r / G.rate_step) * cellH + cellH / 2; g.fillText(r + "%", L.l - 6, y); g.fillStyle = "#e3e8ef"; g.fillRect(L.l - 4, Math.round(y), 4, 1); g.fillStyle = "#5b6676"; }
  g.textAlign = "center"; g.textBaseline = "top";
  for (var s = 300; s <= 850; s += (cellW < 5 ? 100 : 50)) g.fillText(s, L.l + ((s - G.score_from) / G.score_step + 0.5) * cellW, L.t + cellH * v.RB + 6);
  g.fillText("credit score", L.l + cellW * v.SB / 2, L.t + cellH * v.RB + 20);
  var cr = (G.common_rates[v.nu] || []).slice(0, 5), used = []; g.textAlign = "left"; g.textBaseline = "middle"; g.font = "11.5px system-ui,sans-serif";
  cr.slice().sort(function (a, b) { return b.rate - a.rate; }).forEach(function (x) { var y = L.t + (v.RB - 1 - Math.ceil(x.rate / G.rate_step - 1e-9)) * cellH + cellH / 2, yy = y; used.forEach(function (u) { if (Math.abs(u - yy) < 13) yy = u + 13; }); used.push(yy);
    g.strokeStyle = "#0e1b2c"; g.beginPath(); g.moveTo(L.l + cellW * v.SB + 2, y); g.lineTo(L.l + cellW * v.SB + 10, yy); g.stroke(); g.fillStyle = "#0e1b2c"; g.fillText(x.rate.toFixed(2) + "% \u00b7 " + x.loans.toLocaleString("en-US"), L.l + cellW * v.SB + 13, yy); });
  var q = num($("rate").value), s2 = num($("score").value), out = v.n.toLocaleString("en-US") + " loans in this view.";
  if (q !== null && s2 !== null && s2 >= 300 && s2 <= 850 && q >= 0) {
    var sb2 = Math.min(v.SB - 1, Math.floor((s2 - G.score_from) / G.score_step)), rb2 = q <= 0 ? 0 : Math.min(G.rate_bins, Math.ceil(q / G.rate_step - 1e-9)), lo = Math.max(0, sb2 - 2), hi = Math.min(v.SB - 1, sb2 + 1), below = 0, at = 0, tot = 0;
    for (var b2 = 0; b2 < v.RB; b2++) for (var c2 = lo; c2 <= hi; c2++) { var k = v.a[b2 * v.SB + c2]; tot += k; if (b2 < rb2) below += k; else if (b2 === rb2) at += k; }
    var x = L.l + (sb2 + 0.5) * cellW, y2 = L.t + (v.RB - 1 - rb2) * cellH + cellH / 2;
    g.strokeStyle = "#fff"; g.lineWidth = 4; g.beginPath(); g.arc(x, y2, 7, 0, 6.3); g.stroke(); g.strokeStyle = "#c2341c"; g.lineWidth = 2.5; g.beginPath(); g.arc(x, y2, 7, 0, 6.3); g.stroke(); g.fillStyle = "#c2341c"; g.beginPath(); g.arc(x, y2, 2.2, 0, 6.3); g.fill();
    var a0 = G.score_from + lo * G.score_step, a1 = G.score_from + hi * G.score_step + G.score_step - 1;
    out = tot >= 100 ? "Your quote is the red ring. Of " + tot.toLocaleString("en-US") + " loans in this view with a score from " + a0 + " to " + Math.min(850, a1) + ", between " + Math.floor(below / tot * 100) + "% and " + Math.ceil((below + at) / tot * 100) + "% carry a lower rate." : "Your quote is the red ring. Too few loans in this view near that score to place it (" + tot + ").";
  }
  $("read").textContent = out;
  $("common").innerHTML = (G.common_rates[v.nu] || []).slice(0, 12).map(function (x) { return "<tr><td>" + x.rate.toFixed(2) + "%</td><td>" + x.loans.toLocaleString("en-US") + "</td><td>" + x.shelves + "</td></tr>"; }).join("");
}
cv.addEventListener("mousemove", function (e) { if (!cur) return; var r = cv.getBoundingClientRect(), sb = Math.floor((e.clientX - r.left - L.l) / cellW), rb = cur.RB - 1 - Math.floor((e.clientY - r.top - L.t) / cellH);
  if (sb < 0 || sb >= cur.SB || rb < 0 || rb >= cur.RB) { tip.style.display = "none"; return; } var c = cur.a[rb * cur.SB + sb], s0 = G.score_from + sb * G.score_step;
  tip.textContent = "Score " + s0 + " to " + Math.min(850, s0 + G.score_step - 1) + ", rate " + (rb === 0 ? "0%" : "over " + ((rb - 1) * G.rate_step).toFixed(2) + "% up to " + (rb * G.rate_step).toFixed(2) + "%") + ": " + c.toLocaleString("en-US") + (c === 1 ? " loan" : " loans");
  tip.style.display = "block"; tip.style.left = Math.min(r.width - 250, Math.max(0, e.clientX - r.left + 12)) + "px"; tip.style.top = (e.clientY - r.top + 14) + "px"; });
cv.addEventListener("mouseleave", function () { tip.style.display = "none"; });
["nu", "term", "ltv", "rate", "score"].forEach(function (i) { $(i).addEventListener("input", draw); $(i).addEventListener("change", draw); });
window.addEventListener("resize", draw);
fetch("/data/auto-loan-grid.json").then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (j) { G = j; draw(); }).catch(function () { $("read").textContent = "The record could not be loaded. Reload the page."; });
'''


def page():
    d = json.load(open(os.path.join(ROOT, "data", "auto-loan-grid.json"), encoding="utf-8")); n = lambda v: f"{v:,}"
    m = re.search(r"(\d{4})-(\d{2})", d["window"]); since = f"{MONTHS[int(m.group(2)) - 1]} {m.group(1)}"
    cu = d["common_rates"]["used"]; top = cu[0]; ex = d["expectation"]
    nxt = ", ".join(f"{x['rate']:.2f}% ({n(x['loans'])})" for x in cu[1:5])
    title = "Every filed car loan on one screen"
    desc = (f"{n(d['loans']['used'])} used-car and {n(d['loans']['new'])} new-car loans from SEC filings, drawn by credit score and rate, with your quote placed among them. "
            f"The single most common rate on a used-car loan in these files is {top['rate']:.2f}%.")
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} | FinanceRateCalc</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="https://financeratecalc.com/car-loan-map.html">
<style>
:root{{--ink:#0e1b2c;--soft:#5b6676;--line:#cfd6e0;--hot:#c2341c;--bg:#eef1f6}}
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:var(--bg);line-height:1.5}}
header{{background:var(--ink);color:#fff;padding:14px 18px}}header a{{color:#fff;text-decoration:none;font-weight:700}}
main{{max-width:980px;margin:0 auto;padding:18px}}h1{{font-size:28px;line-height:1.2;margin:8px 0 8px}}h2{{font-size:19px;margin:26px 0 6px}}p{{max-width:70ch}}
.bar{{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;background:#fff;border-radius:12px;padding:12px;margin:14px 0 10px}}
.bar label{{font-size:12.5px;color:var(--soft);display:block}}.bar input,.bar select{{width:100%;font-size:16px;padding:8px;border:1px solid var(--line);border-radius:8px;margin-top:3px;color:var(--ink);background:#fff}}
.card{{background:#fff;border-radius:12px;padding:14px;position:relative;overflow-x:auto}}#read{{font-weight:700;margin:0 0 10px}}canvas{{display:block}}
#tip{{position:absolute;display:none;background:var(--ink);color:#fff;font-size:12.5px;padding:6px 9px;border-radius:7px;pointer-events:none;max-width:250px;z-index:2}}
.key{{display:flex;align-items:center;gap:8px;font-size:12.5px;color:var(--soft);margin-top:8px}}.key i{{display:inline-block;width:150px;height:10px;border-radius:3px;background:linear-gradient(90deg,#e8eef7,#3f6fb5,#0e1b2c)}}
table{{border-collapse:collapse;margin:8px 0 14px}}th,td{{padding:6px 14px 6px 0;border-bottom:1px solid var(--line);text-align:right}}th:first-child,td:first-child{{text-align:left}}
.small{{font-size:12.5px;color:var(--soft)}}a{{color:#1d4f9c}}
@media (max-width:720px){{.bar{{grid-template-columns:1fr 1fr}}h1{{font-size:23px}}}}
</style></head><body>
<header><a href="/">FinanceRateCalc</a></header>
<main>
<h1>Every filed car loan on one screen</h1>
<p>Each cell below is a credit score and a rate. The darker it is, the more loans sit there: {n(d["loans"]["used"])} used-car and {n(d["loans"]["new"])} new-car loans written since {since}, from the loan files lenders give the SEC. Type a rate and a score to see where a quote falls among them.</p>
<p>Look for the dark horizontal lines. Loans do not spread evenly; they pile up on particular numbers. The single most common rate on a used-car loan in these files is <b>{top["rate"]:.2f}%</b>: {n(top["loans"])} loans, on {top["shelves"]} of the issuers read. After it come {nxt}.</p>
<div class="bar">
<label>Vehicle<select id="nu"><option value="used">Used</option><option value="new">New</option></select></label>
<label>Term<select id="term"><option value="">Any</option><option value="up to 60">Up to 60 months</option><option value="61-72">61 to 72 months</option><option value="73 and over">73 months or more</option></select></label>
<label>Financed against car's value<select id="ltv"><option value="">Any</option><option value="up to 90">Up to 90%</option><option value="90-110">90 to 110%</option><option value="110-130">110 to 130%</option><option value="over 130">Over 130%</option></select></label>
<label>Your quoted rate, %<input id="rate" inputmode="decimal" placeholder="e.g. 18.9"></label>
<label>Your credit score<input id="score" inputmode="numeric" placeholder="e.g. 690"></label>
</div>
<div class="card"><p id="read">Loading the record.</p><canvas id="map" role="img" aria-label="Grid of filed car loans by credit score and interest rate; darker cells hold more loans. The table below lists the most common rates."></canvas><div id="tip"></div>
<div class="key"><span>fewer loans</span><i></i><span>more loans (steps are logarithmic). Labels at the right: the five most common exact rates and the loans at each.</span></div></div>
<h2>The most common exact rates in this vehicle type</h2>
<table><tr><th>Rate</th><th>Loans at exactly that rate</th><th>Issuers on which it appears</th></tr><tbody id="common"></tbody></table>
<h2>What the picture cannot tell you</h2>
<ul><li>Why loans pile up at a rate. A legal ceiling in a state, one lender's rate sheet and a dealer's habit can each put many loans on one number, and the files do not say which.</li>
<li>What you will be offered, or whether you would be approved. Only loans that were written are in the files.</li>
<li>Anything about loans that banks and credit unions kept. The files cover loans sold into securities.</li>
<li>Loans with a manufacturer-paid low rate are left out.</li></ul>
<p>Where the lines fall in each state: <a href="/car-loan-rates-where-they-stop-by-state.html">where car loan rates stop, state by state</a>.</p>
<p>To match a quote on term and amount financed and take the result to a dealer: <a href="/car-loan-sheet.html">the car loan sheet</a>. If a quote is high: <a href="/car-loan-letter.html">is the rate on my car loan quote high?</a></p>
<p class="small">Source: asset-level files (form ABS-EE) filed with the SEC by issuers of auto loan securities; {d["files_handled"]} of {d["files_in_definition"]} files read. The grid and the count of common rates were <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-loan-grid/README.md">registered before the reading was run</a>, with the expectation that the most common used-car rate above 15% would end in .99 or .00 and appear on at least five issuers; it {"held" if ex["held"] else "did not hold"} ({ex["most_common_used_rate_above_15"]:.2f}%, {ex["shelves"]} issuers). Your quote is placed among loans within 20 score points, as a bracket because a cell is a quarter point of rate wide. Nothing you type is sent anywhere, and this page loads no analytics. Data: <a href="/data/auto-loan-grid.json">auto-loan-grid.json</a>, sha256 {d["sha256"][:12]}…, which names every filing read. Data CC BY 4.0. No lender funds this work.</p>
</main>
<script>{JS}</script></body></html>
'''

import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import car_loan_meta as M


def main():
    h = M.inject(page())
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h
        print("car loan map page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__":
    main()
