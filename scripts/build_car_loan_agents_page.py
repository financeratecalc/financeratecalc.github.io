#!/usr/bin/env python3
"""car-loan-rate-check-for-agents.html: how a car-buying agent checks a quoted loan rate against filed loans.

Written for people who build agents that shop or negotiate for a car buyer. It documents what already exists and is free: the
where_car_loan_sits tool on the public MCP server and the JSON files behind it. Nothing here changes the server.
The worked example is computed by this script from data/auto-offer-distribution.json with the same bracket rule as the tool
(largest published percentile strictly below the value); no figure on the page is typed.
The page states what an agent may say with these figures and what it may not. It ranks no lender and offers no prediction.
--check compares the page with what this script would write.
"""
import html, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "car-loan-rate-check-for-agents.html")
EX = {"shelf": "Ally Auto Receivables", "nu": "used", "score": 690, "band": "660-719", "rate": 18.9}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def below_at_least(cell, value):
    lo = 0
    for p in sorted(map(int, cell["percentiles"])):
        if cell["percentiles"][str(p)] < value: lo = p
    return lo


def page():
    d = json.load(open(os.path.join(ROOT, "data", "auto-offer-distribution.json"), encoding="utf-8")); labels = json.load(open(os.path.join(ROOT, "data", "auto-shelf-labels.json"), encoding="utf-8"))["labels"]
    S = [s for s in d["shelves"] if s["shelf"] == EX["shelf"]][0]; key = f"{EX['nu']}|{EX['band']}"; ci = S["cells"][key]; ca = d["all_bureau_score_shelves"][key]
    m = re.search(r"(\d{4})-(\d{2})", d["window"]); since = f"{MONTHS[int(m.group(2)) - 1]} {m.group(1)}"; n = lambda v: f"{v:,}"; r = lambda v: f"{v:.2f}%"
    total = sum(v["n"] for k, v in d["all_bureau_score_shelves"].items() if k.endswith("|all scores")); issuers = len([s for s in d["shelves"] if s["score_reads_as_bureau"]])
    ex_json = json.dumps({"lender": "Ally", "new_or_used": EX["nu"], "rate_pct": EX["rate"], "credit_score": EX["score"]})
    ex_out = json.dumps({"subject": EX["shelf"], "score_band_used": EX["band"], "position": {
        "among_issuer": {"n": ci["n"], "below_at_least": below_at_least(ci, EX["rate"]), "p25": ci["percentiles"]["25"], "median": ci["percentiles"]["50"], "p75": ci["percentiles"]["75"]},
        "among_all": {"n": ca["n"], "below_at_least": below_at_least(ca, EX["rate"]), "p25": ca["percentiles"]["25"], "median": ca["percentiles"]["50"], "p75": ca["percentiles"]["75"]}}}, indent=1)
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}pre{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.14);border-radius:8px;padding:12px;overflow-x:auto;font-size:13px;line-height:1.45}code{font-size:.95em}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    title = "A rate check for car-buying agents: is the quoted loan rate high among filed loans?"
    desc = (f"For builders of agents that shop or negotiate for a car buyer: one free call places a quoted loan rate among {n(total)} loans filed with the SEC, in the buyer's credit score band and among the named lender's own loans. "
            "No key, no login, receipts with every answer, and plain rules for what an agent may say with the figures.")
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} | FinanceRateCalc</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="https://financeratecalc.com/car-loan-rate-check-for-agents.html">
{style}</head><body>{nav}
<main style="max-width:920px;margin:0 auto;padding:24px 18px">
<h1>A rate check for car-buying agents</h1>
<p>An agent that shops or negotiates for a car buyer can find a price. It has a harder time with the loan: the dealer says a rate, and there is nothing to hold it against except averages and advertised ranges. This is the missing reference. One call places the quoted rate among {n(total)} loans, written since {since}, that {issuers} issuers of auto loan securities filed with the SEC, inside the buyer's credit score band, and among the loans the named lender itself filed.</p>
<p>It is free, needs no key and no login, and every answer names the SEC filings it was read from with their checksums.</p>
<h2>The call</h2>
<p>Remote MCP server (streamable HTTP, no auth): <code>https://frc-mcp.ziyetis.workers.dev</code>, tool <code>where_car_loan_sits</code>. Arguments:</p>
<pre>{html.escape(ex_json)}</pre>
<p><code>lender</code> is the finance company's name or part of it; leave it out to get the list of issuers. <code>credit_score</code> and <code>rate_pct</code> are optional but an answer about a quote needs both. Nothing about the buyer is stored.</p>
<h2>What comes back</h2>
<p>For the example above, the position fields of the answer (computed here from the same data file the tool reads):</p>
<pre>{html.escape(ex_out)}</pre>
<p>Read it this way: among the {n(ci["n"])} {EX["nu"]}-car loans {html.escape(labels.get(EX["shelf"], EX["shelf"]))} filed for borrowers scoring {EX["band"]}, at least {below_at_least(ci, EX["rate"])}% carried a rate below {r(EX["rate"])}; half were at or below {r(ci["percentiles"]["50"])}. Among all {n(ca["n"])} such loans from every issuer that reports a bureau score, at least {below_at_least(ca, EX["rate"])}% were below it; half were at or below {r(ca["percentiles"]["50"])}. The full answer also carries a ready sentence for each position, the filings read, the data file's sha256 and a list of what the figures do not establish.</p>
<h2>Without MCP</h2>
<ul><li><a href="/data/auto-offer-distribution.json">/data/auto-offer-distribution.json</a>: every cell (new or used, score band, percentiles 5 to 95) for all issuers together and for each issuer, with each filing read.</li>
<li><a href="/car-loan-rate-record.html">The monthly record</a>: one dated edition a month under <code>/data/auto-offer-record/YYYY-MM.json</code>, never rewritten, for an agent that needs a figure it can cite by date.</li>
<li><a href="/data/auto-outcomes-24m.json">/data/auto-outcomes-24m.json</a>: what became of 2024 loans over about two years, by rate quarter within groups of like loans.</li></ul>
<p>A position is a bracket between published percentiles: the largest published percentile whose rate is strictly below the quote. Do not interpolate.</p>
<h2>Reading a photographed car loan sheet</h2>
<p>A buyer may hand you a photograph of the <a href="/car-loan-sheet.html">car loan sheet</a> with offers written into its grid. The sheet carries everything needed to answer without a call: the loans it compares with (vehicle type, score band, term band, amount financed against value and their number), the rate a quarter, half and three quarters of them were at or below, and in small type the share of them at or below each rate from 5% to 95%. Place each written rate between the two nearest printed steps and say so as a bracket, for example "above about 60% and below about 65% of those loans". Compare the offers on the total of all payments, and name any add-ons written in the grid. If a row is empty or cannot be read, say which. The record line at the foot gives the date the files were read and the file to check.</p>
<h2>What an agent may say with this, and what it may not</h2>
<ul><li><b>May:</b> "Among the loans this lender filed for borrowers in this score band, at least N% carried a lower rate than the one quoted." State the count, the window and that the loans are the ones sold to investors.</li>
<li><b>May:</b> ask the dealer what rate the lender approved before anything the dealership added, and whether another approval is available.</li>
<li><b>May not:</b> say the quote is unfair, illegal or a markup. The files do not show the rate the lender approved, the buyer's income, the down payment or the car.</li>
<li><b>May not:</b> tell the buyer what rate they will get or whether they will be approved. A position among past loans is not an offer and not a forecast.</li>
<li><b>May not:</b> rank lenders or call one cheaper than another. Issuers lend to different borrowers; the answer has no ranking field for that reason.</li>
<li><b>Should:</b> pass on the <code>does_not_establish</code> list when the figures are shown to a person, and name the source.</li></ul>
<h2>Limits</h2>
<ul><li>Only loans sold into securities are in the files. Banks and credit unions that keep their loans are not.</li>
<li>Loans with a manufacturer-paid low rate are left out, so 0% promotions do not pull the figures down.</li>
<li>The lender on a quote is taken on the caller's word. A dealer can place one loan with several lenders.</li>
<li>The data is read again once a month. Each answer says which filings it used.</li></ul>
<h2>Terms</h2>
<p>Data CC BY 4.0: use it in a free or paid agent, with attribution to FinanceRateCalc and a link. No lender funds this work, and nothing a lender or an agent vendor pays for can change a published figure. If you build this into a product, write to press@financeratecalc.com: products that use the record are listed publicly, and a builder who needs a guaranteed response time or a different cut of the files can ask for one.</p>
<p class="small">The same check for a person, with a letter for the dealer's finance office: <a href="/car-loan-letter.html">is the rate on my car loan quote high?</a> The server and all its tools: <a href="/mcp-server.html">MCP server</a>. How the files are read: <a href="/auto-loan-rates-by-credit-score.html">car loan rates by credit score</a>.</p>
</main></body></html>
'''


import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import car_loan_meta as M

def main():
    h = M.inject(page())
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h
        print("car loan agents page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__":
    main()
