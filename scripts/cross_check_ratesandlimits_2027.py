#!/usr/bin/env python3
"""Compare this site's 2027 rule tables with the 2027 figures Rates and Limits published on 2026-11-30.
Their figures were read on 2026-12-01 from https://ratesandlimits.com/api/v1/<program>/2027.json (the 401(k) deferral
from the page /401k-contribution-limit/2027) through a page-reading tool that reports the content; the files were not
downloaded byte for byte. Ours are read here from the rule files. Writes eval/cross-check-ratesandlimits-2027-2026-12-01.json."""
import json, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEIRS = [  # (our table, our role, their figure, their value as read, multiply)
 ("irs-retirement-plan-limits-2027","deferral","401k-contribution-limit/elective-deferral",25500,1),
 ("irs-retirement-plan-limits-2027","catchup50","401k-catch-up-contribution/catch-up-50",8500,1),
 ("irs-retirement-plan-limits-2027","catchup6063","401k-catch-up-contribution/catch-up-60-63",11750,1),
 ("irs-retirement-plan-limits-2027","ira","ira-contribution-limit/ira-contribution",7500,1),
 ("irs-retirement-plan-limits-2027","ira_catchup","ira-contribution-limit/ira-catch-up",1100,1),
 ("irs-retirement-plan-limits-2027","simple","simple-ira-contribution-limit/salary-reduction",17500,1),
 ("irs-retirement-plan-limits-2027","simple_catchup","simple-ira-contribution-limit/catch-up-50",4000,1),
 ("irs-retirement-plan-limits-2027","simple_catchup6063","simple-ira-contribution-limit/catch-up-60-63",5250,1),
 ("irs-inflation-adjustments-2027","std_mfj","standard-deduction/married-jointly",33200,1),
 ("irs-inflation-adjustments-2027","std_hoh","standard-deduction/head-of-household",24925,1),
 ("irs-inflation-adjustments-2027","std_single","standard-deduction/single",16600,1),
 ("irs-inflation-adjustments-2027","gift","gift-tax-exclusion/annual-exclusion",20000,1),
 ("irs-inflation-adjustments-2027","fsa","fsa-contribution-limit/health-fsa",3500,1),
 ("ssa-cola-and-wage-base-2027","taxable_max","social-security-wage-base/wage-base",192300,1),
 ("ssa-cola-and-wage-base-2027","cola","social-security-cola/cola",3.6,1),
 ("ssa-cola-and-wage-base-2027","earnings_test_under","social-security-cola/earnings-test-lower-exempt-amount (monthly 2,130 x 12)",2130,12),
 ("ssa-cola-and-wage-base-2027","earnings_test_fra_year","social-security-cola/earnings-test-higher-exempt-amount (monthly 5,660 x 12)",5660,12),
 ("cms-medicare-premiums-deductibles-2027","part_b_premium","medicare-part-b-deductible/premium",209.4,1),
 ("cms-medicare-premiums-deductibles-2027","part_b_deductible","medicare-part-b-deductible/deductible",292,1),
 ("cms-medicare-premiums-deductibles-2027","part_a_deductible","medicare-part-b-deductible/part-a-deductible",1776,1),
]
def ours(table, role):
    for c in json.load(open(os.path.join(R, "rules", table + ".json")))["cells"]:
        if c["role"] == role:
            return next(v for k, v in c.items() if k in ("limit_usd", "value_pct", "pct", "value", "rate_pct"))
    return None
rows, missing = [], []
for t, role, fig, v, m in THEIRS:
    o = ours(t, role)
    if o is None: missing.append({"our_table": t, "role": role, "their_figure": fig}); continue
    rows.append({"our_table": t, "role": role, "ours": o, "theirs": round(v * m, 2), "their_figure": fig, "agree": float(o) == round(v * m, 2)})
out = {"what": "This site's 2027 tables against the 2027 figures of Rates and Limits (ratesandlimits.com), an independent publisher",
       "date": "2026-12-01", "method": __doc__.split("\n", 1)[1].strip(),
       "their_2027_published": "2026-11-30, after our note of that day; confirmed by their reply of 2026-12-01",
       "compared": len(rows), "agree": sum(r["agree"] for r in rows), "disagree": sum(not r["agree"] for r in rows),
       "rows": rows, "role_not_in_our_table": missing,
       "terms_of_reuse": "Their reply of 2026-12-01 confirms the yearly history may be used as a reference table with attribution, a link back, and the evidence fields (source, quote, snapshot, verification date) kept with each figure."}
json.dump(out, open(os.path.join(R, "eval", "cross-check-ratesandlimits-2027-2026-12-01.json"), "w"), indent=1); print(out["compared"], out["agree"], out["disagree"], missing)
