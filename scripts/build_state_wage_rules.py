#!/usr/bin/env python3
"""rules/us-states/: state minimum wages that change on 1 January 2027, one cell per state, each with the state
agency page it was read from. Kept apart from the federal rule files and their gate (as rules/world/ is).

Every amount below was found on the state's own page (labor department, governor or legislature) through searches
restricted to that state's official domain on 2026-12-06; the list of sixteen states came first from secondary
reports and no amount was taken from them. An amount seen only in a report is not written here.

  python3 scripts/build_state_wage_rules.py           write rules/us-states/min-wage-2027-01-01.json and index.json
  python3 scripts/build_state_wage_rules.py --check   fail if a file differs from what this script writes
"""
import hashlib, json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W = os.path.join(R, "rules", "us-states")
MR = "FinanceRateCalc, from the public source named; not an official file of the issuer; CC BY 4.0; corrections: https://financeratecalc.com/corrections.html"
# state, postal code, amount from 2027-01-01, amount in force through 2026-12-31, issuer, source URL, scope note
S = [
 ("Arizona", "AZ", 15.65, 15.15, "Industrial Commission of Arizona", "https://www.azica.gov/sites/default/files/2026-09/2027%20THE%20FAIR%20WAGES%20AND%20HEALTHY%20FAMILIES%20ACT_1.pdf", "the poster names an exemption for certain small businesses and a tip credit of up to $3.00"),
 ("California", "CA", 17.40, 16.90, "California Department of Industrial Relations, Labor Commissioner's Office", "https://www.dir.ca.gov/DIRNews/2026/2026-66.html", "statewide rate for all employers; fast-food, certain health-care and local rates are higher"),
 ("Colorado", "CO", 15.71, 15.16, "Colorado Department of Labor and Employment, Division of Labor Standards and Statistics", "https://cdle.colorado.gov/press-releases/press-release-colorado-minimum-wage-will-increase-to-1571/hour-in-2027", "tipped workers $12.69; local minimum wages may be higher"),
 ("Connecticut", "CT", 17.48, 16.94, "Office of the Governor of Connecticut; Connecticut Department of Labor", "https://portal.ct.gov/governor/news/press-releases/2026/08-2026/governor-lamont-announces-minimum-wage-will-increase", ""),
 ("Maine", "ME", 15.70, 15.10, "Maine Department of Labor", "https://www.maine.gov/labor/news_events/article.shtml?id=13362373", "direct service (tipped) wage $7.85"),
 ("Michigan", "MI", 15.00, 13.73, "Michigan Department of Labor and Economic Opportunity, Wage and Hour Division", "https://www.michigan.gov/leo/bureaus-agencies/ber/wage-and-hour/min-wage", "covers employers of 2 or more employees aged 16 and older; tipped rate $6.30"),
 ("Minnesota", "MN", 11.87, 11.41, "Minnesota Department of Labor and Industry", "https://www.dli.mn.gov/minwage", "all employers; 90-day training wage under age 20 is $9.68; Minneapolis and St. Paul are higher"),
 ("Montana", "MT", 11.20, 10.85, "Montana Department of Labor and Industry", "https://erd.dli.mt.gov/labor-standards/wage-and-hour-payment-act/state-minimum-wage", "a business not covered by the FLSA with gross annual sales of $110,000 or less may pay $4.00"),
 ("Nebraska", "NE", 15.26, 15.00, "Nebraska Department of Labor", "https://dol.nebraska.gov/webdocs/getfile/18bc2309-85ed-4957-b072-e899caeaca99", "youth rate for ages 14-15 is $13.50"),
 ("New Jersey", "NJ", 16.48, 15.92, "New Jersey Department of Labor and Workforce Development", "https://www.nj.gov/labor/lwdhome/press/2026/20260929_min_wage.shtml", "rate for most employees; seasonal and small employers $16.25, agricultural $15.00"),
 ("Ohio", "OH", 11.40, 11.00, "Ohio Department of Commerce, Bureau of Wage and Hour Administration", "https://com.ohio.gov/about-us/media-center/news/Ohio-Minimum-Wage-to-Increase-in-2027", "non-tipped employees; employers grossing less than $419,000 and employees under 16 fall under the federal $7.25; tipped $5.70"),
 ("Rhode Island", "RI", 17.00, 16.00, "Rhode Island Department of Labor and Training", "https://dlt.ri.gov/regulation-and-safety/labor-standards/minimum-wage", ""),
 ("South Dakota", "SD", 12.30, 11.85, "South Dakota Department of Labor and Regulation", "https://dlr.sd.gov/employment_laws/minimum_wage.aspx", "non-tipped employees; tipped $6.15"),
 ("Vermont", "VT", 14.91, 14.42, "Vermont Department of Labor", "https://labor.vermont.gov/press-release/vermont-department-labor-announces-minimum-wage-increase-starting-january-2027", "tipped $7.46"),
 ("Virginia", "VA", 13.75, 12.77, "Virginia Department of Labor and Industry; Code of Virginia § 40.1-28.10", "https://doli.virginia.gov/programs/labor-law/payment-of-wage/", ""),
 ("Washington", "WA", 17.73, 17.13, "Washington State Department of Labor & Industries", "https://www.lni.wa.gov/news-events/article/26-17", "ages 14-15 may be paid $15.07; some cities are higher"),
]

def build():
    cells = []
    for name, code, amt, was, issuer, url, scope in S:
        c = {"role": "mw_" + code.lower(), "state": name, "postal": code, "item": f"{name} state minimum wage (general rate)", "amount": amt,
             "currency": "USD", "unit": "per hour", "was_amount": was, "issuer": issuer, "source_url": url}
        if scope: c["scope"] = scope
        cells.append(c)
    d = {"rule_id": "frc:us-states:min-wage-2027-01-01", "country": "US",
         "title": "State minimum wages that change on 1 January 2027: the general hourly rate in sixteen states, with the rate in force through 31 December 2026",
         "issuer_of_rule": "each state's labor agency, governor or legislature, named in its cell", "read_on": "2026-12-06",
         "effective_from": "2027-01-01", "effective_to": None, "changes": "Most of these states adjust each 1 January; Alaska, Oregon and the District of Columbia change on 1 July and are not in this file.",
         "cells": cells,
         "contract": {"required_qualifiers": ["the state", "the date from which the rate applies", "that it is the general state rate"],
                      "does_not_establish": ["what any worker must be paid: tipped, youth, training, small-employer, agricultural and industry rates differ, and many cities and counties set higher rates",
                                             "rates in states not listed (no 1 January 2027 change was found for them; that absence was not checked state by state)",
                                             "rates from 1 July 2027", "the federal minimum wage", "tax, legal or financial advice"]},
         "notes": "Sixteen cells, sixteen sources. The earlier amount in each cell is the one the same state source gives for 2026.",
         "machine_readable_by": MR, "verify": "https://financeratecalc.com/verify.html"}
    d["sha256"] = hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    return d

def main():
    d = build(); out = {"min-wage-2027-01-01.json": json.dumps(d, indent=1, ensure_ascii=False) + "\n"}
    idx = {"what": "Amounts set by US states, each cell with the state source it was read from.",
           "rules": [{"rule_id": d["rule_id"], "title": d["title"], "url": "https://financeratecalc.com/rules/us-states/min-wage-2027-01-01.json",
                      "effective_from": d["effective_from"], "effective_to": d["effective_to"], "cells": len(d["cells"]), "sha256": d["sha256"]}]}
    hp = os.path.join(W, "min-wage-history.json")  # written by scripts/build_state_wage_history.py, which reads the file above
    if os.path.exists(hp):
        h = json.load(open(hp, encoding="utf-8"))
        idx["rules"].append({"rule_id": h["rule_id"], "title": h["title"], "url": "https://financeratecalc.com/rules/us-states/min-wage-history.json",
                             "states": len(h["states"]), "periods": sum(len(x["periods"]) for x in h["states"]), "sha256": h["sha256"]})
    op = os.path.join(W, "min-wage-other-states.json")  # written by scripts/build_state_wage_other.py
    if os.path.exists(op):
        o = json.load(open(op, encoding="utf-8"))
        idx["rules"].append({"rule_id": o["rule_id"], "title": o["title"], "url": "https://financeratecalc.com/rules/us-states/min-wage-other-states.json", "counts": o["counts"], "sha256": o["sha256"]})
    out["index.json"] = json.dumps(idx, indent=1, ensure_ascii=False) + "\n"
    if "--check" in sys.argv:
        bad = [f for f, t in out.items() if not os.path.exists(os.path.join(W, f)) or open(os.path.join(W, f), encoding="utf-8").read() != t]
        if bad: raise SystemExit("rules/us-states is not current: " + ", ".join(bad) + "; run scripts/build_state_wage_rules.py")
        print(f"rules/us-states is current: {len(d['cells'])} cells"); return
    os.makedirs(W, exist_ok=True)
    for f, t in out.items(): open(os.path.join(W, f), "w", encoding="utf-8").write(t)
    print(f"wrote rules/us-states/min-wage-2027-01-01.json ({len(d['cells'])} cells) and index.json")

main()
