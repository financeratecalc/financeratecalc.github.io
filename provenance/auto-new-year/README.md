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
