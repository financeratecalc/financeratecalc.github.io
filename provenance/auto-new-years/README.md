# Seven New Years

Registered 2026-12-21, before any run. The definition is the docstring of `scripts/auto_new_years.py` at the commit that added this file:

```
Seven New Years: does the same car cost more to finance in Texas and Florida every time the calendar year turns?

Definition, fixed before this reading was run. Known when it was written: data/auto-new-year.json, one New Year (2026): used
cars of model year 2023, borrowers scoring 500 to 619, three months before against three months after, rose against the
comparison states by 1.69 points in Florida and 0.96 in Texas. Not known: any figure for an earlier New Year.

  trusts    EDGAR form index, every quarter from 2019 QTR1 to the quarter of the run; form ABS-EE; trusts of the shelves in
            data/auto-offer-distribution.json whose score reads as a bureau score (same name rules as
            scripts/auto_offer_distribution.py), series years 2019 to 2026. Each trust is read once, from its earliest ABS-EE
            filing that holds an XML asset file (the pool as first reported); if that filing has none, the next, up to three.
  loans     used, not subvented (the file's flag is 0), a rate, a numeric credit score from 500 to 619, positive amount, term
            and vehicle value, a four-digit model year, borrower state TX, FL or one of the 27 comparison states (COMPARISON,
            the states whose upper line was 29.99 percent in data/auto-state-ceilings.json).
  New Years Y = 2020 to 2026. Before: originated October to December of Y-1. After: January to March of Y.
  cohorts   "two to three": model year Y-3 (the class changes in both statutes as read). "three to four": model year Y-4 (no
            change). "one to two": model year Y-2 (no change). "four to five": model year Y-5 (the class changes).
  the change for a New Year, cohort and state: median rate after minus median rate before, minus the same difference in the
            comparison states. A cell (group, cohort, period) needs 100 loans. The December-to-January change is tabulated
            the same way where each month has 50 loans, and is not part of the expectations.
  order     no figure for a shelf, a trust or a lender.

Expectations written before the run, each reported either way:
  E1  "two to three": in each of Texas and Florida the change is above zero in at least six of the seven New Years (a New
      Year without enough loans counts as not above zero), and its mean over the New Years that have a figure is at least 1.0.
  E2  "three to four": in each state the mean change over the New Years that have a figure is between -0.75 and +0.75.

What it cannot establish: that a statute caused a change. The statutes were read as they stand on 2026-12-20; their wording
in earlier years was not checked. Trusts of the same shelf in earlier years may describe their score differently. Loans that
left a pool before its first report are not in it. No loan is shown to be inside or outside a law.

    python3 scripts/auto_new_years.py --list list.json | --shard K N list.json out.json | --combine DIR LIST out.json | --selftest
```
