#!/usr/bin/env python3
"""car-loan-rates-stop-at-30.html from data/auto-rate-walls.json and data/auto-rate-walls-statutes.json. --check compares."""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE = "car-loan-rates-stop-at-30.html"; OUT = os.path.join(ROOT, FILE)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import car_loan_meta as M
from build_car_loan_state_lines_page import NAMES
NAMES = {**NAMES, "DC": "District of Columbia"}; J = lambda f: json.load(open(os.path.join(ROOT, "data", f), encoding="utf-8"))


def page():
    d = J("auto-rate-walls.json"); L = J("auto-rate-walls-statutes.json"); C = J("car-loan-ceilings.json")["states"]; e = html.escape; assert d["above_30_pct"] == 0
    w1, w2 = (sum(x["met"] is True for x in L[k]) for k in ("W1", "W2")); low = {s: [w for w in x["walls"] if w["rate"] < 30] for s, x in d["states"].items()}; low = {s: w for s, w in low.items() if w}
    def law(s):
        if s in C:
            c = C[s]["classes"]; none = all(k.get("apr") is None and "add_on" not in k for k in c)
            return "read: no fixed ceiling" if none else "read: " + ", ".join(f'{k["apr"]:g}%' if k.get("apr") is not None else f'${k["add_on"]:g} add-on' for k in c)
        return next((x["text"] for x in L["W1"] if x["state"] == s), "seen in part, not settled")
    rows = "".join(f'<tr><td>{e(NAMES[s])}</td><td>{w["rate"]:g}%</td><td>{w["at"]:,}</td><td>{w["step_above"]:,}</td><td>{w["above_pct"]:.1f}%</td><td>{e(law(s))}</td></tr>' for s in sorted(low, key=NAMES.get) for w in low[s])
    test = lambda k: "".join(f'<tr><td>{e(NAMES[x["state"]])}</td><td>{"yes" if x["met"] else "not settled" if x["met"] is None else "no"}</td><td>{e(x["text"])} <a href="{e(x["source"])}">Source</a></td></tr>' for x in L[k])
    title = f"No filed car loan is above 30%: where rates stop, state by state"; desc = f"Of {d['loans']:,} car loans made since January 2025 and filed with the SEC, none has a rate above 30%, and {d['in_last_step_to_30']:,} sit in the last half point below it. In {len(low)} states the rates also pile up at a lower line."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://financeratecalc.com/{FILE}">
<style>
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#0e1b2c;background:#eef1f6;line-height:1.5}}
header{{background:#0e1b2c;padding:14px 18px}}header a{{color:#fff;text-decoration:none;font-weight:700}}main{{max-width:900px;margin:0 auto;padding:18px}}h1{{font-size:28px;line-height:1.2}}h2{{font-size:19px;margin:26px 0 6px}}p,li{{max-width:70ch}}
.scroll{{overflow-x:auto;background:#fff;border-radius:12px;padding:6px 14px}}table{{border-collapse:collapse;font-size:14px}}th,td{{padding:8px 16px 8px 0;border-bottom:1px solid #cfd6e0;text-align:left;vertical-align:top}}tr:last-child td{{border-bottom:0}}.small{{font-size:12.5px;color:#5b6676}}a{{color:#1d4f9c}}
</style></head><body><header><a href="/">FinanceRateCalc</a></header>
<main><h1>{e(title)}</h1>
<p>Lenders filed {d["loans"]:,} car loans made since January 2025 with the SEC. Not one has a contract rate above 30%. The rates do not fade out before that point: {d["in_last_step_to_30"]:,} loans sit above 29.5% and up to 30%, against {d["step_before"]:,} in the half point below. The pile-up at 30% shows in {d["states_with_a_wall_at_30"]} states, including states whose law, as read here, sets no ceiling at all.</p>
<p>So a national limit of 36% on the contract rate would not touch a single loan in this record. A limit that also counts fees could, and so could one applied to lenders whose loans are not here.</p>
<h2>Where a wall stands lower</h2>
<p>A wall here is a half-point step with at least 100 loans, no fewer than the step below it, and at least five times the step above it. Where few loans lie above the wall, it is the end of the range. Where many do, as in Texas or North Carolina, the ceiling depends on the age of the car and the wall belongs to one group of cars.</p>
<div class="scroll"><table><tr><th>State</th><th>Wall at</th><th>Loans in that half point</th><th>In the next one</th><th>All loans above the wall</th><th>The statute</th></tr>{rows}</table></div>
<p>New York stands out: loans stop at 25% although its courts let dealer contracts carry any agreed rate. <a href="/new-york-car-loan-cap.html">More on New York</a>. Lines can also give way without a law: <a href="/car-loan-law-seismograph.html">Missouri and Kansas in 2023</a>.</p>
<h2>Can the loans tell you the law?</h2>
<p>The walls were found first. Before reading the statutes of eleven more states, this was written down: in at least 3 of 5 states with a low wall the statute names the same number, and in at least 5 of 6 large states without one it sets no fixed ceiling below 30%. Both held.</p>
<div class="scroll"><table><tr><th>Low wall</th><th>Same number in the law?</th><th>What it says</th></tr>{test("W1")}</table></div>
<p>{w1} of {len(L["W1"])} matched.</p>
<div class="scroll"><table><tr><th>No low wall</th><th>No ceiling below 30%?</th><th>What it says</th></tr>{test("W2")}</table></div>
<p>{w2} of {len(L["W2"])} matched.</p>
<h2>What this page cannot tell you</h2><ul><li>Why rates stop at 30%. It could be lenders' own policy, what buyers of the loans accept, or a legal limit somewhere. The files do not say.</li>
<li>That no car loan costs more than 30%. Only loans sold into securities by lenders that file with the SEC are here. Dealers that finance their own sales, small lenders and title loans are mostly absent, and some of them charge far more.</li><li>The full cost of a loan. The rate is the contract rate; fees and add-on products are outside it.</li><li>That a given contract is lawful. This is a reading of statutes by one reader, not legal advice.</li></ul>
<p class="small">Try any ceiling on any state: <a href="/car-loan-rate-cap-rehearsal.html">rehearse a rate cap</a>. Data: <a href="/data/auto-rate-walls.json">auto-rate-walls.json</a>, <a href="/data/auto-rate-walls-statutes.json">statutes read</a>. <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/auto-rate-walls/README.md">What was written down first, and the result</a>. This page loads no analytics. Data CC BY 4.0. No lender funds this work.</p>
</main></body></html>
'''


if __name__ == "__main__":
    h = M.inject(page())
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h; print("rate walls page:", "ok" if ok else "STALE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", FILE, len(h))
