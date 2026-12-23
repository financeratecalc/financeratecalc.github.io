# The age the statute names

Registered 2026-12-23, before any run. The definition is the docstring of `scripts/auto_law_birthday.py` at the commit that added this file:

```
The age the statute names: do car loan rates step up at a different age in Mississippi than in Minnesota?

Definition, fixed before this reading was run. Two states whose statutes set the ceiling by the age of the car (year of sale
minus model year) were found on 2026-12-23, after the Texas and Florida readings:
  Mississippi  Code 63-19-43, as printed in the state regulator's rate charts for 2025 and 2026: used cars up to two years
               21% a year, up to four years 26.75%, older 28.75%. The class changes at age 2 to 3 and at 4 to 5.
  Minnesota    Statutes 53C.09, as read in the 2007 edition (the 2005 to 2025 editions were seen only in extracts): up to one
               year 18%, two or three years 19.75%, older 23.25%. The class changes at age 1 to 2 and at 3 to 4. The section
               itself says a seller may proceed under section 47.59 instead, so the ceiling may not bind at all.
Both states had been placed among the 27 comparison states of auto_age_step, auto_new_year and auto_new_years, as states
without a known line. That was an error of this site's; part C measures what it changed.
Known when this was written: for both states, all ages together, that rates run up to 29.99% (data/auto-state-ceilings.json),
so neither ceiling binds every loan; the Texas and Florida results. Not known: any figure by age for either state.

  files, loans   the trusts, first filings and loan filter of scripts/auto_new_years.py (used, not subvented, score 500 to 619),
                 with every month of origination from 2019-01; age 0 to 7. Comparison: the 27 states less MS and MN.
  A cell         group, origination year, 40-point score band and age; it is used with at least 30 loans in the state and 100 in
                 the comparison.
  B step         for a state and boundary a to a+1: over the year-and-band strata with all four cells, the mean of (median at
                 a+1 minus median at a) less the same in the comparison, weighted by the state's loans at a+1. The share step is
                 the same with the share of loans above 21.00% in place of the median.
  C correction   the seven New Years of auto_new_years for Texas and Florida, two to three, recomputed with the 25 states.
  order          no figure for a shelf, a trust or a lender.

Expectations written before the run, each reported either way:
  E1  Mississippi, age 2 to 3: the rate step is at least +0.75 points.
  E2  Mississippi, age 3 to 4 (no change of class): the rate step is between -0.75 and +0.75.
  E3  Mississippi, age 2 to 3: the share of loans above 21.00% steps up by at least 10 percentage points.
  E4  Minnesota: the rate step at age 3 to 4 is larger than at age 2 to 3, the reverse of Mississippi.
  E5  with the corrected comparison, Texas and Florida stay above zero in at least six of seven New Years, mean at least 1.0.

What it cannot establish: that a statute caused a step, or that any loan is inside or outside a law (banks may lend under
their home state's law, and both statutes have alternatives).

    python3 scripts/auto_law_birthday.py --list L | --shard K N L OUT | --combine DIR L OUT | --selftest
```

Statutes read at: https://dbcf.ms.gov/wp-content/uploads/2026/03/2026-Rate-Chart.pdf, https://dbcf.ms.gov/wp-content/uploads/2025/01/2025-Rate-Chart.pdf, https://www.revisor.mn.gov/statutes/2007/cite/53C.09

## Result of the first run (2026-12-23), written after it

368 of 368 trusts, 1,829,054 loans (Mississippi 33,600; Minnesota 10,334). **All five expectations held.** E1 +1.58. E2 -0.56. E3 +44.5 points. E4 +0.31 at three to four against -0.17 at two to three. E5 Texas 7 of 7, mean +1.22; Florida 7 of 7, mean +1.75 (with the 27-state comparison: +1.14 and +1.67).

Share of loans above 21.00%, by age 2, 3, 4, 5: Mississippi 8.3, 52.5, 57.3, 63.5; Florida 0.8, 35.9, 42.3, 52.0; Minnesota 3.3, 3.4, 36.0, 41.1; Texas 0.5, 2.0, 3.8, 54.5; comparison 35.4, 34.7, 43.2, 52.1. Only Mississippi's jump in this share was an expectation; those of the other three states were noticed in the result. Minnesota's step in the median rate is small although its step in the share is large.

## Forecast registered 2026-12-23, before the date it concerns

Loans filtered as above. Before: originated October to December 2026. After: January to March 2027. For each state and the model year that changes class on 1 January 2027, the change in the share of loans above 21.00%, less the same change for the same model year in the 25 comparison states, is at least: Mississippi, model year 2024, 25 points; Florida, 2024, 20 points; Texas, 2022, 25 points; Minnesota, 2023, 15 points. A state needs 50 loans in each period; one without is reported as not readable. It holds only if every readable state holds and at least three are readable.
