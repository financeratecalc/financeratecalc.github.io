# One model year older: the step at the statute's age class

Registered 2026-12-20, before any run. The definition is the docstring of `scripts/auto_age_step.py` at the commit that added this file:

```
One model year older: does the rate step up where the statute's class changes, and only there?

Definition, fixed before this reading was run. Known when it was written: data/auto-addon-tables.json (in Texas and Florida the
upper line of each age class sits on the statute's add-on converted to an annual rate) and data/auto-line-ltv.json. The
statutes as read on 2026-12-20: Florida allows $11 per $100 a year on a used car up to two model years old, $15 up to four,
$17 beyond; Texas $10, $12.50, $15 at the same ages. So within one state, the same lenders and the same months, a car one
model year older falls in a class with a higher ceiling. Not known: any figure by single year of age.

  files, loans   those of scripts/auto_state_ceilings.py (same files, checksums, filter, used cars), with a four-digit model
                 year; age = year of origination minus model year, 0 to 10; loan-to-value as in scripts/auto_line_ltv.py.
  groups         TX, FL, and "comparison": the 27 states whose upper line is 29.99% (COMPARISON below). CT and MD are
                 tabulated the same way and reported without an expectation (their statutes, as read, step at age 2 to 3).
  per cell       group, age and 20-point score bin from 500 to 619, with at least 100 loans: loans, median rate, median
                 loan-to-value.
  a step         for a group and a boundary (age a to a+1): over the six score bins that have both cells in that group and in
                 the comparison group, the mean, weighted by the group's loans at age a+1, of (median at a+1 minus median at
                 a). The step "against comparison" is the group's step minus the comparison group's step over the same bins
                 with the same weights.
  order          no figure for a shelf, a trust or a lender.

Expectations written before the run, each reported either way:
  E1 (rate)  the rate step against comparison is at least +0.75 points at each of: Texas age 4 to 5, Florida age 4 to 5,
             Florida age 2 to 3.
  E2 (placebo) at Florida age 3 to 4 and Texas age 3 to 4, where the class does not change, the rate step against comparison
             is between -0.5 and +0.5.
  E3 (loan size) at Florida age 2 to 3, the largest change of ceiling, the loan-to-value step against comparison is -1.0
             points or lower (a looser ceiling, less of the price of risk carried in the amount lent).

What it cannot establish: that a ceiling caused a step; cars of different ages differ and lenders treat them differently
everywhere, which is why each step is set against the same step in the comparison states. The age classes follow the
statutes as read (model year against year of sale). No loan is shown to be inside or outside a law.

    python3 scripts/auto_age_step.py --shard K N out.json   --combine DIR data/auto-age-step.json   --selftest
```

A correction recorded with this registration: an earlier plan was to compare Indiana loans before and after 1 July 2020, on the belief that Indiana raised its ceiling to 25% on that date. The texts read on 2026-12-20 (the enrolled Senate Bill 395 of 2020 on legiscan.com and the current section on syfert.com) show the 25% figure with no change of rate in 2020; that act prohibited precomputed sales and added a prepaid finance charge. The Indiana comparison was dropped for that reason.

## Result of the first run (2026-12-20), written after it

`data/auto-age-step.json`: 47 of 47 files handled, none left out; 198,026 used-car loans to borrowers scoring 500 to 619 in Texas, Florida, Connecticut, Maryland and the 27 comparison states.

**E1 (rate) did not hold as written: two of three cells.** Rate step against comparison: Florida age 2 to 3 +3.20 (held); Texas 4 to 5 +0.82 (held); Florida 4 to 5 -0.16 (did not hold).

**E2 (placebo) did not hold.** Florida 3 to 4: -0.75; Texas 3 to 4: -0.56; both outside the half point written down. The comparison states have a step of their own there (+0.87 to +0.89) that Texas and Florida do not share.

**E3 (loan size) did not hold; the sign is the opposite.** Florida 2 to 3: loan-to-value step against comparison +1.52 points, where -1.0 or lower was expected. In these files the loan does not shrink against the car where the ceiling loosens.

Not part of the expectations, reported as found. Texas age 2 to 3, where the statute as read goes from $10 to $12.50: +2.15 against comparison. Median rate for these borrowers by age: Florida 17.68% (age 1), 17.89% (2), 20.73% (3), 20.92% (4), 22.25% (5); Texas 17.46%, 17.81%, 19.81%, 20.03%, 22.20%; comparison 20.55%, 20.55%, 20.42%, 21.28%, 22.68%. So on cars up to two model years old these borrowers carry a median rate about 2.7 points lower in Texas and Florida than in the comparison states, and from three years on the three groups are within about one point. Share of each group's low-score loans that are on cars up to two years old: Texas 23.7%, Florida 19.3%, comparison 22.2% (computed from the by-age counts in the data file). Connecticut and Maryland have too few loans per cell for a step in most bins and are in the data file only.

What this does and does not show: the step at two to three years is large in both states and absent in the comparison states, at the age where both statutes change class. The step at four to five years is clear in Texas only. The prediction taken from Melzer and Schroeder for loan size is not borne out at this boundary; their finding concerned dealer-financed loans, and these files are loans sold into securities.

Page: section "One model year older" of `car-loan-rates-where-they-stop-by-state.html`.

## Correction, 2026-12-23

Mississippi and Minnesota were among the 27 comparison states. Their statutes also set the ceiling by the age of the car (Code 63-19-43; Statutes 53C.09), so they should not have been. The figures above stand as they came out. The seven-New-Years reading was recomputed without the two states in `provenance/auto-law-birthday/`: Texas 7 of 7, mean +1.22; Florida 7 of 7, mean +1.75.
