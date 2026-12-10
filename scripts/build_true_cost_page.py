#!/usr/bin/env python3
"""true-cost-of-a-loan.html: three rates for one loan (stated, all-in, after inflation) and the gap against a return
the reader enters. The page calculates in the browser and sends nothing anywhere. Every input is the reader's own
figure or a named assumption; the page prints no official amount, so it needs no receipt. It gives no advice.

  python3 scripts/build_true_cost_page.py [--check]
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "true-cost-of-a-loan.html")
EX = dict(amount=20000, rate=9.5, months=48, fee_pct=3.0, fee_month=12, infl=3.0, ret=4.5, tax=22.0)   # the worked example; all assumed

def calc(amount, rate, months, fee_pct, fee_month, infl, ret, tax):
    r = rate / 1200; pmt = amount * r / (1 - (1 + r) ** -months) if r else amount / months
    net = amount * (1 - fee_pct / 100); out = pmt + fee_month
    pv = lambda i: sum(out / (1 + i) ** t for t in range(1, months + 1))
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if pv(mid) > net: lo = mid
        else: hi = mid
    i = (lo + hi) / 2; stated = (1 + r) ** 12 - 1; allin = (1 + i) ** 12 - 1; real = (1 + allin) / (1 + infl / 100) - 1
    a = ret / 100 * (1 - tax / 100); j = (1 + a) ** (1 / 12) - 1
    npv = net - (pv(j) if j else out * months)
    bal, wal = amount, 0.0
    for t in range(1, months + 1):
        princ = pmt - bal * r; wal += t * princ; bal -= princ
    return dict(pmt=pmt, net=net, paid=out * months, stated=stated * 100, allin=allin * 100, real=real * 100, after_tax=a * 100,
                gap=a * 100 - allin * 100, breakeven=allin * 100 / (1 - tax / 100) if tax < 100 else float("inf"), npv=npv, life=wal / amount / 12)

JS = r"""
function calc(v){var r=v.rate/1200,n=v.months,pmt=r?v.amount*r/(1-Math.pow(1+r,-n)):v.amount/n,net=v.amount*(1-v.fee_pct/100),out=pmt+v.fee_month;
function pv(i){var s=0;for(var t=1;t<=n;t++)s+=out/Math.pow(1+i,t);return s}
var lo=0,hi=1;for(var k=0;k<200;k++){var mid=(lo+hi)/2;if(pv(mid)>net)lo=mid;else hi=mid}
var i=(lo+hi)/2,stated=Math.pow(1+r,12)-1,allin=Math.pow(1+i,12)-1,real=(1+allin)/(1+v.infl/100)-1,a=v.ret/100*(1-v.tax/100),j=Math.pow(1+a,1/12)-1,
npv=net-(j?pv(j):out*n),bal=v.amount,wal=0;for(var t=1;t<=n;t++){var p=pmt-bal*r;wal+=t*p;bal-=p}
return {pmt:pmt,net:net,paid:out*n,stated:stated*100,allin:allin*100,real:real*100,after_tax:a*100,gap:a*100-allin*100,breakeven:v.tax<100?allin*100/(1-v.tax/100):Infinity,npv:npv,life:wal/v.amount/12}}
"""
def money(x): return ("-" if x < 0 else "") + "$" + f"{abs(x):,.0f}"
def page():
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}.three{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:14px 0}.box{border:1px solid rgba(255,255,255,.14);border-radius:8px;padding:12px}.box b{display:block;font-size:26px;margin-top:4px}label{display:block;font-size:13px;margin-top:10px}input{width:100%;padding:8px;background:#11141b;color:#e8e4d8;border:1px solid rgba(255,255,255,.2);border-radius:6px;font-size:15px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]; e = calc(**EX)
    fields = [("amount", "Loan amount ($)", 100), ("rate", "Stated interest rate (% a year)", 0.05), ("months", "Term (months)", 1), ("fee_pct", "Upfront fee (% of the loan, taken from the proceeds)", 0.1),
              ("fee_month", "Insurance or account fee ($ a month)", 1), ("infl", "Inflation you expect (% a year)", 0.1), ("ret", "Return you expect on the money (% a year)", 0.1), ("tax", "Tax on that return (%)", 1)]
    inputs = "".join(f'<label>{lab}<input id="f_{k}" type="number" step="{st}" min="0" value="{EX[k]}"></label>' for k, lab, st in fields)
    title = "The true cost of a loan: stated rate, all-in rate, and the rate after inflation"
    desc = "Three rates for one loan: the rate you are quoted, the rate once fees and insurance are counted, and that rate after inflation. Then the gap against what the borrowed money could earn. Calculated in your browser."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | FinanceRateCalc</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="https://financeratecalc.com/true-cost-of-a-loan.html">
{style}</head><body>{nav}
<main style="max-width:920px;margin:0 auto;padding:24px 18px">
<h1>The true cost of a loan</h1>
<p>Most people compare loans by the interest rate alone. The rate leaves out the fee taken from the proceeds, the insurance added to each payment, how long the money is really in your hands, and inflation. This page puts three rates side by side for one loan, then shows the gap against what the same money could earn.</p>
<div class="grid">{inputs}</div>
<div class="three">
<div class="box">1. The rate you are quoted<b id="o_stated"></b><span class="small">compounded monthly, so it can be compared with the next two</span></div>
<div class="box">2. All-in rate<b id="o_allin"></b><span class="small">counts the upfront fee and the monthly charge</span></div>
<div class="box">3. After inflation<b id="o_real"></b><span class="small">the all-in rate in money of constant buying power</span></div>
</div>
<p id="o_line1"></p>
<h2>If the borrowed money is put to work</h2>
<div class="three">
<div class="box">Return after tax<b id="o_after"></b></div>
<div class="box">Gap (return minus all-in rate)<b id="o_gap"></b></div>
<div class="box">Return needed to break even, before tax<b id="o_be"></b></div>
</div>
<p id="o_line2"></p>
<p class="small">The gain or loss is the loan's proceeds minus all its payments, each payment discounted at the after-tax return. A loan payment is fixed by contract; a return is not. A deposit can pay less after a rate change and an investment can lose value, and the payments stay the same.</p>
<h2>How each number is calculated</h2>
<ul><li><strong>Payment:</strong> the level monthly payment for the amount, stated rate and term, plus the monthly charge.</li>
<li><strong>All-in rate:</strong> the yearly rate at which those payments are worth exactly what you received (the amount minus the upfront fee).</li>
<li><strong>After inflation:</strong> (1 + all-in rate) ÷ (1 + inflation) − 1. It is negative when inflation is higher than the all-in rate.</li>
<li><strong>Average life:</strong> how long, on average, each borrowed dollar stays with you. It is shorter than the term because principal is repaid every month, which is why an upfront fee costs more than it looks.</li></ul>
<h2>Worked example</h2>
<p>All eight inputs here are assumptions chosen for illustration, not official figures: a {money(EX["amount"])} loan at {EX["rate"]}% for {EX["months"]} months, an upfront fee of {EX["fee_pct"]}%, {money(EX["fee_month"])} a month in insurance, inflation of {EX["infl"]}%, a return of {EX["ret"]}% taxed at {EX["tax"]:.0f}%.</p>
<table><tbody>
<tr><td>Money received</td><td>{money(e["net"])}</td></tr><tr><td>Monthly outgo</td><td>{money(e["pmt"] + EX["fee_month"])}</td></tr><tr><td>Total paid</td><td>{money(e["paid"])}</td></tr>
<tr><td>Rate quoted</td><td>{e["stated"]:.2f}%</td></tr><tr><td>All-in rate</td><td>{e["allin"]:.2f}%</td></tr><tr><td>After inflation</td><td>{e["real"]:.2f}%</td></tr>
<tr><td>Average life</td><td>{e["life"]:.1f} years of a {EX["months"] / 12:.0f}-year term</td></tr>
<tr><td>Return after tax</td><td>{e["after_tax"]:.2f}%</td></tr><tr><td>Gap</td><td>{e["gap"]:.2f} points</td></tr>
<tr><td>Return needed to break even, before tax</td><td>{e["breakeven"]:.2f}%</td></tr><tr><td>Gain or loss in today's dollars</td><td>{money(e["npv"])}</td></tr></tbody></table>
<p class="small">This page calculates; it does not advise. It does not say whether to borrow, which lender to use or where to put money, and it sends nothing you type anywhere. Tax treatment of interest paid and earned differs by person and is reduced here to one rate you enter.</p>
</main>
<script>{JS}
var K=["amount","rate","months","fee_pct","fee_month","infl","ret","tax"];
function usd(x){{return (x<0?"-":"")+"$"+Math.abs(Math.round(x)).toLocaleString("en-US")}}
function pc(x){{return isFinite(x)?x.toFixed(2)+"%":"n/a"}}
function run(){{var v={{}};for(var i=0;i<K.length;i++){{v[K[i]]=parseFloat(document.getElementById("f_"+K[i]).value)||0}}
if(v.amount<=0||v.months<1){{return}}v.months=Math.round(v.months);var o=calc(v),g=function(id,t){{document.getElementById(id).textContent=t}};
g("o_stated",pc(o.stated));g("o_allin",pc(o.allin));g("o_real",pc(o.real));g("o_after",pc(o.after_tax));g("o_gap",(o.gap>=0?"+":"")+o.gap.toFixed(2)+" pts");g("o_be",pc(o.breakeven));
g("o_line1","You receive "+usd(o.net)+" and pay "+usd(o.pmt+v.fee_month)+" a month, "+usd(o.paid)+" in all. On average each borrowed dollar stays with you "+o.life.toFixed(1)+" years.");
g("o_line2",o.npv>=0?"At these figures the money earns more than the loan costs: a gain of "+usd(o.npv)+" in today's dollars over the term.":"At these figures the loan costs more than the money earns: a loss of "+usd(-o.npv)+" in today's dollars over the term.")}}
for(var i=0;i<K.length;i++){{document.getElementById("f_"+K[i]).addEventListener("input",run)}}run();
</script></body></html>
'''
def main():
    h = page()
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h; print("true cost page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); e = calc(**EX); print("written", {k: round(v, 3) for k, v in e.items()})
if __name__ == "__main__": main()
