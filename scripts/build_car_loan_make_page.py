#!/usr/bin/env python3
"""car-loan-credit-scores-by-make-and-model.html: the credit scores behind used-car loans, by make and by model.

Built from data/auto-make-scores.json and data/auto-make-detail.json (two registered readings). Used cars on mixed shelves only
(issuers on which no one make has more than 60% of the loans). Tables are in name order. A row that rests on fewer than
MIN_SHELVES of the mixed shelves is shown but marked and left out of every sentence, because it then says more about who the
issuers are than about the car. Every figure in the text is computed from the files by a stated rule: the range of medians over
the makes, the age bands of the two makes named in the registered expectation, and the make whose listed models lie furthest
apart. No figure for a lender. --check compares the page with what this script would write.
"""
import html, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "car-loan-credit-scores-by-make-and-model.html")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MIN_SHELVES = 6


def page():
    S = json.load(open(os.path.join(ROOT, "data", "auto-make-scores.json"), encoding="utf-8")); D = json.load(open(os.path.join(ROOT, "data", "auto-make-detail.json"), encoding="utf-8"))
    n = lambda v: f"{v:,}"; pct = lambda v: f"{v * 100:.0f}%"; e = html.escape
    m = re.search(r"(\d{4})-(\d{2})", S["window"]); since = f"{MONTHS[int(m.group(2)) - 1]} {m.group(1)}"
    U = S["by_new_used"]["used"]["mixed_shelves"]; allm = U["all_makes"]; shelves = {k: v["shelves"] for k, v in U["makes"].items()}
    makes = D["makes"]; wide = {k: v for k, v in makes.items() if shelves.get(k, 0) >= MIN_SHELVES}
    lo = min(v["median_score"] for v in wide.values()); hi = max(v["median_score"] for v in wide.values())
    lo_names = sorted(k for k, v in wide.items() if v["median_score"] == lo); hi_names = sorted(k for k, v in wide.items() if v["median_score"] == hi)
    SPELL = {"MERCEDESBENZ": "Mercedes-Benz", "LANDROVER": "Land Rover", "ALFAROMEO": "Alfa Romeo", "BMW": "BMW", "GMC": "GMC", "RAM": "Ram", "MINI": "Mini"}
    name = lambda k: SPELL.get(k, k.title())
    names = lambda L: ", ".join(name(x) for x in L[:-1]) + (" and " if len(L) > 1 else "") + name(L[-1])
    rate_of = lambda L: (lambda R: ", ".join(R[:-1]) + (" and " if len(R) > 1 else "") + R[-1])([f"{wide[x]['median_rate']:.2f}%" for x in L])
    models = {k: v for k, v in D["models"].items()}; mwide = {k: v for k, v in models.items() if v["shelves"] >= MIN_SHELVES and k.split(" | ")[0] in wide}
    by_make = {}
    for k, v in mwide.items(): by_make.setdefault(k.split(" | ")[0], []).append((v["median_score"], k.split(" | ")[1], v))
    gap_make, gap = max(((mk, max(x[0] for x in L) - min(x[0] for x in L)) for mk, L in by_make.items() if len(L) >= 2), key=lambda t: (t[1], t[0]))
    gl = min(by_make[gap_make]); gh = max(by_make[gap_make])
    mlo = min(mwide.values(), key=lambda v: v["median_score"]); mhi = max(mwide.values(), key=lambda v: v["median_score"])
    mlo_k = [k for k, v in mwide.items() if v is mlo][0]; mhi_k = [k for k, v in mwide.items() if v is mhi][0]
    mname = lambda k: name(k.split(" | ")[0]) + " " + k.split(" | ")[1]
    ex = D["expectation"]["checked"]; age_txt = "; ".join(f"{name(k)}: {v['0-2']} on cars up to two years old, {v['9 and over']} on cars nine years old or more" for k, v in ex.items())

    def make_rows():
        r = ""
        for k in sorted(makes):
            v = makes[k]; few = shelves.get(k, 0) < MIN_SHELVES
            r += (f"<tr{' class=few' if few else ''}><td>{e(name(k))}{' *' if few else ''}</td><td>{n(v['loans'])}</td><td>{v['median_score']}</td><td>{v['median_rate']:.2f}%</td><td>{v['median_age_years']:g}</td>"
                  f"<td>${n(v['median_value'])}</td><td>{pct(v['share_over_110_of_value'])}</td><td>{pct(v['share_term_over_72'])}</td></tr>")
        return r

    def model_rows():
        r = ""
        for k in sorted(models):
            v = models[k]; few = k not in mwide
            r += f"<tr{' class=few' if few else ''}><td>{e(mname(k))}{' *' if few else ''}</td><td>{n(v['loans'])}</td><td>{v['median_score']}</td><td>{v['median_rate']:.2f}%</td><td>{v['median_age_years']:g}</td><td>${n(v['median_value'])}</td></tr>"
        return r
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:12.5px;color:#a5a094}table{border-collapse:collapse;width:100%;margin:8px 0 20px}th,td{padding:6px 8px;border-bottom:1px solid rgba(255,255,255,.14);text-align:right;vertical-align:top}th:first-child,td:first-child{text-align:left}tr.few td{color:#8d8a80}.scroll{overflow-x:auto}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    title = "Credit scores behind used-car loans, by make and model"
    desc = (f"Among {n(allm['loans'])} used-car loans filed with the SEC, the middle credit score of borrowers runs from {lo} ({names(lo_names)}) to {hi} ({names(hi_names)}) by make, "
            f"and from {mlo['median_score']} ({mname(mlo_k)}) to {mhi['median_score']} ({mname(mhi_k)}) by model. Who borrowed, not who would be approved.")
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://financeratecalc.com/car-loan-credit-scores-by-make-and-model.html">
{style}</head><body>{nav}
<main style="max-width:980px;margin:0 auto;padding:24px 18px">
<h1>Credit scores behind used-car loans, by make and model</h1>
<p>Which credit scores stand behind the loans written on each make of used car? The loan files lenders give the SEC name the car and the borrower's score on every loan. Among {n(allm["loans"])} used-car loans written since {since} by lenders that finance many makes, half of all borrowers had a score of {allm["score_half_at_or_below"]} or less. By make, that middle score runs from {lo} ({names(lo_names)}) to {hi} ({names(hi_names)}). The middle rate runs the other way: {rate_of(lo_names)} on the first, {rate_of(hi_names)} on the last.</p>
<p>A badge does not settle it. The same make looks different by the age of the car: {age_txt}. And models of one make lie far apart: among the {name(gap_make)} models listed, the middle score is {gl[0]} on the {gl[1]} and {gh[0]} on the {gh[1]}. Over all models listed, the lowest middle score is {mlo["median_score"]} ({mname(mlo_k)}, middle rate {mlo["median_rate"]:.2f}%) and the highest {mhi["median_score"]} ({mname(mhi_k)}, {mhi["median_rate"]:.2f}%).</p>
<p><b>This shows who borrowed, not who would be approved.</b> Applications that were refused are not in the files, so nothing here says what score is needed for any car.</p>
<h2>By make</h2>
<div class="scroll"><table><tr><th>Make</th><th>Loans</th><th>Middle credit score</th><th>Middle rate</th><th>Middle age of car, years</th><th>Middle value of car</th><th>Financed over 110% of value</th><th>Term over 72 months</th></tr>{make_rows()}</table></div>
<h2>By model</h2>
<p>Every make and model with at least 1,000 loans. A model name is whatever the issuer typed, so one model can be split over several rows.</p>
<div class="scroll"><table><tr><th>Model</th><th>Loans</th><th>Middle credit score</th><th>Middle rate</th><th>Middle age of car, years</th><th>Middle value of car</th></tr>{model_rows()}</table></div>
<p class="small">* Rests on fewer than {MIN_SHELVES} of the {S["mixed_shelves"]} issuers read here. Such a row says more about which issuers wrote the loans than about the car, and it is left out of every sentence above. Some are one group of issuers' way of typing a make or model.</p>
<h2>What the tables do not tell you</h2>
<ul><li>How easy a loan on any car is to get. Only loans that were written are filed.</li>
<li>Anything about buyers who paid cash, leased, or borrowed from a bank or credit union that kept the loan. The files cover only loans sold into securities.</li>
<li>Why the scores differ. The price of the car, its age, who shops where and what dealers stock all go into it.</li>
<li>New cars. Most loans on a new car are written by the maker's own finance arm, and a comparison across makes then compares lenders; they are left out.</li>
<li>Loans from a maker's own finance arm on used cars are left out for the same reason: only issuers on which no make has more than 60% of the loans are read.</li></ul>
<p>To place one quote among filed loans like it: <a href="/car-loan-letter.html">is the rate on my car loan quote high?</a> How much of the difference between rates the public record accounts for: <a href="/what-explains-a-car-loan-rate.html">what explains a car loan rate</a>.</p>
<p class="small">Source: asset-level files (form ABS-EE) filed with the SEC by issuers of auto loan securities; {S["files_handled"]} of {S["files_in_definition"]} files read. Both readings were registered before they were run, with their expectations: <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-make-scores/README.md">scores by make</a> (held) and <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-make-detail/README.md">age and models</a> ({"held" if D["expectation"]["held"] else "did not hold"}). Data: <a href="/data/auto-make-scores.json">auto-make-scores.json</a> (sha256 {S["sha256"][:12]}…) and <a href="/data/auto-make-detail.json">auto-make-detail.json</a> (sha256 {D["sha256"][:12]}…), which name every filing read. Make names are written here in ordinary spelling and model names as the issuers typed them. Data CC BY 4.0. No lender or car maker funds this work.</p>
</main></body></html>
'''


import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import car_loan_meta as M

def main():
    h = M.inject(page())
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h
        print("car loan make page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__":
    main()
