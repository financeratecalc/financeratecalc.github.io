#!/usr/bin/env python3
"""rules/eu-cbam/: three figures of the EU Carbon Border Adjustment Mechanism that are published with a date.

1. The price of a CBAM certificate for each quarter of 2026, as the Commission prints it on its price page
   (Implementing Regulation (EU) 2025/2548: the volume-weighted average of the clearing prices of EU ETS auctions).
2. The mark-up added to a default value, by year, as the introductory part of Annex I to Implementing Regulation
   (EU) 2025/2621 states it after its replacement by Implementing Regulation (EU) 2026/1740.

3. The CBAM factor by year, as Article 10a(1a) of Directive 2003/87/EC states it.

Not here, on purpose: the default values themselves (Annex I, one table per country) and the benchmarks of Implementing
Regulation (EU) 2025/2620. They are needed for a cost per tonne and are not
written into a rule file until each cell has been compared with the Official Journal text.

  python3 scripts/build_eu_cbam_rules.py [--check]
"""
import hashlib, json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W = os.path.join(R, "rules", "eu-cbam")
MR = "FinanceRateCalc, from the public source named; not an official file of the issuer; CC BY 4.0; corrections: https://financeratecalc.com/corrections.html"
PRICE_PAGE = "https://taxation-customs.ec.europa.eu/carbon-border-adjustment-mechanism/price-cbam-certificates_en"
R2548 = "http://data.europa.eu/eli/reg_impl/2025/2548/oj"
R2621 = "http://data.europa.eu/eli/reg_impl/2025/2621/oj"
R1740 = "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=OJ:L_202601740"
# quarter of import, first day, last day, date the page gives for publication, price in euro as printed (None: not yet printed)
Q = [("2026-Q1", "2026-01-01", "2026-03-31", "2026-04-07", "75.36"),
     ("2026-Q2", "2026-04-01", "2026-06-30", "2026-07-06", "75.28"),
     ("2026-Q3", "2026-07-01", "2026-09-30", "2026-10-05", "82.32"),
     ("2026-Q4", "2026-10-01", "2026-12-31", "2027-01-04", None)]
# year from, year to (None: onwards), mark-up in percent for cement, hydrogen, aluminium, iron and steel; fertilisers have one figure
MARKUP = [(2026, 2026, 10), (2027, 2027, 20), (2028, None, 30)]
FERTILISER = 1
D87 = "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:02003L0087-20240301"
# year, CBAM factor in percent, as the sentence of Article 10a(1a) prints it
FACTOR = [(2026, "97.5"), (2027, "95"), (2028, "90"), (2029, "77.5"), (2030, "51.5"), (2031, "39"), (2032, "26.5"), (2033, "14")]

def seal(d):
    d["sha256"] = hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest(); return d

def price():
    assert [q[1] for q in Q] == sorted(q[1] for q in Q) and all(a[2] < b[1] for a, b in zip(Q, Q[1:]))
    for q in Q:
        if q[4] is not None: assert len(q[4].split(".")[1]) == 2 and q[3] > q[2]      # two decimals, published after the quarter ends
    return seal({"rule_id": "frc:eu-cbam:certificate-price-2026", "country": "EU", "title": "Price of a CBAM certificate for goods imported in each quarter of 2026",
        "issuer_of_rule": "European Commission, Directorate-General for Taxation and Customs Union, price page under Implementing Regulation (EU) 2025/2548",
        "issuer_short": "European Commission", "source_url": PRICE_PAGE, "legal_basis_url": R2548, "read_on": "2026-12-07",
        "read_note": "Read from a copy of the price page stored on 2026-12-02. The page prints the price in euro without a unit; a certificate corresponds to one tonne of CO2 equivalent under Regulation (EU) 2023/956.",
        "effective_from": "2026-01-01", "effective_to": "2026-12-31", "currency": "EUR", "unit": "per certificate",
        "cells": [{"quarter_of_import": q, "from": a, "to": b, "publication_date_on_page": p, "price_eur": (float(v) if v is not None else None),
                   "printed": v is not None} for q, a, b, p, v in Q],
        "method": ["Each quarterly price is the average of the clearing prices of the EU ETS auctions of that quarter, each weighted by the volume auctioned; cancelled auctions are left out (Article 1).",
                   "The price is calculated in euro and rounded to the nearest cent.",
                   "The price of a quarter applies to certificates for emissions in goods imported during that quarter."],
        "next_change": {"what": "From 1 January 2027 the Commission calculates a price every calendar week instead of every quarter (Article 5); the page then stops being a table of four figures.",
                        "from": "2027-01-01", "fourth_quarter_2026": "The page gives 4 January 2027 as the date for the fourth quarter of 2026; no figure is printed yet."},
        "contract": {"required_qualifiers": ["the quarter in which the goods were imported", "the year 2026"],
                     "does_not_establish": ["the cost of importing anything: that also needs the embedded emissions, the benchmark and the CBAM factor",
                                            "the price of an EU ETS allowance on any day", "a price for 2027", "a forecast", "tax, customs or legal advice"]},
        "machine_readable_by": MR, "verify": "https://financeratecalc.com/verify.html"})

def markup():
    assert all(a[1] is not None and a[1] + 1 == b[0] for a, b in zip(MARKUP, MARKUP[1:])) and MARKUP[-1][1] is None
    assert [m[2] for m in MARKUP] == sorted(m[2] for m in MARKUP)
    return seal({"rule_id": "frc:eu-cbam:default-value-mark-up", "country": "EU", "title": "Mark-up added to a CBAM default value, by year of import",
        "issuer_of_rule": "European Commission, Implementing Regulation (EU) 2025/2621 of 16 December 2025, Annex I as replaced by Implementing Regulation (EU) 2026/1740 of 20 July 2026 (OJ 31.7.2026)",
        "issuer_short": "European Commission", "source_url": R1740, "amends_url": R2621, "read_on": "2026-12-07",
        "read_note": "Read from a copy of the EUR-Lex text stored on 2026-11-06. The same percentages stood as column headings in the annex of 16 December 2025.",
        "effective_from": "2026-01-01", "effective_to": None, "unit": "percent added to the default value in the column 'total emissions'",
        "cells": [{"sector": "cement, hydrogen, aluminium, iron and steel", "year_from": a, "year_to": b, "mark_up_percent": p} for a, b, p in MARKUP]
               + [{"sector": "fertilisers", "year_from": 2026, "year_to": None, "mark_up_percent": FERTILISER}],
        "quoted": ["the mark-up shall be 10 % for the year 2026, 20 % for the year 2027 and 30 % for the year 2028 and onwards.",
                   "For goods in the fertiliser sector, the mark-up shall be 1 % for the year 2026 and onwards."],
        "history": [{"date": "2025-12-31", "what": "Implementing Regulation (EU) 2025/2621 published; Annex I printed, beside each default value, three further columns with the mark-up already added for 2026, 2027 and 2028 onwards."},
                    {"date": "2026-07-31", "what": "Implementing Regulation (EU) 2026/1740 published; it replaces Annex I and Annex IV in full and applies from 1 January 2026. The three pre-calculated columns are gone; the percentages are stated in the introductory part and the final value is calculated in the CBAM Registry."}],
        "stale_markers": ["a table that prints a column '2026 (with mark-up)' beside a default value reproduces the annex as it stood before 31 July 2026",
                          "a page that states default values and names only Implementing Regulation (EU) 2025/2621, without 2026/1740, may predate the replacement of the annexes"],
        "next_change": {"what": "The mark-up for goods other than fertilisers goes from 10 % to 20 %.", "from": "2027-01-01",
                        "review": "Article 2 of Implementing Regulation (EU) 2025/2621 says the regulation is to be revised in 2027 at the latest."},
        "contract": {"required_qualifiers": ["the year of import", "the sector of the good"],
                     "does_not_establish": ["any default value: those are in Annex I, one table per country of origin", "whether an importer may or must use a default value",
                                            "the cost of importing anything", "tax, customs or legal advice"]},
        "machine_readable_by": MR, "verify": "https://financeratecalc.com/verify.html"})

def factor():
    v = [float(x) for _, x in FACTOR]
    assert [y for y, _ in FACTOR] == list(range(2026, 2034)) and v == sorted(v, reverse=True)
    return seal({"rule_id": "frc:eu-cbam:cbam-factor", "country": "EU", "title": "CBAM factor by year: the share of free allocation that remains for goods covered by the mechanism",
        "issuer_of_rule": "Directive 2003/87/EC of the European Parliament and of the Council, Article 10a(1a), consolidated text of 1 March 2024",
        "issuer_short": "EU Directive 2003/87/EC", "source_url": D87, "read_on": "2026-12-08",
        "read_note": "Read from a copy of the consolidated text of 1 March 2024 stored on 2026-11-07. Amendments to the directive after that date were not read; trade press of December 2025 and later prints the same percentages.",
        "effective_from": "2026-01-01", "effective_to": "2033-12-31", "unit": "percent",
        "cells": [{"year": y, "cbam_factor_percent": float(x)} for y, x in FACTOR],
        "quoted": ["shall be equal to 97,5 % in 2026, 95 % in 2027, 90 % in 2028, 77,5 % in 2029, 51,5 % in 2030, 39 % in 2031, 26,5 % in 2032 and 14 % in 2033.",
                   "From 2034, no CBAM factor shall apply."],
        "next_change": {"what": "The factor goes from 97.5 % to 95 %.", "from": "2027-01-01"},
        "contract": {"required_qualifiers": ["the year"],
                     "does_not_establish": ["that an importer pays 2.5 % of anything in 2026: the factor multiplies the benchmark that is deducted, not the emissions that are charged",
                                            "the benchmark of any good", "the cross-sectoral correction factor", "the cost of importing anything", "tax, customs or legal advice"]},
        "machine_readable_by": MR, "verify": "https://financeratecalc.com/verify.html"})

def build():
    out = {"cbam-certificate-price-2026.json": price(), "cbam-default-value-mark-up.json": markup(), "cbam-factor.json": factor()}
    out["index.json"] = {"what": "EU Carbon Border Adjustment Mechanism: figures published with a date, each with the text it was read from.",
                         "rules": [{"rule_id": v["rule_id"], "title": v["title"], "url": "https://financeratecalc.com/rules/eu-cbam/" + k,
                                    "effective_from": v["effective_from"], "effective_to": v["effective_to"], "sha256": v["sha256"]} for k, v in out.items()]}
    return out

def main():
    out = {k: json.dumps(v, indent=1, ensure_ascii=False) + "\n" for k, v in build().items()}
    if "--check" in sys.argv:
        bad = [k for k, v in out.items() if not os.path.exists(os.path.join(W, k)) or open(os.path.join(W, k), encoding="utf-8").read() != v]
        if bad: raise SystemExit("rules/eu-cbam is not current: " + ", ".join(bad) + "; run scripts/build_eu_cbam_rules.py")
        print("rules/eu-cbam is current"); return
    os.makedirs(W, exist_ok=True)
    for k, v in out.items(): open(os.path.join(W, k), "w", encoding="utf-8").write(v)
    print("wrote rules/eu-cbam/: " + ", ".join(out))

if __name__ == "__main__": main()
