# Among very like car loans, does the rate go with a second signer and with income and employment checks?

Registered 2026-12-19, before any run. The definition below is the docstring of `scripts/auto_rate_signer.py` at the commit that added this file. The first output stands; any later change goes in a dated addendum here.

```
Among very like car loans, does the rate go with a second signer and with whether income and employment were checked?

Definition, fixed before this reading was run. Known when it was written: data/auto-rate-steps.json and data/auto-rate-vehicle.json.
Not known: any figure here.

  files, loans   those of scripts/auto_rate_steps.py (same files, checksums, filter).
  cell           as in auto_rate_steps.py: issuer shelf | origination month | new or used | 20-point score bin | term band |
                 band of amount financed against value; used only with at least 50 loans.
  deviation      the loan's rate less the median rate of its cell, in points.
  groups         second signer: coObligorIndicator as filed (true, false; anything else "not filed");
                 income check: obligorIncomeVerificationLevelCode as filed (the code itself; empty is "not filed");
                 employment check: obligorEmploymentVerificationCode as filed (the code itself; empty is "not filed").
                 The codes are printed as filed. Their meaning is taken from the SEC's own schedule when the result is written up.
  figures        for used and for new cars separately: loans; for each grouping the share of the variance of the deviation
                 that lies between its groups, and per group the number of loans, the median deviation and the share of loans
                 above their cell's median. Further, the same three groupings computed only inside cells in which the
                 grouping takes at least two values with 10 loans each (so that a lender that files one value for every
                 loan does not enter), with the number of such cells.
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: for used cars, inside cells where both occur, loans with a second
signer have a lower median deviation than loans without one.

What it cannot establish: that adding a signer or handing over a pay slip lowers a rate. Who brings a second signer and whose
income a lender chooses to check are not random, and the score in the cell is the first signer's only.

    python3 scripts/auto_rate_signer.py --shard K N out.json   --combine DIR data/auto-rate-signer.json   --selftest
```
