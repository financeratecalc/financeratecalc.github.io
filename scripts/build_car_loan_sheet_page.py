#!/usr/bin/env python3
"""car-loan-sheet.html: a one-page sheet a buyer fills in before going to the dealer and takes along.

Top: what filed loans like the buyer's carried (a quarter, half and three quarters of them at or below which rate), from
data/auto-offer-twins.json when the car's value is given and its base file matches, otherwise from the score band cell of
data/auto-offer-distribution.json. Below it: a grid of boxed cells with three columns, one for each dealer or lender asked, so the offers can be read side by side. A QR code on the
sheet opens the same sheet from the same inputs, so anyone handed the paper can see where its figures come from.

The sheet is also written to be read by a machine from a photograph: the whole ladder of rates is printed in small type and one
line tells the buyer what to ask an AI assistant, so an assistant can place each handwritten offer without fetching anything.

The inputs live in the address after the # sign, which a browser does not send to any server, and this page loads no
analytics: no figure typed here leaves the browser. The exact credit score is never written to the sheet or the code; only its
band is. The page says it is not an official form, predicts no approval and names no lender. QR drawing: assets/qrcode-generator.js
(Kazuhiko Arase, MIT licence, unchanged). --check compares the page with what this script would write.
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "car-loan-sheet.html")

PAGE = r'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Car loan sheet to take to the dealer | FinanceRateCalc</title>
<meta name="description" content="A one-page sheet to fill in before you apply for a car loan: what filed loans like yours carried, from SEC loan-level files, above boxes for up to three offers side by side. With a code anyone can scan to check the figures. Not an official form.">
<link rel="canonical" href="https://financeratecalc.com/car-loan-sheet.html">
<style>
:root{--ink:#0e1b2c;--soft:#5b6676;--line:#cfd6e0;--hot:#c2341c;--bg:#eef1f6}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:var(--bg);line-height:1.45}
header{background:var(--ink);color:#fff;padding:14px 18px}header a{color:#fff;text-decoration:none;font-weight:700}
main{max-width:860px;margin:0 auto;padding:18px}
h1{font-size:26px;line-height:1.2;margin:8px 0 6px}p.lead{color:var(--soft);margin:0 0 14px;max-width:62ch}
.form{background:#fff;border-radius:14px;padding:16px;display:grid;grid-template-columns:1fr 1fr;gap:12px 16px}
.form label{font-size:13px;color:var(--soft);display:block}.form input,.form select{width:100%;font-size:17px;padding:9px 10px;border:1px solid var(--line);border-radius:9px;margin-top:4px;color:var(--ink);background:#fff}
.form .wide{grid-column:1/-1}button{font-size:16px;font-weight:700;padding:11px 16px;border-radius:10px;border:0;background:var(--ink);color:#fff;cursor:pointer}
#msg{font-weight:700;margin:14px 2px}
#sheet{background:#fff;margin-top:14px;padding:26px 28px;border:1px solid var(--line);display:none}
.top{display:flex;justify-content:space-between;gap:16px;align-items:flex-start;border-bottom:2px solid var(--ink);padding-bottom:10px}
.top h2{margin:0;font-size:22px}.top .no{font-size:12px;color:var(--soft);max-width:44ch}
h3{font-size:14px;margin:0 0 6px;letter-spacing:.01em}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{padding:6px 4px;border-bottom:1px solid var(--line);text-align:left;vertical-align:bottom}td.r,th.r{text-align:right}
.mid td{font-weight:700}
table.cells{border:1.5px solid var(--ink);font-size:14px;table-layout:fixed}table.cells td,table.cells th{border:1px solid var(--ink);padding:0 8px;height:34px;vertical-align:middle;text-align:left}table.cells th{background:var(--ink);color:#fff;text-align:center;height:28px}table.cells td:first-child,table.cells th:first-child{width:31%;background:#f3f5f9;font-weight:600;color:var(--ink)}table.cells tr.tall td{height:64px}
.rec{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.rec div{border:1px solid var(--line);border-radius:8px;padding:8px 10px}.rec small{display:block;color:var(--soft);font-size:12px}.rec b{font-size:20px}.rec .mid{border:1.5px solid var(--ink)}
.ai{margin-top:12px;font-size:13px;border:1px dashed var(--ink);border-radius:8px;padding:8px 10px}
.foot{display:flex;gap:16px;align-items:center;margin-top:16px;border-top:1px solid var(--line);padding-top:12px;font-size:12px;color:var(--soft)}
.foot svg{width:118px;height:118px;flex:none}
.note{font-size:12.5px;color:var(--soft);margin-top:14px;max-width:70ch}
@media (max-width:640px){.form{grid-template-columns:1fr}#sheet{padding:18px 12px}table.cells{font-size:12.5px}table.cells td,table.cells th{padding:0 4px}}
@media print{body{background:#fff}header,.form,h1,p.lead,#msg,.note,.noprint{display:none!important}main{padding:0;max-width:none}#sheet{display:block!important;border:0;margin:0;padding:0}}
</style></head><body>
<header><a href="/">FinanceRateCalc</a></header>
<main>
<h1>A sheet to take to the dealer, filled in before you apply</h1>
<p class="lead">Type in the loan you are about to ask for. The sheet shows what filed loans like it carried and leaves boxes for up to three offers, side by side. Print it and take it along. Nothing you type leaves this page.</p>
<div class="form">
<label>Vehicle<select id="nu"><option value="used">Used</option><option value="new">New</option></select></label>
<label>Your credit score<input id="score" inputmode="numeric" placeholder="e.g. 690"></label>
<label>Amount you expect to finance, $<input id="amount" inputmode="numeric" placeholder="e.g. 25,000"></label>
<label>Car's price or book value, $<input id="value" inputmode="numeric" placeholder="e.g. 27,000"></label>
<label>Term, months<input id="term" inputmode="numeric" value="72"></label>
<label class="wide"><button id="print" type="button">Print the sheet</button></label>
</div>
<div id="msg">Enter your credit score, the amount, the car's value and the term.</div>
<div id="sheet">
<div class="top"><div><h2>Car loan sheet</h2><div id="who"></div></div><div class="no"><b>Not an official form.</b> Prepared by the buyer on financeratecalc.com from public SEC filings. It predicts no approval and no rate.</div></div>
<h3 style="margin-top:14px">What filed loans like this one carried</h3><div id="like" style="font-size:13px;color:var(--soft);margin-bottom:8px"></div>
<div class="rec" id="rec"></div>
<div style="font-size:12px;color:var(--soft);margin-top:6px">Payment: this amount and term at that rate. Arithmetic, not an offer.</div>
<div id="ladder" style="font-size:11.5px;color:var(--soft);margin-top:4px"></div>
<h3 style="margin-top:18px">The offers, each column filled in by one dealer or lender</h3>
<table class="cells"><tr><th></th><th>Offer 1</th><th>Offer 2</th><th>Offer 3</th></tr>
<tr><td>Dealer or lender</td><td></td><td></td><td></td></tr><tr><td>Rate (APR)</td><td></td><td></td><td></td></tr><tr><td>Rate the lender approved</td><td></td><td></td><td></td></tr>
<tr><td>Amount financed</td><td></td><td></td><td></td></tr><tr><td>Term, months</td><td></td><td></td><td></td></tr><tr><td>Monthly payment</td><td></td><td></td><td></td></tr>
<tr class="tall"><td>Add-ons and their prices</td><td></td><td></td><td></td></tr><tr><td>Total of all payments</td><td></td><td></td><td></td></tr><tr><td>Filled in by, and date</td><td></td><td></td><td></td></tr></table>
<div class="ai"><b>Ask an AI assistant.</b> Photograph the filled-in sheet and ask: &ldquo;Which offer costs least in total, and where does each rate sit among the loans on this sheet?&rdquo; Everything it needs is printed here.</div>
<div class="foot"><div id="qr"></div><div><b>Check this sheet.</b> Scan to open the same sheet from the same figures. <span id="src"></span></div></div>
</div>
<p class="note">How it is made: the rates come from loan-level files (form ABS-EE) that issuers of auto loan securities file with the SEC, matched to your vehicle type, score band, term and amount financed against the car's value. They show what loans carried, not what you will be offered: income, history and the lender all matter and are not in the files. Loans that banks and credit unions kept are not covered. This page loads no analytics, and the figures sit after the # in the address, which a browser does not send anywhere. Your exact score is not written on the sheet, only its band. <a href="/car-loan-rates-by-amount-financed.html">The tables behind it</a>. <a href="/car-loan-map.html">Every filed loan on one screen</a>. If a quote comes back high: <a href="/car-loan-letter.html">is the rate on my car loan quote high?</a></p>
</main>
<script src="/assets/qrcode-generator.js"></script>
<script>
var D = null, T = null, $ = function (i) { return document.getElementById(i); };
function num(v) { var x = parseFloat(String(v).replace(/[$,%\s]/g, "")); return isFinite(x) ? x : null; }
function band(s) { return s < 580 ? "under 580" : s < 620 ? "580-619" : s < 660 ? "620-659" : s < 720 ? "660-719" : "720 and over"; }
function bandText(b) { return b === "under 580" ? "under 580" : b === "720 and over" ? "720 and over" : b.replace("-", " to "); }
function termBand(n) { return n <= 60 ? "up to 60" : n <= 72 ? "61-72" : "73 and over"; }
function ltvBand(x) { return x <= 90 ? "up to 90" : x <= 110 ? "90-110" : x <= 130 ? "110-130" : "over 130"; }
function payment(P, r, n) { var i = r / 1200; return i === 0 ? P / n : P * i / (1 - Math.pow(1 + i, -n)); }
function usd(v) { return "$" + Math.round(v).toLocaleString("en-US"); }
function pct(v) { return (Math.round(v * 100) / 100).toFixed(2) + "%"; }
function readHash() { var o = {}; location.hash.replace(/^#/, "").split("&").forEach(function (p) { var a = p.split("="); if (a[0]) o[a[0]] = decodeURIComponent(a[1] || ""); }); return o; }
function state() {
  var h = readHash(), s = num($("score").value), b = s !== null && s >= 300 && s <= 850 ? band(s) : (h.b || null);
  return { nu: $("nu").value, b: b, a: num($("amount").value), c: num($("value").value), t: num($("term").value) };
}
function show() {
  if (!D) return;
  var x = state(), ok = x.b && x.a > 0 && x.t > 0 && x.t <= 96;
  if (!ok) { $("sheet").style.display = "none"; $("msg").textContent = "Enter your credit score, the amount, the car's value and the term."; return; }
  var cell = null, like, file, sha, key;
  if (x.c > 0 && T && T.base_file_sha256 === D.sha256) { key = x.nu + "|" + x.b + "|" + termBand(x.t) + "|" + ltvBand(x.a / x.c * 100); cell = T.term_ltv[key] || null; }
  if (cell) {
    var k = key.split("|");
    like = cell.n.toLocaleString("en-US") + " " + x.nu + "-car loans, credit score " + bandText(x.b) + ", term " + (k[2] === "up to 60" ? "up to 60" : k[2] === "61-72" ? "61 to 72" : "73 or more") + " months, financing " + (k[3] === "up to 90" ? "up to 90" : k[3] === "over 130" ? "over 130" : k[3].replace("-", " to ")) + "% of the car's value.";
    file = "auto-offer-twins.json"; sha = T.sha256;
  } else {
    cell = D.all_bureau_score_shelves[x.nu + "|" + x.b]; if (!cell) { $("sheet").style.display = "none"; $("msg").textContent = "The files hold too few loans like this one to show."; return; }
    like = cell.n.toLocaleString("en-US") + " " + x.nu + "-car loans, credit score " + bandText(x.b) + ". Add the car's value to match on term and amount financed as well.";
    file = "auto-offer-distribution.json"; sha = D.sha256;
  }
  var P = cell.percentiles, rows = [["A quarter were at or below", P["25"], ""], ["Half were at or below", P["50"], " class=mid"], ["Three quarters were at or below", P["75"], ""]];
  $("rec").innerHTML = rows.map(function (r) { return "<div" + r[2] + "><small>" + r[0] + "</small><b>" + pct(r[1]) + "</b><small>" + usd(payment(x.a, r[1], x.t)) + " a month</small></div>"; }).join("");
  $("like").textContent = like;
  $("ladder").textContent = "Share of those loans at or below each rate: " + ["5","10","15","20","25","30","35","40","45","50","55","60","65","70","75","80","85","90","95"].map(function (q) { return q + "% " + pct(P[q]).replace("%", ""); }).join(" \u00b7 ") + ".";
  $("who").innerHTML = "<div style='font-size:14px;margin-top:4px'>" + (x.nu === "used" ? "Used" : "New") + " car &middot; credit score " + bandText(x.b) + " &middot; " + usd(x.a) + " to finance" + (x.c > 0 ? " on a car valued " + usd(x.c) : "") + " &middot; " + x.t + " months</div>";
  var hash = "#n=" + x.nu + "&b=" + encodeURIComponent(x.b) + "&a=" + Math.round(x.a) + (x.c > 0 ? "&c=" + Math.round(x.c) : "") + "&t=" + Math.round(x.t) + "&d=" + D.generated;
  try { history.replaceState(null, "", hash); } catch (e) {}
  var made = readHash().d, old = made && made !== D.generated;
  $("src").textContent = "Record read " + D.generated + ", file financeratecalc.com/data/" + file + ", sha256 " + sha.slice(0, 12) + "\u2026 " + D.window.replace("loans originated from", "Loans written from").replace(" on", " on.");
  var q = qrcode(0, "M"); q.addData("https://financeratecalc.com/car-loan-sheet.html" + hash); q.make(); $("qr").innerHTML = q.createSvgTag({ cellSize: 3, margin: 2, scalable: true });
  $("sheet").style.display = "block"; $("msg").textContent = "Your sheet is below. Print it, or show the code on your phone.";
}
function fromHash() { var h = readHash(); if (h.n) $("nu").value = h.n === "new" ? "new" : "used"; if (h.a) $("amount").value = h.a; if (h.c) $("value").value = h.c; if (h.t) $("term").value = h.t; }
["nu", "score", "amount", "value", "term"].forEach(function (i) { $(i).addEventListener("input", show); $(i).addEventListener("change", show); });
$("print").addEventListener("click", function () { window.print(); });
fromHash();
fetch("/data/auto-offer-distribution.json").then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (d) { D = d; show(); return fetch("/data/auto-offer-twins.json"); }).then(function (r) { return r && r.ok ? r.json() : null; }).then(function (j) { if (j) { T = j; show(); } }).catch(function () { if (!D) $("msg").textContent = "The record could not be loaded. Reload the page."; });
</script></body></html>
'''


import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import car_loan_meta as M


def main():
    P = M.inject(PAGE)
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == P
        print("car loan sheet page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(P); print("wrote", os.path.basename(OUT), len(P))


if __name__ == "__main__":
    main()
