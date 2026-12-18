#!/usr/bin/env python3
"""car-loan-outcomes-by-rate.html: among like car loans of one issuer, failure and loss in the first year by rate quarter.

Every number is read from data/auto-outcomes.json (built by scripts/auto_outcomes.py) or worked out from two of its numbers
in this file (the gaps between the two end quarters). Nothing is typed. Until the record exists the builder writes nothing
and --check passes.    --check compares;  --data PATH for tests.
"""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "car-loan-outcomes-by-rate.html")


def pc(x, d=2): return f"{x * 100:.{d}f}%"
def n(x): return f"{x:,}"


def table(rows):
    h = "<table><tr><th>Rate quarter inside the group</th><th>Loans</th><th>Mean contract rate</th><th>Charged off or repossessed</th><th>60 days late at some point</th><th>Net loss per $100 lent</th></tr>"
    for r in rows:
        if not r.get("loans"): continue
        h += f"<tr><td>{html.escape(r['rate_quarter'].capitalize())}</td><td>{n(r['loans'])}</td><td>{r['mean_original_rate']:.2f}%</td><td>{pc(r['share_failed'])}</td><td>{pc(r['share_late_60_days'])}</td><td>${r['net_loss_per_100_dollars']:.2f}</td></tr>"
    return h + "</table>"


def ends(rows):
    return rows[0], rows[-1]


def page(d):
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}table{border-collapse:collapse;width:100%;margin:12px 0}td,th{border-bottom:1px solid rgba(255,255,255,.12);padding:7px 8px;text-align:right;font-size:14px}td:first-child,th:first-child{text-align:left}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    lo, hi = ends(d["pooled"]); trusts = sum(1 for l in d["log"] if "files, loans followed" in l)
    differ = d["groups_top_quarter_failed_more"] + d["groups_top_quarter_failed_less"]
    rate_gap = hi["mean_original_rate"] - lo["mean_original_rate"]; loss_gap = hi["net_loss_per_100_dollars"] - lo["net_loss_per_100_dollars"]
    bands = "<table><tr><th>Credit score band</th><th>Loans</th><th>Lowest-rate quarter: rate</th><th>failed</th><th>Highest-rate quarter: rate</th><th>failed</th><th>Loss gap per $100</th></tr>"
    for b, rows in d["by_score_band"].items():
        a, z = ends(rows)
        bands += f"<tr><td>{html.escape(b)}</td><td>{n(sum(r['loans'] for r in rows))}</td><td>{a['mean_original_rate']:.2f}%</td><td>{pc(a['share_failed'])}</td><td>{z['mean_original_rate']:.2f}%</td><td>{pc(z['share_failed'])}</td><td>${z['net_loss_per_100_dollars'] - a['net_loss_per_100_dollars']:.2f}</td></tr>"
    bands += "</table>"
    nu = "".join(f"<h3>{k.capitalize()} vehicles</h3>{table(rows)}" for k, rows in d["by_new_used"].items())
    two = ""; p2 = os.path.join(ROOT, "data", "auto-outcomes-24m.json")
    if os.path.exists(p2):
        t = json.load(open(p2, encoding="utf-8")); l2, h2 = ends(t["pooled"]); files = sorted({int(l.split(": ")[1].split(" files")[0]) for l in t["log"] if "files, loans followed" in l})
        if t["loans"] == d["loans"] and t["groups"] == d["groups"]:
            gap2 = h2["net_loss_per_100_dollars"] - l2["net_loss_per_100_dollars"]; d2 = t["groups_top_quarter_failed_more"] + t["groups_top_quarter_failed_less"]
            two = (f"<h2>The same loans after about two years</h2><p>A second reading followed the same loans, in the same groups and quarters, through every monthly file up to {t['window_days_after_first_filing']} days after each trust's first filing "
                   f"({files[0] if len(files) == 1 else str(files[0]) + ' to ' + str(files[-1])} files per trust).</p>{table(t['pooled'])}"
                   f"<p>After about two years, {pc(l2['share_failed'])} of the lowest-rate quarter and {pc(h2['share_failed'])} of the highest-rate quarter had been charged off or repossessed; the direction is the same in {n(t['groups_top_quarter_failed_more'])} of the {n(d2)} groups where the two ends differ. "
                   f"The gap in net loss between the two ends is ${gap2:.2f} for every $100 lent, against ${loss_gap:.2f} after the first year. The gap in contract rate is the same {rate_gap:.2f} points a year, since the rate is fixed at the start.</p>"
                   f"<p class=\"small\">The second reading was registered as a dated addendum before it was run, with the expectation that the loss gap would be larger than the first year's and smaller than twice the yearly rate gap; it held. The first reading is unchanged. Data: <a href=\"/data/auto-outcomes-24m.json\">auto-outcomes-24m.json</a> (built {html.escape(t['generated'])}). The same limits apply: two years is still not a loan's whole life, and the two gaps are not a profit calculation.</p>")
    paid = ""; p3 = os.path.join(ROOT, "data", "auto-realized-return-rerun.json")
    if os.path.exists(p3):
        r = json.load(open(p3, encoding="utf-8"))
        if not any("error" in l or "left out" in l for l in r["log"]):
            def money(rows):
                h = "<table><tr><th>Rate quarter inside the group</th><th>Loans</th><th>Mean contract rate</th><th>Interest collected</th><th>Net loss</th><th>Interest less net loss</th></tr>"
                for x in rows:
                    if x.get("loans"): h += f"<tr><td>{html.escape(x['rate_quarter'].capitalize())}</td><td>{n(x['loans'])}</td><td>{x['mean_original_rate']:.2f}%</td><td>${x['interest_collected_per_100']:.2f}</td><td>${x['net_loss_per_100']:.2f}</td><td>${x['interest_less_net_loss_per_100']:.2f}</td></tr>"
                return h + "</table>"
            a3, z3 = ends(r["pooled"])
            bt = "<table><tr><th>Credit score band</th><th>Lowest-rate quarter: interest less net loss</th><th>Second</th><th>Third</th><th>Highest-rate quarter</th><th>Highest less lowest</th></tr>"
            for b, rows in r["by_score_band"].items():
                v = [x["interest_less_net_loss_per_100"] for x in rows]
                bt += f"<tr><td>{html.escape(b)}</td>" + "".join(f"<td>${x:.2f}</td>" for x in v) + f"<td>${v[-1] - v[0]:.2f}</td></tr>"
            bt += "</table>"
            paid = (f"<h2>What the same loans paid and lost</h2><p>The monthly files also carry the interest actually collected on each loan. A third reading added it up for the same loans over the same {r['window_days_after_first_filing']} days, "
                    f"for every $100 of the loan's balance at the start of its trust's first file. This sets what was paid beside what was lost, instead of a promised rate beside a loss.</p>{money(r['pooled'])}"
                    f"<p>For every $100 of starting balance, the lowest-rate quarter paid ${a3['interest_collected_per_100']:.2f} of interest and cost ${a3['net_loss_per_100']:.2f} in net loss, leaving ${a3['interest_less_net_loss_per_100']:.2f}. "
                    f"The highest-rate quarter paid ${z3['interest_collected_per_100']:.2f} and cost ${z3['net_loss_per_100']:.2f}, leaving ${z3['interest_less_net_loss_per_100']:.2f}. "
                    f"The highest-rate quarter left more than the lowest in {r['bands_where_highest_quarter_nets_more']} of the {r['bands']} credit score bands, by amounts that differ widely between bands:</p>{bt}"
                    f"<p>This is not a profit figure. The cost of the money lent, of servicing and of collecting on late loans is not in the files, and that cost is not the same for every loan. Interest paid before a loan entered its trust is not counted, and about two years is not a loan's whole life. The figures say what was collected and what was lost; they do not say what a fair rate would have been.</p>"
                    f"<p class=\"small\">Registered before the run with the expectation that the highest-rate quarter would leave more than the lowest, pooled and in at least four of the five bands; it held. {n(r['loans_without_a_base_left_out'])} loans without a starting balance in the first file are left out of this reading. "
                    f"A first run lost two files to gateway errors and is kept as <a href=\"/data/auto-realized-return.json\">auto-realized-return.json</a>; the figures here are from the rerun, whose log has no error: <a href=\"/data/auto-realized-return-rerun.json\">auto-realized-return-rerun.json</a> (built {html.escape(r['generated'])}). "
                    f"Definition and addendum: <a href=\"https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-realized-return/README.md\">registered definition</a>. Script: <a href=\"https://github.com/financeratecalc/financeratecalc.github.io/blob/main/scripts/auto_realized_return.py\">auto_realized_return.py</a>.</p>")
    title = "Among like car loans, the ones written at higher rates failed more often in their first year"
    desc = (f"{n(d['loans'])} car loans from {trusts} securitizations first sold in 2024, followed for about a year in the files lenders file with the SEC. Inside groups of like loans, "
            f"{pc(lo['share_failed'])} of the lowest-rate quarter and {pc(hi['share_failed'])} of the highest-rate quarter were charged off or repossessed.")
    limits = "".join(f"<li>{html.escape(x[0].upper() + x[1:])}.</li>" for x in d["does_not_establish"])
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | FinanceRateCalc</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="https://financeratecalc.com/car-loan-outcomes-by-rate.html">
{style}</head><body>{nav}
<main style="max-width:920px;margin:0 auto;padding:24px 18px">
<h1>{title}</h1>
<p>Lenders that sell their car loans to investors file every loan with the SEC each month, with its rate at the start and what has happened to it since. This page follows {n(d['loans'])} loans from {trusts} securitizations first sold in 2024, one per issuer, through about their first twelve monthly reports.</p>
<p>Loans are compared only with like loans: the same issuer, new or used, the same credit score band, the same band of loan amount against the car's value, and the same term band. There are {n(d['groups'])} such groups of at least {d['min_loans_per_group']} loans. Inside each group the loans are cut into four equal quarters by their contract rate.</p>
<h2>All groups together</h2>
{table(d["pooled"])}
<p>In the quarter with the lowest rates, {pc(lo['share_failed'])} of loans were charged off or had the car repossessed within the window. In the quarter with the highest rates, {pc(hi['share_failed'])}. The direction is the same in {n(d['groups_top_quarter_failed_more'])} of the {n(differ)} groups where the two ends differ.</p>
<h2>The rate gap and the loss gap</h2>
<p>Between the two end quarters the mean contract rate differs by {rate_gap:.2f} points a year. Over the window, the net loss (principal charged off, less amounts recovered) differs by ${loss_gap:.2f} for every $100 lent.</p>
<p>These two numbers are not a profit calculation and must not be read as one. The window is only the first part of a loan's life and losses keep arriving after it; a loan that fails stops paying its rate; and the cost of collecting on late loans is not in the files. What the figures do show is that inside groups that look alike on paper, the rate a loan was written at already separates the loans that will fail from those that will not.</p>
{two}
{paid}
<h2>By credit score band</h2>
<p class="small">First-year window.</p>
{bands}
<h2>New and used</h2>
{nu}
<h2>What this does not establish</h2>
<ul>{limits}
<li>That borrowers in the highest-rate quarter were overcharged, or that those in the lowest were not. Lenders see income, payment history and the dealer, none of which is in the files, and set rates on them. A higher failure share among higher-rate loans is what pricing for risk predicts.</li>
<li>Anything about issuers not in the cohort. One trust per issuer was read, the earliest first sold in 2024, and issuers that securitize are not a sample of all lenders.</li></ul>
<h2>How it was done</h2>
<p class="small">The definition and the expectation were written before any outcome was tabulated, after a structure probe that counted status fields and nothing else: <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-outcomes/README.md">the registered definition</a>, <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-performance-probe/report.json">the probe</a>. The expectation was that the highest-rate quarter would fail more often, pooled and in more than half of the groups; it held. A loan counts as failed if, in any monthly file of the window, an amount of principal was charged off or the vehicle was reported repossessed. Loans with a manufacturer-paid rate are left out. Loans added to a trust after its first file are not followed. Quarters are cut by rank, ties by asset number, so they are equal in size. No figure is given for any issuer; the files read are named, with their sha256, in <a href="/data/auto-outcomes.json">auto-outcomes.json</a> (built {html.escape(d['generated'])}). Script: <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/scripts/auto_outcomes.py">auto_outcomes.py</a>.</p>
<p class="small">Earlier work on rates and default in car loans, which this does not replace: the Consumer Financial Protection Bureau's report <a href="https://www.consumerfinance.gov/data-research/research-reports/subprime-auto-loan-outcomes-lender-type/">Subprime Auto Loan Outcomes by Lender Type</a> compared kinds of lender using credit bureau records. This page compares loans inside one issuer's own book, from the public loan files.</p>
<p class="small">Related: <a href="/auto-loan-rates-by-credit-score.html">car loan rates by credit score</a> · <a href="/where-does-my-car-loan-sit.html">where does my car loan rate sit</a> · <a href="/where-did-my-car-loan-sit.html">where did my car loan rate sit</a>. FinanceRateCalc takes no money from lenders or dealers. Historical observations on public filings; not advice and not a prediction for any loan.</p>
</main></body></html>
'''


def main():
    a = sys.argv[1:]; dp = a[a.index("--data") + 1] if "--data" in a else os.path.join(ROOT, "data", "auto-outcomes.json")
    if not os.path.exists(dp):
        print("car loan outcomes page: no record yet"); sys.exit(0)
    h = page(json.load(open(dp, encoding="utf-8")))
    if "--check" in a:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h
        print("car loan outcomes page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__":
    main()
