#!/usr/bin/env python3
"""car-loan-midnight.html: a clock to 1 January 2027 for the model years whose legal ceiling rises that night. Everything comes from
scripts/build_ceiling_new_year_page.py (moves) and data/car-loan-ceilings.json. The deadline is the calendar's. --check compares."""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE = "car-loan-midnight.html"; OUT = os.path.join(ROOT, FILE)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import car_loan_meta as M
from build_ceiling_new_year_page import moves, LOAN, TERM
OFF = {"CT": 5, "FL": 5, "KY": 5, "MD": 5, "NC": 5, "PA": 5, "IA": 6, "LA": 6, "MN": 6, "MS": 6, "TX": 6}   # hours behind UTC in winter, most of the state


def page():
    e = html.escape; R = moves(); st = sorted({m["k"] for m in R}, key=lambda k: next(m["name"] for m in R if m["k"] == k)); nm = {m["k"]: m["name"] for m in R}; assert set(st) == set(OFF), set(st) ^ set(OFF)
    D = {k: {"n": nm[k], "o": OFF[k], "m": [[m["my"], m["from"], m["to"], round(m["pay"])] for m in R if m["k"] == k]} for k in st}; top = max(R, key=lambda m: m["to"] - m["from"])
    J = json.dumps(D, separators=(",", ":")).replace("<", "\\u003c"); opt = "".join(f'<option value="{k}"{" selected" if k == top["k"] else ""}>{e(nm[k])}</option>' for k in st)
    li = "".join(f'<li><b>{e(nm[k])}</b>: ' + "; ".join(f'{x[0]} models, {x[1]:g}% to {x[2]:g}%' for x in D[k]["m"]) + "</li>" for k in st)
    title = "At midnight on New Year's Eve, your car gets a year older in the eyes of the law"; desc = f"In {len(st)} states the maximum rate on a dealer-arranged car loan depends on the age of the car. A clock to the moment some model years move up a class: 1 January 2027."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://financeratecalc.com/{FILE}">
<style>
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#0e1b2c;background:#eef1f6;line-height:1.5}}
header{{background:#0e1b2c;padding:14px 18px}}header a{{color:#fff;text-decoration:none;font-weight:700}}main{{max-width:820px;margin:0 auto;padding:18px}}h1{{font-size:30px;line-height:1.15;max-width:20ch}}h2{{font-size:19px;margin:26px 0 6px}}p,li{{max-width:66ch}}
.n{{background:#0e1b2c;color:#fff;border-radius:16px;padding:20px}}label{{display:inline-block;font-size:14px;margin:0 12px 12px 0}}select,button{{font:inherit;padding:10px;border-radius:8px;border:1px solid #6d7c91;background:#fff;color:#0e1b2c}}select{{display:block;margin-top:4px}}
#t{{font-size:clamp(34px,11vw,68px);font-weight:700;font-variant-numeric:tabular-nums;line-height:1.1;margin:8px 0}}.r{{display:flex;align-items:baseline;gap:14px;font-size:clamp(28px,8vw,44px);font-weight:700;margin:14px 0 2px}}.r span:last-child{{color:#ffb35c}}.r i{{font-style:normal;font-size:16px;font-weight:400}}.n p{{margin:4px 0}}.small{{font-size:12.5px;color:#5b6676}}a{{color:#1d4f9c}}
</style></head><body><header><a href="/">FinanceRateCalc</a></header>
<main><h1>{e(title)}</h1>
<div class="n"><label>State<select id="s">{opt}</select></label><label>Model year<select id="y"></select></label>
<p id="l">Time left until 1 January 2027</p><div id="t" role="timer" aria-live="off">1 January 2027</div>
<div class="r"><span id="a">{top["from"]:g}%</span><i>becomes</i><span id="b">{top["to"]:g}%</span></div>
<p id="w">The most a dealer-arranged loan on this car may charge in {e(top["name"])}.</p><p id="p">At the ceiling, that is ${top["pay"]:.0f} more a month on ${LOAN:,} over {TERM} months.</p>
<p style="margin-top:14px"><button id="c" type="button">Copy a link to this car</button> <span id="k" role="status"></span></p></div>
<h2>Why midnight matters</h2>
<p>These states set the ceiling by the age of the car, and count age as the year of the sale minus the model year. The month it was built does not matter. A car sold on 31 December and the same car sold the next day can sit in different classes.</p>
<h2>This is not a reason to hurry</h2>
<p>A ceiling is the most the law allows, not what you will be offered. If your credit is good, your rate is far below it and nothing changes for you. If it is not, the price of the car and an offer from a bank or credit union still matter more than the date.</p>
<h2>What changes, state by state</h2><ul>{li}</ul>
<p>The statutes, one by one: <a href="/car-loan-ceiling-1-january-2027.html">the full list with sources</a>. In past years the loans did follow the calendar: <a href="/car-loan-new-year.html">seven New Years in Texas and Florida</a>.</p>
<p class="small">The clock uses the time in most of the state; parts of Florida, Kentucky and Texas are an hour behind. Limits set in dollars per $100 are shown as a yearly rate over {TERM} months. Banks may lend under other law. This is a reading of statutes, not legal advice. Worked out in your browser; nothing is sent. This page loads no analytics. No lender funds this work.</p>
<script>
var D={J},$=function(i){{return document.getElementById(i)}};
function yrs(v){{$("y").textContent="";D[$("s").value].m.forEach(function(m){{var o=document.createElement("option");o.value=m[0];o.textContent=m[0];$("y").appendChild(o)}});if(v&&D[$("s").value].m.some(function(m){{return m[0]==v}}))$("y").value=v}}
function show(){{var d=D[$("s").value],m=d.m.filter(function(x){{return x[0]==$("y").value}})[0];$("a").textContent=m[1]+"%";$("b").textContent=m[2]+"%";$("w").textContent="The most a dealer-arranged loan on a "+m[0]+" model may charge in "+d.n+".";$("p").textContent="At the ceiling, that is $"+m[3]+" more a month on ${LOAN:,} over {TERM} months.";$("k").textContent="";try{{history.replaceState(null,"","#"+$("s").value+"-"+m[0])}}catch(z){{}}tick()}}
function two(n){{return(n<10?"0":"")+n}}
function tick(){{var d=D[$("s").value],q=Math.floor((Date.UTC(2027,0,1,d.o)-Date.now())/1000);if(q<=0){{$("l").textContent="Since midnight on 1 January 2027 in "+d.n;$("t").textContent="It changed.";return}}$("l").textContent="Time left in "+d.n;var g=Math.floor(q/86400);$("t").textContent=(g?g+"d ":"")+two(Math.floor(q%86400/3600))+":"+two(Math.floor(q%3600/60))+":"+two(q%60)}}
var h=location.hash.slice(1).split("-");if(D[h[0]])$("s").value=h[0];yrs(h[1]||"{top["my"]}");
$("s").addEventListener("change",function(){{yrs();show()}});$("y").addEventListener("change",show);
$("c").addEventListener("click",function(){{var u=location.href;if(navigator.clipboard)navigator.clipboard.writeText(u).then(function(){{$("k").textContent="Copied"}},function(){{$("k").textContent=u}});else $("k").textContent=u}});
show();setInterval(tick,1000);
</script>
</main></body></html>
'''


if __name__ == "__main__":
    h = M.inject(page())
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h; print("midnight page:", "ok" if ok else "STALE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", FILE, len(h))
