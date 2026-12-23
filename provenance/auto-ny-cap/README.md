# New York's pending car loan cap

Registered 2026-12-23, before any run. The definition is the docstring of `scripts/auto_ny_cap.py` at the commit that added this file:

```
New York's pending car loan cap: how many loans are above it, under each of two readings; and do loans thin out under a cap?

Definition, fixed before this reading was run. New York sets no ceiling on dealer-arranged car loans (Personal Property Law
303). Bill S5213/A8423 (in committee, 2025-2026 session) would write "sixteen dollars per one hundred dollars per annum" into
subdivision 1. Its sponsor memo says 16% a year. Two readings are measured:
  simple   16.00% a year.
  add-on   $16 per $100 of the original amount for each year of the term, the way Texas, Florida and Georgia statutes with the
           same form of words work; its annual percentage rate depends on the term (about 26.1% at 60 months, 25.5% at 72).
Known when this was written: used cars in New York, all scores together: 41.5% above 16% and 15.0% above 24%
(data/auto-state-ceilings.json); counts of loans by age of car in the states read before (scores 500 to 619 together). Not known:
any New York figure by score, for new cars, in dollars, or by term; any count by age in a narrower score band.

  files    the trusts and first filings of scripts/auto_new_years.py.
  part A   New York borrowers, new and used, not subvented, originated from 2025-01, score 300 to 850, positive amount, term
           (12 to 96 months) and vehicle value. Score bands: under 540, 540-599, 600-659, 660-719, 720 and over. Extra interest: total of level payments at
           the loan's rate minus the same at 16%, if the loan runs to term.
  part B   used, not subvented, scores 500 to 539, from 2019-01. For a state and boundary where the ceiling rises: loans at the
           older age over loans at the younger, divided by the same ratio in 19 states (OTHERS of auto_law_moves less Arkansas),
           summed over origination years as a Mantel-Haenszel ratio. Boundaries: PA, FL, MS, LA, IA two to three; MN three to
           four; TX four to five; NC four to five before 2023-10 and three to four after.
  order    no figure for a shelf, a trust or a lender.

Expectations written before the run, each reported either way:
  N1  in New York, at least 85% of loans to scores under 600 are above 16%.
  N2  at scores of 720 and over, at most 10% are.
  N3  under the add-on reading at most 15% of all the New York loans are above the ceiling, less than half the share above 16%.
  N4  part B: the ratio is at least 1.25 in Pennsylvania (ceiling 18% to 21%), and between 0.80 and 1.20 in at least five of the
      other eight boundaries.
What it cannot establish: how a court would read the bill; what lenders would do under it; that a missing loan was refused, since
only loans sold into these securities are seen; which of these loans the bill would reach (banks may lend under other law).

    python3 scripts/auto_ny_cap.py --list L | --shard K N L OUT | --combine DIR L OUT | --selftest
```

Texts read at: https://www.nysenate.gov/legislation/laws/PEP/303, https://legislation.nysenate.gov/pdf/bills/2025/S5213, https://www.nysenate.gov/legislation/bills/2025/S5213

## Result of the first run (2026-12-23), written after it

368 of 368 trusts; 30,236 New York loans. **Two of four expectations held.** N1 did not hold: 77.9% of loans to scores under 600 are above 16%, not 85%. N2 held: 2.9%. N3 held: 1.7% above the add-on reading, 37.9% above 16%. N4 did not hold: Pennsylvania 1.20, not 1.25; six of the other eight are within 0.80 to 1.20. Ratios: PA 2 to 3 1.2; FL 2 to 3 1.1; MS 2 to 3 0.92; LA 2 to 3 0.85; IA 2 to 3 0.87; MN 3 to 4 1.12; TX 4 to 5 1.16; NC before 4 to 5 1.25; NC after 3 to 4 1.66.
