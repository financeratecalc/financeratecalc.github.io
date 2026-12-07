#!/usr/bin/env python3
"""rules/us-states/min-wage-other-states.json: the general minimum wage position of the thirty-four states that are
not in min-wage-2027-01-01.json (those sixteen change on 1 January 2027; none of these is known to).

Two kinds of source, marked on every row:
  state    the amount was read on the state's own page (labor agency, governor, legislature) on 2026-12-07
  federal  the amount was read on the US Department of Labor's table of state minimum wage laws (page last
           updated 2026-11-05); the state's own page has not been read yet
A row marked federal is a lead to be confirmed, not a receipt from the issuer. Nothing here comes from a secondary report.

  python3 scripts/build_state_wage_other.py [--check]
"""
import hashlib, json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W = os.path.join(R, "rules", "us-states")
MR = "FinanceRateCalc, from the public source named; not an official file of the issuer; CC BY 4.0; corrections: https://financeratecalc.com/corrections.html"
DOL = "https://www.dol.gov/agencies/whd/minimum-wage/state"
FED = 7.25
# postal, state, amount (None = no state minimum wage law), in_force_from, source_kind, source_url, scope/notes, later changes printed by the source
S = [
 ("AK", "Alaska", 14.00, "2026-07-01", "state", "https://labor.alaska.gov/lss/whhome.htm", "", [("2027-07-01", 15.00, "set by the 2024 ballot measure; adjusted for inflation each 1 January from 2028", "https://labor.alaska.gov/news/2025/news25-11.htm")]),
 ("AR", "Arkansas", 11.00, "2021-01-01", "state", "https://labor.arkansas.gov/labor/labor-standards/minimum-wage-and-overtime/", "employers with 4 or more employees", []),
 ("DE", "Delaware", 15.00, "2025-01-01", "state", "https://industrialaffairs.delaware.gov/wage-hour", "", []),
 ("FL", "Florida", 15.00, "2026-09-30", "state", "https://floridajobs.org/florida-minimum-wage", "the state page gives this rate as in force until 2027-12-31", [("2028-01-01", None, "adjusted for inflation; amount calculated in September 2027", "https://floridajobs.org/florida-minimum-wage")]),
 ("HI", "Hawaii", 16.00, "2026-01-01", "state", "https://labor.hawaii.gov/wsd/minimum-wage/", "", [("2028-01-01", 18.00, "set by statute", "https://labor.hawaii.gov/wsd/minimum-wage/")]),
 ("IL", "Illinois", 15.00, "2025-01-01", "state", "https://labor.illinois.gov/faqs/minimum-wage-overtime-faq.html", "workers aged 18 and over", []),
 ("MD", "Maryland", 15.00, "2024-01-01", "state", "https://www.labor.maryland.gov/labor/wages/wagehrfacts.shtml", "", []),
 ("MA", "Massachusetts", 15.00, "2023-01-01", "state", "https://www.mass.gov/info-details/massachusetts-law-about-minimum-wage", "", []),
 ("MO", "Missouri", 15.00, "2026-01-01", "state", "https://labor.mo.gov/dls/minimum-wage", "the state page gives this as the rate for 2026, and its wage history table and 2027 posters give the same rate for 2027-01-01 through 2027-12-31", []),
 ("NV", "Nevada", 12.00, "2024-07-01", "state", "https://labor.nv.gov/", "", []),
 ("NY", "New York", 16.00, "2026-01-01", "state", "https://dol.ny.gov/minimum-wage", "rest of the state; $17.00 in New York City, Long Island and Westchester County. The state says both rates stay the same on 2027-01-01", []),
 ("NM", "New Mexico", 12.00, "2023-01-01", "state", "https://www.dws.nm.gov/en-us/State-and-Federal-Posters", "the state page notes that certain cities and counties enforce their own higher rates", []),
 ("OR", "Oregon", 15.55, "2026-07-01", "state", "https://www.oregon.gov/boli/workers/pages/minimum-wage.aspx", "standard rate; $16.80 in the Portland metro area and $14.55 in non-urban counties; the state page gives these for 2026-07-01 through 2027-06-30", [("2027-07-01", None, "adjusted for inflation each 1 July; amount not yet on the state page", "https://www.oregon.gov/boli/workers/pages/minimum-wage.aspx")]),
 ("WV", "West Virginia", 8.75, None, "state", "https://labor.wv.gov/Wage-Hour/Minimum_Wage/Pages/default.aspx", "applies where there are six or more non-exempt employees at one work location; below that the federal rate applies; the state page gives no effective date", []),
 ("GA", "Georgia", 5.15, None, "state", "https://dol.georgia.gov/minimum-wage", "state rate; the state page says that, with limited exceptions, the federal rate applies", []),
 ("WY", "Wyoming", 5.15, None, "state", "https://dws.wyo.gov/dws-division/labor-standards/workers-and-job-seekers/faq/", "state rate (W.S. 27-4-202); the state page says most workers must be paid at least the federal rate; no effective date on the page", []),
 ("OK", "Oklahoma", 7.25, None, "state", "https://oklahoma.gov/content/dam/ok/en/labor/documents/safety-and-health/workplace-rights/wage-hour/20190114_TRANS_RUL_WH_Rules.pdf", "the state department's wage law booklet says the Oklahoma rate equals the federal rate; the state act covers employers with ten or more full-time employees at one place or over $100,000 of business a year; the $2.00 rate for other employers was read on the federal table only", []),
] + [(p, n, 7.25, None, "federal", DOL, note, []) for p, n, note in (
 )] + [
 ("KY", "Kentucky", 7.25, "2009-07-01", "state", "https://elc.ky.gov/workplace-standards/Pages/Wages-and-Hours.aspx", "", []),
 ("NH", "New Hampshire", 7.25, "2008-09-01", "state", "https://www.dol.nh.gov/inspections/wage-and-hour/minimum-wage", "state law sets the rate at the federal minimum wage; the date is from the state's minimum wage poster", []),
 ("ID", "Idaho", 7.25, "2009-07-24", "state", "https://www.labor.idaho.gov/businesses/labor-laws/labor-laws-faq/", "Idaho Code 44-1502 says the state rate tracks the federal rate; the date is from the department's Guide to Idaho Labor Laws", []),
 ("IN", "Indiana", 7.25, "2009-07-24", "state", "https://www.in.gov/dol/files/updated-pdfs-4-7-2026/Indiana2009MinimumWage.pdf", "the state law covers employers not covered by the federal law", []),
 ("IA", "Iowa", 7.25, "2008-01-01", "state", "https://www.legis.iowa.gov/docs/code/91D.1.pdf", "Iowa Code 91D.1; small retail and service establishments grossing under $300,000 a year are not required to pay it, per the state poster", []),
 ("KS", "Kansas", 7.25, None, "state", "https://www.dol.ks.gov/employers/workplace-laws/workplace-laws-faqs", "employees not covered by the federal law must be paid the Kansas rate; the state page gives no effective date", []),
 ("ND", "North Dakota", 7.25, "2009-07-24", "state", "https://www.nd.gov/labor/sites/www/files/documents/Brochures/Wage&Hour%20and%20Equal%20Emp.pdf", "the date is from the state's Minimum Wage and Work Conditions Summary poster", []),
 ("PA", "Pennsylvania", 7.25, "2009-07-24", "state", "https://www.pa.gov/agencies/dli/resources/compliance-laws-and-regulations/labor-management-relations/pennsylvania-s-minimum-wage-act/wage-faqs", "the date is from the state's minimum wage law summary poster (LLC-1)", []),
 ("UT", "Utah", 7.25, None, "state", "https://laborcommission.utah.gov/divisions/utah-antidiscrimination-and-labor-uald/wage-claim/", "the state page gives no effective date", []),
] + [
 ("NC", "North Carolina", 7.25, None, "state", "https://www.labor.nc.gov/workplace-rights/employee-rights-regarding-time-worked-and-wages-earned/minimum-wage-nc", "the state page gives no effective date", []),
 ("TX", "Texas", 7.25, "2009-07-24", "state", "https://www.twc.texas.gov/programs/wage-and-hour/texas-minimum-wage-law", "the state adopts the federal rate", []),
 ("WI", "Wisconsin", 7.25, "2009-07-24", "state", "https://dwd.wisconsin.gov/er/laborstandards/minimumwage.htm", "adult rate; the state page labels its rates as of 7/24/09", []),
] + [
 (p, n, None, None, "federal", DOL, "no state minimum wage law; employers covered by the federal law pay the federal rate", []) for p, n in (
 ("LA", "Louisiana"), ("MS", "Mississippi"))] + [
 ("AL", "Alabama", None, None, "state", "https://labor.alabama.gov/Wage_and_Hour_Info.pdf", "the state department says Alabama has no state laws governing wage and hour issues and employers follow the federal rules", []),
 ("SC", "South Carolina", None, None, "state", "https://llr.sc.gov/wage/pdf/employee.pdf", "the state department says there is no state law covering minimum wage; the federal law applies", []),
 ("TN", "Tennessee", None, None, "state", "https://lwdsupport.tn.gov/hc/en-us/articles/360000130587-Should-I-be-paid-minimum-wage", "the state department says there are no state laws regulating minimum wage", []),
]

def build():
    done = {c["postal"] for c in json.load(open(os.path.join(W, "min-wage-2027-01-01.json"), encoding="utf-8"))["cells"]}
    assert len(S) == 34 and len({x[0] for x in S}) == 34 and not ({x[0] for x in S} & done) and len(done) == 16
    cells = []
    for p, n, amt, frm, kind, url, note, later in sorted(S, key=lambda x: x[1]):
        c = {"state": n, "postal": p, "amount": amt, "in_force_from": frm, "source_kind": kind, "source_url": url,
             "federal_rate_applies_to_covered_employers": amt is None or amt < FED}
        if note: c["scope"] = note
        if later: c["later_changes_printed_by_the_source"] = [{"effective_from": d, "amount": a, "note": t, "source_url": u} for d, a, t, u in later]
        cells.append(c)
    d = {"rule_id": "frc:us-states:min-wage-other-states", "country": "US", "title": "State minimum wage, general hourly rate: the thirty-four states not changing on 1 January 2027",
         "read_on": "2026-12-07", "federal_table_last_updated": "2026-11-05", "currency": "USD", "unit": "per hour", "federal_minimum_wage": FED, "cells": cells,
         "counts": {"rows": len(cells), "read_on_the_state_page": sum(c["source_kind"] == "state" for c in cells), "read_on_the_federal_table_only": sum(c["source_kind"] == "federal" for c in cells),
                    "no_state_minimum_wage_law": sum(c["amount"] is None for c in cells)},
         "contract": {"required_qualifiers": ["the state", "the date read", "whether the row was read on the state's page or on the federal table"],
                      "does_not_establish": ["what any worker must be paid: tipped, youth, training, small-employer, agricultural and industry rates differ, and many cities and counties set higher rates",
                                             "that a row read on the federal table matches the state's own page today", "that a state will not change its rate by a law passed after the date read",
                                             "the date a rate came into force where in_force_from is null", "tax, legal or financial advice"]},
         "notes": "New York has two regional rates and Oregon three; the amount field holds the rate for the rest of the state (New York) or the standard rate (Oregon) and the scope field names the others. Missouri's page gives $15.00 for 2027 as well.",
         "machine_readable_by": MR, "verify": "https://financeratecalc.com/verify.html"}
    d["sha256"] = hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    return d

def main():
    d = build(); t = json.dumps(d, indent=1, ensure_ascii=False) + "\n"; f = os.path.join(W, "min-wage-other-states.json")
    if "--check" in sys.argv:
        if not os.path.exists(f) or open(f, encoding="utf-8").read() != t: raise SystemExit("rules/us-states/min-wage-other-states.json is not current; run scripts/build_state_wage_other.py")
        print("min-wage-other-states is current:", d["counts"]); return
    open(f, "w", encoding="utf-8").write(t); print("wrote min-wage-other-states.json:", d["counts"])
main()
