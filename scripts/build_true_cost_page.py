#!/usr/bin/env python3
"""true-cost-of-a-loan.html: three rates for one loan (stated, all-in, after inflation) and the gap against a return
the reader enters. The page calculates in the browser and sends nothing anywhere. Every input is the reader's own
figure or a named assumption. The one official figure offered, the latest 12-month CPI-U change, is read from the sealed
file data/bls-cpi-12-month.json and printed with its source and date. It gives no advice.

  python3 scripts/build_true_cost_page.py [--check]
"""
import hashlib, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "true-cost-of-a-loan.html"); CPI = os.path.join(ROOT, "data", "bls-cpi-12-month.json")
WAGE = os.path.join(ROOT, "data", "state-min-wage-table.json"); WORKER = os.path.join(ROOT, "worker", "index.js")
EX = dict(amount=20000, rate=9.5, months=48, fee_pct=3.0, fee_month=12, infl=3.0, ret=4.5, tax=22.0, io=0, balloon=0.0, budget=400, wage=20.0)   # the worked example; all assumed
EX2 = dict(EX, io=12, balloon=20.0)   # the same loan with 12 interest-only months and a fifth of it left to the end

def cpi():
    d = json.load(open(CPI, encoding="utf-8")); body = {k: v for k, v in d.items() if k != "sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest() != d["sha256"]: sys.exit("CPI reading: seal does not match")
    return d

def seal(d): return hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()

def wage_table():
    """One row per state from the two sealed rule files: the general minimum wage and the dates it changes."""
    a = json.load(open(os.path.join(ROOT, "rules", "us-states", "min-wage-2027-01-01.json"), encoding="utf-8"))
    b = json.load(open(os.path.join(ROOT, "rules", "us-states", "min-wage-other-states.json"), encoding="utf-8"))
    for d in (a, b):
        if seal({k: v for k, v in d.items() if k != "sha256"}) != d["sha256"]: sys.exit("wage rule file: seal does not match")
    st = {}
    for c in a["cells"]:
        st[c["postal"]] = dict(name=c["state"], steps=[["2026-01-01", c["was_amount"]], [a["effective_from"], c["amount"]]], federal=False, unknown_from=None,
                               issuer=c["issuer"], source_url=c["source_url"], rule_id=a["rule_id"], rule_sha256=a["sha256"], read_on=a["read_on"])
    for c in b["cells"]:
        fed = c["amount"] is None or c["federal_rate_applies_to_covered_employers"]; later = c.get("later_changes_printed_by_the_source", [])
        steps = [] if fed else [[c["in_force_from"], c["amount"]]] + [[x["effective_from"], x["amount"]] for x in later if x["amount"] is not None]
        unk = min([x["effective_from"] for x in later if x["amount"] is None], default=None)
        st[c["postal"]] = dict(name=c["state"], steps=steps, federal=fed, unknown_from=None if fed else unk, issuer=None, source_url=c["source_url"],
                               rule_id=b["rule_id"], rule_sha256=b["sha256"], read_on=b["read_on"])
    t = dict(id="frc:table:state-minimum-wage-by-date", what="General state minimum wage per hour by date, derived from two sealed rule files. Where a state has no rate of its own, or one below the federal rate, the federal rate is given, which applies to employers covered by federal law.",
             federal=b["federal_minimum_wage"], federal_rule_id=b["rule_id"], currency="USD", unit="per hour", states=dict(sorted(st.items())),
             does_not_establish=["what any worker must be paid: tipped, youth, training, small-employer and industry rates differ, and many cities and counties set higher rates", "take-home pay: these are rates before tax", "a rate after a change the source announces without an amount"])
    t["sha256"] = seal(t); return t

def wage_on(t, postal, day):
    e = t["states"][postal]
    if e["federal"]: return t["federal"]
    if e["unknown_from"] and day >= e["unknown_from"]: return None
    a = None
    for f, v in e["steps"]:
        if f is None or f <= day: a = v
    return a

def calc(amount, rate, months, fee_pct, fee_month, infl, ret, tax, io=0, balloon=0.0, budget=0, wage=0.0):
    r = rate / 1200; n = months; io = int(min(max(io, 0), n - 1)); m = n - io; B = amount * min(max(balloon, 0), 100) / 100
    unit = lambda A, Bb: ((A - Bb / (1 + r) ** m) * r / (1 - (1 + r) ** -m)) if r else (A - Bb) / m
    pmt = unit(amount, B); net = amount * (1 - fee_pct / 100)
    flows, bal, wal = [], amount, 0.0
    for t in range(1, n + 1):
        princ = 0.0 if t <= io else pmt - bal * r; pay = amount * r if t <= io else pmt
        if t == n: extra = bal - princ; princ += extra; pay += extra
        wal += t * princ; bal -= princ; flows.append(pay + fee_month)
    pv = lambda i: sum(f / (1 + i) ** t for t, f in enumerate(flows, 1))
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if pv(mid) > net: lo = mid
        else: hi = mid
    i = (lo + hi) / 2; stated = (1 + r) ** 12 - 1; allin = (1 + i) ** 12 - 1; real = (1 + allin) / (1 + infl / 100) - 1
    a = ret / 100 * (1 - tax / 100); j = (1 + a) ** (1 / 12) - 1
    u = unit(1.0, min(max(balloon, 0), 100) / 100); can = (budget - fee_month) / u if budget > fee_month and u > 0 else 0.0
    return dict(pmt=pmt, pmt_io=amount * r, last=B, net=net, paid=sum(flows), stated=stated * 100, allin=allin * 100, real=real * 100, after_tax=a * 100,
                cost=sum(flows) - net, interest=sum(flows) - fee_month * n - amount, hours=(sum(flows) - net) / wage if wage > 0 else 0.0, hours_month=(pmt + fee_month) / wage if wage > 0 else 0.0,
                gap=a * 100 - allin * 100, breakeven=allin * 100 / (1 - tax / 100) if tax < 100 else float("inf"), npv=net - pv(j), life=wal / amount / 12, can=can)

JS = r"""
function calc(v){var r=v.rate/1200,n=v.months,io=Math.floor(Math.min(Math.max(v.io,0),n-1)),m=n-io,bp=Math.min(Math.max(v.balloon,0),100)/100,B=v.amount*bp;
function unit(A,Bb){return r?(A-Bb/Math.pow(1+r,m))*r/(1-Math.pow(1+r,-m)):(A-Bb)/m}
var pmt=unit(v.amount,B),net=v.amount*(1-v.fee_pct/100),flows=[],bal=v.amount,wal=0;
for(var t=1;t<=n;t++){var p=t<=io?0:pmt-bal*r,pay=t<=io?v.amount*r:pmt;if(t==n){var x=bal-p;p+=x;pay+=x}wal+=t*p;bal-=p;flows.push(pay+v.fee_month)}
function pv(i){var s=0;for(var t=0;t<n;t++)s+=flows[t]/Math.pow(1+i,t+1);return s}
var lo=0,hi=1;for(var k=0;k<200;k++){var mid=(lo+hi)/2;if(pv(mid)>net)lo=mid;else hi=mid}
var i=(lo+hi)/2,stated=Math.pow(1+r,12)-1,allin=Math.pow(1+i,12)-1,real=(1+allin)/(1+v.infl/100)-1,a=v.ret/100*(1-v.tax/100),j=Math.pow(1+a,1/12)-1,
paid=0;for(var t=0;t<n;t++)paid+=flows[t];var u=unit(1,bp),can=(v.budget>v.fee_month&&u>0)?(v.budget-v.fee_month)/u:0;
var w=v.wage>0?v.wage:0;
return {pmt:pmt,pmt_io:v.amount*r,last:B,io:io,net:net,paid:paid,cost:paid-net,interest:paid-v.fee_month*n-v.amount,hours:w?(paid-net)/w:0,hours_month:w?(pmt+v.fee_month)/w:0,stated:stated*100,allin:allin*100,real:real*100,after_tax:a*100,gap:a*100-allin*100,breakeven:v.tax<100?allin*100/(1-v.tax/100):Infinity,npv:net-pv(j),life:wal/v.amount/12,can:can}}
function wageOn(T,p,d){var e=T.states[p];if(!e)return{amount:null,why:"no such state code"};if(e.federal)return{amount:T.federal,basis:"federal"};
if(e.unknown_from&&d>=e.unknown_from)return{amount:null,why:"the source says the rate changes from "+e.unknown_from+" and the new amount is not in the file"};
var a=null,f=null,nx=null;for(var i=0;i<e.steps.length;i++){var s=e.steps[i];if(s[0]===null||s[0]<=d){a=s[1];f=s[0]}else if(!nx){nx=s}}
return a===null?{amount:null,why:"no rate on file for that date"}:{amount:a,from:f,next:nx,basis:"state"}}
"""
def money(x): return ("-" if x < 0 else "") + "$" + f"{abs(x):,.0f}"
def page():
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}.three{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:14px 0}.box{border:1px solid rgba(255,255,255,.14);border-radius:8px;padding:12px}.box b{display:block;font-size:26px;margin-top:4px}label{display:block;font-size:13px;margin-top:10px}input{width:100%;padding:8px;background:#11141b;color:#e8e4d8;border:1px solid rgba(255,255,255,.2);border-radius:6px;font-size:15px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]; e = calc(**EX); e2 = calc(**EX2); c = cpi(); T = wage_table()
    opts = '<option value="">I entered my own pay</option>' + "".join(f'<option value="{k}">{v["name"]}</option>' for k, v in sorted(T["states"].items(), key=lambda kv: kv[1]["name"]))
    lo = min(T["states"], key=lambda k: wage_on(T, k, "2027-01-01") or 9e9); hi = max(T["states"], key=lambda k: wage_on(T, k, "2027-01-01") or 0)
    hrow = lambda k: f'<tr><td>{T["states"][k]["name"]}</td><td>${wage_on(T, k, "2026-12-31"):.2f}</td><td>{e["cost"] / wage_on(T, k, "2026-12-31"):,.0f}</td><td>${wage_on(T, k, "2027-01-01"):.2f}</td><td>{e["cost"] / wage_on(T, k, "2027-01-01"):,.0f}</td></tr>'
    nfed = sum(1 for v in T["states"].values() if v["federal"] or (v["steps"] and v["steps"][-1][1] == T["federal"]))
    mon = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][int(c["reference_month"][5:]) - 1] + " " + c["reference_month"][:4]
    fields = [("amount", "Loan amount ($)", 100), ("rate", "Stated interest rate (% a year)", 0.05), ("months", "Term (months)", 1), ("fee_pct", "Upfront fee (% of the loan, taken from the proceeds)", 0.1),
              ("fee_month", "Insurance or account fee ($ a month)", 1), ("infl", "Inflation you expect (% a year)", 0.1), ("ret", "Return you expect on the money (% a year)", 0.1), ("tax", "Tax on that return (%)", 1),
              ("io", "Interest-only months at the start", 1), ("balloon", "Left to pay at the end (% of the loan)", 1), ("budget", "Monthly budget ($, optional)", 10), ("wage", "Your pay per hour ($, after tax if you know it)", 0.25)]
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
<h2>What the loan costs in hours of work</h2>
<p>Interest and charges are money you earn and hand over. Enter what you are paid for an hour, or pick a state to use its minimum wage, and the cost is shown as working time.</p>
<label>Or use the minimum wage of a state<select id="f_state" style="width:100%;padding:8px;background:#11141b;color:#e8e4d8;border:1px solid rgba(255,255,255,.2);border-radius:6px;font-size:15px">{opts}</select></label>
<div class="three">
<div class="box">Interest and charges<b id="o_cost"></b><span class="small">everything paid beyond the money received</span></div>
<div class="box">Hours of work<b id="o_hours"></b><span class="small" id="o_weeks"></span></div>
<div class="box">Each month's payment<b id="o_hm"></b><span class="small">hours of work a month</span></div>
</div>
<p class="small" id="o_wnote"></p>
<p id="o_budget"></p>
<p class="small">Latest official reading: consumer prices rose {c["value_pct"]}% over the 12 months ending {mon} (<a href="{c["source_url"]}">{c["issuer"]}, {c["source_document"]}</a>, released {c["released"]}; next release {c["next_release"]}). <button id="use_cpi" type="button" style="padding:4px 10px;border-radius:6px;border:1px solid rgba(255,255,255,.3);background:none;color:inherit;cursor:pointer">Use {c["value_pct"]}%</button> It measures the past year. It is not a forecast, and the inflation box is yours to set.</p>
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
<li><strong>Interest-only months and an amount left to the end:</strong> in the interest-only months the payment is interest alone and the balance does not fall. An amount left to the end is paid with the last payment. Both lower the monthly payment and both keep more of the money with you for longer, so more interest is paid in total and an upfront fee is spread over a longer life.</li>
<li><strong>Monthly budget:</strong> the largest loan whose regular payment, plus the monthly charge, fits the budget at the rate, term and shape entered. The amount left to the end still has to be paid.</li>
<li><strong>Average life:</strong> how long, on average, each borrowed dollar stays with you. It is shorter than the term because principal is repaid every month, which is why an upfront fee costs more than it looks.</li></ul>
<h2>Worked example</h2>
<p>Every input here is an assumption chosen for illustration, not an official figure: a {money(EX["amount"])} loan at {EX["rate"]}% for {EX["months"]} months, an upfront fee of {EX["fee_pct"]}%, {money(EX["fee_month"])} a month in insurance, inflation of {EX["infl"]}%, a return of {EX["ret"]}% taxed at {EX["tax"]:.0f}%. The second column is the same loan with {EX2["io"]} interest-only months and {EX2["balloon"]:.0f}% of it left to the end.</p>
<table><thead><tr><th></th><th>Level payments</th><th>Interest-only start, {EX2["balloon"]:.0f}% at the end</th></tr></thead><tbody>
<tr><td>Money received</td><td>{money(e["net"])}</td><td>{money(e2["net"])}</td></tr>
<tr><td>Monthly outgo</td><td>{money(e["pmt"] + EX["fee_month"])}</td><td>{money(e2["pmt_io"] + EX["fee_month"])} for {EX2["io"]} months, then {money(e2["pmt"] + EX["fee_month"])}</td></tr>
<tr><td>Paid with the last payment</td><td>{money(e["last"])}</td><td>{money(e2["last"])}</td></tr>
<tr><td>Total paid</td><td>{money(e["paid"])}</td><td>{money(e2["paid"])}</td></tr>
<tr><td>Rate quoted</td><td>{e["stated"]:.2f}%</td><td>{e2["stated"]:.2f}%</td></tr><tr><td>All-in rate</td><td>{e["allin"]:.2f}%</td><td>{e2["allin"]:.2f}%</td></tr><tr><td>After inflation</td><td>{e["real"]:.2f}%</td><td>{e2["real"]:.2f}%</td></tr>
<tr><td>Average life</td><td>{e["life"]:.1f} years</td><td>{e2["life"]:.1f} years</td></tr>
<tr><td>Return after tax</td><td>{e["after_tax"]:.2f}%</td><td>{e2["after_tax"]:.2f}%</td></tr><tr><td>Gap</td><td>{e["gap"]:.2f} points</td><td>{e2["gap"]:.2f} points</td></tr>
<tr><td>Return needed to break even, before tax</td><td>{e["breakeven"]:.2f}%</td><td>{e2["breakeven"]:.2f}%</td></tr><tr><td>Gain or loss in today's dollars</td><td>{money(e["npv"])}</td><td>{money(e2["npv"])}</td></tr>
<tr><td>Interest and charges</td><td>{money(e["cost"])}</td><td>{money(e2["cost"])}</td></tr>
<tr><td>Hours of work at an assumed ${EX["wage"]:.0f} an hour</td><td>{e["hours"]:,.0f}</td><td>{e2["hours"]:,.0f}</td></tr>
<tr><td>Largest loan a {money(EX["budget"])} monthly budget supports</td><td>{money(e["can"])}</td><td>{money(e2["can"])}</td></tr></tbody></table>
<h2>The same loan, in hours at the minimum wage</h2>
<p>The level-payment loan above costs {money(e["cost"])} in interest and charges wherever it is taken. In working time it does not cost the same. At the federal minimum wage of ${T["federal"]:.2f}, which is the rate in {nfed} states, it is {e["cost"] / T["federal"]:,.0f} hours. The table gives the states with the lowest and the highest general rate from 1 January 2027, before and after that date.</p>
<table><thead><tr><th>State</th><th>Rate to 31 Dec 2026</th><th>Hours</th><th>Rate from 1 Jan 2027</th><th>Hours</th></tr></thead><tbody>{hrow(lo)}{hrow(hi)}</tbody></table>
<p class="small">Minimum wages are read from the sealed files <a href="/rules/us-states/min-wage-2027-01-01.json">min-wage-2027-01-01</a> and <a href="/rules/us-states/min-wage-other-states.json">min-wage-other-states</a>, which name each state's own page; the table this page uses is <a href="/data/state-min-wage-table.json">state-min-wage-table.json</a>. They are general rates before tax. Tipped, youth and small-employer rates differ, and many cities set higher ones. Hours are before tax, so the true working time is longer.</p>
<p class="small">Assistants can run this calculation through the <a href="/mcp-server.html">FinanceRateCalc MCP server</a> (tool <code>true_cost_of_loan</code>); the answer carries a link that opens this page with the same inputs, so the numbers can be checked here.</p>
<p class="small">This page calculates; it does not advise. It does not say whether to borrow, which lender to use or where to put money, and it sends nothing you type anywhere. Tax treatment of interest paid and earned differs by person and is reduced here to one rate you enter.</p>
</main>
<script>{JS}
var K=["amount","rate","months","fee_pct","fee_month","infl","ret","tax","io","balloon","budget","wage"],CPI={c["value_pct"]},T={json.dumps(T, separators=(",", ":"), ensure_ascii=False)};
function today(){{var d=new Date();return d.getFullYear()+"-"+("0"+(d.getMonth()+1)).slice(-2)+"-"+("0"+d.getDate()).slice(-2)}}
function hrs(x){{return Math.round(x).toLocaleString("en-US")+" h"}}
function usd(x){{return (x<0?"-":"")+"$"+Math.abs(Math.round(x)).toLocaleString("en-US")}}
function pc(x){{return isFinite(x)?x.toFixed(2)+"%":"n/a"}}
function run(){{var v={{}};for(var i=0;i<K.length;i++){{v[K[i]]=parseFloat(document.getElementById("f_"+K[i]).value)||0}}
if(v.amount<=0||v.months<1){{return}}v.months=Math.round(v.months);
var st=document.getElementById("f_state").value,wn=document.getElementById("o_wnote");wn.textContent="";
if(st){{var d=today(),w=wageOn(T,st,d),e=T.states[st];if(w.amount===null){{v.wage=0;wn.textContent=e.name+": "+w.why+"."}}else{{v.wage=w.amount;document.getElementById("f_wage").value=w.amount;
wn.textContent=(w.basis=="federal"?e.name+" has no general rate of its own above the federal minimum wage, so the federal rate of $"+T.federal.toFixed(2)+" an hour is used; it applies to employers covered by federal law":e.name+"'s general minimum wage is $"+w.amount.toFixed(2)+" an hour on "+d+(w.next?" and $"+w.next[1].toFixed(2)+" from "+w.next[0]:""))+". Read "+e.read_on+" from ";
var a=document.createElement("a");a.href=e.source_url;a.textContent=e.issuer||"the state's page";wn.appendChild(a);wn.appendChild(document.createTextNode(". Before tax."))}}}}
var o=calc(v),g=function(id,t){{document.getElementById(id).textContent=t}};
g("o_stated",pc(o.stated));g("o_allin",pc(o.allin));g("o_real",pc(o.real));g("o_after",pc(o.after_tax));g("o_gap",(o.gap>=0?"+":"")+o.gap.toFixed(2)+" pts");g("o_be",pc(o.breakeven));
g("o_line1","You receive "+usd(o.net)+" and pay "+(o.io?usd(o.pmt_io+v.fee_month)+" a month for "+o.io+" months, then ":"")+usd(o.pmt+v.fee_month)+" a month"+(o.last>0?", with "+usd(o.last)+" more due with the last payment":"")+": "+usd(o.paid)+" in all. On average each borrowed dollar stays with you "+o.life.toFixed(1)+" years.");
g("o_line2",o.npv>=0?"At these figures the money earns more than the loan costs: a gain of "+usd(o.npv)+" in today's dollars over the term.":"At these figures the loan costs more than the money earns: a loss of "+usd(-o.npv)+" in today's dollars over the term.");
g("o_cost",usd(o.cost));g("o_hours",v.wage>0?hrs(o.hours):"enter your pay");g("o_weeks",v.wage>0?"about "+(o.hours/40).toFixed(1)+" weeks of full-time work at $"+v.wage.toFixed(2)+" an hour":"");g("o_hm",v.wage>0?hrs(o.hours_month):"");
g("o_budget",o.can>0?"A budget of "+usd(v.budget)+" a month supports a loan of up to "+usd(o.can)+" on these terms, of which you would receive "+usd(o.can*(1-v.fee_pct/100))+".":"")}}
document.getElementById("use_cpi").addEventListener("click",function(){{document.getElementById("f_infl").value=CPI;run()}});
var q=new URLSearchParams(location.search);for(var i=0;i<K.length;i++){{if(q.has(K[i])&&isFinite(parseFloat(q.get(K[i])))){{document.getElementById("f_"+K[i]).value=parseFloat(q.get(K[i]))}}}}
if(q.has("state")&&T.states[q.get("state")]){{document.getElementById("f_state").value=q.get("state")}}
document.getElementById("f_state").addEventListener("change",run);document.getElementById("f_wage").addEventListener("input",function(){{document.getElementById("f_state").value=""}});
for(var i=0;i<K.length;i++){{document.getElementById("f_"+K[i]).addEventListener("input",run)}}run();
</script></body></html>
'''
def worker_copy():
    w = open(WORKER, encoding="utf-8").read(); a, b = "// true-cost-calc:begin (generated by scripts/build_true_cost_page.py; do not edit here)\n", "// true-cost-calc:end\n"
    return w, (w.index(a) + len(a) if a in w else -1), (w.index(b) if b in w else -1)
def main():
    h = page(); t = json.dumps(wage_table(), indent=1, ensure_ascii=False) + "\n"; w, i, j = worker_copy(); js = JS.strip() + "\n"
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h and os.path.exists(WAGE) and open(WAGE, encoding="utf-8").read() == t and i > 0 and w[i:j] == js
        print("true cost page, wage table and the worker's copy of the calculation:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(WAGE, "w", encoding="utf-8").write(t)
    if i > 0 and w[i:j] != js: open(WORKER, "w", encoding="utf-8").write(w[:i] + js + w[j:])
    open(OUT, "w", encoding="utf-8").write(h); e = calc(**EX); print("written", {k: round(v, 3) for k, v in e.items()})
if __name__ == "__main__": main()
