#!/usr/bin/env python3
"""where-did-my-car-loan-sit.html: the rate on a car loan already taken, placed among the loans made in the same month.

Reads two published files in the reader's browser and prints nothing that is not in them:
  data/auto-rate-series.json          month by month since 2016, by score band and new or used (scripts/auto_rate_series.py)
  data/auto-offer-distribution.json   loans made from 2025-06 on, same bands (scripts/auto_offer_distribution.py)
The bracket function is the one of the offer pages (build_offer_position_page.JS, offerPosition). The sentence here is this
page's own because the monthly series carries five percentiles (10, 25, 50, 75, 90), not nineteen.
Months the series marks provisional are not offered: they hold only the first trusts sold and move as later ones arrive.
--check compares the page with what this script would write.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_offer_position_page import JS as SHARED
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "where-did-my-car-loan-sit.html")
THENJS = r'''// car-loan-then:begin
function scoreBand(s) { s = Number(s); if (!(s >= 300 && s <= 850)) return null; return s < 580 ? "under 580" : s < 620 ? "580-619" : s < 660 ? "620-659" : s < 720 ? "660-719" : "720 and over"; }
function monthName(m) { return ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][Number(m.slice(5)) - 1] + " " + m.slice(0, 4); }
function thenCell(series, newUsed, score, month) {
  // The score band where the month has a cell for it; otherwise all scores. A provisional month is never used.
  var b = scoreBand(score), k = b ? newUsed + "|" + b : null, c = k && series[k] ? series[k][month] : null;
  if (c && !c.provisional) return { band: b, cell: c };
  c = series[newUsed + "|all scores"] ? series[newUsed + "|all scores"][month] : null;
  return c && !c.provisional ? { band: null, cell: c } : null;
}
function thenSentence(pos, cell, rate, newUsed, band, month) {
  // pos from offerPosition. Brackets are the published percentiles; the outer ones are named from the cell, not assumed.
  var ps = Object.keys(cell.percentiles).map(Number).sort(function (a, b) { return a - b; }), lowest = ps[0], highest = ps[ps.length - 1];
  var f = function (v) { return (Math.round(v * 100) / 100).toFixed(2) + "%"; };
  var below = pos.below_at_least === 0 ? "fewer than " + lowest + "%" : "at least " + pos.below_at_least + "%";
  var above = pos.at_or_below_at_most === 100 ? "fewer than " + (100 - highest) + "%" : "at least " + (100 - pos.at_or_below_at_most) + "%";
  return "Of " + cell.n.toLocaleString("en-US") + " " + newUsed + " vehicle loans made in " + monthName(month) + (band ? " to borrowers with credit scores " + band : " to borrowers of all scores") + ", read from " + cell.trusts + " trusts: " + below + " carried a lower rate than " + f(rate) + ", and " + above + " carried the same or a higher one. Half were written at or below " + f(pos.median) + "; a quarter at or below " + f(pos.p25) + "; three quarters at or below " + f(pos.p75) + ".";
}
function nowSentence(cell, newUsed, band, windowText, issuers) {
  if (!cell) return null;
  var f = function (v) { return (Math.round(v * 100) / 100).toFixed(2) + "%"; };
  return "Among " + cell.n.toLocaleString("en-US") + " " + newUsed + " vehicle loans" + (band ? " to borrowers with credit scores " + band : "") + " in the files of " + issuers + " issuers, " + windowText + ": half were written at or below " + f(cell.percentiles["50"]) + ", a quarter at or below " + f(cell.percentiles["25"]) + ", three quarters at or below " + f(cell.percentiles["75"]) + ".";
}
// car-loan-then:end'''
PAGE = r'''
var S = null, N = null;
function $(i) { return document.getElementById(i); }
function show() {
  if (!S) return;
  var nu = $("nu").value, month = $("month").value, rate = parseFloat($("rate").value), score = parseFloat($("score").value), out = [];
  if (month && isFinite(rate)) {
    var c = thenCell(S.series, nu, score, month);
    if (!c) out.push("<p class=small>Fewer than " + S.min_loans_per_cell + " " + nu + " vehicle loans for that month in the files read.</p>");
    else {
      out.push("<h3>When your loan was made</h3><p>" + thenSentence(offerPosition(c.cell, rate), c.cell, rate, nu, c.band, month) + "</p>");
      if (N) { var b = scoreBand(score), nc = N.all_bureau_score_shelves[nu + "|" + (b || "all scores")], ns = nowSentence(nc, nu, b, N.window, N.shelves.length);
        if (ns) out.push("<h3>Loans being written now</h3><p>" + ns + "</p><p class=small>The second group is a different set of trusts and uses the score you typed, which may no longer be your score. Read it as a level, not as a like-for-like comparison, and not as a rate anyone will offer you.</p>"); }
    }
  }
  $("out").innerHTML = out.join("") || "<p class=small>Choose the month your loan was made and enter its rate.</p>";
}
fetch("/data/auto-rate-series.json").then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (d) {
  S = d; var all = d.series["used|all scores"], ms = Object.keys(all).filter(function (m) { return !all[m].provisional; }).sort().reverse(), sel = $("month");
  ms.forEach(function (m) { var o = document.createElement("option"); o.value = m; o.textContent = monthName(m); sel.appendChild(o); });
  $("cover").textContent = d.loans_kept.toLocaleString("en-US") + " loans from " + d.trusts_read + " trusts, " + monthName(ms[ms.length - 1]) + " to " + monthName(ms[0]) + "; built " + d.generated + ".";
  var q = new URLSearchParams(location.search); ["month", "nu", "rate", "score"].forEach(function (k) { if (q.get(k)) $(k).value = q.get(k); }); show();
  return fetch("/data/auto-offer-distribution.json").then(function (r) { return r.ok ? r.json() : null; }).then(function (n) { N = n; show(); });
}).catch(function () { if (!S) $("out").innerHTML = "<p class=small>The record of securitized auto loans is not published here yet.</p>"; });
["month", "nu", "rate", "score"].forEach(function (k) { $(k).addEventListener("input", show); $(k).addEventListener("change", show); });
'''


def page():
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}label{display:block;margin:10px 0 4px;font-size:14px}input,select{width:100%;max-width:520px;padding:9px;border-radius:6px;border:1px solid rgba(255,255,255,.25);background:rgba(255,255,255,.06);color:inherit;font-size:15px}input::placeholder{color:#b9b4a6;opacity:1}select option{color:#111}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    title = "Where did my car loan rate sit among the loans made that month?"
    desc = "Enter the month your car loan was made, its rate, your credit score then, and new or used. The page places the rate among the loans made that month in the same score band, from the loan-level files auto lenders file with the SEC, and shows the same band for loans being written now. Nothing you enter leaves your browser."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | FinanceRateCalc</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="https://financeratecalc.com/where-did-my-car-loan-sit.html">
{style}</head><body>{nav}
<main style="max-width:920px;margin:0 auto;padding:24px 18px">
<h1>{title}</h1>
<p>If you are still paying a car loan, the month it was made is on your contract. Lenders that sold their loans to investors filed every one of them with the SEC, with the rate and the credit score. This page places your rate among the loans made in that same month to borrowers in your score band. What you type stays in your browser.</p>
<p class="small" id="cover"></p>
<label for="month">Month the loan was made</label><select id="month"><option value="">Choose…</option></select>
<label for="nu">Vehicle</label><select id="nu"><option value="used">Used</option><option value="new">New</option></select>
<label for="score">Your credit score when you took the loan</label><input id="score" inputmode="numeric">
<label for="rate">The rate on the contract, percent</label><input id="rate" inputmode="decimal">
<div id="out" style="margin-top:18px"></div>
<h2>What a position does not tell you</h2>
<ul><li>Why your loan was written at its rate. Income, the amount financed against the car's value, the term and the dealer all move it; only the month, the score band and new or used are held fixed here.</li>
<li>Whether the rate was fair, or whether a different loan would cost you less now. Fees, the remaining balance, the car's value and your score today all enter that, and none of them is on this page.</li>
<li>Anything about loans that were not sold into these securities. Banks and credit unions that keep their loans are not in the files.</li>
<li>That the lenders in the files were the same from month to month. The count of trusts is printed with each answer.</li>
<li>Loans with a manufacturer-paid low rate are left out, so the figures are not pulled down by 0% promotions.</li>
<li>The most recent months are not offered. They hold only the first trusts sold and change as later ones are filed.</li></ul>
<p class="small">Source: asset-level files (form ABS-EE) filed with the SEC by the issuers of auto loan securities; each trust is read once, from its first filing. The data files name every filing read with its sha256. Positions are brackets between published percentiles, not interpolated. Data: <a href="/data/auto-rate-series.json">auto-rate-series.json</a> and <a href="/data/auto-offer-distribution.json">auto-offer-distribution.json</a>. The same series as a chart: <a href="/car-loan-rates-history.html">car loan rates by credit score since 2016</a>. What happened to like loans written at higher and lower rates: <a href="/car-loan-outcomes-by-rate.html">car loan outcomes by rate</a>. For a rate you have been offered and not yet signed: <a href="/where-does-my-car-loan-sit.html">where does my car loan rate sit</a>. FinanceRateCalc takes no money from lenders or dealers. This is arithmetic on public filings, not advice.</p>
</main><script>{SHARED}
{THENJS}{PAGE}</script></body></html>
'''


def main():
    h = page()
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h
        print("car loan then page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__":
    main()
