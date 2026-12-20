#!/usr/bin/env python3
"""where-does-my-car-loan-sit.html: a car loan rate placed among the loans one issuer sold into securities.

Reads data/auto-offer-distribution.json in the reader's browser (built by scripts/auto_offer_distribution.py from SEC files).
The position and sentence functions are the ones of the mortgage offer page (imported from build_offer_position_page.JS);
the cell choice and the note are in CARJS below and are tested by scripts/check_car_loan.mjs.  --check compares the page.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_offer_position_page import JS as SHARED
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "where-does-my-car-loan-sit.html")
CARJS = r'''// car-loan:begin
function scoreBand(s) { s = Number(s); if (!(s >= 300 && s <= 850)) return null; return s < 580 ? "under 580" : s < 620 ? "580-619" : s < 660 ? "620-659" : s < 720 ? "660-719" : "720 and over"; }
function carCell(shelf, newUsed, score) {
  // The score band is used only where the shelf reports a bureau score and has enough loans in that band; otherwise all scores.
  var b = scoreBand(score), k = shelf && shelf.score_reads_as_bureau && b ? newUsed + "|" + b : null;
  if (k && shelf.cells[k]) return { key: k, band: b, cell: shelf.cells[k] };
  k = newUsed + "|all scores";
  return shelf && shelf.cells[k] ? { key: k, band: null, cell: shelf.cells[k] } : null;
}
function carNote(x) {
  // x: shelf, newUsed, rate, pos, band, window, url. Written only when at least half of the loans in the cell carried a lower rate.
  if (!x.pos || x.pos.below_at_least < 50) return null;
  var p = function (v) { return (Math.round(v * 100) / 100).toFixed(2) + "%"; };
  return "Subject: Request to review the rate on my auto loan offer\n\nHello,\n\nI have been offered a rate of " + p(x.rate) + " on a " + x.newUsed + " vehicle loan.\n\nIn the loan files that " + x.shelf + " filed with the SEC, covering " + x.window + ", half of the " + x.newUsed + " vehicle loans" + (x.band ? " to borrowers with credit scores in my range (" + x.band + ")" : "") + " were written at " + p(x.pos.median) + " or less, and three quarters at " + p(x.pos.p75) + " or less (" + x.pos.n.toLocaleString("en-US") + " loans).\n\nI understand that these are loans sold into securities, that income, the amount financed and the term also move the rate, and that my loan may differ from the typical one. I would be grateful if you could tell me what rate the lender approved before any dealer addition, and whether the rate can be reduced.\n\nThe figures come from public SEC filings and can be checked here: " + x.url + "\n\nThank you,\n";
}
// car-loan:end'''
PAGE = r'''
var D = null;
function $(i) { return document.getElementById(i); }
function show() {
  if (!D) return;
  var S = D.shelves.filter(function (s) { return s.shelf === $("shelf").value; })[0], nu = $("nu").value, rate = parseFloat($("rate").value), score = parseFloat($("score").value), out = [], note = null;
  if (S) $("scoreNote").textContent = S.score_reads_as_bureau ? "This issuer describes its score as: " + S.score_described_as + "." : "This issuer describes its score as \"" + S.score_described_as + "\", which is not a credit bureau score; its loans are shown for all scores together.";
  if (isFinite(rate)) {
    var c = S ? carCell(S, nu, score) : null;
    if (S && !c) out.push("<p class=small>Fewer than " + D.min_loans_per_cell + " " + nu + " vehicle loans for this issuer in the window.</p>");
    if (c) {
      var who = S.shelf + "'s " + nu + " vehicle loans" + (c.band ? ", scores " + c.band : ", all scores"), pos = offerPosition(c.cell, rate);
      out.push("<h3>" + who + "</h3><p>" + positionSentence(pos, "rate of " + rate.toFixed(2) + "%", who, "pct") + "</p>");
      var qs = new URLSearchParams({ shelf: S.shelf, nu: nu, rate: rate }); if (isFinite(score)) qs.set("score", score);
      note = carNote({ shelf: S.shelf, newUsed: nu, rate: rate, pos: pos, band: c.band, window: D.window, url: "https://financeratecalc.com/where-does-my-car-loan-sit.html?" + qs.toString() });
    }
    var b = scoreBand(score), pk = nu + "|" + (b || "all scores"), pc = D.all_bureau_score_shelves[pk];
    if (pc) { var pw = "all " + nu + " vehicle loans read from issuers that report a bureau score" + (b ? ", scores " + b : ""); out.push("<h3>" + pw.replace(/^./, function (m) { return m.toUpperCase(); }) + "</h3><p>" + positionSentence(offerPosition(pc, rate), "rate of " + rate.toFixed(2) + "%", pw, "pct") + "</p>"); }
  }
  $("noteBox").style.display = note ? "block" : "none"; if (note) $("note").value = note;
  $("out").innerHTML = out.join("") || "<p class=small>Choose the issuer and enter the rate you were offered.</p>";
}
fetch("/data/auto-offer-distribution.json").then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (d) {
  D = d; var fill = function (L) { var sel = $("shelf"), keep = sel.value; sel.innerHTML = "<option value=\"\">Choose…</option>"; d.shelves.map(function (s) { return [L[s.shelf] ? L[s.shelf] + " (filed as " + s.shelf + ")" : s.shelf, s.shelf]; }).sort().forEach(function (x) { var o = document.createElement("option"); o.value = x[1]; o.textContent = x[0]; sel.appendChild(o); }); sel.value = keep; };
  fill({}); fetch("/data/auto-shelf-labels.json").then(function (r) { return r.ok ? r.json() : null; }).then(function (j) { if (j && j.labels) { fill(j.labels); var q2 = new URLSearchParams(location.search); if (q2.get("shelf")) $("shelf").value = q2.get("shelf"); show(); } }).catch(function () {});
  $("cover").textContent = d.shelves.length + " issuers, " + d.shelves.reduce(function (a, s) { return a + s.loans_kept; }, 0).toLocaleString("en-US") + " loans, " + d.window + "; built " + d.generated + ".";
  var q = new URLSearchParams(location.search); ["shelf", "nu", "rate", "score"].forEach(function (k) { if (q.get(k)) $(k).value = q.get(k); }); show();
}).catch(function () { $("out").innerHTML = "<p class=small>The record of securitized auto loans is not published here yet.</p>"; });
["shelf", "nu", "rate", "score"].forEach(function (k) { $(k).addEventListener("input", show); $(k).addEventListener("change", show); });
$("copy").addEventListener("click", function () { var t = $("note"); t.select(); try { navigator.clipboard.writeText(t.value).then(function () { $("copied").textContent = "Copied."; }); } catch (e) { document.execCommand("copy"); $("copied").textContent = "Copied."; } });
var EXS = { rate: ["11.9", "7.49"], score: ["705", "640"] };
Object.keys(EXS).forEach(function (k, idx) { var el = $(k), list = EXS[k], i = 0, touched = false; el.addEventListener("focus", function () { touched = true; el.placeholder = "e.g. " + list[0]; }); el.placeholder = list[0];
  setTimeout(function () { setInterval(function () { if (touched) return; i = (i + 1) % (list.length + 1); el.placeholder = i < list.length ? list[i] : ""; }, 2400); }, 300 * idx); });
'''


def page():
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}label{display:block;margin:10px 0 4px;font-size:14px}input,select,textarea{width:100%;max-width:520px;padding:9px;border-radius:6px;border:1px solid rgba(255,255,255,.25);background:rgba(255,255,255,.06);color:inherit;font-size:15px}textarea{max-width:none;font-size:14px}input::placeholder{color:#b9b4a6;opacity:1}select option{color:#111}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    title = "Where does my car loan rate sit among the loans this lender actually wrote?"
    desc = "Enter the rate you were offered on a car loan, your credit score and new or used. The page places it among the loans that issuer sold into securities, by score band, from the loan-level files issuers file with the SEC. Nothing you enter leaves your browser."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | FinanceRateCalc</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="https://financeratecalc.com/where-does-my-car-loan-sit.html">
{style}</head><body>{nav}
<main style="max-width:920px;margin:0 auto;padding:24px 18px">
<h1>{title}</h1>
<p>A dealer quotes one rate. The lender behind it has written thousands of loans to people with your credit score, at many different rates, and reports each one to investors. This page places your rate among them. What you type stays in your browser.</p>
<p class="small" id="cover"></p>
<label for="shelf">Lender, as its securities are named in SEC filings</label><select id="shelf"><option value="">Choose…</option></select>
<p class="small" id="scoreNote"></p>
<label for="nu">Vehicle</label><select id="nu"><option value="used">Used</option><option value="new">New</option></select>
<label for="score">Your credit score</label><input id="score" inputmode="numeric">
<label for="rate">The rate you were offered, percent</label><input id="rate" inputmode="decimal">
<div id="out" style="margin-top:18px"></div>
<div id="noteBox" style="display:none;margin-top:18px"><h2>Ask about it</h2>
<p>At least half of the loans in this group were written at a lower rate. The note below states what the filings show and asks what the lender approved before any dealer addition. It is yours to edit and send; nothing is sent from this page.</p>
<textarea id="note" rows="14"></textarea>
<p><button id="copy" type="button" style="padding:9px 16px;border-radius:6px;border:1px solid rgba(255,255,255,.4);background:transparent;color:inherit;font-size:15px;cursor:pointer">Copy the note</button> <span class="small" id="copied"></span></p></div>
<h2>What a position does not tell you</h2>
<ul><li>Anything about loans that were not sold into these securities. A lender keeps some loans and sells others; the ones here are the ones it sold.</li>
<li>Why a loan was written at its rate. Income, the amount financed against the car's value, the term and the dealer all move it; only the score band and new or used are held fixed here.</li>
<li>Whether your offer is a good one, or what you will be offered elsewhere. A quote from a bank or credit union before you visit the dealer remains the strongest thing to bring.</li>
<li>Loans with a manufacturer-paid low rate are left out, so the figures are not pulled down by 0% promotions.</li></ul>
<p class="small">Source: asset-level files (form ABS-EE) filed with the SEC by the issuers of auto loan securities; the data file names each filing read and its sha256. Positions are brackets between published percentiles, not interpolated; issuers appear in name order, with no ranking. Definition <a href="/provenance/auto-offer-distribution/README.md">registered before the first run</a>. Data: <a href="/data/auto-offer-distribution.json">auto-offer-distribution.json</a>. All score bands in one table: <a href="/auto-loan-rates-by-credit-score.html">car loan rates by credit score</a>. For a car loan you are already paying: <a href="/where-did-my-car-loan-sit.html">where did my car loan rate sit</a>. To take the figures to a dealer: <a href="/car-loan-letter.html">a one-page letter for the finance office</a> ($27; seeing where a quote sits stays free). For a mortgage offer: <a href="/where-does-my-offer-sit.html">where does my offer sit</a>. FinanceRateCalc takes no money from lenders or dealers. This is arithmetic on public filings, not advice.</p>
</main><script>{SHARED}
{CARJS}{PAGE}</script></body></html>
'''


WORKER = os.path.join(ROOT, "worker", "index.js")
def worker_with_js():
    w = open(WORKER, encoding="utf-8").read(); a, b = "// car-loan:begin", "// car-loan:end"
    return w[:w.index(a)] + CARJS + w[w.index(b) + len(b):]


import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import car_loan_meta as M

def main():
    h = M.inject(page())
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h and open(WORKER, encoding="utf-8").read() == worker_with_js()
        print("car loan page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    nw = worker_with_js(); open(WORKER, "w", encoding="utf-8").write(nw)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__":
    main()
