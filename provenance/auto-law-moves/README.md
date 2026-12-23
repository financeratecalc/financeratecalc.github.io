# A statute moved the age

Registered 2026-12-23, before any run. The definition is the docstring of `scripts/auto_law_moves.py` at the commit that added this file:

```
A statute moved the age. Did the loans move with it? And four more states read from their statutes first.

Definition, fixed before this reading was run. Statutes read on 2026-12-23; age is the year of the loan minus the model year:
  North Carolina  G.S. 25A-15(c). Contracts before 1 October 2023: 18% at one and two years, 20% at three, 22% at four, 29% at
                  five and older. From that date (S.L. 2023-60): 20% at one to three, 26% at four and five, 30% at six and
                  older. So a rate above 23% was open from age five before, and is open from age four after.
  Iowa            Code 322.19: 2% a month up to two years, 2.25% a month older (24% and 27% a year).
  Louisiana       R.S. 6:969.10: 24% up to two years, 27% up to four, 33% older.
  Pennsylvania    12 Pa.C.S. 6243(e): 18% up to two years, 21% older.
  Georgia         Code 10-1-33: $13, $15 and $17 per $100 a year by the same ages, but subsection (d) lets buyer and seller agree
                  any charge in writing above $5,000 financed. The classes should therefore leave no mark.
All five had been among this site's comparison states. The other 20 (OTHERS) were not read statute by statute: a published
50-state table and searches named no age class for them. The last expectation is a check on that.
Known when this was written: data/auto-law-birthday.json (the 25 states together by age; MS, MN, TX, FL by age), and that in
each of these states, all ages together, rates run up to 29.99%. Not known: any figure by age for any of the 25 states alone,
or for North Carolina before and after the change.

  files, loans   as in scripts/auto_law_birthday.py (scores 500 to 619, used, not subvented, from 2019-01, age 0 to 7), all 27.
  a step         for a state, a threshold and a boundary a to a+1: over strata of year (2023 split at 1 October) and 40-point
                 score band with at least 30 loans in the state and 100 in the 20 other states at both ages, the change in the
                 share of loans above the threshold less the same change in the 20 states, weighted by the state's loans at a+1.
  order          no figure for a shelf, a trust or a lender.

Expectations written before the run, each reported either way:
  E1  North Carolina before October 2023, above 23%: the step at four to five is at least 20 points, and at least 15 more than
      the step at three to four.
  E2  North Carolina from October 2023, above 23%: the step at three to four is at least 20 points, and at least 15 more than
      the step at four to five. (The break has moved one year.)
  E3  Iowa, above 24%: the step at two to three is at least 15 points.
  E4  Louisiana, above 24%: the step at two to three is at least 15 points.
  E5  Pennsylvania, above 18%: the step at two to three is at least 15 points.
  E6  Georgia, above 22.5%: the steps at two to three and at four to five are both within 10 points of zero.
  E7  none of the 20 other states has a step of 15 points or more, up or down, above 21%, at any boundary from one to two up
      to six to seven (each against the other 19; boundaries with at least 500 loans at a+1).

What it cannot establish: that a statute caused a step, or that any loan is inside or outside a law. Lenders changed other
things in October 2023 too. A state missing from E7's exceptions is not shown to have no age class.

    python3 scripts/auto_law_moves.py --list L | --shard K N L OUT | --combine DIR L OUT | --selftest
```

Statutes read at: https://www.ncleg.gov/EnactedLegislation/SessionLaws/HTML/2023-2024/SL2023-60.html, https://law.justia.com/codes/north-carolina/2022/chapter-25a/section-25a-15/, https://ncleg.gov/EnactedLegislation/Statutes/PDF/BySection/Chapter_25A/GS_25A-15.pdf, https://www.legis.iowa.gov/docs/code/322.19.pdf, https://legis.la.gov/legis/LawPrint.aspx?d=106278, https://codes.findlaw.com/pa/title-12-pacsa-commerce-and-trade/pa-csa-sect-12-6243/, https://law.justia.com/codes/georgia/title-10/chapter-1/article-2/section-10-1-33

## Result of the first run (2026-12-23), written after it

368 of 368 trusts; 1,217,736 loans in 25 states, 103,390 in North Carolina. **Six of seven expectations held.** E1 +27.0 at four to five, -4.8 at three to four. E2 +39.9 at three to four, -2.9 at four to five. E3 +21.0. E4 +24.6. E5 +39.3. E6 +0.1 and -1.7. **E7 did not hold**: Arkansas has a step of +42.9 at four to five above 21%; the other 117 state boundaries are all within 5.6 points. No explanation for Arkansas has been found.

## Forecast registered 2026-12-23, before the date it concerns

Loans filtered as above. October to December 2026 against January to March 2027, less the same change for the same model year in the 20 other states. North Carolina, share above 23%: model year 2023 at least +25 points; model year 2022 within 10 points of zero. Pennsylvania, share above 18%: model year 2024 at least +20 points. A state needs 50 loans in each period. It holds only if all three hold.

## Consequence for earlier readings

NC, IA, LA, PA and GA were comparison states in auto-age-step, auto-new-year, auto-new-years and auto-law-birthday. The first four have steps of their own, so those comparisons were not clean. The published figures stand; they have not been recomputed with the 20 states.
