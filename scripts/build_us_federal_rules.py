#!/usr/bin/env python3
"""rules/us-federal/: federal amounts that are tables rather than single limits, each with the notice it was read from.

First file: the HHS poverty guidelines for 2026 (91 FR 1797, document 2026-00755), three tables, household sizes 1 to 8
and the amount added for each further person. The notice applies from 2026-01-13 unless the office running a programme
sets another date for that programme; which year's guidelines a given programme uses on a given day is therefore not
something this file establishes.

  python3 scripts/build_us_federal_rules.py [--check]
"""
import hashlib, json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W = os.path.join(R, "rules", "us-federal")
MR = "FinanceRateCalc, from the public source named; not an official file of the issuer; CC BY 4.0; corrections: https://financeratecalc.com/corrections.html"
FR = "https://www.federalregister.gov/documents/2026/01/15/2026-00755/annual-update-of-the-hhs-poverty-guidelines"
# area, first person, each additional person, the eight amounts as printed in the notice
T = [("48 contiguous states and the District of Columbia", "us", 15960, 5680, [15960, 21640, 27320, 33000, 38680, 44360, 50040, 55720]),
     ("Alaska", "ak", 19950, 7100, [19950, 27050, 34150, 41250, 48350, 55450, 62550, 69650]),
     ("Hawaii", "hi", 18360, 6530, [18360, 24890, 31420, 37950, 44480, 51010, 57540, 64070])]
# what the prior-guidelines table of the issuer prints for earlier years, 48 states and DC: first person, each additional, four-person
EARLIER = [(2025, 15650, 5500, 32150), (2024, 15060, 5380, 31200)]

def seal(d):
    d["sha256"] = hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest(); return d

def build():
    tables = []
    for area, code, first, add, printed in T:
        assert printed == [first + add * i for i in range(8)], area   # the printed table and the printed increment agree
        tables.append({"area": area, "code": code, "first_person_usd": first, "each_additional_person_usd": add,
                       "by_household_size_usd": {str(i + 1): v for i, v in enumerate(printed)}})
    for y, first, add, four in EARLIER: assert first + 3 * add == four
    d = {"rule_id": "frc:us-federal:hhs-poverty-guidelines-2026", "country": "US", "title": "HHS poverty guidelines for 2026: annual income by household size, three areas",
         "issuer_of_rule": "US Department of Health and Human Services, Annual Update of the HHS Poverty Guidelines, 91 FR 1797 (document 2026-00755)",
         "issuer_short": "HHS", "source_url": FR, "read_on": "2026-12-07", "effective_from": "2026-01-13", "effective_to": None,
         "effective_note": "The notice applies from 2026-01-13 unless an office administering a programme that uses the guidelines specifies a different date for that programme.",
         "currency": "USD", "unit": "per year", "tables": tables,
         "superseded_48_states": [{"year": y, "first_person_usd": a, "each_additional_person_usd": b, "four_person_usd": c,
                                   "source_url": "https://aspe.hhs.gov/topics/poverty-economic-mobility/poverty-guidelines/prior-hhs-poverty-guidelines-federal-register-references"} for y, a, b, c in EARLIER],
         "contract": {"required_qualifiers": ["the guideline year (2026)", "the household size", "the area (48 states and DC, Alaska or Hawaii)"],
                      "does_not_establish": ["which year's guidelines a programme uses on a given date: several programmes keep the earlier year's guidelines for a plan year or a fiscal year",
                                             "anyone's eligibility for any programme", "how a programme rounds a percentage of the guidelines or counts income",
                                             "the Census Bureau poverty thresholds, which are a different series"]},
         "next_update_expected": "The guidelines are updated at least once a year; the 2026 notice was signed on 13 January.",
         "machine_readable_by": MR, "verify": "https://financeratecalc.com/verify.html"}
    seal(d)
    idx = {"what": "Federal amounts published as tables, each with the notice it was read from.",
           "rules": [{"rule_id": d["rule_id"], "title": d["title"], "url": "https://financeratecalc.com/rules/us-federal/hhs-poverty-guidelines-2026.json",
                      "effective_from": d["effective_from"], "effective_to": None, "tables": len(tables), "sha256": d["sha256"]}]}
    return {"hhs-poverty-guidelines-2026.json": d, "index.json": idx}

def main():
    out = {k: json.dumps(v, indent=1, ensure_ascii=False) + "\n" for k, v in build().items()}
    if "--check" in sys.argv:
        bad = [k for k, v in out.items() if not os.path.exists(os.path.join(W, k)) or open(os.path.join(W, k), encoding="utf-8").read() != v]
        if bad: raise SystemExit("rules/us-federal is not current: " + ", ".join(bad) + "; run scripts/build_us_federal_rules.py")
        print("rules/us-federal is current"); return
    os.makedirs(W, exist_ok=True)
    for k, v in out.items(): open(os.path.join(W, k), "w", encoding="utf-8").write(v)
    print("wrote rules/us-federal/: " + ", ".join(out))

if __name__ == "__main__": main()
