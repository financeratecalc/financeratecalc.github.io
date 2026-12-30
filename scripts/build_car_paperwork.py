#!/usr/bin/env python3
"""car-paperwork-refunds.html: what Texas law says comes back from a vehicle service contract and a GAP waiver after the car is sold,
the loan is paid off early or the buyer cancels, with the letter and the last day. Every number of the law comes from data/car-paperwork.json.
The example prices are the visitor's own entries and stay in the browser; analytics gets the page view and one letter_copied event with no details. --check compares."""
import html, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE = "car-paperwork-refunds.html"; OUT = os.path.join(ROOT, FILE)
CSS = re.search(r'CSS = """(.*?)"""', open(os.path.join(ROOT, "scripts", "build_second_look.py"), encoding="utf-8").read(), re.S).group(1) + ".f{display:flex;gap:8px;flex-wrap:wrap}.f label{flex:1 1 100px;font-size:14px;font-weight:600}.f input{width:100%;margin-top:3px}.big,#gday{font:400 27px/1.15 \"Archivo Black\",Impact,sans-serif;margin:14px 0 4px}"
JS = """var R=%s,$=function(i){return document.getElementById(i)},who="other",S=R.service,G=R.gap;
function iso(d){return d.getFullYear()+"-"+("0"+(d.getMonth()+1)).slice(-2)+"-"+("0"+d.getDate()).slice(-2)}
function say(d){return d.toLocaleDateString("en-US",{year:"numeric",month:"long",day:"numeric"})}
function plus(id,n){var v=$(id).value.split("-");if(v.length<3)return null;var d=new Date(+v[0],v[1]-1,+v[2]);d.setDate(d.getDate()+n);return d}
function money(){var p=+$("p").value,t=+$("t").value,u=+$("u").value;if(!(p>0&&t>0&&u>=0&&u<=t)){$("m").textContent="";$("mn").textContent="Enter the price, the full term and the months already used.";return}
var x=u<1?p:Math.max(0,p*(t-u)/t-S.fee_after);$("m").textContent="About $"+Math.round(x).toLocaleString("en-US");
$("mn").textContent=u<1?"Inside the first "+(S.full_before_day-1)+" days the full price comes back, with no fee.":"The unused "+(t-u)+" of "+t+" months, less the $"+S.fee_after+" fee the law allows. This counts by time; your contract may count by miles instead, and claims already paid can be deducted."}
function go(){[].forEach.call(document.querySelectorAll(".o"),function(b){b.setAttribute("aria-pressed",b.dataset.w==who)});var ok=who!="dealer";$("k").className=ok?"k d":"k";$("k").style.background=ok?"":"#6b4a1c";
$("k").innerHTML=ok?"<span>From the day they get your notice, the refund is due within</span><b>"+(S.due_before_day-1)+" days</b><span>After that the law adds "+S.penalty_pct+"%% of the unpaid amount for each month. Cancel before day "+S.full_before_day+" and the full price comes back with no fee; later it is the unused share, less a fee of up to $"+S.fee_after+"."+(who=="unknown"?" Look for the word Provider or Obligor on the contract first.":"")+"</span>":"<span>If the dealer itself is the provider</span><b>This law may not cover it</b><span>The Texas chapter does not apply to a contract that a licensed dealer issues on a car it sold, as its own provider, backed by an insurance policy ("+S.exempt_cite+"). Your refund then depends on what the contract says. Read its cancellation section and ask in writing anyway.</span>";
$("l").innerHTML="<p>To: <i>Provider named on the contract</i><br>Service contract: <i>number</i>, vehicle <i>VIN</i></p><p>I cancel this service contract as of the date of this letter. "+(ok?"Under "+S.cite+", please refund the amount the law provides for. I understand it is due before the "+S.due_before_day+"th day after you receive this notice.":"Please refund the unused part of the price as the contract's cancellation terms provide, and tell me how you calculated it.")+"</p><p>Please send the refund to me at the address below"+(ok?"":", or tell me in writing why none is due")+". If the contract was financed and a balance is still owed, tell me in writing where you sent the money.</p><p><i>Name, address, signature, date</i></p>";
var d=plus("sent",S.due_before_day-1);$("day").textContent=d?say(d):"";var e=plus("paid",G.days);$("gday").textContent=e?say(e):"";$("copy").textContent="Copy the letter"}
[].forEach.call(document.querySelectorAll(".o"),function(b){b.onclick=function(){who=b.dataset.w;go()}});["p","t","u"].forEach(function(i){$(i).oninput=money});
$("sent").value=$("paid").value=iso(new Date());$("sent").onchange=$("paid").onchange=go;
$("copy").onclick=function(){var b=this;navigator.clipboard.writeText($("l").innerText).then(function(){b.textContent="Copied";if(window.gtag)gtag("event","letter_copied")},function(){b.textContent="Select the letter and copy it"})};go();money()"""


def page():
    R = json.load(open(os.path.join(ROOT, "data", "car-paperwork.json"), encoding="utf-8")); e = html.escape; s, g = R["service"], R["gap"]
    title = "The car is gone. Some of its paperwork still owes you money."; desc = f"Texas: cancel a vehicle service contract and the refund is due within {s['due_before_day'] - 1} days, with {s['penalty_pct']}% a month added if it is late. Pay a dealer-financed loan off early and the unused GAP fee is due back within {g['days']} days. The letter, the last day and the limits."
    links = lambda u: ", ".join(f'<a href="{e(x)}">text {n}</a>' for n, x in enumerate(u, 1))
    def stake(x):
        t = x["text"]
        if "dollars" in x: t = t.format(dollars=f'{x["dollars"]:,.2f}', accounts=f'{x["accounts"]:,}', avg=f'{round(x["dollars"] / x["accounts"]):,}')
        return f'<p>{e(t)} <a href="{e(x["source"])}">{e(x["who"])}</a>.</p>'
    stakes = "".join(stake(x) for x in R["stakes"])
    dump = json.dumps({k: R[k] for k in ("service", "gap")}, separators=(",", ":")).replace("<", "\\u003c")
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://financeratecalc.com/{FILE}">
<script async src="https://www.googletagmanager.com/gtag/js?id=G-ND9P4F3PHT"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','G-ND9P4F3PHT');</script>
<style>{CSS}</style></head><body><main><a class="home" href="/">FinanceRateCalc</a>
<h1>{e(title)}</h1><p>A service contract and a GAP waiver are often sold with a car and folded into the loan. When you sell the car, pay the loan off early or just stop wanting them, {e(R["state"])} law sets what comes back and by when.</p>
<h2>1. The service contract: you have to ask</h2><p class="s">It does not end by itself, and the right to cancel belongs to you, not to the next owner. What could come back?</p>
<div class="f"><label>Price paid, $<input id="p" type="number" inputmode="decimal" min="0" value="3000"></label><label>Full term, months<input id="t" type="number" inputmode="numeric" min="1" value="60"></label><label>Months used<input id="u" type="number" inputmode="numeric" min="0" value="24"></label></div><p class="big" id="m"></p><p class="s" id="mn" aria-live="polite"></p><p class="s">The three figures above are an example. Change them to yours.</p>
<h2>Who is named as provider on the contract?</h2><div id="b"><button class="o" type="button" data-w="other">A company other than the dealer</button><button class="o" type="button" data-w="dealer">The dealer itself</button><button class="o" type="button" data-w="unknown">I do not know</button></div>
<div class="k" id="k" aria-live="polite"></div><div class="letter" id="l"></div><button class="c" id="copy" type="button">Copy the letter</button>
<h2><label for="sent">What day will they receive it?</label></h2><input type="date" id="sent"><p id="day"></p><p class="s">Last day for the refund under the Texas rule.</p>
<div class="q"><h2>2. The GAP waiver: they have to pay, you have to check</h2><p class="s">When a loan arranged at the dealer ends early, the holder of the contract must refund or credit the unused GAP fee within {g["days"]} days, or have the administrator do it ({e(g["cite"])}). You do not need to ask, and nobody checks that it arrived except you. In the first {g["free_look"]} days you can cancel for the whole fee. Amounts under ${g["min"]} are not refunded.</p><h2><label for="paid">What day was the loan paid off?</label></h2><input type="date" id="paid"><p id="gday"></p><p class="s">If nothing has reached you or your payoff statement by this day, write to the lender and name the section. The rule covers a waiver that requires you to keep the car insured and was sold with dealer-arranged financing ({e(g["scope_cite"])}).</p></div>
<h2>Does the money really go missing?</h2><div class="s">{stakes}<p>{e(R["stakes_note"])}</p></div>
<h2>Before you send it</h2><p class="s">The service contract rule covers contracts bought for personal use. A refund on a financed contract may go to the lender while a balance is owed. If the provider or lender does not answer, the Texas Department of Licensing and Regulation takes complaints about service contracts and the Office of Consumer Credit Commissioner about vehicle financing. This is general information, not legal advice.</p>
<h2>What the law says</h2><div class="st"><h3>Service contract</h3><p>{e(s["cite"])}: cancel at any time. Before day {s["full_before_day"]}: full price, no fee. From day {s["full_before_day"]}: the prorated price for the remaining term, by miles, time or another measure the contract states; fee up to ${s["fee_after"]}. Refund or credit due before day {s["due_before_day"]} after the provider receives the notice; after that, {s["penalty_pct"]}% of the unpaid amount for each month, on top. Exemption: {e(s["exempt_cite"])}.</p><p>{e(s["edition"])}. Read {e(R["read"])}: {links(s["sources"])}.</p></div>
<div class="st"><h3>GAP waiver</h3><p>{e(g["cite"])}: on early termination the holder refunds or credits within {g["days"]} days, or instructs the administrator within 30 days, who then has 30 days. Buyer may cancel within {g["free_look"]} days for the entire fee. No refund under ${g["min"]}.</p><p>{e(g["edition"])}. Read {e(R["read"])}: {links(g["sources"])}.</p></div>
<p class="s">{e(R["not_read"])} The rules are also in <a href="/data/car-paperwork.json">one data file</a>. Credit priced into your insurance? See the <a href="/insurance-second-look.html">second look</a>.</p>
<p class="s st">Google Analytics counts visits to this page, clicks on its links and how often the letter is copied. Your prices, your dates and your letter are never sent. This page sells nothing. No dealer, lender or contract provider funds this work. Found a mistake? <a href="mailto:press@financeratecalc.com?subject=Car%20paperwork">press@financeratecalc.com</a></p></main>
<script>{JS % dump}</script></body></html>
'''


if __name__ == "__main__":
    h = page()
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h; print("car paperwork:", "ok" if ok else "STALE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", FILE, len(h))
