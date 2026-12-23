# New Year's Day: the same car, a month later

Registered 2026-12-20, before any run. The definition is the docstring of `scripts/auto_new_year.py` at the commit that added this file:

```
New Year's Day: when the calendar year turns, does the same car cost more to finance in Texas and Florida?

Definition, fixed before this reading was run. Known when it was written: data/auto-age-step.json (borrowers scoring 500 to
619 carry a median rate about 2.7 points lower on cars up to two model years old in Texas and Florida than in the comparison
states, and the difference is gone at three) and the statutes as read on 2026-12-20, which class a used car by its model
year against the year of the sale. If the class follows the calendar, a 2023 model sold in December 2025 is two years old and
the same car sold in January 2026 is three. Not known: any figure by month of origination.

  files, loans   those of scripts/auto_state_ceilings.py (same files, checksums, filter, used cars), credit score 500 to 619,
                 model years 2021 to 2024, originated from 2025-10 to 2026-03.
  groups         TX, FL, and "comparison": the 27 states whose upper line is 29.99% (COMPARISON below).
  before, after  before: originated 2025-10, 2025-11 or 2025-12. after: 2026-01, 2026-02 or 2026-03.
  per cell       group, model year and period with at least 100 loans: loans and median rate. Also loans and median rate for
                 each single month with at least 50 loans.
  the change     for a group and model year: median rate after minus median rate before. "Against comparison": the group's
                 change minus the comparison group's change for the same model year.
  order          no figure for a shelf, a trust or a lender.

Expectations written before the run, each reported either way:
  E1  model year 2023 (two years old before, three after): the change against comparison is at least +1.5 points in Florida
      and at least +1.0 in Texas.
  E2  model years 2022 and 2024 (no class change at this New Year): the change against comparison is between -0.75 and
      +0.75 in both states.
Model year 2021 (four years old before, five after, the second class change) is reported without an expectation.

What it cannot establish: that a statute caused a change; rates move from month to month for many reasons, which is why each
change is set against the same cars in the comparison states. The month of origination is as filed. No loan is shown to be
inside or outside a law.

    python3 scripts/auto_new_year.py --shard K N out.json   --combine DIR data/auto-new-year.json   --selftest
```

## Result of the first run (2026-12-20), written after it

`data/auto-new-year.json`: 47 of 47 files handled, none left out; 33,582 loans.

**E1 did not hold as written: one of two cells.** Model year 2023, change against comparison: Florida +1.69 (held, at least 1.5 written down); Texas +0.96 (did not hold, at least 1.0 written down).

**E2 did not hold: one of four cells.** Texas 2022: +0.14 (held). Texas 2024: -1.36; Florida 2022: -0.84; Florida 2024: -1.33 (did not hold). The 2024 models, in the lowest class before and after, stayed at about 17.4% to 17.8% in both states while the same cars rose 1.52 points in the comparison states.

Month by month, model year 2023, median rate: Florida 17.73% (Oct), 17.69% (Nov), 18.00% (Dec), 20.07% (Jan), 19.34% (Feb), 21.61% (Mar); Texas 17.47%, 17.48%, 17.62%, 19.34%, 19.14%, 20.20%; comparison 19.63%, 19.15%, 19.97%, 20.12%, 20.67%, 21.37%. From December to January: Florida +2.07, Texas +1.72, comparison +0.15. The single-month comparison was not the registered measure (three months against three was) and is reported as found.

Model year 2021 (four to five years, the second class change), no expectation: Texas +0.68 against comparison, Florida +0.19.

## Forecast registered 2026-12-20, before the date it concerns

On 1 January 2027 model year 2024 passes from two years to three. Forecast: for borrowers scoring 500 to 619, the median rate on used cars of model year 2024 rises from December 2026 to January 2027 by at least 1.0 point more in Texas, and by at least 1.0 point more in Florida, than in the comparison states (same definition of groups, loans and files' filter as above; a month needs at least 50 loans in each group). To be read when asset files covering originations of both months have been filed, and reported either way.

Page: `car-loan-new-year.html`, built by `scripts/build_car_loan_new_year_page.py`.

## Correction, 2026-12-23

Mississippi and Minnesota were among the 27 comparison states. Their statutes also set the ceiling by the age of the car (Code 63-19-43; Statutes 53C.09), so they should not have been. The figures above stand as they came out. The seven-New-Years reading was recomputed without the two states in `provenance/auto-law-birthday/`: Texas 7 of 7, mean +1.22; Florida 7 of 7, mean +1.75.
