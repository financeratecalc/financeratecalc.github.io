# Statute add-on tables in the loan files (Texas, Florida, Kentucky)

Registered 2026-12-20, before any run. The definition is the docstring of `scripts/auto_addon_tables.py` at the commit that added this file:

```
Statute tables in the loan files: do rates in Texas, Florida and Kentucky pile up on the add-on tables of their statutes?

Definition, fixed before this reading was run. Known when it was written: data/auto-state-ceilings.json (the upper line of
used-car loans is 24.68% in Texas, 26.81% in Florida, 25.00% in Kentucky), and the statute texts read on 2026-12-20: Texas
Finance Code 348.104, Florida Statutes 520.08 and Kentucky Revised Statutes 190.110 each set a maximum finance charge in
dollars per $100 per year ("add-on") by the age of the car. Converted to an annual percentage rate for equal monthly payments,
$15 over 60 months is 24.68% and $17 over 72 months is 26.81%. Not known: any figure by term or by age of car.

  files, loans   those of scripts/auto_state_ceilings.py (same files, checksums, filter, used cars), borrower state TX, FL or
                 KY, further needing a four-digit model year. Age = year of origination minus model year.
  add-on used    TX: age 0-2 $10, age 3-4 $12.50, age 5+ $15. FL: age 0-2 $11, age 3-4 $15, age 5+ $17.
                 KY: age 0 or less $11, age 1-2 $13, age 3+ $15.
  predicted      for an add-on a and a term of n months: the monthly rate r at which n equal payments of (100 + a*n/12)/n
                 have present value 100, times 1200, to two decimals.
  per group      state, add-on class and original term in months, with at least 200 loans: the loans; the predicted rate; the
                 loans within 0.01 of it; the group's upper line (the highest exact rate holding at least 0.5% of the group
                 and at least 5 loans); the share of loans more than 0.01 above the predicted rate; the highest rate.
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: in each of four groups (Texas age 5+ at 60 and at 72 months,
Florida age 5+ at 60 and at 72 months) the group has at least 200 loans and its upper line is within 0.01 of the predicted
rate (24.68, 24.10, 27.50, 26.81).

What it cannot establish: that any loan is inside or outside a law. Banks may lend under the law of their home state, the
files do not say which rule a loan was written under, and a loan above a predicted rate is not shown to be unlawful. The
age classes here are an approximation of the statutes' wording (model year against year of sale).

    python3 scripts/auto_addon_tables.py --shard K N out.json   --combine DIR data/auto-addon-tables.json   --selftest
```

Statute texts read on 2026-12-20: Texas Finance Code 348.104 (codes.findlaw.com and law.onecle.com); Florida Statutes 520.08 (flsenate.gov and codes.findlaw.com); Kentucky Revised Statutes 190.110 (law.justia.com and codes.findlaw.com, search extracts only: the classes and the $11, $13 and $15 figures were read, the full text was not).

## Result of the first run (2026-12-20), written after it

`data/auto-addon-tables.json`: 47 of 47 files handled, none left out, 157,394 used-car loans in Texas, Florida and Kentucky with a model year.

**The expectation held in all four groups.** Texas, age 5+: 60 months, predicted 24.68%, upper line 24.68% (387 of 2,247 loans within 0.01); 72 months, predicted 24.10%, upper line 24.10% (870 of 8,619). Florida, age 5+: 60 months, predicted 27.50%, upper line 27.50% (105 of 1,421); 72 months, predicted 26.81%, upper line 26.81% (298 of 8,754).

Not part of the expectation, reported as found. The lower classes show the same thing at 60 and 72 months in Florida ($11: 18.80%, 18.44%; $15: 24.68%, 24.10%) and for $12.50 in Texas (21.05%; at 72 months the line is 20.60% against a predicted 20.61%, with 1,000 loans within 0.01). Texas cars up to two model years old do not follow the $10 figure: their line is 18.00% at every common term and 45.4% of the 72-month loans lie above the converted add-on; the other ceilings a Texas contract may use were not read. At terms one or two months longer than a standard term (61, 73, 76) the line is usually the figure of the standard term below it, so many loans there lie a few hundredths above the converted figure for their own term. Kentucky: the $13 class at 72 months has its line on the predicted 21.32% (31 loans), but the $15 class does not (line 25.00% at 60 and 72 months, with 29 and 77 loans on the predicted figures and about 2% to 6% of loans above them). In every group some loans lie above the predicted rate; that is not a finding about any loan.

Page: section "A table from the statute book, found in the files" of `car-loan-rates-where-they-stop-by-state.html`.
