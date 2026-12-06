#!/usr/bin/env python3
"""rules/us-states/min-wage-history.json: the general state minimum wage in sixteen states as dated periods, 2024 onward,
each period with the state page its amount was read from.

Why it exists: when an assistant states a wrong rate for one of these states, the wrong rate is usually a real rate
of another year (eval/state-wage-probe-2026-12/reading-amount-year.json). This file lets anyone map a stated amount
to the period it belonged to.

Every amount was seen on the state's own domain (labor agency, governor, legislature) through searches restricted to
that domain on 2026-12-06. No amount comes from a secondary report. The 2027 amounts must equal the cells of
rules/us-states/min-wage-2027-01-01.json; the script fails if they do not.

  python3 scripts/build_state_wage_history.py           write the file
  python3 scripts/build_state_wage_history.py --check   fail if the file differs from what this script writes
"""
import hashlib, json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W = os.path.join(R, "rules", "us-states")
MR = "FinanceRateCalc, from the public source named; not an official file of the issuer; CC BY 4.0; corrections: https://financeratecalc.com/corrections.html"
RULE = json.load(open(os.path.join(W, "min-wage-2027-01-01.json"), encoding="utf-8"))
U27 = {c["postal"]: c["source_url"] for c in RULE["cells"]}; A27 = {c["postal"]: c["amount"] for c in RULE["cells"]}
AZ = "https://www.azica.gov/labor-department"; CT = "https://portal.ct.gov/dol/divisions/wage-and-workplace-standards"
ME = "https://www.maine.gov/labor/labor_laws/minimumwagefaq/"; MT = "https://erd.dli.mt.gov/labor-standards/wage-and-hour-payment-act/state-minimum-wage"
NE = "https://dol.nebraska.gov/webdocs/getfile/18bc2309-85ed-4957-b072-e899caeaca99"; NJ = "https://www.nj.gov/labor/wageandhour/assets/PDFs/MW-571_MinWageFlier.pdf"
RI = "https://dlt.ri.gov/regulation-and-safety/labor-standards/minimum-wage"; VT = "https://labor.vermont.gov/rights-and-wages"
MIL = "https://legislature.michigan.gov/Laws/MCL?objectName=MCL-408-934"; MIN = "https://www.michigan.gov/mcda/labor-market-information/michigans-labor-market-news/2025/02/06/mi-minimum-wage"
VAP = "https://doli.virginia.gov/programs/labor-law/payment-of-wage/"
# postal: [(effective_from, amount, source_url, note)]; "27" stands for the 2027 cell of the rule file
H = {
 "AZ": [("2024-01-01", 14.35, AZ, ""), ("2025-01-01", 14.70, AZ, ""), ("2026-01-01", 15.15, AZ, ""), "27"],
 "CA": [("2024-01-01", 16.00, "https://www.dir.ca.gov/iwc/MW-2025.pdf", ""), ("2025-01-01", 16.50, "https://www.dir.ca.gov/iwc/MW-2025.pdf", ""),
        ("2026-01-01", 16.90, "https://www.dir.ca.gov/DIRNews/2025/2025-118.html", ""), "27"],
 "CO": [("2024-01-01", 14.42, "https://cdle.colorado.gov/sites/cdle/files/2024%20COMPS%20Order%20%2339%20Poster%20English%20%5Baccessible%5D.pdf", ""),
        ("2025-01-01", 14.81, "https://cdle.colorado.gov/dlss", ""), ("2026-01-01", 15.16, "https://cdle.colorado.gov/dlss", ""), "27"],
 "CT": [("2024-01-01", 15.69, CT, "the rate before it was $15.00 from 2023-06-01"), ("2025-01-01", 16.35, CT, ""), ("2026-01-01", 16.94, CT, ""), "27"],
 "ME": [("2024-01-01", 14.15, ME, ""), ("2025-01-01", 14.65, ME, ""), ("2026-01-01", 15.10, ME, ""), "27"],
 "MI": [("2024-01-01", 10.33, MIN, ""), ("2025-01-01", 10.56, MIN, ""), ("2025-02-21", 12.48, MIL, "changed inside the year, on 21 February 2025"), ("2026-01-01", 13.73, MIL, ""), "27"],
 "MN": [("2024-01-01", 10.85, "https://www.dli.mn.gov/news/new-year-new-minimum-wage-rates-jan-1-2025", "large-employer rate; in 2024 the state still had a lower small-employer rate"),
        ("2025-01-01", 11.13, "https://www.dli.mn.gov/news/new-year-new-minimum-wage-rates-jan-1-2025", "one rate for all employers from this date"), ("2026-01-01", 11.41, "https://www.dli.mn.gov/minwage", ""), "27"],
 "MT": [("2024-01-01", 10.30, MT, ""), ("2025-01-01", 10.55, MT, ""), ("2026-01-01", 10.85, MT, ""), "27"],
 "NE": [("2024-01-01", 12.00, NE, ""), ("2025-01-01", 13.50, NE, ""), ("2026-01-01", 15.00, NE, ""), "27",
        ("2028-01-01", 15.53, NE, "scheduled"), ("2029-01-01", 15.80, NE, "scheduled"), ("2030-01-01", 16.08, NE, "scheduled")],
 "NJ": [("2024-01-01", 15.13, NJ, "rate for most employees"), ("2025-01-01", 15.49, NJ, "rate for most employees"), ("2026-01-01", 15.92, NJ, "rate for most employees"), "27"],
 "OH": [("2024-01-01", 10.45, "https://com.ohio.gov/about-us/media-center/news/ohio-minimum-wage-to-increase-in-2024", "non-tipped employees"),
        ("2025-01-01", 10.70, "https://com.ohio.gov/about-us/media-center/news/ohio-minimum-wage-set-to-increase-in-2025", "non-tipped employees"),
        ("2026-01-01", 11.00, "https://com.ohio.gov/about-us/media-center/news/ohio+minimum+wage+set+to+increase+in+2026", "non-tipped employees"), "27"],
 "RI": [("2024-01-01", 14.00, RI, ""), ("2025-01-01", 15.00, RI, ""), ("2026-01-01", 16.00, RI, ""), "27"],
 "SD": [("2024-01-01", 11.20, "https://dlr.sd.gov/news/releases24/2024_10_22_nr_minimum_wage_increase.pdf", ""), ("2025-01-01", 11.50, "https://dlr.sd.gov/news/releases24/2024_10_22_nr_minimum_wage_increase.pdf", ""),
        ("2026-01-01", 11.85, "https://dlr.sd.gov/employment_laws/minimum_wage.aspx", ""), "27"],
 "VT": [("2024-01-01", 13.67, VT, ""), ("2025-01-01", 14.01, VT, ""), ("2026-01-01", 14.42, VT, ""), "27"],
 "VA": [("2023-01-01", 12.00, "https://doli.virginia.gov/minimum-wage-increases-to-12-00-per-hour/", "in force for two years, 2023 and 2024"),
        ("2025-01-01", 12.41, "https://doli.virginia.gov/wp-content/uploads/2024/08/Minimum-Wage-Memo-to-Employers.pdf", ""),
        ("2026-01-01", 12.77, "https://doli.virginia.gov/2025/07/29/virginia-minimum-wage-rate-increasing-effective-january-1-2026/", ""), "27", ("2028-01-01", 15.00, VAP, "scheduled")],
 "WA": [("2024-01-01", 16.28, "https://www.lni.wa.gov/news-events/article/23-29", ""), ("2025-01-01", 16.66, "https://www.lni.wa.gov/news-events/article/24-24", ""),
        ("2026-01-01", 17.13, "https://www.lni.wa.gov/news-events/article/25-36", ""), "27"],
}

def build():
    import datetime as dt
    states = []
    for c in RULE["cells"]:
        p = [(("2027-01-01", A27[c["postal"]], U27[c["postal"]], "") if x == "27" else x) for x in H[c["postal"]]]
        assert [x[0] for x in p] == sorted(x[0] for x in p), c["postal"]
        assert [x[1] for x in p] == sorted(x[1] for x in p), c["postal"] + ": a rate fell"
        was = [x[1] for x in p if x[0] == "2026-01-01"][0]; assert abs(was - c["was_amount"]) < 0.005, c["postal"] + ": 2026 rate differs from the rule file"
        per = []
        for i, (frm, amt, url, note) in enumerate(p):
            to = (dt.date.fromisoformat(p[i + 1][0]) - dt.timedelta(days=1)).isoformat() if i + 1 < len(p) else None
            e = {"effective_from": frm, "effective_to": to, "amount": amt, "source_url": url}
            if note: e["note"] = note
            per.append(e)
        states.append({"state": c["state"], "postal": c["postal"], "issuer": c["issuer"], "periods": per})
    d = {"rule_id": "frc:us-states:min-wage-history", "country": "US",
         "title": "State minimum wage, general hourly rate, as dated periods from 2024: sixteen states",
         "read_on": "2026-12-06", "currency": "USD", "unit": "per hour", "states": states,
         "contract": {"required_qualifiers": ["the state", "the dates between which the rate applied", "that it is the general state rate"],
                      "does_not_establish": ["what any worker had to be paid: tipped, youth, training, small-employer, agricultural and industry rates differ, and many cities and counties set higher rates",
                                             "rates before the first period listed for a state", "rates in states not listed", "that a period marked scheduled will not be changed by a later law",
                                             "tax, legal or financial advice"]},
         "notes": "A period with effective_to null is the last one this file knows. Periods after 2027-01-01 are in the file only where the state source prints them (Nebraska, Virginia). Michigan changed twice in 2025.",
         "machine_readable_by": MR, "verify": "https://financeratecalc.com/verify.html"}
    d["sha256"] = hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    return d

def main():
    d = build(); t = json.dumps(d, indent=1, ensure_ascii=False) + "\n"; f = os.path.join(W, "min-wage-history.json")
    n = sum(len(s["periods"]) for s in d["states"])
    if "--check" in sys.argv:
        if not os.path.exists(f) or open(f, encoding="utf-8").read() != t: raise SystemExit("rules/us-states/min-wage-history.json is not current; run scripts/build_state_wage_history.py")
        print(f"min-wage-history is current: {len(d['states'])} states, {n} periods"); return
    open(f, "w", encoding="utf-8").write(t); print(f"wrote min-wage-history.json: {len(d['states'])} states, {n} periods")

main()
