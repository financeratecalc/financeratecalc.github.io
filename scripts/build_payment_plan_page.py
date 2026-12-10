#!/usr/bin/env python3
"""what-rate-is-this-payment-plan.html: the yearly rate behind a payment plan that states no rate.

A seller or funder gives a plan (so many payments of so much, perhaps the first one today, perhaps a fee or a factor rate)
and no interest rate. This page solves for the rate at which those payments are worth the money actually received.
The solver is the JS below; the same arithmetic is written again in Python (solve) and the two are compared by
scripts/check_payment_plan.mjs, which also reads the example figures printed on the page.   --check compares the page.
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "what-rate-is-this-payment-plan.html")
PPY = {"monthly": 12, "weekly": 52, "business-daily": 252, "daily": 365}
EX = [dict(label="Twelve payments of $105 for a $1,200 purchase, the first one paid today", amount=1200, payment=105, n=12, freq="monthly", first_today=True, fee=0),
      dict(label="A $50,000 advance at a 1.30 factor rate, repaid in 152 business-day payments", amount=50000, payment=round(50000 * 1.30 / 152, 2), n=152, freq="business-daily", first_today=False, fee=0),
      dict(label="A $10,000 loan with a $1,300 fixed fee, repaid in 26 weekly payments, $200 taken from the proceeds", amount=10000, payment=round(11300 / 26, 2), n=26, freq="weekly", first_today=False, fee=200)]
JS = r'''// payment-plan:begin
function planRate(v) {
  // v: amount (stated price or advance), payment, n (number of payments), freq, first_today (bool), fee (taken from the proceeds)
  var ppy = { monthly: 12, weekly: 52, "business-daily": 252, daily: 365 }[v.freq];
  if (!ppy || !(v.amount > 0) || !(v.payment > 0) || !(v.n >= 1)) return { verdict: "needs", missing: "amount, payment, number of payments and how often they fall" };
  var received = v.amount - (v.fee || 0) - (v.first_today ? v.payment : 0), m = v.n - (v.first_today ? 1 : 0), total = v.payment * v.n + 0, later = v.payment * m;
  if (!(received > 0) || m < 1) return { verdict: "not_checked", why: "nothing is left to repay after the first payment and the fee" };
  var out = { verdict: "ok", received: received, payments_after_today: m, total_paid: total, cost: later - received, periods_per_year: ppy,
    flat_rate_pct: (total - v.amount) / v.amount / (v.n / ppy) * 100 };
  if (later <= received) { out.periodic_rate = 0; out.nominal_pct = 0; out.effective_pct = 0; out.note = "the later payments do not exceed the money received"; return out; }
  var lo = 0, hi = 1;
  function pv(i) { return v.payment * (1 - Math.pow(1 + i, -m)) / i; }
  while (pv(hi) > received && hi < 1e6) hi *= 2;
  for (var k = 0; k < 200; k++) { var mid = (lo + hi) / 2; if (pv(mid) > received) lo = mid; else hi = mid; }
  var i = (lo + hi) / 2;
  out.periodic_rate = i; out.nominal_pct = i * ppy * 100; out.effective_pct = (Math.pow(1 + i, ppy) - 1) * 100;
  return out;
}
// payment-plan:end'''


def solve(v):
    ppy = PPY[v["freq"]]; received = v["amount"] - v.get("fee", 0) - (v["payment"] if v["first_today"] else 0); m = v["n"] - (1 if v["first_today"] else 0)
    total = v["payment"] * v["n"]; later = v["payment"] * m
    pv = lambda i: v["payment"] * (1 - (1 + i) ** -m) / i
    lo, hi = 0.0, 1.0
    while pv(hi) > received and hi < 1e6: hi *= 2
    for _ in range(200):
        mid = (lo + hi) / 2
        if pv(mid) > received: lo = mid
        else: hi = mid
    i = (lo + hi) / 2
    return dict(received=received, m=m, total=total, cost=later - received, flat=(total - v["amount"]) / v["amount"] / (v["n"] / ppy) * 100, nominal=i * ppy * 100, effective=((1 + i) ** ppy - 1) * 100)


def page():
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}table{border-collapse:collapse;width:100%;margin:12px 0}td,th{border-bottom:1px solid rgba(255,255,255,.12);padding:7px 8px;text-align:left;font-size:14px}label{display:block;margin:10px 0 4px;font-size:14px}input,select{width:100%;max-width:520px;padding:9px;border-radius:6px;border:1px solid rgba(255,255,255,.25);background:rgba(255,255,255,.06);color:inherit;font-size:15px}input[type=checkbox]{width:auto}input::placeholder{color:#b9b4a6;opacity:1}#o b{font-size:20px}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    rows = ""
    for e in EX:
        r = solve(e)
        rows += f"<tr><td>{e['label']}</td><td>${r['received']:,.0f}</td><td>${r['cost']:,.0f}</td><td>{r['flat']:.1f}%</td><td>{r['nominal']:.1f}%</td><td>{r['effective']:.1f}%</td></tr>"
    title = "What rate is this payment plan? The yearly rate behind payments that state none"
    desc = "Enter a payment plan: the amount, the payments, how often they fall, whether the first is paid today, any fee. The page solves for the yearly rate at which those payments are worth the money you actually receive. Works for instalment plans, fixed-fee loans and factor-rate advances."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | FinanceRateCalc</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="https://financeratecalc.com/what-rate-is-this-payment-plan.html">
{style}</head><body>{nav}
<main style="max-width:920px;margin:0 auto;padding:24px 18px">
<h1>What rate is this payment plan?</h1>
<p>Some offers state a payment plan and no interest rate: twelve payments with the first one today, a "fixed fee" instead of interest, a factor rate. The rate is still there. It is the rate at which the payments are worth the money you actually walk away with. Enter the plan; what you type stays in your browser.</p>
<label for="amount">Amount: the price financed, the loan or the advance, USD</label><input id="amount" inputmode="decimal">
<label for="payment">Each payment, USD</label><input id="payment" inputmode="decimal">
<label for="n">Number of payments</label><input id="n" inputmode="numeric">
<label for="freq">How often</label><select id="freq"><option value="monthly">Every month</option><option value="weekly">Every week</option><option value="business-daily">Every business day</option><option value="daily">Every day</option></select>
<label><input id="first_today" type="checkbox"> The first payment is made today</label>
<label for="fee">Fee taken out of the money you receive, USD (optional)</label><input id="fee" inputmode="decimal">
<label for="factor">Or: a factor rate (for example 1.30); the payment is worked out from it</label><input id="factor" inputmode="decimal">
<div id="o" style="margin-top:18px"></div>
<h2>Three plans, worked</h2>
<table><thead><tr><th>Plan</th><th>Money received</th><th>Cost</th><th>Cost per year as a share of the amount</th><th>Yearly rate (periodic rate times periods)</th><th>Yearly rate, compounded</th></tr></thead><tbody>{rows}</tbody></table>
<p>The fourth column is the figure a seller tends to quote: the fee divided by the amount and the time. It treats the whole amount as owed until the last day. The fifth and sixth count what is true of every such plan: each payment returns part of the money, so the cost is carried by a balance that keeps shrinking.</p>
<h2>What this is and is not</h2>
<ul><li>It is arithmetic on the plan you enter. Business-day plans are counted as 252 payments a year; that is a convention, stated here so the figure can be repeated.</li>
<li>It is not a Regulation Z disclosure, and the "yearly rate" here is not the APR a lender must print, which follows rules of its own.</li>
<li>A plan repaid as a percent of sales has no fixed schedule; the rate depends on how fast the sales come. Enter the schedule you expect and the result holds for that schedule only.</li>
<li>It does not say whether to take the offer.</li></ul>
<p class="small">To see what a rate costs in total, after inflation and in hours of work: <a href="/true-cost-of-a-loan.html">the true cost of a loan</a>. FinanceRateCalc takes no money from lenders or funders.</p>
</main><script>{JS}
function $(i) {{ return document.getElementById(i); }}
function num(i) {{ var x = parseFloat(String($(i).value).replace(/[,$\\s]/g, "")); return isFinite(x) ? x : NaN; }}
function pc(x) {{ return x.toFixed(1) + "%"; }}
function usd(x) {{ return "$" + Math.round(x).toLocaleString("en-US"); }}
function show() {{
  var v = {{ amount: num("amount"), payment: num("payment"), n: num("n"), freq: $("freq").value, first_today: $("first_today").checked, fee: num("fee") || 0 }}, f = num("factor");
  if (isFinite(f) && f > 1 && v.amount > 0 && v.n >= 1 && !isFinite(v.payment)) v.payment = v.amount * f / v.n;
  var r = planRate(v), o = $("o");
  if (r.verdict !== "ok") {{ o.innerHTML = "<p class=small>" + (r.verdict === "needs" ? "Enter the " + r.missing + "." : r.why) + "</p>"; return; }}
  o.innerHTML = "<p>Yearly rate behind this plan: <b>" + pc(r.nominal_pct) + "</b> (" + pc(r.effective_pct) + " compounded).</p><ul><li>You receive " + usd(r.received) + " and pay " + usd(r.payment_total || v.payment * r.payments_after_today) + " in " + r.payments_after_today + " later payments of " + usd(v.payment) + ": a cost of " + usd(r.cost) + ".</li><li>Quoted the simple way (cost divided by the amount and the time), the same plan sounds like " + pc(r.flat_rate_pct) + " a year.</li></ul>";
}}
var q = new URLSearchParams(location.search);
["amount", "payment", "n", "freq", "fee", "factor"].forEach(function (k) {{ if (q.get(k)) $(k).value = q.get(k); $(k).addEventListener("input", show); $(k).addEventListener("change", show); }});
if (q.get("first_today") === "1") $("first_today").checked = true; $("first_today").addEventListener("change", show);
var EXS = {{ amount: ["1200", "50000"], payment: ["105", "427.63"], n: ["12", "152"], fee: ["0", "200"], factor: ["1.30"] }};
Object.keys(EXS).forEach(function (k, idx) {{
  var el = $(k), list = EXS[k], i = 0, touched = false;
  el.addEventListener("focus", function () {{ touched = true; el.placeholder = "e.g. " + list[0]; }});
  el.placeholder = list[0];
  setTimeout(function () {{ setInterval(function () {{ if (touched) return; i = (i + 1) % (list.length + 1); el.placeholder = i < list.length ? list[i] : ""; }}, 2400); }}, 300 * idx);
}});
show();
</script></body></html>
'''


def main():
    h = page()
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h
        print("payment plan page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    if "--examples" in sys.argv:
        print(json.dumps([dict(e, **solve(e)) for e in EX])); return
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__":
    main()
