# How much of the difference between car loan rates goes with what the public files hold

Registered 2026-12-19, before any run. The definition below is the docstring of `scripts/auto_rate_explained.py` at the commit that added this file. The first output stands; any later change goes in a dated addendum here.

```
How much of the difference between car loan rates goes with what the public files hold, and how much with none of it?

Definition, fixed before this reading was run. Known when it was written: data/auto-rate-steps.json, data/auto-rate-vehicle.json
and data/auto-rate-signer.json (three readings of the spread inside narrow cells). Not known: any figure here.

  files, loans   those of scripts/auto_rate_steps.py (same files, checksums, filter), further needing a model year.
  steps          the loans are grouped more finely at each step, in this order, fixed beforehand:
                   1 new or used
                   2 + credit score, in 20-point bins
                   3 + term band (up to 60, 61-72, 73 and over)
                   4 + band of amount financed against the car's value
                   5 + issuer shelf
                   6 + month the loan was written
                   7 + the car: age band and value band of scripts/auto_rate_vehicle.py
                   8 + second signer (true, false, not filed)
                   9 + the borrower's state as filed
  measure        after each step, the share of the variance of the rate that remains inside the groups:
                 (sum of squares inside groups / (loans - groups)) / (total sum of squares / (loans - 1)).
                 Dividing by loans less groups keeps small groups from making the share fall by arithmetic alone; a group of
                 one loan adds nothing to either count. Also given: the number of groups, the share of loans in groups of
                 one, and the standard deviation that remains, in points.
  figures        for all loans, and for used and new separately (step 1 is then empty). No other cut.
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: for used cars at least a quarter of the variance remains after step 9.

What it cannot establish: what the remaining share is. Income, work history, the rest of the credit file, the dealer, the day
and any bargaining are all in it and cannot be told apart. It is not a measure of unfairness. The order of the steps decides
how much each step is credited with; only the share remaining after the last step does not depend on the order. Loans that
were not sold into these securities are not covered.

    python3 scripts/auto_rate_explained.py --shard K N out.json   --combine DIR data/auto-rate-explained.json   --selftest
```

## Result of the first run (2026-12-19), written after it

`data/auto-rate-explained.json`: 47 of 47 files handled, none left out, 799,392 loans (649,392 used, 150,000 new).

**The expectation did not hold.** For used cars 19.55% of the variance remains after step 9, less than the quarter expected. After step 8, before state, 22.14% remains. Step 9 leaves 55.5% of used-car loans alone in their group, so it rests on the others.

Used cars: standard deviation of the rate 7.27 points; after credit score 37.85% of the variance remains (4.47 points); after term 37.33%; after amount financed against value 30.72%; after issuer 25.21%; after month 24.87%; after the car 22.23%; after second signer 22.14%; after state 19.55% (3.21 points).

New cars: 5.75 points; after score 34.86%; after all steps 10.18% (1.84 points), with 51.7% of loans alone in their group at the last step.

Page: `what-explains-a-car-loan-rate.html`, built by `scripts/build_car_loan_explained_page.py`.
