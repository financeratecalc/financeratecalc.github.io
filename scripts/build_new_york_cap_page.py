#!/usr/bin/env python3
"""new-york-car-loan-cap.html from data/auto-ny-cap.json: New York's pending car loan cap under two readings. --check compares."""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE = "new-york-car-loan-cap.html"; OUT = os.path.join(ROOT, FILE)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import car_loan_meta as M, reading_receipts as RR
from build_car_loan_ceilings import apr
from build_car_loan_state_lines_page import NAMES
usd = lambda v: f"${v:,.0f}"


def bars(B):
    W, H0, L, R = 420, 56, 96, 52; H = H0 * len(B) + 6; X = lambda v: v * (W - L - R) / 100
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Share of New York loans above each ceiling, by credit score; the table below has the figures" style="width:100%;height:auto;font-family:system-ui,sans-serif">']
    for i, b in enumerate(B):
        y = i * H0 + 8; o.append(f'<text x="{L - 10}" y="{y + 26}" text-anchor="end" font-size="14" fill="#0e1b2c">{html.escape(b["band"])}</text>')
        for k, c, dy in (("share_above_16_pct", "#257de0", 0), ("share_above_add_on_reading_pct", "#f47230", 21)):
            w = max(X(b[k]), 1.5); o.append(f'<rect x="{L}" y="{y + dy}" width="{w:.1f}" height="17" rx="{min(4, w / 2):.1f}" fill="{c}"/><text x="{L + w + 7:.1f}" y="{y + dy + 13}" font-size="13" fill="#0e1b2c">{b[k]:.1f}%</text>')
    return "".join(o) + "</svg>"


def page():
    d = json.load(open(os.path.join(ROOT, "data", "auto-ny-cap.json"), encoding="utf-8")); e = html.escape; N = d["new_york"]; A = N["all"]; X = d["expectations"]; V = d["volume"]; hold = lambda k: "held" if X[k]["held"] else "did not hold"
    a60, a72 = apr(16, 60), apr(16, 72); s16, sad = A["share_above_16_pct"], A["share_above_add_on_reading_pct"]
    tb = "".join(f'<tr><td>{e(n)}</td><td>{x["loans"]:,}</td><td>{x["median_rate"]:.2f}%</td><td>{x["share_above_16_pct"]:.1f}%</td><td>{x["share_above_add_on_reading_pct"]:.1f}%</td><td>{usd(x["median_extra_interest_usd_of_loans_above_16"])}</td></tr>' for n, x in [("All", A), ("New cars", N["new"]), ("Used cars", N["used"])] + [("Score " + b["band"], b) for b in N["bands"]])
    vt = "".join(f'<tr><td>{NAMES[v["state"]]}{ {"before": ", before October 2023", "after": ", from October 2023"}.get(v["period"], "")}</td><td>{v["from_age"]} to {v["from_age"] + 1}</td><td>{v["loans_younger"]:,}</td><td>{v["loans_older"]:,}</td><td>{v["ratio_against_19_states"]:.2f}</td></tr>' for v in V)
    up = sum(v["ratio_against_19_states"] > 1 for v in V); lo = min(V, key=lambda v: v["ratio_against_19_states"]); hi = max(V, key=lambda v: v["ratio_against_19_states"])
    R25 = json.load(open(os.path.join(ROOT, "data", "auto-cap-rehearsal.json"), encoding="utf-8"))["states"]["NY"]; H = lambda i: sum(b["apr"][i] for g in R25.values() for b in g if len(b["apr"]) > i); n25 = sum(sum(b["apr"]) for g in R25.values() for b in g); at25, past25 = H(50), H(51); over25 = 100 * sum(sum(b["apr"][51:]) for g in R25.values() for b in g) / n25
    title = f"A New York bill to cap car loans at 16%: {s16:.0f}% of loans are above it, or {sad:.0f}%, depending on how one phrase is read"
    desc = f"Bill S5213/A8423 would have limited dealer-arranged car loans in New York to \"sixteen dollars per one hundred dollars per annum\". Of {A['loans']:,} filed loans since January 2025, {s16}% are above 16% a year; {sad}% are above the ceiling if the phrase is an add-on charge, as in Texas or Florida."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://financeratecalc.com/{FILE}">
<style>
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#0e1b2c;background:#eef1f6;line-height:1.5}}
header{{background:#0e1b2c;padding:14px 18px}}header a{{color:#fff;text-decoration:none;font-weight:700}}main{{max-width:900px;margin:0 auto;padding:18px}}h1{{font-size:28px;line-height:1.2}}h2{{font-size:19px;margin:26px 0 6px}}p,li{{max-width:70ch}}
.card{{background:#fff;border-radius:12px;padding:14px}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;font-size:14px}}th,td{{padding:7px 16px 7px 0;border-bottom:1px solid #cfd6e0;text-align:left;vertical-align:top}}.small{{font-size:12.5px;color:#5b6676}}a{{color:#1d4f9c}}.k{{display:inline-block;width:12px;height:12px;border-radius:3px;margin:0 6px 0 0;vertical-align:-1px}}
</style></head><body><header><a href="/">FinanceRateCalc</a></header>
<main><h1>{e(title)}</h1>
<p>New York sets no fixed ceiling on the interest of a car loan arranged by a dealer: the seller and the buyer may agree any rate. A bill of the 2025-2026 session, <a href="https://www.nysenate.gov/legislation/bills/2025/S5213">S5213</a> in the Senate and A8423 in the Assembly, would have replaced that with "a rate not to exceed sixteen dollars per one hundred dollars per annum". Its sponsor's memo describes this as 16% a year. The session ended with the bill in committee, so it would have to be introduced again in 2027. The same proposal has been introduced in every two-year session since 2019.</p>
<p>In some other states' car loan statutes, dollars per $100 per year is an add-on charge: it is taken on the whole original amount for every year of the term, although the balance falls every month. <a href="/car-loan-maximum-rate-by-state.html">Texas, Florida, Georgia and Kentucky</a> write their limits this way. Read like that, $16 works out to {a60:.1f}% a year over 60 months and {a72:.1f}% over 72.</p>
<div class="card" style="max-width:620px"><p style="margin:0 0 8px"><span class="k" style="background:#257de0"></span>above 16% a year &nbsp; <span class="k" style="background:#f47230"></span>above $16 per $100 a year as an add-on</p>{bars(N["bands"])}<p class="small">Share of New York loans above each ceiling, by the borrower's credit score.</p></div>
<h2>Why the phrase is open to two readings</h2>
<p>The bill changed only the first subdivision of <a href="https://www.nysenate.gov/legislation/laws/PEP/303">section 303</a> of the Personal Property Law. That subdivision computes the charge on the cash price less the down payment, plus official fees. The second applies it to equal monthly instalments over one year, and proportionately for longer or shorter contracts. Neither, as read here, mentions a declining balance or an annual percentage rate. Kentucky's statute, as it stood in 2011, limited the charge in dollars per $100, had the same one-year and "proportionately" structure, and called the method add-on (<a href="https://law.justia.com/codes/kentucky/2011/190-00/190-110/190-110.pdf">KRS 190.110</a>). The sponsor's memo points to 16%; the structure of the section resembles the add-on states. Which one a court or the regulator would adopt is not something this page can say. If the proposal returns, a sentence naming the annual percentage rate would settle it.</p>
<h2>The figures</h2>
<div class="scroll"><table><tr><th>New York loans</th><th>Loans</th><th>Median rate</th><th>Above 16% a year</th><th>Above the add-on reading</th><th>Interest beyond 16%, median of loans above it</th></tr>{tb}</table></div>
<p>For a loan above 16%, the interest beyond what 16% would cost has a median of {usd(A["median_extra_interest_usd_of_loans_above_16"])} over the full term. That assumes every payment is made on schedule; many loans end early, so it is an upper guide and not a saving anyone would be sure of.</p>
<h2>The loans already stop at 25%</h2>
<p>Seen after the run and not predicted: {at25:,} of the {n25:,} loans carry a rate above 24.5% and up to 25%, and {past25} are in the next half point. Only {over25:.1f}% are above 25%. That is New York's <a href="https://nysenate.gov/legislation/laws/PEN/190.40">criminal usury</a> line for loans, although New York courts have treated dealer contracts as sales <a href="https://www.nycourts.gov/reporter/3dseries/2017/2017_50492.htm">whose rate is whatever the parties agree</a>. The files show where the rates stop, not why. It also means that a ceiling of about 26%, the add-on reading, would lie above where nearly all of these loans already end.</p>
<h2>Do loans thin out under a ceiling?</h2>
<p>The usual objection to a cap is that lenders stop lending. States whose ceiling rises with the age of the car allow a look at it: if the lower ceiling keeps loans out, there should be relatively more loans just past the age where it rises. The table compares loans on the older cars with loans on the younger ones, against the same ratio in 19 other states. Above 1 means more loans than expected once the ceiling is higher.</p>
<div class="scroll"><table><tr><th>State</th><th>Age where the ceiling rises</th><th>Loans, younger</th><th>Loans, older</th><th>Ratio against 19 states</th></tr>{vt}</table></div>
<p>The answer is mixed. {up} of {len(V)} are above 1, from {lo["ratio_against_19_states"]:.2f} in {NAMES[lo["state"]]} to {hi["ratio_against_19_states"]:.2f} in {NAMES[hi["state"]]} after its 2023 change. Every ceiling in this table is about 18% or higher, so it does not show what a 16% limit would do. It covers borrowers scoring 500 to 539 and only loans sold into securities; a missing loan may have been made by someone else, on another car, or not at all.</p>
<p>Another state or another ceiling: <a href="/car-loan-rate-cap-rehearsal.html">rehearse a rate cap</a>.</p>
<h2>What was written down first</h2>
<ul><li>At least 85% of loans to scores under 600 are above 16%: {hold("N1_low_scores")} ({X["N1_low_scores"]["share_pct"]}%).</li>
<li>At scores of 720 and over, at most 10% are: {hold("N2_high_scores")} ({X["N2_high_scores"]["share_pct"]}%).</li>
<li>Under the add-on reading, at most 15% of all loans are above the ceiling: {hold("N3_add_on_reading")} ({X["N3_add_on_reading"]["share_pct"]}%).</li>
<li>The loan count ratio is at least 1.25 in Pennsylvania and between 0.80 and 1.20 in at least five of the other eight rows: {hold("N4_volume")} ({X["N4_volume"]["pennsylvania"]:.2f}, and {X["N4_volume"]["others_between_0_8_and_1_2"]} of eight).</li></ul>
<h2>What this page cannot tell you</h2><ul><li>How the text would be interpreted, or whether it will be introduced again. The last action listed for it is a referral to committee in each chamber on 7 January 2026. This is a reading of a text, not legal advice.</li>
<li>Which of these loans it would reach. The files do not separate contracts under section 303 from loans made by banks under other law.</li>
<li>All car loans in New York. These are loans that were sold into securities by lenders who file with the SEC; credit unions and small dealers are mostly absent.</li>
<li>Whether a cap is a good idea.</li></ul>
<p class="small">Source: {d["trusts_read"]} auto loan pools' asset-level files (form ABS-EE) filed with the SEC; loans to New York borrowers from January 2025, new and used cars, loans with a manufacturer's subsidized rate left out. <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-ny-cap/README.md">Definition registered before the run, and result</a>. Data: <a href="/data/auto-ny-cap.json">auto-ny-cap.json</a>. This page loads no analytics. Data CC BY 4.0. No lender funds this work.</p>
</main></body></html>
'''


if __name__ == "__main__":
    h = RR.add(M.inject(page()), FILE)
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h; print("new york cap page:", "ok" if ok else "STALE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", FILE, len(h))
