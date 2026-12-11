# Insurer-posted rates beside hospital-posted rates: definition (registered before the first run)

Registered 2026-12-11. Changes after the first run go in ADDENDUM files beside this one; this text is not edited.

## Question

For the same hospital, insurer, service code and setting, does the negotiated rate the insurer posts under the Transparency in
Coverage rules (45 CFR 147.212 and parallel rules) equal the negotiated rate the hospital posts under 45 CFR 180.50?

## Scope of the first probe

- Insurer: UnitedHealthcare, chosen because it appears in the hospital files of 28 of the 30 hospitals in data/hospital-rates.
- Files: UnitedHealthcare in-network rate files listed by its public directory (transparency-in-coverage.uhc.com). Stage A only
  lists files (name, date, size) and commits the list. Stage B reads at most three in-network files chosen from that list by
  the rule below; no other file is read.
- Choice rule for stage B: insured (not third-party-administrator) commercial files whose names mention a state where one of
  the 30 hospitals is, smallest first.
- Hospitals: the 30 locations in data/hospital-rates/index.json. A hospital is matched to insurer rows by the employer
  identification number in its own file name (the TIN the insurer file lists). NPIs are not used. A hospital whose file
  name carries no such number is left out and listed.
- Codes: the 86 codes in scripts/hospital_rates.py CODES.
- Insurer rows kept: negotiated_type "negotiated" or "fee schedule" with a dollar negotiated_rate, billing_class
  "institutional", no modifier. Percentages, per diems and derived amounts are listed as such and not compared.
- Hospital rows kept: payer name containing "united" or "uhc", dollar rate, no modifier.

## How the two are compared

For each hospital, code and setting: the set of insurer dollar rates and the set of hospital dollar rates for UnitedHealthcare
plans. Outcome per cell: "a rate appears on both sides" (equal within one dollar), "both post rates, none equal", "insurer only",
"hospital only". Plan names differ between the two sides and are not matched by meaning; both names are shown as posted.

## What is published

Counts of each outcome, without hospital names, in provenance/insurer-rates/. Cell-level results naming hospitals stay out of
the repository. A difference is not reported as an error by either party: contracts can carry several rates for one code
(by plan, by product, by date), and the two rules differ in what they require.

## Not done

No ranking of hospitals or insurers. No statement that anyone breaks a rule. No paid model runs.
