#!/usr/bin/env python3
"""data/car-loan-ceilings.json and car-loan-maximum-rate-by-state.html: the finance charge ceiling on a dealer-arranged used-car
loan by state and age of car, for the states whose statutes this site has read. One page, one data file.

The rates are typed here from the statutes, each with its source, how it was read and its limits; everything else is computed.
Age is the year of the sale minus the model year. A class gives the highest age it covers (null: all older) and either `apr`
(percent a year) or `add_on` (dollars per $100 of the amount financed per year of the term), which the page converts to an
annual percentage rate for a loan repaid in equal monthly payments. --check compares both files.
"""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE = "car-loan-maximum-rate-by-state.html"; OUT = os.path.join(ROOT, FILE); DATA = os.path.join(ROOT, "data", "car-loan-ceilings.json")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import car_loan_meta as M
from build_car_loan_state_lines_page import NAMES
A = lambda *c: [{"max_age": a, "apr": r} for a, r in c]; D = lambda *c: [{"max_age": a, "add_on": r} for a, r in c]
R = {  # state: (citation, source, classes, limits)
 "AL": ("Code 5-19-3", "https://banking.alabama.gov/wp-content/uploads/2023/08/AL_MC_Act.pdf", A((None, None)), "No fixed ceiling from $2,000 financed; courts can refuse an unconscionable charge. Read in extracts."),
 "NY": ("Personal Property Law 303", "https://www.nysenate.gov/legislation/laws/PEP/303", A((None, None)), "The seller and the buyer may agree any rate. Bills S5213 and A8423 of the 2025-2026 session would have set a limit of $16 per $100 a year; they did not pass, and the phrase can be read two ways."),
 "SC": ("Code 37-2-201 and 37-2-305", "https://consumer.sc.gov/node/55", A((None, None)), "No fixed ceiling: a dealer may charge up to 18%, or up to a higher maximum rate that it has filed with the Department of Consumer Affairs and posted at the place of business."),
 "VA": ("Code 6.2-311", "https://law.lis.virginia.gov/vacode/6.2-311", A((None, None)), "The seller and the buyer may agree any rate."),
 "AZ": ("Revised Statutes 44-291", "https://www.azleg.gov/ars/44/00291.htm", A((None, None)), "Up to the rate set by contract. Loans against a car already owned have limits of their own."),
 "IL": ("815 ILCS 375/21", "https://ilga.gov/ftp/ILCS/Ch%200815/Act%200375/081503750K21.html", A((None, 36)), "The limit is an all-in annual percentage rate under the Predatory Loan Prevention Act, which counts some charges that an ordinary rate leaves out."),
 "MO": ("Revised Statutes 408.300", "https://revisor.mo.gov/main/OneSection.aspx?section=408.300", A((None, None)), "The charge the parties agree in the contract. The section does not mention cars separately."),
 "WA": ("Revised Code 63.14.130", "https://codes.findlaw.com/wa/title-63-personal-property/wa-rev-code-63-14-130/", A((None, None)), "The amount or rate agreed in the contract and disclosed."),
 "WI": ("Statutes 218.0142(3)", "https://docs.legis.wisconsin.gov/document/statutes/218.0144", A((None, None)), "Retail installment sales after 31 October 1984 have no maximum finance charge."),
 "AR": ("Constitution, Amendment 89, section 3", "https://law.justia.com/constitution/arkansas/amendments/amendment-89/", A((None, 17)), "Most filed loans to Arkansas borrowers are above this figure; banks may lend under another state's law."),
 "CO": ("Revised Statutes 5-2-201(2)", "https://colorado.public.law/statutes/crs_5-2-201", A((None, 21)), "The statute gives a tiered alternative, which matters for small amounts."),
 "CT": ("General Statutes 36a-772(a)", "https://law.counselstack.com/statute/ct/36a-772", A((2, 17), (None, 19)), "Read in full on one publisher's copy."),
 "FL": ("Statutes 520.08", "https://codes.findlaw.com/fl/title-xxxiii-regulation-of-trade-commerce-investments-and-solicitations/fl-st-sect-520-08/", D((2, 11), (4, 15), (None, 17)), ""),
 "GA": ("Code 10-1-33", "https://law.justia.com/codes/georgia/title-10/chapter-1/article-2/section-10-1-33", D((2, 13), (4, 15), (None, 17)), "These classes apply up to $5,000 financed. Above that, buyer and seller may agree any finance charge in writing, so there is no ceiling here."),
 "IA": ("Code 322.19", "https://www.legis.iowa.gov/docs/code/322.19.pdf", A((2, 24), (None, 27)), "The statute states 2% and 2.25% a month."),
 "IN": ("Code 24-4.5-2-201(2)", "https://law.counselstack.com/statute/in/24-4.5-2-201", A((None, 25)), "Read in extracts."),
 "KY": ("Revised Statutes 190.110", "https://law.justia.com/codes/kentucky/2021/chapter-190/section-190-110/", D((0, 11), (2, 13), (None, 15)), "Read in extracts. Filed loans do not stop at these figures."),
 "LA": ("Revised Statutes 6:969.10", "https://legis.la.gov/legis/LawPrint.aspx?d=106278", A((2, 24), (4, 27), (None, 33)), "Section 6:969.11 makes exceptions that were not read."),
 "MA": ("General Laws chapter 255B, section 14", "https://malegislature.gov/Laws/GeneralLaws/PartIII/TitleIV/Chapter255B/Section14", A((None, 21)), ""),
 "MD": ("Commercial Law 12-609", "https://codes.findlaw.com/md/commercial-law/md-code-coml-sect-12-609/", A((2, 24), (None, 27)), ""),
 "MI": ("Compiled Laws 492.118 and 445.1854", "https://www.legislature.mi.gov/documents/mcl/archive/2026/September/mcl-Act-162-of-1995.pdf", A((None, 25)), ""),
 "MN": ("Statutes 53C.09", "https://www.revisor.mn.gov/statutes/2007/cite/53C.09", A((1, 18), (3, 19.75), (None, 23.25)), "Read in full in the 2007 edition and in extracts of later ones. A seller may proceed under section 47.59 instead."),
 "MS": ("Code 63-19-43", "https://dbcf.ms.gov/wp-content/uploads/2026/03/2026-Rate-Chart.pdf", A((2, 21), (4, 26.75), (None, 28.75)), "Read in the regulator's 2025 and 2026 rate charts."),
 "NC": ("General Statutes 25A-15(b) and (c)", "https://ncleg.gov/EnactedLegislation/Statutes/PDF/BySection/Chapter_25A/GS_25A-15.pdf", A((3, 21), (5, 26), (None, 30)), "Contracts from 1 October 2023. For one to three years subsection (c) says 20%, and allows the higher rate of subsection (b), 21% from $3,000 financed."),
 "NE": ("Revised Statutes 45-365(1)(a)", "https://nebraskalegislature.gov/laws/statutes.php?statute=45-365", A((None, 18)), "Read in one copy. Filed loans run well above this figure, so another rule probably applies to many of them."),
 "OH": ("Revised Code 1317.061", "https://codes.ohio.gov/ohio-revised-code/section-1317.061", A((None, 25)), ""),
 "OK": ("Statutes title 14A, section 2-201(2)", "https://law.justia.com/codes/oklahoma/2019/title-14a/section-14a-2-201/", A((None, 21)), "The statute gives a tiered alternative, which matters for small amounts."),
 "PA": ("12 Pa.C.S. 6243(e)", "https://codes.findlaw.com/pa/title-12-pacsa-commerce-and-trade/pa-csa-sect-12-6243/", A((2, 18), (None, 21)), ""),
 "TX": ("Finance Code 348.104 and 348.105", "https://occc.texas.gov/motor-vehicle-sales-finance-mvsf/rate-charts", [{"max_age": 2, "apr": 18}, {"max_age": 4, "add_on": 12.5}, {"max_age": None, "add_on": 15}], "Up to two years the 18% alternative rate of section 348.105 is higher than the add-on. Other Texas ceilings were not read."),
}


def apr(add_on, n):
    pay = (100 + add_on * n / 12) / n; lo, hi = 0.0, 0.2
    for _ in range(80):
        m = (lo + hi) / 2
        if sum(pay / (1 + m) ** k for k in range(1, n + 1)) > 100: lo = m
        else: hi = m
    return round(lo * 1200, 2)


def rate(c, n): return c["apr"] if "apr" in c else apr(c["add_on"], n)
def ages(cl, i): lo = 0 if i == 0 else cl[i - 1]["max_age"] + 1; hi = cl[i]["max_age"]; return "any age" if lo == 0 and hi is None else f"{lo} years and older" if hi is None else f"{lo} years" if lo == hi else f"up to {hi} years" if lo == 0 else f"{lo} to {hi} years"


def data():
    line = json.load(open(os.path.join(ROOT, "data", "auto-state-ceilings.json"), encoding="utf-8"))["states"]
    return {"id": "frc:data:car-loan-ceilings", "read_on": "2026-12-23", "what_this_is": "Ceilings on the finance charge of a dealer-arranged used-car loan, as read in state statutes. Not legal advice and not all the law that can apply: banks may lend under their home state's law, statutes offer alternatives, and texts change.",
            "age_rule": "year of the sale minus the model year", "add_on_rule": "add_on is dollars per $100 of the amount financed per year of the term; its annual percentage rate depends on the term",
            "states": {k: {"name": NAMES[k], "citation": c, "source": u, "classes": [{**x, "ages": ages(cl, i), **({"apr_at_60_months": apr(x["add_on"], 60), "apr_at_72_months": apr(x["add_on"], 72)} if "add_on" in x else {})} for i, x in enumerate(cl)], "limits": l,
                           "highest_recurring_rate_in_filed_loans": line[k]["upper_line"] if k in line else None} for k, (c, u, cl, l) in sorted(R.items())}}


def page(d):
    e = html.escape; S = d["states"]; rows = ""
    for k, s in sorted(S.items(), key=lambda x: x[1]["name"]):
        cl = "".join("<div><b>no fixed ceiling</b></div>" if c.get("apr", 0) is None else f"<div>{e(c['ages'])}: <b>{c['apr']:g}%</b></div>" if "apr" in c else f"<div>{e(c['ages'])}: <b>{c['apr_at_60_months']:.2f}%</b> over 60 months, {c['apr_at_72_months']:.2f}% over 72 <span class='small'>(${c['add_on']:g} per $100 a year)</span></div>" for c in s["classes"])
        rows += f'<tr id="{k.lower()}"><td>{e(s["name"])}</td><td>{cl}<div class="small">{e(s["limits"])}</div></td><td><a href="{e(s["source"])}">{e(s["citation"])}</a></td></tr>'
    opts = "".join(f'<option value="{k}">{e(s["name"])}</option>' for k, s in sorted(S.items(), key=lambda x: x[1]["name"])); J = json.dumps({k: {"n": s["name"], "c": s["classes"], "l": s["limits"], "s": s["citation"]} for k, s in S.items()}, separators=(",", ":")).replace("<", "\\u003c")
    title = "Maximum car loan interest rate by state and age of car"; desc = f"The highest finance charge a dealer-arranged used-car loan may carry, for {len(S)} states, as read in their statutes, by age of the car. In {sum(len(s['classes']) > 1 for s in S.values())} of them it changes with the model year, and the class can change on 1 January."
    nc = S["NC"]["classes"]; Q = json.load(open(os.path.join(ROOT, "data", "ceilings-asked.json"), encoding="utf-8")); QX = Q["expectations"]; rt = sorted({x["right"] for x in Q["models"]})
    ask = (f'<h2>What language models answer from memory</h2><p>On 23 December 2026 three language models were asked {Q["questions"]} questions of this kind, each naming a state, a model year and a sale in December 2026. They had no search and no source. ' + (f'Each was right on {rt[0]} of {Q["questions"]}' if len(rt) == 1 else "They were right on " + ", ".join(str(x["right"]) for x in Q["models"]) + f' of {Q["questions"]}') + '. Every one of them gave the same rate for cars of different ages in at least one state where the statute sets different rates.</p>'
           f'<p class="small">Models: {e(", ".join(x["model"] for x in Q["models"]))}; one maker, one attempt each. The replies often said the figure should be checked. This says nothing about answers given with search. Written down before asking: none would be right on more than 12 ({"held" if QX["A1_none_above_12"]["held"] else "did not hold"}). <a href="https://github.com/financeratecalc/financeratecalc.github.io/tree/main/provenance/ceilings-asked">Questions, every reply and the definition</a>.</p>')
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://financeratecalc.com/{FILE}">
<style>
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#0e1b2c;background:#eef1f6;line-height:1.5}}
header{{background:#0e1b2c;padding:14px 18px}}header a{{color:#fff;text-decoration:none;font-weight:700}}main{{max-width:900px;margin:0 auto;padding:18px}}h1{{font-size:28px;line-height:1.2}}h2{{font-size:19px;margin:26px 0 6px}}p,li{{max-width:70ch}}
.card{{background:#fff;border-radius:12px;padding:16px}}label{{display:inline-block;margin:0 14px 10px 0;font-size:14px}}select{{display:block;font:inherit;padding:8px;border:1px solid #9aa4b2;border-radius:8px;background:#fff;min-width:130px}}#a{{font-size:20px;font-weight:600;margin:6px 0}}
.scroll{{overflow-x:auto}}table{{border-collapse:collapse;font-size:14px}}th,td{{padding:9px 16px 9px 0;border-bottom:1px solid #cfd6e0;text-align:left;vertical-align:top}}.small{{font-size:12.5px;color:#5b6676}}a{{color:#1d4f9c}}
</style></head><body><header><a href="/">FinanceRateCalc</a></header>
<main><h1>{e(title)}</h1>
<p>Many states cap the interest on a car loan arranged by a dealer, and some set the cap by the age of the car: the year of the sale minus the model year. In North Carolina a dealer-arranged loan may carry up to {nc[0]["apr"]:g}% on a car up to three years old, {nc[1]["apr"]:g}% at four or five and {nc[2]["apr"]:g}% from six. This page gives the figure for {len(S)} states, each read in the statute it links to.</p>
<div class="card"><label>State<select id="s">{opts}</select></label><label>Model year<select id="m"></select></label><label>Year of sale<select id="y"><option>2026</option><option>2027</option></select></label><label>Months<select id="n"><option>36</option><option>48</option><option selected>60</option><option>72</option><option>84</option></select></label>
<div id="a" aria-live="polite"></div><p class="small" id="b" style="margin:0"></p></div>
<p class="small">Worked out in your browser; nothing is sent.</p>
<h2>Every state read so far</h2><div class="scroll"><table><tr><th>State</th><th>Ceiling by age of a used car</th><th>Statute</th></tr>{rows}</table></div>
<h2>Is this the most I can be charged?</h2>
<p>Not always. A bank may lend under the law of its home state, some statutes offer an alternative, and a loan you take directly from a bank or credit union can follow other rules. In the loan files lenders submit to the SEC, some loans sit above these figures in most states. If a dealer's contract shows a higher rate than the one here, the state's financial regulator can say which rule applies.</p>
<h2>Do the loans follow these lines?</h2>
<p>In several states they do, closely. Where a state moves the line at an age, the loans jump at that age: <a href="/car-loan-age-line.html">four states and four statutes</a>. When North Carolina changed its ages in 2023, <a href="/car-loan-law-moved.html">the jump moved with them</a>. Which model years change class next: <a href="/car-loan-ceiling-1-january-2027.html">1 January 2027, state by state</a>. Where rates stop in 39 states, read from the files: <a href="/car-loan-rates-where-they-stop-by-state.html">state by state</a>. New York has no ceiling, and a bill that would have set one did not pass: <a href="/new-york-car-loan-cap.html">how many loans are above it</a>. Try a ceiling of your own on any state: <a href="/car-loan-rate-cap-rehearsal.html">rehearse a rate cap</a>. What a border is worth: <a href="/car-loan-price-of-a-state-line.html">the same loan in two neighboring states</a>.</p>
{ask}
<h2>What this page cannot tell you</h2><ul><li>The law of the states not listed. They were not read, and their absence does not mean there is no cap.</li><li>Whether a given contract is lawful. This is a reading of statutes on {d["read_on"]}, not legal advice.</li><li>What you will be offered.</li></ul>
<p class="small">Add-on charges are converted to an annual percentage rate for equal monthly payments. Data: <a href="/data/car-loan-ceilings.json">car-loan-ceilings.json</a>. This page loads no analytics. Data CC BY 4.0. No lender funds this work.</p>
<script>
var D={J};var $=function(i){{return document.getElementById(i)}};
for(var y=2027;y>=2008;y--){{var o=document.createElement("option");o.textContent=y;if(y==2022)o.selected=true;$("m").appendChild(o)}}$("s").value="NC";
function apr(a,n){{var p=(100+a*n/12)/n,l=0,h=.2;for(var i=0;i<80;i++){{var m=(l+h)/2,v=0;for(var k=1;k<=n;k++)v+=p/Math.pow(1+m,k);if(v>100)l=m;else h=m}}return l*1200}}
function go(){{var s=D[$("s").value],age=$("y").value-$("m").value,n=+$("n").value;if(age<0){{$("a").textContent="That model year is later than the sale.";$("b").textContent="";return}}
var c=s.c.filter(function(x){{return x.max_age===null||age<=x.max_age}})[0],r="apr" in c?c.apr:apr(c.add_on,n);var free=$("s").value=="GA";if(r===null){{$("a").textContent=s.n+": no fixed ceiling";$("b").textContent=s.s+". "+s.l;return}}
$("a").textContent=s.n+", used car "+age+(age==1?" year":" years")+" old: "+(free?"no ceiling above $5,000 financed; below that, ":"up to ")+(Math.round(r*100)/100)+"% a year";$("b").textContent=s.s+". "+s.l}}
["s","m","y","n"].forEach(function(i){{$(i).addEventListener("change",go)}});go();
</script>
</main></body></html>
'''


if __name__ == "__main__":
    assert apr(15, 60) == 24.68 and apr(17, 72) == 26.81
    d = data(); j = json.dumps(d, indent=1, ensure_ascii=False) + "\n"; h = M.inject(page(d))
    if "--check" in sys.argv:
        ok = all(os.path.exists(p) and open(p, encoding="utf-8").read() == t for p, t in ((DATA, j), (OUT, h))); print("car loan ceilings:", "ok" if ok else "STALE"); sys.exit(0 if ok else 1)
    open(DATA, "w", encoding="utf-8").write(j); open(OUT, "w", encoding="utf-8").write(h); print("wrote", FILE, len(h), len(d["states"]), "states")
