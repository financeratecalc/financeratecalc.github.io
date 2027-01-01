#!/usr/bin/env python3
"""medicare-second-look.html: Medicare's income surcharge (IRMAA) is set from a tax return two years old; Social Security
makes a new determination after a listed life event, if asked. The page applies the published table to the reader's
numbers. Every amount, threshold, event and day count comes from data/medicare-second-look.json, which names its sources.
With CHECKOUT set, the filled request (Form SSA-44 line by line, statement, proof, dates) opens after one payment through
Lemon Squeezy; with CHECKOUT empty the page offers nothing for sale. Nothing typed leaves the browser; analytics gets
the page view and events with no details. --check compares."""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_second_look as B
FILE = "medicare-second-look.html"; OPEN_FILE = "medicare-second-look-opened.html"; BASE = "https://financeratecalc.com"
CHECKOUT = ""   # https://financeratecalc.lemonsqueezy.com/checkout/buy/<id>; empty = nothing is sold
PRICE = 49
D = json.load(open(os.path.join(ROOT, "data", "medicare-second-look.json"), encoding="utf-8")); e = html.escape
PY, IY, R_ = D["premium_year"], D["income_year_used"], D["rules"]
CSS = B.CSS + """.pol label{display:block}.two{display:grid;grid-template-columns:1fr 1fr;gap:0 10px}.two>*{min-width:0}.f{margin:0 0 12px}.f label{display:block;font-weight:600;margin:0 0 4px}.f input,.f select{width:100%;min-width:0;max-width:100%}.f input[type=date],.f input[type=month]{font-size:15px;padding:9px 6px}.f small{display:block;font-size:13px;margin-top:3px}.k.n{background:#2a1a3a}.hook{background:#2a1a3a;color:#fff;border-radius:8px;padding:14px;margin:14px 0 6px}.hook b{display:block;font:400 30px/1.05 "Archivo Black",Impact,sans-serif;margin:0 0 4px}.hook span{display:block;font-size:14px}.hook .r{margin-top:10px;padding-top:10px;border-top:1px solid #6b5a7b}
.plan{border-collapse:collapse;width:100%;background:#fff;font-size:14px;margin:8px 0}.plan td,.plan th{border:1px solid #2a1a3a;padding:7px 8px;text-align:left;vertical-align:top}.big{font:400 36px/1.04 "Archivo Black",Impact,sans-serif;margin:4px 0 10px}.buy{display:block;width:100%;background:#fff;color:#1c6b4a;border:0;border-radius:8px;padding:14px;font:700 18px system-ui;cursor:pointer;margin-top:12px}.pg{background:#fff;padding:26px 22px 14px;margin-top:16px;font:15px/1.5 Georgia,serif;box-shadow:0 2px 0 #2a1a3a}.pg h3{font:700 13px system-ui;margin:0 0 14px;color:#5b4a6b}.pg i{background:#efe6f5;font-style:normal;padding:0 3px}.src a{display:block;font-size:14px;margin:0 0 4px}ul{padding-left:20px;margin:0 0 12px}details{background:#fff;border:1.5px solid #2a1a3a;border-radius:8px;margin:0 0 6px;padding:0 12px}summary{font-weight:600;padding:10px 0;cursor:pointer}summary h5{display:inline;font:inherit;margin:0}details p{font-size:15px;margin:0 0 10px}.so{font-size:13px;display:block;margin-top:4px}.st h4{font-size:15px;margin:14px 0 6px}.tw{overflow-x:auto}.tw .plan{font-size:12.5px}.tw .plan td,.tw .plan th{padding:6px 5px}
@media print{body main>*:not(#out){display:none}body main>#out{display:block}body{background:#fff}main{max-width:none;padding:0}.pg{box-shadow:none;break-after:page;margin:0;padding:0}.pg h3{display:none}.pg .c{display:none}}"""
JS = r"""var D=%s,LIVE=%s,URL_="%s",KEY="frc-medicare-opened",open_=LIVE&&isOpen(),offered=false,shown=false,PY=D.premium_year,IY=D.income_year_used,RU=D.rules,EV=[],$=function(i){return document.getElementById(i)};
function isOpen(){try{var t=+localStorage.getItem(KEY);return !!t&&Date.now()-t<366*864e5}catch(e){return false}}function ev(n){if(window.gtag)gtag("event",n)}
function usd(v,c){return"$"+Number(v).toLocaleString("en-US",{minimumFractionDigits:c?2:0,maximumFractionDigits:c?2:0})}
function num(i){var v=parseFloat(String($(i).value).replace(/[$, ]/g,""));return isNaN(v)?null:v}
function say(d){return d.toLocaleDateString("en-US",{year:"numeric",month:"long",day:"numeric"})}function add(d,n){d=new Date(d);d.setDate(d.getDate()+n);return d}
function day(v){var a=String(v).split("-");return a.length==3?new Date(+a[0],a[1]-1,+a[2]):null}
function level(st,m){var b=D.bounds[st];if(st=="separate")return m<=b[0]?0:m<b[1]?4:5;if(m<=b[0])return 0;if(m<=b[1])return 1;if(m<=b[2])return 2;if(m<=b[3])return 3;return m<b[4]?4:5}
function extra(l){return D.part_b[l]+($("pd").value=="y"?D.part_d[l]:0)}
D.events.forEach(function(x){$("ev").add(new Option(x.label,x.k))});["s0","s1"].forEach(function(i){for(var k in D.status)$(i).add(new Option(D.status[k],k))});
function calc(){var m0=num("m0"),a=num("a1"),t=num("t1")||0,x=D.events.filter(function(y){return y.k==$("ev").value})[0];if(m0==null||a==null)return null;
 var l0=level($("s0").value,m0),l1=level($("s1").value,a+t),x0=extra(l0),x1=extra(l1);return{m0:m0,a:a,t:t,e:x,yr:+$("yr").value,n:+$("pp").value,l0:l0,l1:l1,x0:x0,x1:x1,save:x0-x1,ed:$("ed").value,a2:$("a2")?num("a2"):null}}
function lastq(ed){if(!ed)return false;var a=ed.split("-");return +a[0]==PY-1&&+a[1]>=10}
function draw(){var c=calc(),k=$("card"),box=$("box");$("yrh").textContent=$("yr").value==PY?"This is an estimate. The form asks you to send a signed copy of the return once it is filed.":"If the "+$("yr").value+" return is filed, a signed copy or an IRS transcript is the proof.";
 if(!c){k.style.display=box.style.display="none";$("out").innerHTML="";return}k.style.display="";var per=c.n>1?" for each of you":"";if(!shown){shown=true;ev("medicare_result")}
 if(c.l0==0){k.className="k n";k.innerHTML="<span>With that income and filing status</span><b>No surcharge is due</b><span>"+usd(c.m0)+" is at or under the "+PY+" threshold. If you are being charged one, Social Security may hold a different figure: call 1-800-772-1213.</span>";box.style.display="none";$("out").innerHTML="";return}
 if(c.save<=0){k.className="k n";k.innerHTML="<span>Surcharge now: "+usd(c.x0,1)+" a month"+per+"</span><b>This would not lower it</b><span>The newer income lands in "+(c.l1>c.l0?"a higher":"the same")+" band. Social Security counts a drop only if it lowers or removes the surcharge.</span>";box.style.display="none";$("out").innerHTML="";return}
 k.className="k d";k.innerHTML="<span>Surcharge now: "+usd(c.x0,1)+" a month"+per+". With the newer income: "+usd(c.x1,1)+".</span><b>"+usd(c.save*12*c.n)+" in "+PY+"</b><span>"+usd(c.save,1)+" a month less"+per+", counted from January "+PY+" if Social Security agrees. It decides; this is the published table applied to your numbers.</span>";
 if(!LIVE){box.style.display="none";$("next").style.display="";return}
 box.style.display="";if(!open_&&!offered){offered=true;ev("medicare_offered")}$("sell").style.display=open_?"none":"";$("done").style.display=open_?"":"none";$("n").textContent=c.n>1?"Two requests, one for each of you":"Your request, line by line";$("out").innerHTML=open_?pack(c):"";if($("ics"))$("ics").onclick=ics}
function pack(c){var sent=day($("sd").value)||new Date(),fu=add(sent,RU.our_reminder_days),nd=day($("nd").value),q=lastq(c.ed),who=c.n>1?["You","Your spouse"]:["You"],o="",mm=c.ed?c.ed.slice(5,7)+"/"+c.ed.slice(0,4):"<i>mm/yyyy</i>",est=c.yr==PY;
 var rows=[[sent,"Request sent",""],[fu,"No answer yet? Call and ask where it stands. Our "+RU.our_reminder_days+"-day reminder; Social Security gives no time limit for its answer.","Medicare surcharge: no answer yet? Call Social Security"]].concat(
  q?[[new Date(PY,2,31),"Your event was in the last three months of "+(PY-1)+". A request made by this day can also correct "+(PY-1)+" (20 CFR 418.1310).","Medicare surcharge: last day for a request that also corrects "+(PY-1)]]:[],
  nd?[[add(nd,RU.mail_days+RU.reconsideration_days),"Last day to ask for reconsideration of the notice dated "+say(nd)+" ("+RU.reconsideration_days+" days, counted from "+RU.mail_days+" days after its date). Only needed if Social Security used wrong tax data; the request above has no such limit.","Medicare surcharge: last day to ask for reconsideration"]]:[],
  est?[[new Date(PY+1,3,15),"Send the signed "+PY+" return once it is filed","Send Social Security the signed "+PY+" return"]]:[],
  [[new Date(PY,10,20),"The "+(PY+1)+" notice arrives around now. Check which year it used: the newer year you gave is kept until the IRS sends tax data for it.","Medicare "+(PY+1)+" notice: check the surcharge again"]]).sort(function(x,y){return x[0]-y[0]});EV=rows.filter(function(x){return x[2]});
 who.forEach(function(w){o+="<div class=pg><h3>Form SSA-44, line by line"+(c.n>1?": "+w.toLowerCase():"")+"</h3><p><b>What to write on Form SSA-44</b>"+(c.n>1?" ("+w+": each person on Medicare files their own)":"")+"</p><table class=plan><tr><th>Where</th><th>Write</th></tr>"
 +"<tr><td>Top</td><td><i>Name and Social Security number, as on the card</i></td></tr><tr><td>Step 1</td><td>Check &ldquo;"+c.e.form+"&rdquo;. Date: "+mm+"</td></tr>"
 +"<tr><td>Step 2</td><td>Tax year: "+c.yr+"<br>Adjusted gross income: "+usd(c.a)+"<br>Tax-exempt interest: "+usd(c.t)+"<br>Filing status: "+D.status[$("s1").value]+"</td></tr>"
 +"<tr><td>Step 3</td><td>"+(c.a2!=null&&c.a2<c.a+c.t?"Yes. Tax year: "+(c.yr+1)+"<br>Estimated adjusted gross income: "+usd(c.a2)+"<br>Estimated tax-exempt interest: <i>amount</i><br>Filing status: <i>as you expect to file</i>":"No, unless you expect "+(c.yr+1)+" to be lower still. Without it, Social Security uses the Step 2 year for the next year too.")+"</td></tr><tr><td>Step 4</td><td>Attach the proof on the next pages</td></tr><tr><td>Step 5</td><td><i>Signature, phone, mailing address</i></td></tr></table><p>The form is free: ssa.gov/forms/ssa-44.pdf. This page is not the form.</p></div>"});
 o+="<div class=pg><h3>Your statement</h3><p><b>Your statement, ready to copy</b></p><p>Optional. Social Security takes signed statements on Form SSA-795 (free: ssa.gov/forms/ssa-795.pdf). Copy this into it, change what is not exact, and sign.</p><p>I ask for a new determination of my income-related monthly adjustment amount for "+PY+". "+c.e.say+" in "+mm+". Because of this, my modified adjusted gross income fell from "+usd(c.m0)+" in "+IY+" to "+usd(c.a+c.t)+" in "+c.yr+(est?" (my estimate)":"")+". I ask Social Security to use tax year "+c.yr+". The proof is attached.</p><button class=c type=button id=cp>Copy the statement</button></div>";
 o+="<div class=pg><h3>Proof</h3><p><b>What to attach</b></p><p><b>The event.</b> "+c.e.proof+"</p><p><b>The income.</b> "+(est?"Your estimate for "+PY+" goes on the form. Send a signed copy of the "+PY+" return once it is filed.":"A signed copy of your "+c.yr+" return or an IRS transcript. If it is not filed yet, write your estimate and send the signed copy once it is.")+"</p><p>Originals and certified copies are mailed back, or you can show them at an office.</p></div>";
 o+="<div class=pg><h3>Sending it</h3><p><b>Four ways to send it</b></p><p>1. Online: sign in to my Social Security and choose &ldquo;Upload your request to lower an IRMAA&rdquo;.<br>2. Fax or mail the form and proof to your local Social Security office.<br>3. Call 1-800-772-1213 and say you want to lower your IRMAA because of a life-changing event.<br>4. Book an office visit at the same number.</p><p>Keep a copy of everything and note the day you sent it.</p></div>";
 o+="<div class=pg><h3>Your dates</h3><p><b>Your dates</b></p><table class=plan><tr><th>Date</th><th>What</th></tr>"+rows.map(function(x){return"<tr><td>"+say(x[0])+"</td><td>"+x[1]+"</td></tr>"}).join("")+"</table><button class=c type=button id=ics>Add these to my calendar</button></div>";
 o+="<div class=pg><h3>Keep this page</h3><p><b>What came back</b></p><table class=plan><tr><th>Person</th><th>Monthly before</th><th>Monthly after</th><th>Answered on</th></tr>"+who.map(function(w){return"<tr><td>"+w+"</td><td>"+usd(D.standard_part_b+c.x0,1)+"</td><td><i>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;</i></td><td><i>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;</i></td></tr>"}).join("")+"</table></div>";return o}
function ics(){function z(d){return d.getFullYear()+("0"+(d.getMonth()+1)).slice(-2)+("0"+d.getDate()).slice(-2)}var t="BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//FinanceRateCalc//Medicare second look//EN\r\n"+EV.map(function(x,i){return"BEGIN:VEVENT\r\nUID:frc-medicare-"+i+"-"+z(x[0])+"@financeratecalc.com\r\nDTSTAMP:"+z(new Date())+"T000000Z\r\nDTSTART;VALUE=DATE:"+z(x[0])+"\r\nDTEND;VALUE=DATE:"+z(add(x[0],1))+"\r\nSUMMARY:"+x[2]+"\r\nDESCRIPTION:https://financeratecalc.com/medicare-second-look.html\r\nEND:VEVENT\r\n"}).join("")+"END:VCALENDAR\r\n",a=document.createElement("a");a.href=URL.createObjectURL(new Blob([t],{type:"text/calendar"}));a.download="medicare-second-look.ics";document.body.appendChild(a);a.click();a.remove()}
document.addEventListener("click",function(x){if(x.target.id=="cp"){var p=x.target.previousElementSibling;navigator.clipboard.writeText(p.innerText).then(function(){x.target.textContent="Copied"},function(){x.target.textContent="Select the text and copy it"})}});
function paid(){try{localStorage.setItem(KEY,String(Date.now()))}catch(e){}open_=true;ev("medicare_opened");draw()}
if(LIVE)$("buy").onclick=function(){ev("medicare_buy_click");var d=0,f=function(){if(!d){d=1;window.open(URL_,"_blank","noopener")}},g=function(){try{if(window.createLemonSqueezy)createLemonSqueezy();LemonSqueezy.Setup({eventHandler:function(x){if(x&&x.event==="Checkout.Success")paid()}});d=1;LemonSqueezy.Url.Open(URL_)}catch(x){d=0;f()}};if(window.LemonSqueezy)return g();var s=document.createElement("script");s.src="https://app.lemonsqueezy.com/js/lemon.js";s.onload=g;s.onerror=f;document.head.appendChild(s);setTimeout(function(){if(!window.LemonSqueezy)f()},5000)};
[].forEach.call(document.querySelectorAll("input,select"),function(x){x.oninput=draw});draw()"""


def usd(v, c=False): return f"${v:,.2f}" if c else f"${int(v):,}"
def dump(x): return json.dumps(x, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")


def all_questions():
    S = D["scale"]; b = D["bounds"]; pb, pd = D["part_b"], D["part_d"]
    F_, L_ = "Form SSA-44 (12-2026)", "CMS fact sheet"
    num = [("much", f"What are the {PY} IRMAA brackets?", [f"{PY} IRMAA brackets", f"Medicare surcharge income limits {PY}", f"IRMAA thresholds {PY} single and married"],
            f"The surcharge starts above {usd(b['single'][0])} for a single filer and {usd(b['joint'][0])} on a joint return, by income on the {IY} return. There are five bands. The first adds {usd(pb[1], True)} a month to Part B and {usd(pd[1], True)} to Part D; the top one, from {usd(b['single'][4])} single or {usd(b['joint'][4])} joint, adds {usd(pb[5], True)} and {usd(pd[5], True)}. The full table is on this page.", [L_, "CMS notice"]),
           ("much", f"Which year's income sets the {PY} surcharge?", [f"what year income is {PY} IRMAA based on", "IRMAA two year lookback", f"does {PY - 1} income affect {PY} Medicare premium"],
            f"The {IY} federal tax return. If that return was not available, Social Security used {IY - 1}.", [F_, "SSA POMS HI 01120.005"]),
           ("much", "How much can a second look save?", ["how much can I save with SSA-44", "IRMAA savings after retirement", "is it worth appealing IRMAA"],
            f"It depends on the bands before and after. Dropping out of the first band saves {usd((pb[1] + pd[1]) * 12, True)} a year for each person with Part B and Part D; out of the third, {usd((pb[3] + pd[3]) * 12, True)}; out of the top band, {usd((pb[5] + pd[5]) * 12, True)}. The fields above apply the table to your numbers.", [L_]),
           ("much", "I am one dollar over the line. Do I pay the whole surcharge?", ["IRMAA cliff", "one dollar over IRMAA threshold"],
            f"Yes. The bands are steps: income of more than {usd(b['single'][0])} single or {usd(b['joint'][0])} joint puts the whole year in the first band, {usd(pb[1], True)} a month for Part B.", [L_]),
           ("much", "How many people pay the surcharge?", ["how many people pay IRMAA", "what percent of Medicare beneficiaries pay IRMAA"],
            f"{S['payers_millions']} million people are projected to pay the Part B surcharge in {S['payers_year']}.", ["2026 Medicare Trustees Report"]),
           ("when", "From when does a lower surcharge count? Do I get back what I already paid?", ["when does SSA-44 take effect", "IRMAA refund after SSA-44", "is IRMAA reduction retroactive"],
            "Generally from January 1 of the year in which you ask, and Social Security corrects the months already charged in that year. It is not dated to the day of the event.", ["20 CFR 418.1230"]),
           ("when", "Is there a deadline?", ["SSA-44 deadline", "how long do I have to appeal IRMAA", "IRMAA 60 days"],
            f"A request based on a life-changing event can be made at any time in the year. If the event was in the last three months of a year, a request made by March 31 of the next year can also correct the earlier year. An appeal of the notice itself, for example when the tax data was wrong, has {R_['reconsideration_days']} days.", ["20 CFR 418.1310", "SSA POMS HI 01140.001"]),
           ("how", "Do spouses file together?", ["does my spouse need a separate SSA-44", "IRMAA appeal married couple both on Medicare"],
            "No. A new determination applies only to the person who asks, so each spouse on Medicare makes a request.", ["SSA POMS HI 01120.001"])]
    return [{"group": g, "q": q, "asked_as": al, "a": a_, "source": so} for g, q, al, a_, so in num] + D["questions"]


def page():
    live = bool(CHECKOUT); S = D["scale"]; b = D["bounds"]; pb, pd = D["part_b"], D["part_d"]
    title = "Is Medicare billing you on a salary you no longer earn?"
    desc = (f"Your {PY} Medicare premium was set from your {IY} tax return. After retirement, fewer hours, a death or a divorce, Social Security will look again if you ask. "
            f"See what the {PY} table gives for your numbers, up to {usd((pb[5] + pd[5]) * 12, True)} a year for each person.")
    def rng(x, i): return (f"{usd(x[i - 1])} to {usd(x[i])}" if i < 4 else f"{usd(x[3])} to under {usd(x[4])}" if i == 4 else f"{usd(x[4])} or more")
    rows = "".join(f"<tr><td>{rng(b['single'], i)}</td><td>{rng(b['joint'], i)}</td><td>{usd(pb[i], True)}</td><td>{usd(pd[i], True)}</td><td>{usd((pb[i] + pd[i]) * 12, True)}</td></tr>" for i in range(1, 6))
    sep = b["separate"]
    events = "".join(f"<li><b>{e(x['form'])}.</b> {e(x['proof'])}</li>" for x in D["events"])
    lines = "".join(f"<li>{e(x)}</li>" for x in D["rule_lines"])
    srcs = "".join(f'<a href="{e(s["url"])}">{e(s["name"])}</a>' for s in D["sources"])
    QS = all_questions()
    names = [x["name"] for x in D["sources"]]
    import re as _re
    def slug(q): return "q-" + _re.sub(r"[^a-z0-9]+", "-", q.lower()).strip("-")[:60]
    def src_links(keys): return ", ".join(f'<a href="{e(next(x["url"] for x in D["sources"] if x["name"].startswith(k)))}">{e(k)}</a>' for k in keys)
    qhtml = "".join(f'<h4>{e(t)}</h4>' + "".join(f'<details id="{slug(x["q"])}"><summary><h5>{e(x["q"])}</h5></summary><p>{e(x["a"])} <span class="so">{src_links(x["source"])}</span></p></details>' for x in QS if x["group"] == g) for g, t in D["question_groups"].items() if any(x["group"] == g for x in QS))
    ways = "".join(f"<li>{e(x)}</li>" for x in D["ways_to_ask"])
    def lvl(st, m):
        bb = b[st]
        if st == "separate": return 0 if m <= bb[0] else 4 if m < bb[1] else 5
        return 0 if m <= bb[0] else 1 if m <= bb[1] else 2 if m <= bb[2] else 3 if m <= bb[3] else 4 if m < bb[4] else 5
    def ex(who, st0, m0, st1, m1, n):
        l0, l1 = lvl(st0, m0), lvl(st1, m1); x0, x1 = pb[l0] + pd[l0], pb[l1] + pd[l1]
        return (f"<p><b>{e(who)}</b> Income on the {IY} return: {usd(m0)}, {e(D['status'][st0]).lower()}. Surcharge for Part B and Part D: {usd(x0, True)} a month{' each' if n > 1 else ''}. "
                f"Income after the event: {usd(m1)}. Surcharge: {usd(x1, True)}. Difference: {usd(x0 - x1, True)} a month{' each' if n > 1 else ''}, {usd((x0 - x1) * 12 * n, True)} for {PY}.</p>")
    examples = ex("One person who stopped working.", "single", 185000, "single", 96000, 1) + ex("A couple, both on Medicare, after one of them retired.", "joint", 430000, "joint", 192000, 2) + "<p>Examples only. Social Security decides each request.</p>"
    said = "".join(f'<li><b>{e(x["said"])}</b> {e(x["rules"])} <span class="so">{src_links(x["source"])}</span></li>' for x in D["often_said"])
    faq = [(x["q"], x["a"]) for x in QS]
    ld = [{"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
          {"@context": "https://schema.org", "@type": "WebApplication", "name": "Medicare second look", "url": f"{BASE}/{FILE}", "applicationCategory": "FinanceApplication", "operatingSystem": "Any",
           "description": f"Applies the {PY} Medicare income-related adjustment table to a person's own income before and after a life-changing event and shows the difference. Runs in the browser; nothing typed is sent.",
           "offers": ({"@type": "Offer", "price": str(PRICE), "priceCurrency": "USD", "description": "The filled request: Form SSA-44 line by line, statement, proof list, dates. The calculation is free."} if live else {"@type": "Offer", "price": "0", "priceCurrency": "USD"}),
           "isBasedOn": [s["url"] for s in D["sources"][:3]], "dateModified": D["read"], "publisher": {"@type": "Organization", "name": "FinanceRateCalc", "url": BASE}}]
    sell = (f'''<div class="k n" id="box" style="display:none"><div class="two"><div class="f"><label for="sd">Day you send it</label><input id="sd" type="date"></div><div class="f"><label for="nd">Date on the notice</label><input id="nd" type="date"></div></div><div class="f"><label for="a2">Next year&rsquo;s income, if lower still</label><input id="a2" inputmode="decimal" placeholder="optional" autocomplete="off"><small style="color:#fff">For Step 3 of the form. Leave empty if you do not expect a further drop.</small></div><div id="sell"><span>Ready to fill in and send</span><div class="big" id="n"></div><span>Every line of Form SSA-44 with your numbers, Step 3 for next year included, your statement ready to copy, the proof your event needs, four ways to send it, and your dates in your calendar. A couple&rsquo;s two requests are both included.</span><button class="buy" id="buy" type="button">Open my request, ${PRICE}</button><p style="font-size:14px;margin:10px 0 0">One payment, no account, no phone call. Not useful to you? Write within 30 days and it is <a href="/refund.html" style="color:#fff">refunded</a>, no reason needed. Opens on this device for a year. The form itself is free and you send it yourself. Social Security decides.</p></div><div id="done"><span>Your request is open</span><div class="big">Print it or save it</div><button class="buy" type="button" onclick="print()">Print</button></div></div>'''
            if live else '<div id="box" style="display:none"><input id="sd" type="hidden"><input id="nd" type="hidden"><input id="a2" type="hidden"></div>')
    foot = ("What you type stays on this device; the store never receives it. Google Analytics counts visits, clicks on links, and whether a result was shown, the request was offered and it was opened, with no details."
            if live else "What you type stays on this device. Google Analytics counts visits, clicks on links and whether a result was shown, with no details. This page sells nothing.")
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} {PY} IRMAA second look | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{BASE}/{FILE}">
<link rel="alternate" type="text/markdown" href="{BASE}/medicare-second-look.md">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{BASE}/{FILE}"><meta property="og:type" content="website">
<script type="application/ld+json">{dump(ld)}</script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-ND9P4F3PHT"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','G-ND9P4F3PHT');</script>
<style>{CSS}</style></head><body><main><a class="home" href="/">FinanceRateCalc</a>
<h1>{e(title)}</h1><p>Your {PY} premium was set from your {IY} tax return. If you retired, cut back, divorced or lost a spouse since then, Social Security will look again. Only if you ask.</p>
<div class="hook"><b>{S["payers_millions"]} million</b><span>people are projected to pay Medicare&rsquo;s income surcharge in {S["payers_year"]}.</span><div class="r"><b>{S["requests_per_year"]:,}</b><span>requests a year to look again, by Social Security&rsquo;s own estimate.</span></div></div>
<p class="s">First figure: {e(S["payers_note"])}. Second: {e(S["requests_note"])}. About seven in ten were made across a desk. The two figures are not from the same year.</p>
<h2>What Social Security used</h2><div class="f"><label for="s0">How you filed for {IY}</label><select id="s0"></select></div><div class="f"><label for="m0">Income on that return</label><input id="m0" inputmode="decimal" placeholder="185,000" autocomplete="off"><small>Adjusted gross income plus tax-exempt interest. It is on the notice. If the notice names {IY - 1} instead, that return was used: enter its figures.</small></div>
<h2>What changed</h2><div class="f"><label for="ev">The event</label><select id="ev"></select><small>The list is Social Security&rsquo;s and it is closed. A one-time gain, such as a home sale or a Roth conversion, is not on it.</small></div><div class="f"><label for="ed">Month it happened</label><input id="ed" type="month"></div>
<h2>Your income after it</h2><div class="f"><label for="yr">Which year shows the drop</label><select id="yr"><option value="{PY - 1}">{PY - 1}, already over</option><option value="{PY}">{PY}, my estimate</option></select><small>Pick {PY} if this year will be lower than {PY - 1}. Otherwise {PY - 1}.</small></div>
<div class="f"><label for="a1">Adjusted gross income</label><input id="a1" inputmode="decimal" placeholder="96,000" autocomplete="off"></div><div class="f"><label for="t1">Tax-exempt interest</label><input id="t1" inputmode="decimal" placeholder="0" autocomplete="off"></div><p class="s" id="yrh"></p>
<div class="f"><label for="s1">How you file for that year</label><select id="s1"></select></div>
<div class="two"><div class="f"><label for="pp">On Medicare</label><select id="pp"><option value="1">Just me</option><option value="2">Both of us</option></select></div><div class="f"><label for="pd">Drug plan (Part D)</label><select id="pd"><option value="y">Yes</option><option value="n">No</option></select></div></div>
<div class="k" id="card" style="display:none" aria-live="polite"></div>
<p class="s" id="next" style="display:none;margin-top:12px">To ask: online through my Social Security, by phone at 1-800-772-1213, at an office, or by fax or mail. <a href="https://www.ssa.gov/forms/ssa-44.pdf">Form SSA-44</a> is the usual way and it is free, but it is not required. Either way you need proof of the event and of the newer income; both are listed below.</p>
{sell}
<div id="out"></div>
<div class="st"><h3>The {PY} table</h3><p>Monthly surcharge on top of the standard Part B premium of {usd(D["standard_part_b"], True)}, by income on the {IY} return.</p><div class="tw"><table class="plan"><tr><th>Single, over</th><th>Joint, over</th><th>Part B</th><th>Part D</th><th>A year, each</th></tr>{rows}</table></div>
<p>Married, filing separately, lived with spouse during the year: above {usd(sep[0])} and under {usd(sep[1])}, {usd(pb[4], True)} and {usd(pd[4], True)} a month; {usd(sep[1])} or more, {usd(pb[5], True)} and {usd(pd[5], True)}.</p></div>
<div class="st"><h3>The rules in five lines</h3><ul>{lines}</ul></div>
<div class="st"><h3>Two examples, worked from the table</h3>{examples}</div>
<div class="st"><h3>Ways to ask</h3><ul>{ways}</ul></div>
<div class="st" id="questions"><h3>Questions people ask</h3>{qhtml}</div>
<div class="st"><h3>Often said, and what the rules say</h3><ul>{said}</ul></div>
<div class="st"><h3>The eight events and the proof each takes</h3><ul>{events}</ul><p>From the instructions of Form SSA-44. Work stoppage and work reduction are two events with the same proof.</p><p><b>The paper is the hard part.</b> Proof of the event has to be an original or a certified copy, mailed or shown at an office; Social Security sends originals back. Stopping or reducing work is the lightest case: with no employer paper, your signed statement on the form is accepted. A death, a divorce or a marriage needs the certified record.</p></div>
<div class="st"><h3>Where this comes from</h3><div class="src">{srcs}</div><p>Read {e(D["read"])}. The same data as a file: <a href="/data/medicare-second-look.json">medicare-second-look.json</a>.</p><p>No ads, no insurance sales, no lead forms, no phone calls. We never ask for your Social Security number. {foot} General information, not tax or legal advice. Other second looks: <a href="/insurance-second-look.html">insurance priced on credit</a>. Found a mistake? <a href="mailto:press@financeratecalc.com?subject=Medicare%20second%20look">press@financeratecalc.com</a></p></div></main><script>{JS % (dump({k: v for k, v in D.items() if k not in ("questions", "often_said", "question_groups", "sources", "what", "scale", "rule_lines", "not_events", "ways_to_ask")}), "true" if live else "false", CHECKOUT)}</script></body></html>
'''


def src_url(k): return next(x["url"] for x in D["sources"] if x["name"].startswith(k))
def band_rows():
    b = D["bounds"]; pb, pd = D["part_b"], D["part_d"]; out = []
    for i in range(1, 6):
        rng = lambda x: (f"over {usd(x[i - 1])} up to {usd(x[i])}" if i < 4 else f"over {usd(x[3])} and under {usd(x[4])}" if i == 4 else f"{usd(x[4])} or more")
        out.append((i, rng(b["single"]), rng(b["joint"]), pb[i], pd[i], round((pb[i] + pd[i]) * 12, 2)))
    return out


def markdown():
    b = D["bounds"]; pb, pd = D["part_b"], D["part_d"]; S = D["scale"]; sep = b["separate"]; L = []
    L += [f"# Medicare income surcharge (IRMAA) for {PY}: the table, and how to ask Social Security to look again", "",
          f"The {PY} surcharge is set from the {IY} federal tax return (or {IY - 1} if that return was not available). After one of eight life-changing events Social Security makes a new determination from a more recent year, if the person asks. Social Security decides each request.", "",
          f"Read {D['read']} by FinanceRateCalc from the sources at the end. Interactive page: {BASE}/{FILE} . Data: {BASE}/data/medicare-second-look.json . Licence: CC BY 4.0. Not tax or legal advice.", "",
          f"## The {PY} table", "", f"Standard Part B premium: {usd(D['standard_part_b'], True)} a month. Monthly surcharge on top of it, by modified adjusted gross income (adjusted gross income plus tax-exempt interest) on the {IY} return:", "",
          "| Single filer | Joint return | Part B surcharge | Part D surcharge | A year, one person |", "|---|---|---|---|---|"]
    L += [f"| {a} | {c} | {usd(x, True)} | {usd(y, True)} | {usd(z, True)} |" for _, a, c, x, y, z in band_rows()]
    L += ["", f"No surcharge at or under {usd(b['single'][0])} (single) or {usd(b['joint'][0])} (joint). Married, filing separately, lived with spouse during the year: over {usd(sep[0])} and under {usd(sep[1])}, {usd(pb[4], True)} and {usd(pd[4], True)} a month; {usd(sep[1])} or more, {usd(pb[5], True)} and {usd(pd[5], True)}.", "",
          "## The rules", ""] + [f"- {x}" for x in D["rule_lines"]] + ["", f"- {D['not_events']}", "",
          "## The eight events and the proof each takes", ""] + [f"- **{x['form']}.** {x['proof']}" for x in D["events"]] + ["",
          "## Ways to ask", ""] + [f"- {x}" for x in D["ways_to_ask"]] + ["", "Form SSA-44 is the usual way and is free; it is not required.", "",
          "## How many people", "", f"{S['payers_millions']} million people are projected to pay the Part B surcharge in {S['payers_year']} ({S['payers_note']}). {S['requests_per_year']:,} requests a year to look again: {S['requests_note']}.", "",
          "## Questions and answers", ""]
    for x in all_questions(): L += [f"### {x['q']}", "", x["a"], "", "Sources: " + "; ".join(f"[{k}]({src_url(k)})" for k in x["source"]), ""]
    L += ["## Often said, and what the rules say", ""] + [f"- {x['said']} {x['rules']} (" + "; ".join(x["source"]) + ")" for x in D["often_said"]] + ["", "## Sources", ""] + [f"- [{x['name']}]({x['url']})" for x in D["sources"]]
    return "\n".join(L) + "\n"


HF = "data/hf-mirrors/medicare-irmaa-second-look"
def hf_files():
    qs = all_questions()
    card = f"""---
license: cc-by-4.0
task_categories:
- question-answering
language:
- en
tags:
- medicare
- irmaa
- social-security
- finance
- sourced-answers
pretty_name: Medicare IRMAA {PY}, table and second-look rules with sources
size_categories:
- n<1K
---

# Medicare income surcharge (IRMAA) {PY}: the table, the rules for a new determination, and {len(qs)} sourced answers

Medicare sets the {PY} income surcharge from the {IY} tax return. After one of eight life-changing events (stopping work, reducing work, death of a spouse, divorce, marriage, loss of income-producing property, loss of pension, an employer settlement) Social Security makes a new determination from a more recent year, if asked.

**Files.** `irmaa_{PY}_table.json`: thresholds and monthly Part B and Part D amounts by filing status, the events with the proof each takes, the timing rules, the ways to ask, and the sources. `irmaa_second_look_qa.jsonl`: {len(qs)} questions, each with the phrasings people use, an answer, and the official source of the answer. `often_said.jsonl`: {len(D['often_said'])} statements often made that the rules do not support, each with what the rules say.

**Where it comes from.** Transcribed by FinanceRateCalc on {D['read']} from the CMS fact sheet and notice for {PY}, Form SSA-44 (12-2026), 20 CFR part 418 and Social Security's manual. Every answer names its source; links are in the table file. Amounts are for premium year {PY} only.

**Limits.** General information, not tax or legal advice. Social Security decides each request. One premium year, English only. Corrections are logged at {BASE}/corrections.html and this dataset is rebuilt from the same file as the page.

Page with the calculation in the browser: {BASE}/{FILE} . Markdown: {BASE}/medicare-second-look.md . Builder: https://github.com/financeratecalc/financeratecalc.github.io/blob/main/scripts/build_medicare_second_look.py
"""
    table = {k: D[k] for k in ("premium_year", "income_year_used", "standard_part_b", "part_b", "part_d", "bounds", "status", "events", "rule_lines", "not_events", "ways_to_ask", "rules", "sources", "read")}
    return {"README.md": card,
            f"irmaa_{PY}_table.json": json.dumps(table, indent=1, ensure_ascii=False) + "\n",
            "irmaa_second_look_qa.jsonl": "".join(json.dumps({"question": x["q"], "also_asked_as": x["asked_as"], "answer": x["a"], "sources": [{"name": k, "url": src_url(k)} for k in x["source"]], "premium_year": PY}, ensure_ascii=False) + "\n" for x in qs),
            "often_said.jsonl": "".join(json.dumps({"said": x["said"], "what_the_rules_say": x["rules"], "sources": [{"name": k, "url": src_url(k)} for k in x["source"]]}, ensure_ascii=False) + "\n" for x in D["often_said"])}


OPENED = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Your request is open | FinanceRateCalc</title><meta name="robots" content="noindex">'
          '<script>try{localStorage.setItem("frc-medicare-opened",String(Date.now()))}catch(e){}location.replace("/medicare-second-look.html")</script></head><body><p style="font:14px system-ui;margin:20px"><a href="/">FinanceRateCalc</a></p><p style="font:16px system-ui;margin:20px">Your request is open. '
          '<a href="/medicare-second-look.html">Go to the page</a> and enter your numbers.</p></body></html>\n')

if __name__ == "__main__":
    import re
    assert not CHECKOUT or re.match(r"https://financeratecalc\.lemonsqueezy\.com/checkout/buy/[0-9a-f-]{36}$", CHECKOUT), "not a store checkout link"
    bad = 0
    for f, h in [(FILE, page()), ("medicare-second-look.md", markdown())] + [(HF + "/" + k, v) for k, v in hf_files().items()] + ([(OPEN_FILE, OPENED)] if CHECKOUT else []):
        p = os.path.join(ROOT, f)
        if "--check" in sys.argv: ok = os.path.exists(p) and open(p, encoding="utf-8").read() == h; bad += not ok; print(f, "ok" if ok else "STALE")
        else: os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w", encoding="utf-8").write(h); print("wrote", f, len(h))
    sys.exit(1 if bad else 0)
