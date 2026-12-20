#!/usr/bin/env python3
"""what-explains-a-car-loan-rate.html: how much of the difference between car loan rates goes with what the public files hold.

Built from data/auto-rate-explained.json (registered reading). For used and for new cars, the ladder of steps with the share of
the variance of the rate that remains after each and the standard deviation that remains. Every figure in the text is taken from
the file; the registered expectation and whether it held are printed. The page says what the remaining share is not: it is not
named, not a measure of unfairness, and the order of the steps decides what each step is credited with. No figure for a lender.
--check compares the page with what this script would write.
"""
import html, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "what-explains-a-car-loan-rate.html")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
LABEL = {"credit score, 20-point bins": "Credit score (20-point bins)", "term band": "+ length of the loan", "amount financed against value": "+ amount financed against the car's value", "issuer shelf": "+ which issuer filed the loan",
         "month written": "+ month the loan was written", "the car: age and value": "+ the car's age and value", "second signer": "+ a second signer or none", "state": "+ the borrower's state"}


def page():
    d = json.load(open(os.path.join(ROOT, "data", "auto-rate-explained.json"), encoding="utf-8")); n = lambda v: f"{v:,}"; pct = lambda v: f"{v * 100:.1f}%"
    m = re.search(r"(\d{4})-(\d{2})", d["window"]); since = f"{MONTHS[int(m.group(2)) - 1]} {m.group(1)}"
    U = d["used"]; st = {s["step"]: s for s in U["steps"]}; score = st["credit score, 20-point bins"]; last = U["steps"][-1]; before_state = st["second signer"]
    held = last["share_of_variance_remaining"] >= 0.25

    def table(nu):
        a = d[nu]; rows = ""
        for s in a["steps"]:
            if s["step"] == "new or used": continue
            rows += f"<tr><td>{html.escape(LABEL[s['step']])}</td><td>{pct(s['share_of_variance_remaining'])}</td><td>{s['standard_deviation_remaining_points']:.2f} points</td><td>{n(s['groups'])}</td><td>{pct(s['share_of_loans_in_groups_of_one'])}</td></tr>"
        return (f"<h3>{nu.capitalize()} cars: {n(a['loans'])} loans, rates spread {a['standard_deviation_points']:.2f} points around their average</h3>"
                f"<table><tr><th>Loans grouped by</th><th>Difference still left</th><th>Spread still left</th><th>Groups</th><th>Loans alone in their group</th></tr>{rows}</table>")
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:12.5px;color:#a5a094}table{border-collapse:collapse;width:100%;margin:8px 0 20px}th,td{padding:7px 8px;border-bottom:1px solid rgba(255,255,255,.14);text-align:right;vertical-align:top}th:first-child,td:first-child{text-align:left}h3{margin:18px 0 4px}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    title = "What explains a car loan rate, and what the public record cannot"
    desc = (f"Among {n(U['loans'])} used-car loans filed with the SEC, credit score alone goes with {pct(1 - score['share_of_variance_remaining'])} of the difference between rates. After score, term, amount financed, issuer, month, the car, a second signer and state, "
            f"{pct(last['share_of_variance_remaining'])} is still left: a spread of {last['standard_deviation_remaining_points']:.2f} points that nothing in the files accounts for.")
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} | FinanceRateCalc</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="https://financeratecalc.com/what-explains-a-car-loan-rate.html">
{style}</head><body>{nav}
<main style="max-width:960px;margin:0 auto;padding:24px 18px">
<h1>What explains a car loan rate, and what the public record cannot</h1>
<p>Two people can be handed different rates for a car loan. How much of that difference goes with things that can be looked up? The loan files lenders give the SEC allow a count. Among {n(U["loans"])} used-car loans written since {since}, rates were spread {U["standard_deviation_points"]:.2f} points around their average. Grouping the loans by credit score alone leaves {pct(score["share_of_variance_remaining"])} of that difference; score goes with the other {pct(1 - score["share_of_variance_remaining"])}.</p>
<p>Then the loans are grouped more and more finely: by the length of the loan, by how much was financed against the car's value, by which issuer filed the loan, by the month, by the car's age and value, by whether there was a second signer, and by state. After all of it, {pct(last["share_of_variance_remaining"])} of the difference is still there. Among loans alike in every one of those respects, rates are still spread {last["standard_deviation_remaining_points"]:.2f} points around their group's average. Before the last step, state, the figure is {pct(before_state["share_of_variance_remaining"])}; {pct(last["share_of_loans_in_groups_of_one"])} of the loans are alone in their group once state is added, so that last step rests on the loans that are not.</p>
{table("used")}
{table("new")}
<p>"Difference still left" is the share of the variance of the rate that remains inside the groups, counted so that small groups do not shrink it by arithmetic alone. "Spread still left" is the standard deviation inside the groups.</p>
<h2>What the part that is left is, and is not</h2>
<ul><li>It is not named by these files. Income, work history, the rest of the credit file, the dealer, the day and any bargaining are all inside it, and the files cannot tell them apart.</li>
<li>It is not a measure of unfairness. A lender can have sound reasons the files do not carry.</li>
<li>The order of the steps decides how much each step is credited with. Only the figure after the last step does not depend on the order.</li>
<li>It covers loans sold into securities. Banks and credit unions that keep their loans are not in the files.</li>
<li>Loans with a manufacturer-paid low rate are left out.</li></ul>
<p>What it does mean for one buyer: a rate cannot be judged from a credit score alone, and the part no table accounts for is the part worth asking about. To place one quote among loans matched on score, term and amount financed: <a href="/car-loan-letter.html">is the rate on my car loan quote high?</a> The largest single step after score: <a href="/car-loan-rates-by-amount-financed.html">rates by how much of the car's value is financed</a>. Which scores stand behind the loans on each make and model: <a href="/car-loan-credit-scores-by-make-and-model.html">credit scores by make and model</a>.</p>
<p class="small">Source: asset-level files (form ABS-EE) filed with the SEC by issuers of auto loan securities; {d["files_handled"]} of {d["files_in_definition"]} files read. The steps, their order and the measure were <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-rate-explained/README.md">registered before the reading was run</a>, with the expectation that at least a quarter of the difference would remain for used cars after the last step. It {"held" if held else "did not hold"}: {pct(last["share_of_variance_remaining"])} remained. Data: <a href="/data/auto-rate-explained.json">auto-rate-explained.json</a>, sha256 {d["sha256"][:12]}…, which names every filing read. Data CC BY 4.0. No lender funds this work.</p>
</main></body></html>
'''


import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import car_loan_meta as M

def main():
    h = M.inject(page())
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h
        print("car loan explained page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__":
    main()
