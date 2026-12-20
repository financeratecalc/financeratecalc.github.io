#!/usr/bin/env python3
"""car-loan-letter.html: a quote placed among filed car loans, and a one-page letter for the dealer's finance office.

Free on the page: where the quoted rate sits and what the difference costs, from data/auto-offer-distribution.json, read in the
reader's browser. Paid: the full letter filled in with the reader's own figures ($27 once, Lemon Squeezy checkout; $20 through a link passed on by someone who bought it). The price is
stated above the form, before anything is typed. No figure is hidden: every rate on the page is also on the free rate pages.

Like loans: when the reader gives the car's price or book value, the comparison is made in the cell of data/auto-offer-twins.json that
matches new or used, score band, term band and amount financed against value (at least 300 loans; used only while that file names
the same base file checksum as the offer distribution). Without a value the page shows the score band alone, says that this is
not like with like, and offers no letter. With a value but no cell of 300 loans, the score band is used and the letter says so.
The letter is offered only when the quote is above the rate half of the loans in the cell used were written at or below.
Beside a like-loans result the page lists the middle rate of the neighbouring cells (same score band and term, each band of amount
financed against value) and says how much less would have to be financed to fall in the next band down. It calls this what
happened among filed loans and says it is not a promise of a rate. It states the
record and asks three questions. It predicts nothing and says nothing about whether the offer is fair. A lender is named only when the reader chooses the one
on their quote, and then the page and the letter state what that lender itself filed (its cell of the same data file), no more.
Below the result the page states what became of 2024 loans in the same score band by rate quarter (data/auto-outcomes-24m.json):
a record of past loans, said to be no forecast.
The reader's loan figures never leave the browser; the checkout receives none of them.
Measurement: the site's Google Analytics tag (the one of the hand pages, disclosed on privacy.html) and three event names
(letter_offered, letter_buy_click, letter_opened) with a source label taken from ?src= in the link. No loan figure is sent.
New-tool notices: a mailto link, no form; the reader writes from their own mail program (privacy.html says what is kept).
The bracket function is the one of the offer pages (build_offer_position_page.JS, offerPosition); no interpolation.
car-loan-letter-opened.html is where the store sends a buyer after payment: it marks the letter opened on that device and goes
to the letter page. It takes no query string, because the store's button link did not carry one through (a 404 on 2026-12-19).
--check compares both pages with what this script would write.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_offer_position_page import JS as SHARED
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "car-loan-letter.html"); OUT2 = os.path.join(ROOT, "car-loan-letter-opened.html")
CHECKOUT = "https://financeratecalc.lemonsqueezy.com/checkout/buy/a6bf37fe-22b4-49ae-9e1a-21971ac3197f"
PRICE = "$27"
FRIEND_PRICE = "$20"
FRIEND_CODE = "FRIEND"    # the Lemon Squeezy discount code ($7 off this product), active in the store since 2026-12-19
CSS = r'''<style>
:root{--ink:#0e1b2c;--mute:#5b6675;--line:#dfe4ea;--bg:#eef1f5;--hot:#c2341c}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.45 "Helvetica Neue",Inter,system-ui,sans-serif}
a{color:inherit}main{max-width:520px;margin:0 auto;padding:0 0 40px}
header{background:var(--ink);color:#fff;padding:16px 18px 30px}
.brand{font-size:13px;display:flex;justify-content:space-between;opacity:.8}.brand a{text-decoration:none}
h1{font-size:27px;line-height:1.14;letter-spacing:-.6px;margin:16px 0 8px}header p{margin:0;font-size:14.5px;opacity:.85}
.card{background:#fff;margin:-16px 14px 0;border-radius:14px;padding:16px;box-shadow:0 1px 0 var(--line),0 10px 28px rgba(14,27,44,.09)}
.price{font-size:13.5px;color:var(--mute);margin:0 0 12px}.price b{color:var(--ink)}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px 12px}label{display:block;font-size:12.5px;color:var(--mute);margin-bottom:3px}
input,select{width:100%;padding:10px;border:1px solid #c5ccd6;border-radius:8px;font:16px inherit;background:#fff;color:var(--ink)}
input:focus,select:focus,button:focus,a:focus{outline:3px solid #7aa7e0;outline-offset:1px}
#verdict{font-size:20px;line-height:1.2;font-weight:700;letter-spacing:-.3px;margin:18px 0 0}
.scale{position:relative;height:66px;margin:30px 4px 4px}.bar{position:absolute;left:0;right:0;top:30px;height:10px;border-radius:5px}
.tick{position:absolute;top:24px;width:2px;height:22px;background:var(--ink);opacity:.35}.tl{position:absolute;top:50px;font-size:11px;color:var(--mute);transform:translateX(-50%);white-space:nowrap}
.me{position:absolute;top:-4px;transform:translateX(-50%);text-align:center}.me b{display:inline-block;background:var(--hot);color:#fff;font-size:12.5px;padding:3px 8px;border-radius:999px;white-space:nowrap}.me i{display:block;width:2px;height:30px;background:var(--hot);margin:0 auto}
.stake{display:flex;align-items:baseline;gap:10px;margin-top:20px;padding-top:14px;border-top:1px solid var(--line)}.stake strong{font-size:38px;letter-spacing:-1.3px;line-height:1;color:var(--hot)}.stake span{font-size:13.5px;color:var(--mute);line-height:1.3}
.paper{position:relative;margin:18px 14px 0;background:#fff;border-radius:3px;padding:22px 20px 0;box-shadow:0 1px 0 var(--line),0 14px 34px rgba(14,27,44,.14);font:14px/1.55 Georgia,"Times New Roman",serif;overflow:hidden}
.paper:before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--ink)}
.meta{display:flex;justify-content:space-between;gap:10px;font:11.5px "Helvetica Neue",system-ui,sans-serif;color:var(--mute);border-bottom:1px solid var(--line);padding-bottom:9px;margin-bottom:12px}
.paper p{margin:0 0 10px;overflow-wrap:anywhere}.paper ol{margin:0 0 10px;padding-left:20px}.paper li{margin:5px 0}
table{width:100%;border-collapse:collapse;font:12.5px "Helvetica Neue",system-ui,sans-serif}td,th{padding:7px 3px;border-bottom:1px solid var(--line);text-align:right;font-variant-numeric:tabular-nums}
th{font-weight:600;color:var(--mute);font-size:11.5px}td:first-child,th:first-child{text-align:left}tr.mine td{font-weight:700;color:var(--hot)}
.locked{margin:14px -20px 0;padding:16px 20px 20px;background:#f6f8fa;border-top:1px dashed #b9c2cd;font:14px/1.4 "Helvetica Neue",system-ui,sans-serif}
.locked h2{margin:0 0 8px;font-size:13px;color:var(--mute);font-weight:600}.locked ul{margin:0 0 14px;padding-left:18px}.locked li{margin:6px 0}
button{width:100%;border:0;border-radius:10px;background:var(--ink);color:#fff;font:700 17px "Helvetica Neue",system-ui,sans-serif;padding:15px;display:flex;justify-content:space-between;cursor:pointer}
button.plain{background:#fff;color:var(--ink);border:1px solid var(--ink);justify-content:center;margin:0 0 20px}
.fine{font-size:12px;color:var(--mute);text-align:center;margin:9px 0 0}.sign{margin:22px 0 22px}
.trust{margin:20px 18px 0;font-size:12.5px;color:var(--mute);display:grid;grid-template-columns:1fr 1fr;gap:12px 14px}.trust b{display:block;color:var(--ink);font-size:14px}
.rest{margin:26px 18px 0;font-size:14px}.rest h2{font-size:17px;margin:0 0 6px}.rest li{margin:6px 0}.rest .small{font-size:12.5px;color:var(--mute)}
@media print{body{background:#fff}header,.card,.trust,.rest,.locked,button,.paper .fine{display:none!important}.paper{box-shadow:none;margin:0;padding:0;font-size:12.5pt}.paper:before{display:none}main{max-width:none}}
</style>'''
PAGEJS = r'''
var D = null, O = null, T = null, LABELS = {}, UNLOCK_KEY = "frc-letter-opened", DAYS = 30, SRC = "", OFFERED = false, FRIEND_CODE = "__FRIENDCODE__", FRIEND = false;
function ev(name) { try { gtag("event", name, { src: SRC || "none" }); } catch (e) {} }
function $(i) { return document.getElementById(i); }
function scoreBand(s) { s = Number(s); if (!(s >= 300 && s <= 850)) return null; return s < 580 ? "under 580" : s < 620 ? "580-619" : s < 660 ? "620-659" : s < 720 ? "660-719" : "720 and over"; }
function payment(P, r, n) { var i = r / 1200; return i === 0 ? P / n : P * i / (1 - Math.pow(1 + i, -n)); }
function usd(v) { return "$" + Math.round(v).toLocaleString("en-US"); }
function pct(v) { return (Math.round(v * 100) / 100).toFixed(2) + "%"; }
function opened() { try { var t = Number(localStorage.getItem(UNLOCK_KEY)); return t && Date.now() - t < DAYS * 864e5; } catch (e) { return false; } }
function markOpened() { try { localStorage.setItem(UNLOCK_KEY, String(Date.now())); } catch (e) {} ev("letter_opened"); show(); }
function termBand(n) { return n <= 60 ? "up to 60" : n <= 72 ? "61-72" : "73 and over"; }
function ltvBand(x) { return x <= 90 ? "up to 90" : x <= 110 ? "90-110" : x <= 130 ? "110-130" : "over 130"; }
function likeText(k) { var a = k.split("|"); return "a term of " + (a[2] === "up to 60" ? "up to 60" : a[2] === "61-72" ? "61 to 72" : "73 or more") + " months and an amount financed of " + (a[3] === "up to 90" ? "up to 90" : a[3] === "over 130" ? "over 130" : a[3].replace("-", " to ")) + " percent of the car's value"; }
function letterInputs() {
  var rate = parseFloat($("rate").value), P = parseFloat($("amount").value), n = parseInt($("term").value, 10), nu = $("nu").value, band = scoreBand($("score").value);
  if (!D || !isFinite(rate) || !(rate > 0 && rate < 40) || !(P >= 1000) || !(n >= 12 && n <= 96) || !band) return null;
  var cell = D.all_bureau_score_shelves[nu + "|" + band]; if (!cell) return null;
  var x = { rate: rate, P: P, n: n, nu: nu, band: band, cell: cell, pos: offerPosition(cell, rate), lender: null, bandCell: cell, like: null, value: parseFloat($("value").value), state: null };
  if (!(x.value >= 500)) x.value = null;
  if (x.value && T && T.base_file_sha256 === D.sha256) { var k = nu + "|" + band + "|" + termBand(n) + "|" + ltvBand(P / x.value * 100), tc = T.term_ltv[k]; if (tc) { x.cell = tc; x.pos = offerPosition(tc, rate); x.like = k; } }
  var stv = $("state").value; if (stv && T && T.base_file_sha256 === D.sha256 && T.state[nu + "|" + band + "|" + stv]) x.state = { code: stv, cell: T.state[nu + "|" + band + "|" + stv] };
  var S = D.shelves.filter(function (s) { return s.shelf === $("lender").value; })[0];
  if (S) { var lc = S.score_reads_as_bureau ? S.cells[nu + "|" + band] : null;
    x.lender = { shelf: S.shelf, label: LABELS[S.shelf] || S.shelf, cell: lc || null, pos: lc ? offerPosition(lc, rate) : null }; }
  return x;
}
function rowsOf(x) {
  var c = x.cell.percentiles, rows = [[x.rate, "Rate offered to me", "mine"], [c["75"], "Three quarters were at or below", ""], [c["50"], "Half were at or below", ""], [c["25"], "A quarter were at or below", ""]];
  return "<table><tr><th></th><th>Rate</th><th>Monthly</th><th>Interest</th></tr>" + rows.map(function (r) { var m = payment(x.P, r[0], x.n);
    return "<tr class='" + r[2] + "'><td>" + r[1] + "</td><td>" + pct(r[0]) + "</td><td>" + usd(m) + "</td><td>" + usd(m * x.n - x.P) + "</td></tr>"; }).join("") + "</table>";
}
function scaleOf(x) {
  var c = x.cell.percentiles, lo = c["5"], hi = c["95"], at = function (r) { return Math.max(0, Math.min(100, (r - lo) / (hi - lo) * 100)).toFixed(1); };
  var t = function (k, name) { return "<div class=tick style='left:" + at(c[k]) + "%'></div><div class=tl style='left:" + at(c[k]) + "%'>" + name + " " + c[k].toFixed(1) + "%</div>"; };
  return "<div class=scale aria-hidden=true><div class=bar style='background:linear-gradient(90deg,#1f6f4a 0%,#8fb39f " + at(c["50"]) + "%,#e6c7a1 " + at(c["75"]) + "%,#c2341c 100%)'></div>" + t("25", "quarter") + t("50", "half") + t("75", "\u00be") +
    "<div class=me style='left:" + at(x.rate) + "%'><b>You " + x.rate.toFixed(1) + "%</b><i></i></div></div>";
}
function since() { var m = /(\d{4})-(\d{2})/.exec(D.window || ""); return m ? "written since " + ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][Number(m[2]) - 1] + " " + m[1] : D.window; }
function who(x) { return x.cell.n.toLocaleString("en-US") + " " + x.nu + "-car loans " + since() + " to borrowers with a credit score of " + x.band.replace("-", " to ") + (x.like ? ", " + likeText(x.like) : ""); }
function stateLine(x) {
  if (!x.state) return ""; var c = x.state.cell.percentiles;
  return "<p class=price style='margin-top:14px'><b>In " + x.state.code + ":</b> among " + x.state.cell.n.toLocaleString("en-US") + " " + x.nu + "-car loans in this score band filed for borrowers there, a quarter were at or below " + pct(c["25"]) + ", half " + pct(c["50"]) + ", three quarters " + pct(c["75"]) + ". Matched on state and score only.</p>";
}
function neighbours(x) {
  if (!x.like) return ""; var a = x.like.split("|"), order = ["up to 90", "90-110", "110-130", "over 130"], lim = { "up to 90": 90, "90-110": 110, "110-130": 130 }, i = order.indexOf(a[3]);
  var cells = order.map(function (b) { var c = T.term_ltv[a[0] + "|" + a[1] + "|" + a[2] + "|" + b]; return c ? { b: b, c: c } : null; }).filter(Boolean); if (cells.length < 2) return "";
  var name = function (b) { return b === "up to 90" ? "up to 90%" : b === "over 130" ? "over 130%" : b.replace("-", " to ") + "%"; };
  var rows = cells.map(function (z) { return "<tr" + (z.b === a[3] ? " class=mine" : "") + "><td>" + name(z.b) + (z.b === a[3] ? " (this loan)" : "") + "</td><td>" + pct(z.c.percentiles["50"]) + "</td><td>" + z.c.n.toLocaleString("en-US") + "</td></tr>"; }).join("");
  var step = "";
  if (i > 0) { var down = order[i - 1], dc = T.term_ltv[a[0] + "|" + a[1] + "|" + a[2] + "|" + down], less = x.P - x.value * lim[down] / 100;
    if (dc && less > 0) step = " Financing " + usd(Math.ceil(less / 50) * 50) + " less would place this loan among those financed at " + name(down) + " of the car's value, where half were at or below " + pct(dc.percentiles["50"]) + "."; }
  return "<p class=price style='margin-top:14px'><b>Same score and term, by how much of the car's value is financed.</b></p><table><tr><th>Financed, of the car's value</th><th>Half at or below</th><th>Loans</th></tr>" + rows + "</table>" +
    "<p class=price style='margin-top:8px'>" + step + " This is what happened among filed loans. Borrowers who finance less differ in ways the files do not show, so it is not a promise of a rate.</p>";
}
function needValue() { return "<p class=price style='margin-top:14px'><b>Add the car's price or book value.</b> A loan for more than the car is worth carries a much higher rate than one for less, at the same credit score. With the value, the page compares your quote with loans like yours, and the letter is written from that comparison.</p>"; }
function lenderLine(x) {
  var L = x.lender; if (!L) return "";
  if (!L.cell) return "<p class=price style='margin-top:14px'>" + L.label + " filed too few " + x.nu + "-car loans in this score band, or does not report a bureau score, so nothing is said about its own loans.</p>";
  var c = L.cell.percentiles, head = "Among the " + L.cell.n.toLocaleString("en-US") + " such loans " + L.label + " itself filed: ";
  return "<p class=price style='margin-top:14px'><b>" + head + "</b>" + (L.pos.below_at_least >= 50 ? "at least " + L.pos.below_at_least + "% carried a lower rate than your quote." : "your quote is not high. Half of them were at or below " + pct(c["50"]) + ".") +
    " A quarter were at or below " + pct(c["25"]) + ", half " + pct(c["50"]) + ", three quarters " + pct(c["75"]) + ".</p>";
}
function outcomeLine(x) {
  var rows = O && O.by_score_band && O.by_score_band[x.band]; if (!rows) return "";
  var lo = rows.filter(function (r) { return r.rate_quarter === "lowest rates"; })[0], hi = rows.filter(function (r) { return r.rate_quarter === "highest rates"; })[0]; if (!lo || !hi) return "";
  var N = rows.reduce(function (a, r) { return a + r.loans; }, 0), f = function (v) { return (Math.round(v * 1000) / 10).toFixed(1) + "%"; };
  return "<p class=price style='margin-top:14px'><b>What became of loans like these.</b> Among " + N.toLocaleString("en-US") + " loans in this score band first filed in 2024 and followed for " + O.window_days_after_first_filing +
    " days, the quarter written at the highest rates, compared within groups of like loans, had " + f(hi.share_failed) + " charged off or repossessed; the quarter at the lowest rates, " + f(lo.share_failed) +
    ". A record of past loans, not a forecast for yours. <a href='/car-loan-outcomes-by-rate.html'>How this was read</a>.</p>";
}
function show() {
  var x = letterInputs(), v = $("verdict"), g = $("graph"), p = $("paper");
  if (!x) { v.textContent = D ? "Enter the rate, amount, term and your credit score." : ""; g.innerHTML = ""; p.style.display = "none"; return; }
  var noValue = !x.value, med = x.cell.percentiles["50"], above = x.pos.below_at_least >= 50, mine = payment(x.P, x.rate, x.n) * x.n, mid = payment(x.P, med, x.n) * x.n;
  if (!above) {
    v.textContent = x.rate <= med ? "Your quote is at or below the rate half of these borrowers were given." : "Your quote is close to the middle of what these borrowers were given.";
    g.innerHTML = scaleOf(x) + "<p class=price style='margin-top:14px'>Among " + who(x) + ". There is nothing here for a letter to ask, so none is offered.</p>" + (noValue ? needValue() : "") + stateLine(x) + lenderLine(x); p.style.display = "none"; return;
  }
  if (noValue) {
    v.textContent = "Among borrowers in your score band, at least " + x.pos.below_at_least + "% were given a lower rate. Score is not the whole comparison.";
    g.innerHTML = scaleOf(x) + needValue() + stateLine(x) + lenderLine(x); p.style.display = "none"; return;
  }
  v.textContent = x.like ? "At least " + x.pos.below_at_least + "% of loans like yours were written at a lower rate." : "At least " + x.pos.below_at_least + "% of borrowers in your score band were given a lower rate.";
  g.innerHTML = scaleOf(x) + "<div class=stake><strong>" + usd(mine - mid) + "</strong><span>more interest than at the rate half of them were at or below (" + pct(med) + "), over " + x.n + " months</span></div>" + "<p class=price style='margin-top:14px'>" + (x.like ? "Like yours means: " + x.nu + " car, credit score " + x.band + ", " + likeText(x.like) + ". " + x.cell.n.toLocaleString("en-US") + " such loans." : "Fewer than 300 filed loans match your term and amount against value, so this compares on score band and new or used only.") + "</p>" + neighbours(x) + stateLine(x) + lenderLine(x) + outcomeLine(x);
  var head = "<div class=meta><span>To: Finance office</span><span>Data " + D.generated + " \u00b7 sha256 " + (x.like ? T.sha256 : D.sha256).slice(0, 8) + "\u2026" + (x.like ? T.sha256 : D.sha256).slice(-4) + "</span></div>" +
    "<p><b>Re: " + pct(x.rate) + " APR, " + x.n + " months, " + usd(x.P) + ", " + x.nu + " vehicle</b></p>" +
    "<p>Before I sign, I would like us to look at the public record together. Lenders that sell their car loans to investors file each loan with the U.S. Securities and Exchange Commission. Among " + who(x) + ":</p>" + rowsOf(x);
  var body = opened() ?
    (x.lender && x.lender.cell && x.lender.pos.below_at_least >= 50 ? "<p style='margin-top:12px'>The lender named on my quote is " + x.lender.label + ", which files its loans as " + x.lender.shelf + ". Among the " + x.lender.cell.n.toLocaleString("en-US") + " " + x.nu + "-car loans it filed, " + since() + ", to borrowers in the same score band, a quarter were at or below " + pct(x.lender.cell.percentiles["25"]) + ", half at or below " + pct(x.lender.cell.percentiles["50"]) + " and three quarters at or below " + pct(x.lender.cell.percentiles["75"]) + ". The rate I have been offered is above the rate at least " + x.lender.pos.below_at_least + "% of them received.</p>" : "") +
    "<p style='margin-top:12px'>Among the loans in the table, the rate I have been offered is above the rate at least " + x.pos.below_at_least + "% of these borrowers received." + (x.like ? "" : " The table matches on credit score and new or used only; too few filed loans match my term and amount against value to say more.") + " I am not saying the offer is wrong. These files do not show income, where the down payment came from or the car itself, and they cover only loans that were sold to investors. I am asking three things before I decide:</p>" +
    "<ol><li>What rate did the lender approve for me, before anything the dealership adds? Half of the loans in the table were written at or below " + pct(x.cell.percentiles["50"]) + ".</li><li>Which lender is this offer from, and is another approval available today?</li><li>If I come back with my own financing at a lower rate, does the price of the car stay the same?</li></ol>" +
    "<p>Every figure above can be checked against the file it came from: financeratecalc.com/data/" + (x.like ? "auto-offer-twins.json, sha256 " + T.sha256 : "auto-offer-distribution.json, sha256 " + D.sha256) + ". The file lists each SEC filing that was read.</p>" +
    "<p class=sign>Signed: ______________________ &nbsp; Date: ____________</p><button class=plain onclick='window.print()'>Print the letter</button>" + (FRIEND_CODE ? "<p class=fine style='margin:0 0 20px'>Know someone buying a car? This link gives them the letter for __FRIENDPRICE__: <a href='/car-loan-letter.html?friend=1&src=friend'>financeratecalc.com/car-loan-letter.html?friend=1&amp;src=friend</a></p>" : "") :
    "<div class=locked><h2>In the full letter</h2><ul><li>These figures and the rest of the letter on one printable page</li><li>Three questions to ask before you sign, starting with the rate the lender approved before anything the dealership adds</li><li>If you chose your lender above and your quote is high among its own loans, what that lender itself filed</li><li>The full checksum of the data file, so the finance office can check every figure itself</li></ul>" +
    "<button id=buy><span>Open my letter</span><span>" + (FRIEND ? "__FRIENDPRICE__" : "__PRICE__") + "</span></button>" + (FRIEND ? "<p class=fine>A friend passed this on: __FRIENDPRICE__ instead of __PRICE__.</p>" : "") + "<p class=fine>One payment. No account, no subscription. Your loan figures stay on this device; the checkout never receives them. <a href='/refund.html'>Refunds</a>.</p></div>";
  p.innerHTML = head + body; p.style.display = "block"; if (!OFFERED && !opened()) { OFFERED = true; ev("letter_offered"); }
  var b = $("buy"); if (b) b.addEventListener("click", buy);
}
function buy() {
  ev("letter_buy_click"); var ps = []; if (SRC) ps.push("checkout[custom][src]=" + SRC); if (FRIEND) ps.push("checkout[discount_code]=" + FRIEND_CODE);
  var url = "__CHECKOUT__" + (ps.length ? "?" + ps.join("&") : ""), done = false, fallback = function () { if (!done) { done = true; window.open(url, "_blank", "noopener"); } };
  var go = function () { try { if (window.createLemonSqueezy) window.createLemonSqueezy();
      window.LemonSqueezy.Setup({ eventHandler: function (e) { if (e && e.event === "Checkout.Success") markOpened(); } }); done = true; window.LemonSqueezy.Url.Open(url); } catch (e) { done = false; fallback(); } };
  if (window.LemonSqueezy) return go();
  var s = document.createElement("script"); s.src = "https://app.lemonsqueezy.com/js/lemon.js"; s.onload = go; s.onerror = fallback; document.head.appendChild(s); setTimeout(function () { if (!window.LemonSqueezy) fallback(); }, 5000);
}
fetch("/data/auto-offer-distribution.json").then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (d) {
  D = d; var all = 0; Object.keys(d.all_bureau_score_shelves).forEach(function (k) { if (k.indexOf("|all scores") > 0) all += d.all_bureau_score_shelves[k].n; });
  var sel = $("lender"), fill = function () { var keep = sel.value; sel.innerHTML = "<option value=''>Not sure / not listed</option>" + d.shelves.map(function (s) { return [LABELS[s.shelf] || s.shelf, s.shelf]; }).sort(function (a, b) { return a[0] < b[0] ? -1 : 1; }).map(function (a) { return "<option value=\"" + a[1] + "\">" + a[0] + "</option>"; }).join(""); sel.value = keep; };
  fill(); fetch("/data/auto-shelf-labels.json").then(function (r) { return r.ok ? r.json() : null; }).then(function (j) { if (j && j.labels) { LABELS = j.labels; fill(); show(); } }).catch(function () {});
  fetch("/data/auto-offer-twins.json").then(function (r) { return r.ok ? r.json() : null; }).then(function (j) { if (j) { T = j; var ss = {}, sl = $("state"), keep = sl.value; Object.keys(j.state).forEach(function (k) { ss[k.split("|")[2]] = 1; });
    sl.innerHTML = "<option value=''>Any</option>" + Object.keys(ss).sort().map(function (c) { return "<option>" + c + "</option>"; }).join(""); sl.value = keep || q.get("state") || ""; show(); } }).catch(function () {});
  fetch("/data/auto-outcomes-24m.json").then(function (r) { return r.ok ? r.json() : null; }).then(function (j) { if (j) { O = j; show(); } }).catch(function () {});
  $("total").textContent = all.toLocaleString("en-US") + " loans on record"; $("totalnote").textContent = "from " + d.shelves.length + " issuers, " + since();
  var q = new URLSearchParams(location.search);
  try { var sv = (q.get("src") || "").toLowerCase(); if (/^[a-z0-9-]{1,24}$/.test(sv)) sessionStorage.setItem("frc-src", sv); SRC = sessionStorage.getItem("frc-src") || "";
    if (FRIEND_CODE && q.get("friend") === "1") sessionStorage.setItem("frc-friend", "1"); FRIEND = !!FRIEND_CODE && sessionStorage.getItem("frc-friend") === "1"; } catch (e) {}
  if (q.get("paid") === "1") { try { localStorage.setItem(UNLOCK_KEY, String(Date.now())); } catch (e) {} ev("letter_opened"); history.replaceState(null, "", location.pathname); }
  ["rate", "amount", "term", "nu", "score", "value"].forEach(function (k) { if (q.get(k)) $(k).value = q.get(k); }); show();
}).catch(function () { $("verdict").textContent = "The record of securitized car loans could not be loaded. Try again in a moment."; });
["rate", "amount", "term", "nu", "score", "lender", "value", "state"].forEach(function (k) { $(k).addEventListener("input", show); $(k).addEventListener("change", show); });
'''.replace("__CHECKOUT__", CHECKOUT).replace("__PRICE__", PRICE).replace("__FRIENDPRICE__", FRIEND_PRICE).replace("__FRIENDCODE__", FRIEND_CODE)



# Example figures typed into the empty boxes as placeholders, one quote after another. They are placeholders only: nothing is
# submitted or computed from them, they stop when a box is used, and they stand still when the visitor asks for reduced motion.
HINTJS = r"""
(function () {
  var ex = [{rate: "18.9", score: "690", amount: "25,000", value: "21,000"}, {rate: "9.4", score: "735", amount: "32,000", value: "36,000"}, {rate: "22.5", score: "610", amount: "18,500", value: "15,000"}];
  var ids = ["rate", "score", "amount", "value"], el = {}, k = 0, timer = null, still = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  ids.forEach(function (id) { el[id] = document.getElementById(id); });
  function used() { return ids.some(function (id) { return el[id].value !== "" || document.activeElement === el[id]; }); }
  function show(q, n) { var left = n; ids.forEach(function (id) { var t = q[id]; el[id].placeholder = "e.g. " + t.slice(0, Math.max(0, Math.min(t.length, left))); left -= t.length; }); }
  function total(q) { return ids.reduce(function (a, id) { return a + q[id].length; }, 0); }
  function clear() { ids.forEach(function (id) { el[id].placeholder = ""; }); }
  if (still) { show(ex[0], 99); return; }
  var n = 0, hold = 0;
  timer = setInterval(function () {
    if (used()) { ids.forEach(function (id) { el[id].placeholder = "e.g. " + ex[0][id]; }); return; }
    var q = ex[k % ex.length], T = total(q);
    if (n <= T) { show(q, n); n++; } else if (hold < 22) { hold++; } else { n = 0; hold = 0; k++; }
  }, 90);
})();
"""

def page():
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read(); i = src.index("<!-- Google tag"); tag = src[i:src.index("</script>", src.index("gtag('config'", i)) + 9]
    title = "Is my car loan rate high? See where it sits, and take a letter to the dealer"
    desc = ("Enter a car loan quote and your credit score. The page shows, free, where the rate sits among loans lenders filed with the SEC and what the difference costs. "
            "A one-page letter for the dealer's finance office, filled in with your figures, is " + PRICE + ". Your loan figures stay on your device.")
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | FinanceRateCalc</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="https://financeratecalc.com/car-loan-letter.html">
{CSS}{tag}</head><body><main>
<header><div class="brand"><a href="/">FinanceRateCalc</a><a href="/auto-loan-rates-by-credit-score.html">Car loan record</a></div>
<h1>Is the rate on your car loan quote high?</h1>
<p>See where it sits among loans that lenders actually wrote and filed with the SEC, before you sign.</p></header>
<div class="card">
<p class="price"><b>Seeing where you stand is free.</b> The letter for the dealer's finance office is {PRICE}, one payment.</p>
<div class="grid">
<div><label for="rate">Quoted rate, APR %</label><input id="rate" inputmode="decimal" autocomplete="off"></div>
<div><label for="score">Your credit score</label><input id="score" inputmode="numeric" autocomplete="off"></div>
<div><label for="amount">Amount financed, $</label><input id="amount" inputmode="decimal" autocomplete="off"></div>
<div><label for="value">Car's price or book value, $</label><input id="value" inputmode="decimal" autocomplete="off"></div>
<div><label for="term">Term, months</label><input id="term" inputmode="numeric" autocomplete="off" value="72"></div>
<div><label for="state">Your state (optional)</label><select id="state"><option value="">Any</option></select></div>
<div><label for="nu">Vehicle</label><select id="nu"><option value="used">Used</option><option value="new">New</option></select></div>
<div><label for="lender">Lender on the quote (optional)</label><select id="lender"><option value="">Not sure / not listed</option></select></div>
</div>
<p id="verdict" aria-live="polite"></p><div id="graph"></div></div>
<div class="paper" id="paper" style="display:none"></div>
<div class="trust"><div><b id="total">Loans on record</b><span id="totalnote"></span></div><div><b>SEC filings</b>every figure traces to a filed loan file</div><div><b>No lender pays us</b>no ads, no referrals to lenders, no lead forms</div><div><b>Not a verdict</b>the letter states the record and asks; it accuses no one</div></div>
<div class="rest"><h2>What this does not tell you</h2>
<ul><li>Whether your offer is fair. Income, where the down payment came from, the car itself and the dealer all move a rate, and none of them is in these files. Loans are matched on new or used, credit score band, term band and the amount financed against the car's value, no further.</li>
<li>That the value you type is the one a lender would use. The files carry the value the lender recorded; a price and a book value can differ.</li>
<li>That a lower rate is available to you. A position among past loans is not an offer and not a prediction.</li>
<li>That your quote comes from the lender you chose. The page takes your word for it; a dealer can place a loan with several lenders.</li>
<li>Anything about lenders that keep their loans. Banks and credit unions that do not sell loans to investors are not in the files.</li>
<li>Loans with a manufacturer-paid low rate are left out, so 0% promotions do not pull the figures down.</li></ul>
<p><a href="mailto:press@financeratecalc.com?subject=Tell%20me%20about%20new%20tools&amp;body=Please%20email%20me%20when%20FinanceRateCalc%20adds%20a%20new%20tool.">Email me when a new tool comes out</a>. It opens your own mail program; your address is used for that and nothing else, and a reply saying stop ends it.</p>
<p class="small">Not at the dealer yet? <a href="/car-loan-sheet.html">Take a filled-in sheet with you</a>, free. Positions are brackets between published percentiles, not interpolated. Data: <a href="/data/auto-offer-distribution.json">auto-offer-distribution.json</a>, which names every filing read, and its finer cut <a href="/data/auto-offer-twins.json">auto-offer-twins.json</a> (<a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-offer-twins/README.md">definition registered before it was read</a>). The same figures are free in the monthly <a href="/car-loan-rate-record.html">car loan rate record</a>, on <a href="/auto-loan-rates-by-credit-score.html">car loan rates by credit score</a> and <a href="/where-does-my-car-loan-sit.html">where does my car loan sit</a>. This page is not financial advice and FinanceRateCalc is not a lender or a broker. <a href="/terms.html">Terms</a> · <a href="/privacy.html">Privacy</a> · <a href="/refund.html">Refunds</a>.</p></div>
</main><script>{SHARED}
{PAGEJS}{HINTJS}</script></body></html>
'''


def opened_page():
    return '''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Your letter is open | FinanceRateCalc</title><meta name="robots" content="noindex">
<script>try { localStorage.setItem("frc-letter-opened", String(Date.now())); } catch (e) {} location.replace("/car-loan-letter.html");</script></head>
<body><p style="font:14px system-ui;margin:20px"><a href="/">FinanceRateCalc</a></p><p style="font:16px system-ui;margin:20px">Your letter is open. <a href="/car-loan-letter.html">Go to the letter page</a> and enter your figures.</p></body></html>
'''


import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import car_loan_meta as M

def main():
    h = M.inject(page()); h2 = opened_page()
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h and os.path.exists(OUT2) and open(OUT2, encoding="utf-8").read() == h2
        print("car loan letter page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(OUT2, "w", encoding="utf-8").write(h2)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__":
    main()
