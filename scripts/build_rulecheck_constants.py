#!/usr/bin/env python3
"""Adds to rulecheck/constants.json the amounts that stop being current on 2027-01-01, read from rules/expiring.json.
The thirteen mortgage entries written by hand in October are kept as they are, except that the 2026 conforming baseline
now names its replacement. Only whole-dollar amounts of five digits or more are added: shorter ones match too much
unrelated text for a check that reads lines without a model.

  python3 scripts/build_rulecheck_constants.py [--check]
"""
import json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = os.path.join(R, "rulecheck", "constants.json")
KW = {"deferral": ["401(k)", "401k", "403(b)", "403b", "elective deferral", "deferral limit", "contribution limit", "thrift savings", "457"],
      "catchup6063": ["catch-up", "catch up", "catchup"],
      "simple": ["simple ira", "simple 401", "simple plan", "simple retirement"],
      "std_mfj": ["standard deduction"], "std_hoh": ["standard deduction"], "std_single": ["standard deduction"],
      "gift": ["gift", "annual exclusion"],
      "taxable_max": ["social security", "wage base", "taxable maximum", "oasdi", "fica"],
      "earnings_test_under": ["earnings test", "earnings limit", "retirement earnings", "exempt amount", "social security"],
      "earnings_test_fra_year": ["earnings test", "earnings limit", "retirement earnings", "exempt amount", "social security"]}
def usd(x): return f"${int(x):,}"
def build():
    d = json.load(open(P, encoding="utf-8")); exp = json.load(open(os.path.join(R, "rules", "expiring.json"), encoding="utf-8"))
    base = [c for c in d["constants"] if not c.get("from_expiring")]
    for c in base:
        if c.get("current") and c["rule"] == "frc:rule:fhfa-conforming-loan-limits-2026" and c["value"] in [r["value_until_then"] for r in exp["rows"] if r["family"] == "fhfa-conforming-loan-limits"]:
            r = next(r for r in exp["rows"] if r["family"] == "fhfa-conforming-loan-limits" and r["value_until_then"] == c["value"] and "baseline (most" in r["key"])
            c["replaced_by"] = f"{usd(r['value_from_then'])} (2027, {r['issuer']})"; c["replacement_values"] = [r["value_from_then"]]
    add = []
    for r in exp["rows"]:
        if not r["changes"] or r["unit"] != "USD" or r["key"] not in KW: continue
        v = r["value_until_then"]
        if v != int(v) or v < 10000: continue
        add.append({"value": int(v), "kind": "usd", "meaning": "2026 " + r["item"], "valid_to": r["current_until"], "current": True,
                    "replaced_by": f"{usd(r['value_from_then'])} (2027, {r['rule_from']['source_document']})", "rule": r["rule_until"]["id"],
                    "keywords": KW[r["key"]], "source": r["rule_from"]["source_url"], "replacement_values": [int(r["value_from_then"])], "from_expiring": True})
    d["constants"] = base + add; d["version"] = "0.2.0"; d["generated"] = "2026-12-04"
    d["note"] = "Dated US rule constants: mortgage (FHA, conforming, MIP, VA) and, from version 0.2.0, the retirement, tax and Social Security amounts that stop being current on 2027-01-01. 'superseded' values are stale today; 'current' values carry the date after which they become stale and the value that replaces them. Machine-readable by FinanceRateCalc from the public sources named; not an official file of any agency; CC BY 4.0."
    return json.dumps(d, indent=1, ensure_ascii=False) + "\n"
out = build()
if "--check" in sys.argv:
    if open(P, encoding="utf-8").read() != out: raise SystemExit("rulecheck/constants.json is not current")
    print("rulecheck constants current:", len(json.loads(out)["constants"]), "entries")
else:
    open(P, "w", encoding="utf-8").write(out); d = json.loads(out); print(len(d["constants"]), [(c["value"], c["replaced_by"][:28]) for c in d["constants"] if c.get("from_expiring")])
