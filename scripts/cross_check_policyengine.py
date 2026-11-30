#!/usr/bin/env python3
"""Cross-check of this site's 2026 and 2027 rule tables against PolicyEngine-US parameters (open source, AGPL-3.0).
usage: cross_check_policyengine.py <path to a checkout of github.com/PolicyEngine/policyengine-us> <commit> [out.json]
Reads their YAML and our rule files; nothing is typed. A PolicyEngine value "written" means the year has its own entry;
where it has none their engine projects the amount by an index, and this script does not run their engine."""
import json, os, sys, yaml
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PE = os.path.join(sys.argv[1], "policyengine_us", "parameters", "gov"); COMMIT = sys.argv[2]
def series(path, key=None, bracket=None):
    d = yaml.safe_load(open(os.path.join(PE, path)))
    if key: d = d[key]
    if bracket is not None: d = d["brackets"][bracket]["amount"]
    return {str(k)[:7]: v for k, v in d["values"].items()}
def ours(table, role):
    r = json.load(open(os.path.join(ROOT, "rules", table + ".json"))); c = next(x for x in r["cells"] if x["role"] == role)
    return c.get("limit_usd") if c.get("limit_usd") is not None else c.get("value_pct")
R = "irs/gross_income/retirement_contributions/"
MAP = [  # our family, role, their file, key, bracket, how their value is turned into ours, their date key per year
 ("irs-retirement-plan-limits", "deferral", R + "limit/401k.yaml", None, None, 1), ("irs-retirement-plan-limits", "catchup50", R + "catch_up/limit/k401.yaml", None, 1, 1),
 ("irs-retirement-plan-limits", "catchup6063", R + "catch_up/limit/k401.yaml", None, 2, 1), ("irs-retirement-plan-limits", "ira", R + "limit/ira.yaml", None, None, 1),
 ("irs-retirement-plan-limits", "ira_catchup", R + "catch_up/limit/ira.yaml", None, None, 1),
 ("irs-inflation-adjustments", "std_single", "irs/deductions/standard/amount.yaml", "SINGLE", None, 1), ("irs-inflation-adjustments", "std_mfj", "irs/deductions/standard/amount.yaml", "JOINT", None, 1),
 ("irs-inflation-adjustments", "std_hoh", "irs/deductions/standard/amount.yaml", "HEAD_OF_HOUSEHOLD", None, 1),
 ("ssa-cola-and-wage-base", "taxable_max", "ssa/social_security/wage_base.yaml", None, None, 1), ("ssa-cola-and-wage-base", "taxable_max", "irs/payroll/social_security/cap.yaml", None, None, 1),
 ("ssa-cola-and-wage-base", "earnings_test_under", "ssa/social_security/earnings_test/exempt_amount_under_fra.yaml", None, None, 1),
 ("ssa-cola-and-wage-base", "earnings_test_fra_year", "ssa/social_security/earnings_test/exempt_amount_year_of_fra.yaml", None, None, 1),
 ("ssa-cola-and-wage-base", "cola", "ssa/cola_history/rate.yaml", None, None, 100),   # theirs is a fraction, keyed to the December before the year
 ("cms-medicare-premiums-deductibles", "part_b_premium", "hhs/medicare/part_b/base_premium.yaml", None, None, 1), ("cms-medicare-premiums-deductibles", "part_a_deductible", "hhs/medicare/part_a/deductible.yaml", None, None, 1)]
rows = []
for fam, role, path, key, br, mult in MAP:
    s = series(path, key, br)
    for y in ("2026", "2027"):
        k = (str(int(y) - 1) + "-12") if "cola_history" in path else (y + "-01")
        written = k in s; theirs = round(s[k] * mult, 4) if written else None; o = ours(fam + "-" + y, role)
        rows.append({"item": role, "year": y, "ours": o, "their_file": path + ("#" + key if key else "") + ("#bracket" + str(br) if br is not None else ""), "theirs_written": theirs,
                     "result": "agree" if written and float(theirs) == float(o) else "DISAGREE" if written else "not written for this year (projected by their index)"})
cnt = {}
for r in rows: cnt[(r["year"], r["result"].split(" (")[0])] = cnt.get((r["year"], r["result"].split(" (")[0]), 0) + 1
doc = {"what": "Cross-check of this site's 2026 and 2027 rule tables against PolicyEngine-US parameters", "date": "2026-11-30", "their_repository": "https://github.com/PolicyEngine/policyengine-us", "their_commit": COMMIT, "their_licence": "AGPL-3.0 (values read and compared here; none copied into this site's tables)",
       "summary": {y: {k[1]: v for k, v in cnt.items() if k[0] == y} for y in ("2026", "2027")}, "rows": rows,
       "observations": ["Where both write a value, they agree.", "The Social Security taxable maximum is held in two of their files; one writes the 2027 amount and the other stops at 2026.",
                        "For 2027 their files write the standard deduction and one copy of the taxable maximum; the retirement plan limits, the earnings test amounts, the 2027 cost-of-living adjustment, the Part B premium and the Part A deductible are not written and would be projected by their index. This script does not run their engine, so it does not say what the projected amounts are or whether they differ from the announced ones."],
       "not_compared": ["SIMPLE limits, gift exclusion, health FSA limit, Part B deductible: no matching parameter file found in the directories read (gov/irs, gov/ssa, gov/hhs/medicare).", "Mortgage tables: outside their scope."]}
out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(ROOT, "eval", "cross-check-policyengine-2026-11-30.json")
json.dump(doc, open(out, "w"), indent=1, ensure_ascii=False); print(json.dumps(doc["summary"]))
for r in rows:
    if r["result"] != "agree": print(r["year"], r["item"], r["ours"], r["their_file"].split("/")[-1], r["result"][:30])
