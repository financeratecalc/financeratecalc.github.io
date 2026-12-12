#!/usr/bin/env python3
"""car-loan-rates-history.html: car loan rates by credit score, month by month since 2016, from SEC loan-level files.

Every number is read from data/auto-rate-series.json (built by scripts/auto_rate_series.py). The chart is drawn here as
static SVG. Until the record exists the builder writes nothing and --check passes.   --check compares;  --data PATH for tests.
"""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "car-loan-rates-history.html")
BANDS = ["720 and over", "660-719", "620-659", "580-619", "under 580"]
COLORS = {"720 and over": "#5BA4E6", "660-719": "#6CC48A", "620-659": "#E8C14A", "580-619": "#E8894A", "under 580": "#D9606B"}


def firm(months):
    return {m: c for m, c in months.items() if not c["provisional"]}


def year_median(months, year):
    v = sorted(c["percentiles"]["50"] for m, c in months.items() if m.startswith(str(year)) and not c["provisional"])
    return v[len(v) // 2] if len(v) >= 6 else None


def chart(series, nu, w=600, h=400):
    keys = [f"{nu}|{b}" for b in BANDS if f"{nu}|{b}" in series]
    months = sorted({m for k in keys for m in series[k]})
    if len(months) < 12: return ""
    vals = [c["percentiles"]["50"] for k in keys for c in series[k].values()]
    lo, hi = 0, max(5, int(max(vals) / 5 + 1) * 5); L, R, T, B = 52, 10, 14, 40
    X = lambda m: L + (months.index(m)) / (len(months) - 1) * (w - L - R); Y = lambda v: T + (hi - v) / (hi - lo) * (h - T - B)
    g = "".join(f'<line x1="{L}" x2="{w - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="rgba(255,255,255,.12)"/><text x="{L - 6}" y="{Y(v) + 4:.1f}" text-anchor="end" font-size="16" fill="#a5a094">{v}%</text>' for v in range(0, hi + 1, 5))
    g += "".join(f'<text x="{X(m):.1f}" y="{h - 12}" text-anchor="middle" font-size="16" fill="#a5a094">{m[:4]}</text>' for m in months if m.endswith("-01") and int(m[:4]) % 2 == 0)
    lines = ""
    for k in keys:
        b = k.split("|")[1]; pts = sorted(series[k].items())
        solid = " ".join(f"{X(m):.1f},{Y(c['percentiles']['50']):.1f}" for m, c in pts if not c["provisional"])
        prov = [(m, c) for m, c in pts if c["provisional"]]
        firm_pts = [(m, c) for m, c in pts if not c["provisional"]]
        dash = " ".join(f"{X(m):.1f},{Y(c['percentiles']['50']):.1f}" for m, c in (firm_pts[-1:] + prov)) if prov else ""
        lines += f'<polyline fill="none" stroke="{COLORS[b]}" stroke-width="2.5" points="{solid}"><title>{html.escape(b)}</title></polyline>'
        if dash: lines += f'<polyline fill="none" stroke="{COLORS[b]}" stroke-width="2.5" stroke-dasharray="4 4" opacity=".7" points="{dash}"/>'
    legend = "".join(f'<span style="display:inline-block;margin-right:14px"><span style="display:inline-block;width:12px;height:3px;background:{COLORS[k.split("|")[1]]};vertical-align:middle;margin-right:5px"></span>{html.escape(k.split("|")[1])}</span>' for k in keys)
    return (f'<figure style="margin:16px 0"><svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Middle rate by credit score band, {nu} vehicles, by month of origination">{g}{lines}</svg>'
            f'<figcaption class="small">{legend}<br>Middle (median) contract rate by month the loan was made. Dashed: months still filling as later trusts are sold.</figcaption></figure>')


def fed_section():
    fp = os.path.join(ROOT, "data", "auto-rate-vs-fed.json")
    if not os.path.exists(fp): return ""
    f = json.load(open(fp, encoding="utf-8")); P = f["pairs"]; sid = "RIFLPBCIANM72NM"
    a, b, c = P.get(f"new|720 and over vs {sid}"), P.get(f"new|660-719 vs {sid}"), P.get(f"new|all scores vs {sid}")
    if not (a and b and c): return ""
    return (f"<h2>Checked against the Federal Reserve</h2><p>The Federal Reserve reports the rate on 72-month new-car loans at commercial banks four times a year. "
            f"Over the {a['months']} reported months from {a['first']['month']} to {a['last']['month']}, the bank rate moved {a['change_fed']:+.2f} points; the middle rate on securitized new-car loans "
            f"to borrowers scoring 720 and over moved {a['change_ours']:+.2f}, and for 660-719 {b['change_ours']:+.2f}. Month by month the two follow each other closely "
            f"(correlation {a['correlation']:.2f} for 720 and over, {b['correlation']:.2f} for 660-719), and the bank rate sits between the two bands, on average {abs(a['mean_gap_points']):.2f} points "
            f"above the first and {abs(b['mean_gap_points']):.2f} below the second.</p><p>Without the score bands the match is weak (correlation {c['correlation']:.2f}): the all-borrower middle rate moves "
            f"with which issuers happened to securitize that month. That is why the figures here are by credit score.</p>"
            f"<p class=\"small\">Fed series {sid} (G.19), read from FRED; the values used are stored with their source in "
            f"<a href=\"https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-rate-vs-fed/fred-{sid}.txt\">a receipt file</a>. Comparison: <a href=\"/data/auto-rate-vs-fed.json\">auto-rate-vs-fed.json</a>. "
            f"The populations differ (bank loans only on one side, every lender type on the other), so this checks direction and level, not equality.</p>")


def page(d):
    S = d["series"]; src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}table{border-collapse:collapse;width:100%;margin:12px 0}td,th{border-bottom:1px solid rgba(255,255,255,.12);padding:7px 8px;text-align:right;font-size:14px}td:first-child,th:first-child{text-align:left}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    # comparison years: the first year from 2017 and the latest year whose 720-and-over used series has six firm months.
    # 2016 months are drawn only from loans still unpaid when the first 2017 trusts were sold, so they start no comparison.
    ref = S.get("used|720 and over", {}); full = [y for y in range(2017, 2100) if year_median(ref, y) is not None]
    y0, y1 = (str(full[0]), str(full[-1])) if full else (None, None)
    rows = ""
    for nu in ("used", "new"):
        for b in BANDS:
            k = f"{nu}|{b}"
            if k not in S: continue
            a, z = year_median(S[k], y0), year_median(S[k], y1)
            last = sorted(firm(S[k]).items())[-1] if firm(S[k]) else None
            if a is None or z is None or not last: continue
            rows += (f"<tr><td>{nu}, {b}</td><td>{a:.2f}%</td><td>{z:.2f}%</td><td>{z - a:+.2f}</td><td>{last[0]}</td><td>{last[1]['percentiles']['50']:.2f}%</td>"
                     f"<td>{last[1]['n']:,}</td><td>{last[1]['median_score'] if last[1]['median_score'] is not None else '–'}</td></tr>")
    lead = ""
    k = "used|720 and over"
    if k in S and year_median(S[k], y0) is not None and year_median(S[k], y1) is not None:
        a, z = year_median(S[k], y0), year_median(S[k], y1)
        lead = (f"<p>For used cars bought by borrowers with credit scores of 720 and over, the middle contract rate on loans made in {y0} was {a:.2f}%; "
                f"on loans made in {y1}, {z:.2f}%. These are loans as they were sold to investors, read one by one from {d['trusts_read']:,} trusts' filings.</p>")
    title = "Car loan rates by credit score since 2016, month by month"
    desc = f"The middle rate on US car loans by credit score band and month of origination since 2016, from {d['loans_kept']:,} loans in {d['trusts_read']:,} securitization trusts' loan-level SEC filings. Not a survey."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | FinanceRateCalc</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="https://financeratecalc.com/car-loan-rates-history.html">
{style}</head><body>{nav}
<main style="max-width:920px;margin:0 auto;padding:24px 18px">
<h1>{title}</h1>
{lead}
<h2>Used vehicles</h2>{chart(S, "used")}
<h2>New vehicles</h2>{chart(S, "new")}
<h2>First full year against the latest full year</h2>
<div style="overflow-x:auto"><table><thead><tr><th>Vehicle, credit score</th><th>{y0} middle rate</th><th>{y1} middle rate</th><th>Change, points</th><th>Latest firm month</th><th>Its middle rate</th><th>Its loans</th><th>Its median score</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="small">A year's middle rate is the median of its monthly middle rates, firm months only, and is shown only when the year has at least six firm months. The median score column shows when the mix of borrowers in a band moved.</p>
{fed_section()}
<h2>What this is and is not</h2>
<p>Every auto loan securitization files a loan-level list of its pool with the SEC (form ABS-EE). Each trust is read once, from its first filing, before any loan was paid off, so early payoffs do not bias the rates. Manufacturer-subsidised (subvented) loans are left out. Score bands are used only where the issuer describes its score as a credit bureau score.</p>
<p>The 2016 months are drawn only from loans that were still unpaid when the first trusts filing these lists were sold in 2017, so they lean towards loans that were not paid off early; they are charted but start no comparison.</p>
<p>These are loans that were sold into securities, not every car loan, and the mix of issuers changes from year to year: the loan count, trust count and median score of each month are in the data file. The rate is the contract rate reported to investors, not an APR quote, and says nothing about what any one buyer will be offered.</p>
<p class="small">Data: <a href="/data/auto-rate-series.json">auto-rate-series.json</a> (sealed, sha256 {d['sha256'][:16]}…; every trust read is listed with its filing and the sha256 of the file). Definition registered before the first run: <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/scripts/auto_rate_series.py">scripts/auto_rate_series.py</a>. Months from {d['provisional_from']} on are provisional. Refreshed monthly. Today's rates by band: <a href="/auto-loan-rates-by-credit-score.html">car loan rates by credit score</a>; where one rate sits: <a href="/where-does-my-car-loan-sit.html">where does my car loan sit</a>. FinanceRateCalc takes no money from lenders or dealers.</p>
</main></body></html>
'''


def main():
    a = sys.argv; fp = a[a.index("--data") + 1] if "--data" in a else os.path.join(ROOT, "data", "auto-rate-series.json")
    if not os.path.exists(fp):
        print("car loan rate history page: no record yet, nothing written"); sys.exit(0)
    out = page(json.load(open(fp, encoding="utf-8")))
    if "--check" in a:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == out
        print("car loan rate history page:", "matches" if ok else "differs from the builder"); sys.exit(0 if ok else 1)
    if "--data" in a:
        print(len(out), "chars (test, not written)"); return
    open(OUT, "w", encoding="utf-8").write(out); print("wrote", OUT)


if __name__ == "__main__":
    main()
