#!/usr/bin/env python3
"""Adds to rulecheck/constants.json the amounts that stop being current on 2027-01-01, read from rules/expiring.json.
The thirteen mortgage entries written by hand in October are kept as they are, except that the 2026 conforming baseline
now names its replacement. Only whole-dollar amounts of five digits or more are added: shorter ones match too much
unrelated text for a check that reads lines without a model.

  python3 scripts/build_rulecheck_constants.py [--check]
"""
import json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = os.path.join(R, "rulecheck", "constants.json")
KW = {"deferral": ["401(k)", "401k", "403(b)", "403b", "elective deferral", "deferral limit", "contribution limit", "thrift savings", "457"],
      "catchup6063": ["catch-up", "catch up", "catchup"],
      "simple": ["simple ira", "simple 401", "simple plan", "simple retirement"],
      "std_mfj": ["standard deduction"], "std_hoh": ["standard deduction"], "std_single": ["standard deduction"],
      "gift": ["gift", "annual exclusion"],
      "feie": ["foreign earned income", "feie", "form 2555", "2555"],
      **{r: ["traditional ira", "deduct", "deductible", "deduction"] for r in ("ira_ded_single_lo", "ira_ded_single_hi", "ira_ded_mfj_lo", "ira_ded_mfj_hi", "ira_ded_spouse_lo", "ira_ded_spouse_hi")},
      **{r: ["roth"] for r in ("roth_single_lo", "roth_single_hi", "roth_mfj_lo", "roth_mfj_hi")},
      "taxable_max": ["social security", "wage base", "taxable maximum", "oasdi", "fica"],
      "earnings_test_under": ["earnings test", "earnings limit", "retirement earnings", "exempt amount", "social security"],
      "earnings_test_fra_year": ["earnings test", "earnings limit", "retirement earnings", "exempt amount", "social security"]}
def usd(x): return f"${int(x):,}"
# Amounts that belong to a tax year rather than to the calendar: a return for that year, filed in the next year, still
# uses them. From 0.3.1 they carry tax_year: true so that a reader can tell "last year's return" from "out of date".
TAX_YEAR_ROLES = {"std_mfj", "std_hoh", "std_single", "feie", "ira_ded_single_lo", "ira_ded_single_hi", "ira_ded_mfj_lo", "ira_ded_mfj_hi",
                  "ira_ded_spouse_lo", "ira_ded_spouse_hi", "roth_single_lo", "roth_single_hi", "roth_mfj_lo", "roth_mfj_hi"}
PRIOR = [("irs-retirement-plan-limits-2026", "https://www.irs.gov/newsroom/401k-limit-increases-to-23500-for-2025-ira-limit-remains-7000",
          "IRS News Release IR-2024-285 (2024-11-01), Notice 2024-80", {"deferral": 23500, "simple": 16500}),
         ("irs-inflation-adjustments-2026", "https://www.irs.gov/newsroom/one-big-beautiful-bill-provisions-individuals-and-workers",
          "IRS, One, Big, Beautiful Bill provisions (2025 standard deduction)", {"std_mfj": 31500, "std_hoh": 23625, "std_single": 15750}),
         ("ssa-cola-and-wage-base-2026", "https://www.ssa.gov/news/en/cola/factsheets/2025.html",
          "SSA 2025 COLA fact sheet", {"taxable_max": 176100, "earnings_test_under": 23400, "earnings_test_fra_year": 62160}),
         # From 0.3.1. The 2025 amount is the one IR-2025-103 prints as superseded ("up from $130,000 for tax year 2025").
         ("irs-inflation-adjustments-2026", "https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2026-including-amendments-from-the-one-big-beautiful-bill",
          "IRS News Release IR-2025-103, which prints the 2025 amount", {"feie": 130000}),
         # From 0.3.2. IR-2025-111 prints each 2025 phase-out range as "up from between ... for 2025".
         ("irs-retirement-plan-limits-2026", "https://www.irs.gov/newsroom/401k-limit-increases-to-24500-for-2026-ira-limit-increases-to-7500",
          "IRS News Release IR-2025-111, which prints the 2025 ranges",
          {"ira_ded_single_lo": 79000, "ira_ded_single_hi": 89000, "ira_ded_mfj_lo": 126000, "ira_ded_mfj_hi": 146000, "ira_ded_spouse_lo": 236000,
           "ira_ded_spouse_hi": 246000, "roth_single_lo": 150000, "roth_single_hi": 165000, "roth_mfj_lo": 236000, "roth_mfj_hi": 246000})]
def build():
    d = json.load(open(P, encoding="utf-8")); exp = json.load(open(os.path.join(R, "rules", "expiring.json"), encoding="utf-8"))
    base = [c for c in d["constants"] if not c.get("from_expiring") and not c.get("from_prior_year") and not c.get("from_state_wage")]
    for c in base:
        if c.get("current") and c["rule"] == "frc:rule:fhfa-conforming-loan-limits-2026" and c["value"] in [r["value_until_then"] for r in exp["rows"] if r["family"] == "fhfa-conforming-loan-limits"]:
            r = next(r for r in exp["rows"] if r["family"] == "fhfa-conforming-loan-limits" and r["value_until_then"] == c["value"] and "baseline (most" in r["key"])
            c["replaced_by"] = f"{usd(r['value_from_then'])} (2027, {r['issuer']})"; c["replacement_values"] = [r["value_from_then"]]
    # From 0.4.1: the 2027 FHA floor and ceiling. The thirteen October entries had no 2027 value ("HUD publishes it in
    # December"). HUD published on 2026-12-04; the values are read from rules/fha-forward-loan-limits-2027.json and
    # rules/fhfa-conforming-loan-limits-2027.json, and the 2026 values they replace from the 2026 files. No amount is typed.
    def rule(n): return json.load(open(os.path.join(R, "rules", n + ".json"), encoding="utf-8"))
    def one(x): return next(c for c in x["cells"] if c.get("units") == 1 and "floor_usd" in c)
    def basel(x): return next(c["limit_usd"] for c in x["cells"] if c.get("units") == 1 and c.get("area", "").startswith("baseline (most"))
    f26, f27, q26, q27 = rule("fha-forward-loan-limits-2026"), rule("fha-forward-loan-limits-2027"), rule("fhfa-conforming-loan-limits-2026"), rule("fhfa-conforming-loan-limits-2027")
    doc27 = re.search(r"HUD No\. [\d-]+", f27["issuer_of_rule"]).group(0)
    nxt27 = {int(one(f26)["floor_usd"]): int(one(f27)["floor_usd"]), int(one(f26)["ceiling_usd"]): int(one(f27)["ceiling_usd"]), int(basel(q26)): int(basel(q27))}
    for c in base:
        if c.get("current") and c["rule"] == f26["rule_id"] and c["value"] in nxt27:
            c["replaced_by"] = f"{usd(nxt27[c['value']])} (2027, {doc27})"; c["replacement_values"] = [nxt27[c["value"]]]; c["source_2027"] = f27["source_url"]
        elif c.get("role_check"):
            fl, bl = nxt27[int(one(f26)["floor_usd"])], nxt27[int(basel(q26))]
            c["replaced_by"] = f"2027 limits: FHA floor {usd(fl)}, conforming baseline {usd(bl)}; {usd(c['value'])} remains valid only as the MIP threshold"
            c["replacement_values"] = [v for v in c["replacement_values"] if v not in (fl, bl)] + [fl, bl]
        elif not c.get("current") and c["kind"] == "usd":
            for v in list(c.get("replacement_values", [])):
                if v in nxt27 and nxt27[v] not in c["replacement_values"]:
                    c["replacement_values"].append(nxt27[v]); c["replaced_by"] += f"; {usd(nxt27[v])} from 2027-01-01"
    add = []
    for r in exp["rows"]:
        if not r["changes"] or r["unit"] != "USD" or r["key"] not in KW: continue
        v = r["value_until_then"]
        if v != int(v) or v < 10000: continue
        add.append({"value": int(v), "kind": "usd", "meaning": "2026 " + r["item"], "valid_to": r["current_until"], "current": True,
                    "replaced_by": f"{usd(r['value_from_then'])} (2027, {r['rule_from']['source_document']})", "rule": r["rule_until"]["id"],
                    "keywords": KW[r["key"]], "source": r["rule_from"]["source_url"], "replacement_values": [int(r["value_from_then"])], "from_expiring": True, **({"tax_year": True} if r["key"] in TAX_YEAR_ROLES else {})})
    # From 0.3.0: the 2025 amounts that the 2026 rule files record as superseded, so that a 2025 amount still used as the
    # current one is reported today. The amount is read from the 2026 rule file (was_usd, or its 'supersedes' text, which
    # must contain it), the rule named is that 2026 file, and the source is the agency's own 2025 page.
    nxt = {r["key"]: int(r["value_from_then"]) for r in exp["rows"] if r["changes"] and r["unit"] == "USD"}
    for fam, src, doc25, prior in PRIOR:
        rule = json.load(open(os.path.join(R, "rules", fam + ".json"), encoding="utf-8"))
        cells = {c["role"]: c for c in rule["cells"]}
        for role, v25 in prior.items():
            c = cells[role]; v26 = int(c["limit_usd"])
            if c.get("was_usd") is not None:
                if int(c["was_usd"]) != v25: raise SystemExit(f"{fam} {role}: was_usd {c['was_usd']} is not {v25}")
            elif usd(v25) not in rule.get("supersedes", ""):
                raise SystemExit(f"{fam}: {usd(v25)} is not in its 'supersedes' text")
            if v25 == v26 or v25 < 10000: raise SystemExit(f"{fam} {role}: {v25} cannot be a superseded entry")
            v27 = nxt.get(role)
            repl = f"{usd(v26)} (2026, {rule['source_document']})" + (f"; {usd(v27)} from 2027-01-01" if v27 else "")
            add.append({"value": v25, "kind": "usd", "meaning": "2025 " + c["item"], "valid_to": "2025-12-31",
                        "replaced_by": repl, "rule": rule["rule_id"], "keywords": KW[role], "source": src,
                        "replacement_values": [v26] + ([v27] if v27 else []), "from_prior_year": True, "source_2025": doc25, **({"tax_year": True} if role in TAX_YEAR_ROLES else {})})
    # From 0.4.0: state minimum wages in force through 2026-12-31 in the sixteen states that change theirs on 2027-01-01,
    # read from rules/us-states/min-wage-2027-01-01.json (each rate from the state's own page). Hourly rates are short
    # numbers, which the five-digit rule above keeps out; they come in with two conditions the other entries do not have:
    # a wage keyword and the state's name must both be present (kind usd_cents, 'require').
    sw = json.load(open(os.path.join(R, "rules", "us-states", "min-wage-2027-01-01.json"), encoding="utf-8"))
    WK = ["minimum wage", "minimum_wage", "min wage", "min_wage", "minwage", "minimumwage", "wage floor", "hourly minimum"]
    for c in sw["cells"]:
        add.append({"value": c["was_amount"], "kind": "usd_cents", "meaning": f"2026 {c['state']} state minimum wage", "valid_to": "2026-12-31", "current": True,
                    "replaced_by": f"${c['amount']:.2f} (from 2027-01-01, {c['issuer']})", "rule": sw["rule_id"], "keywords": WK,
                    "require": [[c["state"].lower()]], "source": c["source_url"], "replacement_values": [c["amount"]], "from_state_wage": True})
    d["constants"] = base + add; d["version"] = "0.4.1"; d["generated"] = "2027-01-01"
    d["note"] = "Dated US rule constants: mortgage (FHA, conforming, MIP, VA); from version 0.2.0, the retirement, tax and Social Security amounts that stop being current on 2027-01-01; from version 0.3.0, the 2025 amounts they replaced; from version 0.4.0, the 2026 state minimum wages of the sixteen states that change theirs on 2027-01-01 (state name and a wage keyword both required); from version 0.3.1, the foreign earned income exclusion; from version 0.3.2, the IRA deduction and Roth IRA income phase-out ranges. From version 0.4.1, the 2026 FHA floor and ceiling name their 2027 replacements (HUD No. 26-103), and earlier years' entries name the 2027 value beside the 2026 one. 'superseded' values are stale today; 'current' values carry the date after which they become stale and the value that replaces them. Machine-readable by FinanceRateCalc from the public sources named; not an official file of any agency; CC BY 4.0."
    return json.dumps(d, indent=1, ensure_ascii=False) + "\n"
out = build()
if "--check" in sys.argv:
    if open(P, encoding="utf-8").read() != out: raise SystemExit("rulecheck/constants.json is not current")
    print("rulecheck constants current:", len(json.loads(out)["constants"]), "entries")
else:
    open(P, "w", encoding="utf-8").write(out); d = json.loads(out); print(len(d["constants"]), [(c["value"], c["replaced_by"][:28]) for c in d["constants"] if c.get("from_expiring")])
