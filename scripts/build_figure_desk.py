#!/usr/bin/env python3
"""figure-desk.html: sample issue of a weekly sheet of official figures that change, each with a sentence to say and its source.
Every number is read from rules/*-2026.json and rules/*-2027.json; none is typed here. The board at the top turns from the 2026
value to the 2027 value; while a tile turns it is blank, so no frame shows a figure that was never published. --check compares."""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE = "figure-desk.html"; OUT = os.path.join(ROOT, FILE)
ROWS = [("irs-retirement-plan-limits", "role", "deferral", "limit_usd", "401(k) employee deferral limit", "401(k) limit", "For 2027 you can defer up to {new} into a 401(k), up from {old} in 2026.", "For 2027 the 401(k) deferral limit is {new}, the same as in 2026."),
        ("irs-retirement-plan-limits", "role", "ira", "limit_usd", "IRA contribution limit", None, "The IRA contribution limit for 2027 is {new}, up from {old} in 2026.", "The IRA contribution limit for 2027 is {new}, the same as in 2026."),
        ("ssa-cola-and-wage-base", "role", "cola", "value_pct", "Social Security cost-of-living adjustment", "Soc. Sec. raise", "Social Security benefits rise {new} for 2027; the 2026 adjustment was {old}.", "Social Security benefits rise {new} for 2027, the same adjustment as for 2026."),
        ("ssa-cola-and-wage-base", "role", "taxable_max", "limit_usd", "Earnings subject to Social Security tax", "Soc. Sec. wage cap", "In 2027 Social Security tax applies to earnings up to {new}, up from {old}.", "In 2027 Social Security tax applies to earnings up to {new}, as in 2026."),
        ("cms-medicare-premiums-deductibles", "role", "part_b_premium", "limit_usd", "Medicare Part B standard premium", "Medicare Part B", "The standard Part B premium for 2027 is {new} a month; in 2026 it was {old}.", "The standard Part B premium for 2027 is {new} a month, as in 2026."),
        ("irs-inflation-adjustments", "role", "std_mfj", "limit_usd", "Standard deduction, married filing jointly", "Std. deduction, joint", "For tax year 2027 the standard deduction for a married couple filing jointly is {new}; for 2026 it was {old}.", "For tax year 2027 the standard deduction for a married couple filing jointly is {new}, as for 2026."),
        ("irs-inflation-adjustments", "role", "gift", "limit_usd", "Annual gift exclusion", "Gift exclusion", "The annual gift exclusion for 2027 is {new} per recipient; for 2026 it was {old}.", "The annual gift exclusion for 2027 is {new} per recipient, as for 2026."),
        ("fhfa-conforming-loan-limits", "area", "baseline (most of the US)", "limit_usd", "Conforming loan limit, one unit, most of the US", "Conforming loan", "The 2027 conforming loan limit for a one-unit home in most of the US is {new}; in 2026 it was {old}.", "The 2027 conforming loan limit for a one-unit home in most of the US is {new}, as in 2026.")]


def usd(v): return f"${v:,.2f}" if v != int(v) else f"${int(v):,}"
def fmt(v, f): return f"{v:g}%" if f == "value_pct" else usd(v)
def diff(o, n, f):
    if o == n: return "no change"
    d = n - o; return f"{d:+.1f} points" if f == "value_pct" else ("+" if d > 0 else "−") + usd(abs(round(d, 2)))
def rule(stem, y): return json.load(open(os.path.join(ROOT, "rules", f"{stem}-{y}.json"), encoding="utf-8"))


def rows():
    R = []
    for stem, k, val, f, label, short, s_ch, s_same in ROWS:
        a, b = rule(stem, 2026), rule(stem, 2027); o = next(c for c in a["cells"] if c.get(k) == val)[f]; n = next(c for c in b["cells"] if c.get(k) == val)[f]
        R.append({"label": label, "short": short, "old": fmt(o, f), "new": fmt(n, f), "same": o == n, "say": (s_same if o == n else s_ch).format(new=fmt(n, f), old=fmt(o, f)), "src": b["issuer_of_rule"].split(" (announced")[0].split(" and ")[0], "diff": diff(o, n, f), "rule": b["rule_id"].split(":")[-1]})
    return R


CSS = """*{box-sizing:border-box}:root{--ink:#10241c;--green:#0f4a37;--paper:#eef4ea;--rule:#c9dcc6;--red:#d22a12;--card:#fbfdf8;--y:#ffd21f}
@font-face{font-family:"Archivo Black";src:url(/assets/fonts/archivo-black-subset.woff2) format("woff2");font-display:swap}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:var(--paper) repeating-linear-gradient(to bottom,transparent 0 31px,var(--rule) 31px 32px);line-height:1.45}
.fd-top{background:#0b0d0c;padding:12px 16px}.fd-top a{color:#fff;font-weight:700;text-decoration:none}
#board{background:#0b0d0c;color:#fff;padding:8px 12px 20px}.bw{max-width:640px;margin:0 auto}.bh{display:flex;justify-content:space-between;align-items:center;font:400 19px "Archivo Black",Impact,sans-serif;color:var(--y)}.sub{font-size:13.5px;color:#b9c2bd;margin:2px 0 14px;display:flex;justify-content:space-between;align-items:center;gap:10px}
#again{font:inherit;font-size:13px;color:var(--y);background:none;border:1.5px solid var(--y);border-radius:99px;padding:4px 12px;cursor:pointer}#again:focus-visible{outline:3px solid #fff;outline-offset:2px}
.row{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:5px 0;border-top:1px solid #23302a}.lb{font-size:12.5px;font-weight:700;color:var(--y);line-height:1.15;max-width:13ch}
.fl,.yr i{display:flex;gap:2px;font-style:normal}.t{display:inline-block;width:22px;height:34px;text-align:center;font:400 21px/34px "Archivo Black",Impact,sans-serif;color:#fff;background:linear-gradient(#2b2f2d 0 49%,#0b0d0c 49% 53%,#1d211f 53%);border-radius:3px}.t.e{background:#141816}.yr .t{width:26px;height:40px;font-size:25px;line-height:40px;color:var(--y)}
.lead{background:var(--green);color:#fff;padding:14px 16px}.lead>div{max-width:612px;margin:0 auto}.lead h1{font:400 24px/1.12 "Archivo Black",Impact,sans-serif;margin:0}.lead p{margin:6px 0 0;font-size:14.5px;color:#d6e8dd}.for{margin:12px 0 0;border:1.5px dashed #8fc0a6;border-radius:10px;padding:8px 12px;font-size:13.5px;color:#d6e8dd}.for strong{color:#fff}
main{max-width:640px;margin:0 auto;padding:16px 14px 36px}
.r{background:var(--card);border:1.5px solid var(--ink);border-radius:14px;padding:14px 14px 12px;margin:0 0 16px;box-shadow:5px 5px 0 var(--ink)}
.top{display:flex;justify-content:space-between;gap:10px;align-items:flex-start}h2.fig{font-size:15px;font-weight:700;margin:0;max-width:22ch;font-family:inherit}.chip{font-size:13px;font-weight:700;background:var(--red);color:#fff;border-radius:99px;padding:3px 10px;white-space:nowrap}.same .chip{background:#dfe7dc;color:var(--ink)}
.oldw{position:relative;margin-top:10px;min-height:44px}.old{font:400 30px/44px "Archivo Black",Impact,sans-serif;color:#8d9892}.stamp{display:inline-block;margin-left:14px;vertical-align:8px;transform:rotate(-7deg);border:3px solid var(--red);outline:1.5px solid var(--red);outline-offset:2px;color:var(--red);font:400 14px/1 "Archivo Black",Impact,sans-serif;padding:6px 9px;border-radius:6px}
.now{font:400 44px/1 "Archivo Black",Impact,sans-serif;font-variant-numeric:tabular-nums;margin:4px 0 12px;color:var(--green);display:flex;align-items:center;gap:12px;flex-wrap:wrap}.ok{font:700 12.5px/1 system-ui,sans-serif;color:#0b6a3e;border:2px solid #0b6a3e;border-radius:99px;padding:5px 10px;transform:rotate(-3deg)}
.say{margin:0;padding:9px 12px;background:#eaf3e6;border-left:4px solid var(--green);border-radius:0 8px 8px 0;font-size:15.5px}.src{margin:9px 0 0;font-size:12.5px;color:#43524b}.src a{color:#0b5a3d}
h2.sec{font:400 21px/1.15 "Archivo Black",Impact,sans-serif;margin:24px 2px 8px}.box{background:var(--ink);color:#eaf3e6;border-radius:14px;padding:14px;font-size:15px}.box a{color:var(--y)}
.box2{background:var(--card);border:1.5px solid var(--ink);border-radius:14px;padding:14px;font-size:15px}.box2 a{color:#0b5a3d;font-weight:700}.d{font-size:12.5px;color:#43524b;margin:20px 2px 0}"""

JS = """var W=%d,B=%s,T=null;
function cell(c){return '<span class="t'+(c==" "?' e':'')+'">'+(c==" "?"&nbsp;":c)+'</span>'}
function at(o,n,i,f,r){var st=6+r*3+i*1.2;if(o==n||f<st)return o;if(f>=st+7)return n;return " "}
function render(f){var h="";B.forEach(function(x,r){var v="";for(var i=0;i<W;i++)v+=cell(at(x.o[i],x.n[i],i,f,r));h+='<div class="row"><span class="lb">'+x.l+'</span><span class="fl" aria-hidden="true">'+v+'</span><span class="vh">'+x.o.trim()+' in 2026, '+x.n.trim()+' in 2027</span></div>'});document.getElementById("rows").innerHTML=h;var y="";for(var i=0;i<4;i++)y+=cell(at("2026"[i],"2027"[i],i,f-2,-2));document.getElementById("y").innerHTML=y}
function play(){clearInterval(T);var f=0;render(0);T=setInterval(function(){f++;render(f);if(f>50)clearInterval(T)},70)}
if(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches)render(999);else{render(0);setTimeout(play,1200)}
document.getElementById("again").addEventListener("click",play);"""


def page():
    e = html.escape; R = rows(); changed = sum(not r["same"] for r in R); B = [r for r in R if r["short"]]; W = max(max(len(r["old"]), len(r["new"])) for r in B)
    bd = json.dumps([{"l": r["short"], "o": r["old"].rjust(W), "n": r["new"].rjust(W)} for r in B], separators=(",", ":")).replace("<", "\\u003c")
    cards = "".join(f'<section class="r{" same" if r["same"] else ""}"><div class="top"><h2 class="fig">{e(r["label"])}</h2><span class="chip">{e(r["diff"])}</span></div>'
                    f'<div class="oldw"><span class="old">{e(r["old"])}</span>{"" if r["same"] else "<span class=stamp>2026 value</span>"}</div><div class="now">{e(r["new"])}<span class="ok">{"Unchanged for 2027" if r["same"] else "2027 value"}</span></div>'
                    f'<p class="say">{e(r["say"])}</p><p class="src">Source: {e(r["src"])}. <a href="/rules/{e(r["rule"])}.json">Rule file</a></p></section>' for r in R)
    title = "The Figure Desk: official figures that change, with the sentence to say and the source"; desc = f"Sample issue for 1 January 2027: {changed} of {len(R)} widely quoted US official figures change, each shown with its 2026 value, its 2027 value, a sentence to use and the issuing release."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://financeratecalc.com/{FILE}">
<style>{CSS}.vh{{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}}</style></head><body><div class="fd-top"><a href="/">FinanceRateCalc</a></div>
<div id="board"><div class="bw"><div class="bh"><span>The Figure Desk</span><span class="yr"><i id="y" aria-hidden="true"></i></span></div><div class="sub"><span>Sample issue · values for 1 January 2027</span><button id="again" type="button">Play again</button></div><div id="rows"></div></div></div>
<div class="lead"><div><h1>{changed} of these {len(R)} numbers change on 1 January</h1><p>What to tell clients, and the official release behind each line.</p><div class="for">In a subscriber's copy this line reads: prepared for the clients of <strong>their name and firm</strong>.</div></div></div>
<main>{cards}
<h2 class="sec">What the assistants say</h2><div class="box">Planned for each issue: one of these figures is put to the main AI assistants, and each answer is read the way a credit officer reads a file. Is a source shown? Is the date stated? Is the figure still in force? Does the answer admit doubt? No grades are shown here yet because none has been run. How this site has tested assistants before: <a href="/written-before-the-data.html">the record of what was expected and what was found</a>.</div>
<h2 class="sec">Check your own page</h2><div class="box2">Give the address of your page or paste its text. An official amount that is no longer in force is marked, with the current value and its source. <a href="/check-my-page.html">Open the page check</a></div>
<h2 class="sec">The weekly issue</h2><div class="box2">This page is a sample. A weekly issue is planned from January 2027 at $15 a month, cancel any time. Subscriptions are not open yet. To be told when they open, write to <a href="mailto:press@financeratecalc.com?subject=Figure%20Desk">press@financeratecalc.com</a>.</div>
<p class="d">Every number on this page is read from the rule file named beside it, which records the issuing release; none is typed by hand. These are published figures, not tax, legal or financial advice. Display typeface: Archivo Black, SIL Open Font License. This page loads no analytics. No lender funds this work.</p></main>
<script>{JS % (W, bd)}</script></body></html>
'''


if __name__ == "__main__":
    h = page()
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h; print("figure desk:", "ok" if ok else "STALE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", FILE, len(h))
