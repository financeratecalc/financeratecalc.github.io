#!/usr/bin/env python3
"""car-loan-rate-cap-rehearsal.html from data/auto-cap-rehearsal.json: type a ceiling, see the share of filed loans above it.
--check compares."""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE = "car-loan-rate-cap-rehearsal.html"; OUT = os.path.join(ROOT, FILE)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import car_loan_meta as M
from build_car_loan_state_lines_page import NAMES
NAMES = {**NAMES, "DC": "District of Columbia"}


def page():
    d = json.load(open(os.path.join(ROOT, "data", "auto-cap-rehearsal.json"), encoding="utf-8")); e = html.escape; S = d["summary"]; X = d["expectations"]; hold = lambda k: "held" if X[k]["held"] else "did not hold"
    J = json.dumps({"b": d["score_bands"], "s": {k: {"n": NAMES[k], "new": [[b["apr"], b["add_on"]] for b in g["new"]], "used": [[b["apr"], b["add_on"]] for b in g["used"]]} for k, g in d["states"].items()}}, separators=(",", ":")).replace("<", "\\u003c")
    opts = '<option value="US">All states</option>' + "".join(f'<option value="{k}">{e(NAMES[k])}</option>' for k in sorted(S, key=NAMES.get))
    tr = "".join(f'<tr><td>{e(NAMES[k])}</td><td>{S[k]["loans"]:,}</td><td>{S[k]["above_16_pct"]:.1f}%</td><td>{S[k]["above_16_dollar_add_on_pct"]:.1f}%</td></tr>' for k in sorted(S, key=NAMES.get)); lo, hi = X["C3_states_differ"]["lowest"], X["C3_states_differ"]["highest"]
    title = "Rehearse a car loan rate cap: how many loans would be above it?"; desc = f"Type a ceiling and pick a state. The page counts how many of {d['loans']:,} car loans filed with the SEC since January 2025 carry a rate above it, by credit score, whether the text means a yearly rate or dollars per $100."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://financeratecalc.com/{FILE}">
<style>
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#0e1b2c;background:#eef1f6;line-height:1.5}}
header{{background:#0e1b2c;padding:14px 18px}}header a{{color:#fff;text-decoration:none;font-weight:700}}main{{max-width:900px;margin:0 auto;padding:18px}}h1{{font-size:28px;line-height:1.2}}h2{{font-size:19px;margin:26px 0 6px}}p,li{{max-width:70ch}}
.card{{background:#fff;border-radius:12px;padding:16px}}label{{display:inline-block;margin:0 14px 12px 0;font-size:14px}}select,input{{display:block;font:inherit;padding:8px;border:1px solid #9aa4b2;border-radius:8px;background:#fff;min-width:110px}}input{{width:110px}}#a{{font-size:21px;font-weight:600;margin:4px 0;max-width:none}}
.r{{display:grid;grid-template-columns:96px 1fr;gap:10px;align-items:center;font-size:14px;margin:7px 0}}.t{{display:flex;align-items:center;gap:7px}}.t i{{display:block;height:18px;border-radius:0 4px 4px 0;background:#257de0;min-width:2px}}
.scroll{{overflow-x:auto}}table{{border-collapse:collapse;font-size:14px}}th,td{{padding:7px 16px 7px 0;border-bottom:1px solid #cfd6e0;text-align:left;vertical-align:top}}.small{{font-size:12.5px;color:#5b6676}}a{{color:#1d4f9c}}
</style></head><body><header><a href="/">FinanceRateCalc</a></header>
<main><h1>{e(title)}</h1>
<p>Pick a state, type the ceiling a bill proposes, and say how the text writes it. The answer counts real loans: {d["loans"]:,} new and used car loans that lenders filed with the SEC, made since January 2025.</p>
<div class="card"><label>State<select id="s">{opts}</select></label><label>Ceiling<input id="c" type="number" min="1" max="39.5" step="0.5" value="16" inputmode="decimal"></label><label>The text says<select id="u"><option value="0">percent a year</option><option value="1">dollars per $100 a year, add-on</option></select></label><label>Cars<select id="v"><option value="both">new and used</option><option value="used">used</option><option value="new">new</option></select></label>
<div aria-live="polite"><p id="a"></p><p id="o" style="margin:0 0 10px"></p></div><div id="g"></div><p class="small" id="z" style="margin:8px 0 0">Share above the ceiling, by credit score. Worked out in your browser; nothing is sent. The address bar keeps your choice, so the link can be shared.</p></div>
<h2>Why the wording is a separate choice</h2>
<p>"$16 per $100 per year" can mean 16% a year. In some state statutes it is an add-on: the charge is taken on the full original amount for every year, although the balance falls, and it comes to about 26% a year over 60 months. The two readings can differ by most of the loans. <a href="/new-york-car-loan-cap.html">A New York bill shows how</a>.</p>
<h2>A ceiling of 16, both ways, in every state</h2>
<div class="scroll"><table><tr><th>State</th><th>Loans counted</th><th>Above 16% a year</th><th>Above $16 per $100 a year, add-on</th></tr>{tr}</table></div>
<p>Some states already have a ceiling, and the loans there reflect it: <a href="/car-loan-maximum-rate-by-state.html">what 29 statutes allow</a>, and <a href="/car-loan-rates-stop-at-30.html">where rates stop in each state</a>.</p>
<h2>What this page cannot tell you</h2><ul><li>What would happen after a cap. A loan above the line today might be refused, made smaller, or made at the line. <a href="https://www.fdic.gov/media/168356">Melzer and Schroeder (2015)</a> studied used-car loans of 2011 to 2013 and found little sign that binding limits kept risky borrowers from getting credit; dealers financed more of the sales themselves, and the authors read the terms as the cost moving into the price of the car.</li>
<li>How many loans a bill would reach. The files do not say which law each loan was made under, and banks may lend under their home state's law.</li><li>All car loans. Only loans sold into securities by lenders that file with the SEC are here; most credit unions and small dealers are not. Loans with a manufacturer's subsidized rate are left out.</li><li>Whether a cap is a good idea. This page takes no position.</li></ul>
<h2>What was written down first</h2><ul><li>New York comes out as in the separate New York reading: {hold("C1_new_york_agrees")}.</li><li>At most 0.5% of all the loans are above 36% a year: {hold("C2_few_above_36")} ({X["C2_few_above_36"]["share_pct"]:.3f}%).</li><li>The share above 16% differs by at least 20 points between states with 5,000 loans or more: {hold("C3_states_differ")} ({e(NAMES[lo[0]])} {lo[1]}%, {e(NAMES[hi[0]])} {hi[1]}%).</li><li>In at least 40 of 51, the add-on share is under a fifth of the yearly-rate share: {hold("C4_add_on_a_fifth")} ({X["C4_add_on_a_fifth"]["states"]} of 51). Where rates run past 26%, the add-on reading catches many loans too.</li></ul>
<p class="small">Source: {d["trusts_read"]} auto loan pools' asset-level files (form ABS-EE). <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-cap-rehearsal/README.md">Definition registered before the run, and result</a>. Data: <a href="/data/auto-cap-rehearsal.json">auto-cap-rehearsal.json</a>. This page loads no analytics. Data CC BY 4.0. No lender funds this work.</p>
<script>
var D={J};var $=function(i){{return document.getElementById(i)}};
function cnt(st,v,b,k,c){{var n=0,a=0;(st=="US"?Object.keys(D.s):[st]).forEach(function(q){{(v=="both"?["new","used"]:[v]).forEach(function(w){{D.s[q][w].forEach(function(x,j){{if(b!==null&&j!==b)return;x[k].forEach(function(m,i){{n+=m;if(i>c*2)a+=m}})}})}})}});return [n,a]}}
function p(x){{return x[0]?(100*x[1]/x[0]).toFixed(1)+"%":"no loans"}}
function go(){{var c=Math.round($("c").value*2)/2,k=+$("u").value,s=$("s").value,v=$("v").value;$("g").textContent="";if(!(c>=1&&c<=39.5)){{$("a").textContent="Type a ceiling between 1 and 39.5.";$("o").textContent="";return}}
var t=cnt(s,v,null,k,c),o=cnt(s,v,null,1-k,c),nm=s=="US"?"All states":D.s[s].n,w=["above "+c+"% a year","above $"+c+" per $100 a year as an add-on"];
$("a").textContent=nm+": "+p(t)+" of "+t[0].toLocaleString("en-US")+" loans are "+w[k];$("o").textContent="Read the other way, "+w[1-k]+": "+p(o)+".";
D.b.forEach(function(l,j){{var x=cnt(s,v,j,k,c),r=document.createElement("div");r.className="r";var a=document.createElement("span");a.textContent=l;var q=document.createElement("div");q.className="t";var i=document.createElement("i");var few=x[0]<30;i.style.width=few?"0":(75*x[1]/x[0])+"%";var e=document.createElement("span");e.textContent=few?"under 30 loans":p(x);if(!few)q.appendChild(i);q.appendChild(e);r.appendChild(a);r.appendChild(q);$("g").appendChild(r)}});
try{{history.replaceState(null,"","#"+[s,c,k?"addon":"apr",v].join("-"))}}catch(z){{}}}}
var h=location.hash.slice(1).split("-");if(h.length==4&&(h[0]=="US"||D.s[h[0]])){{$("s").value=h[0];if(+h[1]>=1&&+h[1]<=39.5)$("c").value=h[1];$("u").value=h[2]=="addon"?"1":"0";if(["both","new","used"].indexOf(h[3])>=0)$("v").value=h[3]}}else $("s").value="NY";
["s","u","v"].forEach(function(i){{$(i).addEventListener("change",go)}});$("c").addEventListener("input",go);go();
</script>
</main></body></html>
'''


if __name__ == "__main__":
    h = M.inject(page())
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h; print("cap rehearsal page:", "ok" if ok else "STALE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", FILE, len(h))
