#!/usr/bin/env python3
"""car-loan-rates-by-amount-financed.html: the middle car loan rate by how much of the car's value was financed.

Built from data/auto-offer-twins.json (registered finer cut of the offer distribution): for new and used cars and each term
band, a table of credit score band by amount financed against the car's value, each cell the rate half of the loans were at or
below, with the count. The opening is generated: for used cars at the term band holding the most loans, the gap between the lowest and the highest
value band in every score band that has both, smallest and largest named.
The page says what the tables are (what filed loans carried) and that they do not show what a larger down payment would do
for any one borrower: borrowers who finance less differ in ways the files do not show. No figure for a lender.
--check compares the page with what this script would write.
"""
import html, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "car-loan-rates-by-amount-financed.html")
BANDS = ["720 and over", "660-719", "620-659", "580-619", "under 580"]; LTV = ["up to 90", "90-110", "110-130", "over 130"]; TERMS = ["61-72", "73 and over", "up to 60"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
LNAME = {"up to 90": "up to 90%", "90-110": "90 to 110%", "110-130": "110 to 130%", "over 130": "over 130%"}; TNAME = {"61-72": "61 to 72 months", "73 and over": "73 months or more", "up to 60": "up to 60 months"}


def page():
    d = json.load(open(os.path.join(ROOT, "data", "auto-offer-twins.json"), encoding="utf-8")); C = d["term_ltv"]; n = lambda v: f"{v:,}"; r = lambda v: f"{v:.2f}%"
    m = re.search(r"(\d{4})-(\d{2})", d["window"]); since = f"{MONTHS[int(m.group(2)) - 1]} {m.group(1)}"
    # the opening: for used cars at the term band holding the most loans, the gap between the lowest and highest value bands in every score band that has both
    t0 = max(TERMS, key=lambda t: sum(v["n"] for k, v in C.items() if k.startswith("used|") and k.split("|")[2] == t))
    gaps = [(C[f"used|{b}|{t0}|over 130"]["percentiles"]["50"] - C[f"used|{b}|{t0}|up to 90"]["percentiles"]["50"], b) for b in BANDS if f"used|{b}|{t0}|up to 90" in C and f"used|{b}|{t0}|over 130" in C]
    higher = sum(1 for g, _ in gaps if g > 0); gmin = min(gaps); gmax = max(gaps); lo = C[f"used|{gmax[1]}|{t0}|up to 90"]; hi = C[f"used|{gmax[1]}|{t0}|over 130"]
    bn = lambda b: b.replace("-", " to ")

    def table(nu, t):
        rows = ""
        for b in BANDS:
            cells = [C.get(f"{nu}|{b}|{t}|{l}") for l in LTV]
            if not any(cells): continue
            rows += f"<tr><td>{html.escape(b)}</td>" + "".join(f"<td>{r(c['percentiles']['50'])}<br><span class=small>{n(c['n'])} loans</span></td>" if c else "<td class=small>fewer than 300</td>" for c in cells) + "</tr>"
        return (f"<h3>{nu.capitalize()} cars, {TNAME[t]}</h3><table><tr><th>Credit score</th>" + "".join(f"<th>Financed {LNAME[l]} of value</th>" for l in LTV) + f"</tr>{rows}</table>") if rows else ""
    tables = "".join(table(nu, t) for nu in ("used", "new") for t in TERMS)
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:12.5px;color:#a5a094}table{border-collapse:collapse;width:100%;margin:8px 0 20px}th,td{padding:7px 8px;border-bottom:1px solid rgba(255,255,255,.14);text-align:right;vertical-align:top}th:first-child,td:first-child{text-align:left}h3{margin:18px 0 4px}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    title = "Car loan rates by how much of the car's value is financed, at the same credit score"
    desc = (f"At the same credit score and term, car loans for more than the car is worth carried far higher rates than loans for less. Tables of the middle rate by credit score band and amount financed against value, from {n(d['loans'])} loans filed with the SEC. "
            "What filed loans carried, not what a larger down payment would do for one borrower.")
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} | FinanceRateCalc</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="https://financeratecalc.com/car-loan-rates-by-amount-financed.html">
{style}</head><body>{nav}
<main style="max-width:960px;margin:0 auto;padding:24px 18px">
<h1>Car loan rates by how much of the car's value is financed</h1>
<p>Credit score is the figure everyone quotes for a car loan rate. The loan files lenders give the SEC show a second one that goes with large differences in rate: how much is financed against what the car is worth. Among used-car loans written since {since} with a term of {TNAME[t0]}, the middle rate on loans financed at over 130% of the car's value was higher than on loans financed at up to 90% of it in {higher} of the {len(gaps)} credit score bands: by {gmin[0]:.2f} points for scores {bn(gmin[1])}, and by as much as {gmax[0]:.2f} points for scores {bn(gmax[1])}, where half of the {n(lo["n"])} loans financed at up to 90% were written at or below {r(lo["percentiles"]["50"])} and half of the {n(hi["n"])} financed at over 130% at or below {r(hi["percentiles"]["50"])}.</p>
<p>A loan can exceed the car's value when taxes, fees, add-on products or the unpaid balance of a traded-in car are financed with it.</p>
<p>The tables give the rate half of the loans in each cell were at or below, and the number of loans. {n(d["loans"])} loans in all, from {d["files_handled"]} asset files; a cell is shown only with at least 300 loans.</p>
{tables}
<p>To compare one quote with loans matched this way: <a href="/car-loan-letter.html">is the rate on my car loan quote high?</a> How much of the difference between rates goes with score, term and amount financed together, and how much with nothing in the files: <a href="/what-explains-a-car-loan-rate.html">what explains a car loan rate</a>.</p>
<h2>What the tables do not tell you</h2>
<ul><li>What a larger down payment would do for you. Borrowers who finance less of a car's value differ from those who finance more in income, savings and what they are trading in, and none of that is in the files. The tables show what loans carried, not what a change would cause.</li>
<li>Whether any rate is fair. Income, the car itself and the dealer all move a rate.</li>
<li>Anything about lenders that keep their loans. Banks and credit unions that do not sell loans to investors are not in the files.</li>
<li>The value is the one the lender recorded for the car. A sticker price and a book value can differ from it.</li>
<li>Loans with a manufacturer-paid low rate are left out, so 0% promotions do not pull the figures down.</li></ul>
<p class="small">Source: asset-level files (form ABS-EE) filed with the SEC by issuers of auto loan securities, the same files as the <a href="/car-loan-rate-record.html">monthly rate record</a>. The cut by term and amount financed was <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-offer-twins/README.md">registered before it was read</a>, with the expectation that matching on term and amount financed narrows the spread of rates; it held in {d["term_ltv_cells_with_narrower_middle_half"]} of {d["term_ltv_cells"]} cells. Data: <a href="/data/auto-offer-twins.json">auto-offer-twins.json</a>, sha256 {d["sha256"][:12]}…, which names every filing read. Percentiles are nearest rank. Data CC BY 4.0. No lender funds this work.</p>
</main></body></html>
'''


import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import car_loan_meta as M

def main():
    h = M.inject(page())
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h
        print("car loan ltv page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__":
    main()
