#!/usr/bin/env python3
"""data/wrong-year-cost.json: what follows, under the agency's own stated rule, when a figure of the wrong year is used.
Amounts and differences are computed from this site's rule files. The rule that turns a difference into a consequence
is quoted from the agency's page, with the address and the day it was read; it is not one of this site's receipted
figures. These are worked examples of a mechanism, not statements about any person.

  python3 scripts/build_wrong_year_cost.py [--check]
"""
import json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def v(fam, y, role=None, area=None):
    for c in json.load(open(os.path.join(R, "rules", f"{fam}-{y}.json")))["cells"]:
        if (role and c.get("role") == role) or (area and c.get("area") == area and c.get("units") == 1): return c["limit_usd"]
    raise SystemExit(f"missing {fam} {y} {role or area}")
def usd(x): return "$" + (f"{x:,.2f}" if x != int(x) else f"{int(x):,}")
def build():
    d26, d27 = v("irs-retirement-plan-limits", "2026", "deferral"), v("irs-retirement-plan-limits", "2027", "deferral")
    e26, e27 = v("ssa-cola-and-wage-base", "2026", "earnings_test_under"), v("ssa-cola-and-wage-base", "2027", "earnings_test_under")
    b26, b27 = v("cms-medicare-premiums-deductibles", "2026", "part_b_premium"), v("cms-medicare-premiums-deductibles", "2027", "part_b_premium")
    c26, c27 = v("fhfa-conforming-loan-limits", "2026", area="baseline (most of the US)"), v("fhfa-conforming-loan-limits", "2027", area="baseline (most of the US)")
    IRS = {"agency": "IRS", "page": "Consequences to a participant who makes excess deferrals to a 401(k) plan", "url": "https://www.irs.gov/retirement-plans/consequences-to-a-participant-who-makes-excess-deferrals-to-a-401k-plan", "read_on": "2026-12-03", "page_reviewed": "2026-10-31"}
    SSA = {"agency": "SSA", "page": "Receiving benefits while working", "url": "https://www.ssa.gov/benefits/retirement/planner/whileworking.html", "read_on": "2026-12-03"}
    rows = [
     {"item": "401(k) elective deferral limit", "direction": "next year's figure used early", "when": "in 2026, after the 2027 limit was announced",
      "wrong": d27, "right": d26, "difference": d27 - d26,
      "what_follows": f"Deferring up to {usd(d27)} for 2026 puts {usd(d27 - d26)} over the 2026 limit of {usd(d26)}.",
      "rule_as_the_agency_states_it": "The excess, with its earnings, must be distributed by 15 April of the following year. If it is not, it is included in taxable income for the year it was contributed and taxed again when it is distributed.", "rule_source": IRS},
     {"item": "401(k) elective deferral limit", "direction": "last year's figure still used", "when": "in 2027",
      "wrong": d26, "right": d27, "difference": d27 - d26,
      "what_follows": f"Stopping at {usd(d26)} in 2027 leaves {usd(d27 - d26)} of the allowed deferral unused. Nothing is owed; the room is lost when the year ends.",
      "rule_as_the_agency_states_it": None, "rule_source": None},
     {"item": "Social Security earnings limit, under full retirement age all year", "direction": "next year's figure used early", "when": "in 2026",
      "wrong": e27, "right": e26, "difference": e27 - e26,
      "what_follows": f"Earning up to {usd(e27)} in 2026 is {usd(e27 - e26)} over the 2026 limit of {usd(e26)}; at $1 for every $2 that is {usd((e27 - e26) / 2)} of benefits withheld.",
      "rule_as_the_agency_states_it": "Benefits are reduced by $1 for every $2 earned above the annual limit. From the month of full retirement age the benefit is recalculated to give credit for the months it was reduced or withheld.", "rule_source": SSA},
     {"item": "Social Security earnings limit, under full retirement age all year", "direction": "last year's figure still used", "when": "in 2027",
      "wrong": e26, "right": e27, "difference": e27 - e26,
      "what_follows": f"Holding earnings to {usd(e26)} in 2027 gives up {usd(e27 - e26)} of earnings that would have reduced no benefit.",
      "rule_as_the_agency_states_it": "Benefits are reduced by $1 for every $2 earned above the annual limit.", "rule_source": SSA},
     {"item": "Conforming loan limit, one unit, most of the US", "direction": "last year's figure still used", "when": "for loans in 2027",
      "wrong": c26, "right": c27, "difference": c27 - c26,
      "what_follows": f"A loan between {usd(c26)} and {usd(c27)} is within the 2027 limit and is treated as above the limit by anyone still using the 2026 figure.",
      "rule_as_the_agency_states_it": None, "rule_source": None},
     {"item": "Medicare Part B standard monthly premium", "direction": "last year's figure still used", "when": "in 2027",
      "wrong": b26, "right": b27, "difference": round(b27 - b26, 2),
      "what_follows": f"A budget built on {usd(b26)} a month is short by {usd(round(b27 - b26, 2))} a month, {usd(round((b27 - b26) * 12, 2))} over the year. Nothing is owed beyond the premium itself.",
      "rule_as_the_agency_states_it": None, "rule_source": None}]
    return {"what": __doc__.split("\n\n")[0].split(": ", 1)[1], "amounts_from": "rules/*-2026.json and rules/*-2027.json", "built_from_rules_of": "2026-12-03",
            "note": "Two directions are shown because they differ. Most limits rise, so last year's figure usually costs unused room and no penalty; next year's figure used before its first day is the direction in which the agencies' rules attach a cost.",
            "not_claimed": "That anyone did this, how often it happens, or what any one person should do. No case of harm from an out-of-date figure given by an AI system is documented in eval/consequence-record.json; these rows show what the rule would do.",
            "rows": rows}
def main():
    out = json.dumps(build(), indent=1, ensure_ascii=False) + "\n"; p = os.path.join(R, "data", "wrong-year-cost.json")
    if "--check" in sys.argv:
        if not os.path.exists(p) or open(p).read() != out: raise SystemExit("data/wrong-year-cost.json is not current")
        print("wrong-year-cost.json is current:", len(json.loads(out)["rows"]), "rows"); return
    open(p, "w").write(out); [print(r["direction"][:12], "|", r["what_follows"]) for r in json.loads(out)["rows"]]
main()
