# Among very like car loans, does the rate go with the car?

Registered 2026-12-19, before any run. The definition below is the docstring of `scripts/auto_rate_vehicle.py` at the commit that added this file. The first output stands; any later change goes in a dated addendum here.

```
Among very like car loans, does the rate go with the car: its age, its value, its make?

Definition, fixed before this reading was run. Known when it was written: data/auto-rate-steps.json (loans in one cell of
issuer, month, score, term and amount financed against value still differ by several points). Not known: any figure here.

  files, loans   those of scripts/auto_rate_steps.py (same files, checksums, filter), further needing a model year and a make.
  cell           as in auto_rate_steps.py: issuer shelf | origination month | new or used | 20-point score bin | term band |
                 band of amount financed against value; used only with at least 50 loans.
  deviation      the loan's rate less the median rate of its cell, in points.
  groups         age: origination year less model year (0 or less, 1-2, 3-5, 6-8, 9 and over);
                 value: the vehicle value as filed (under 15,000; 15,000-25,000; 25,000-40,000; 40,000 and over);
                 make: the manufacturer name as filed, upper-cased, letters and digits only; a make with fewer than 2,000
                 loans in cells is counted under OTHER.
  figures        for used and for new cars separately: loans; for each grouping the share of the variance of the deviation
                 that lies between its groups (between-group sum of squares over the total), and per group the number of
                 loans, the median deviation and the share of loans above their cell's median. Makes in name order, no ranking.
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: for used cars the age grouping carries a larger share of the variance
than the value grouping and than the make grouping, and the median deviation rises from each age group to the next.

What it cannot establish: that the car causes the rate. Who buys an older or a cheaper car differs in income and history that
the files do not show, and the value is on each issuer's own basis. The cell already holds amount financed against value, so
the value grouping here is the price of the car, not the down payment.

    python3 scripts/auto_rate_vehicle.py --shard K N out.json   --combine DIR data/auto-rate-vehicle.json   --selftest
```
