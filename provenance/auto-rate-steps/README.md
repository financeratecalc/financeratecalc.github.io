# Distance of car loan rates above the lowest rates of very like loans

Registered 2026-12-19, before any run. The definition below is the docstring of `scripts/auto_rate_steps.py` at the commit that added this file. The first output stands; any later change goes in a dated addendum here.

Earlier work this does not repeat and cannot match: studies using lenders' own records, which observe the rate a lender approved and the amount added at the dealership (Grunewald, Lanning, Low and Salz; Jiang and co-authors), and the Center for Responsible Lending's 2011 estimate. The public files used here carry only the contract rate.

```
How far above the lowest rates of very like loans do the others sit, and does that distance stop at round steps?

Definition, fixed before this reading was run. Known when it was written: the offer distribution and its finer cut
(data/auto-offer-distribution.json, data/auto-offer-twins.json). Not known: any figure of this reading.

Background, not a finding of this reading: studies with lenders' own records describe a rate the lender approves and an amount
a dealer may add up to a limit. The public files carry only the rate on the contract. This reading asks whether the contract
rates alone show a step. It cannot say what any step is caused by.

  files, loans   those of scripts/auto_offer_twins.py (same asset files, checksums compared, same filter), with a usable term
                 and value, an origination month and a numeric credit score.
  cell           issuer shelf | origination month | new or used | credit score in a 20-point bin | term band | band of amount
                 financed against the car's value. A cell is used only with at least 50 loans.
  floor          the 10th percentile (nearest rank) of the rates in the cell.
  distance       rate less the cell's floor, in points, rounded to 0.01, for loans at or above the floor.
  figures        pooled over all cells, and separately for terms up to 60 months and longer: the number of cells and loans;
                 the share of loans at the floor (distance 0.00); the share in each 0.25-point interval (lo, hi] up to 5
                 points and above; the distance half, three quarters and nine tenths of loans are at or below; and for each
                 boundary c from 1.00 to 3.50 in steps of 0.25 the cliff index: the share in (c - 0.25, c] divided by the
                 share in (c, c + 0.25].
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: pooled, the largest cliff index among the boundaries 1.00 to 3.50
falls at 2.00 or at 2.50.

What it cannot establish: that a distance is an amount added by a dealer, or anything a dealer or a lender did. Loans in one
cell still differ in income, the car and the exact score, term and value, and all of that is in the distance. Rates are often
set on a grid, which by itself makes distances fall on quarter points; the cliff index compares neighbouring intervals for
that reason and does not count quarter points.

    python3 scripts/auto_rate_steps.py --shard K N out.json   --combine DIR data/auto-rate-steps.json   --selftest
```

## Result of the first run (2026-12-19), written after it

`data/auto-rate-steps.json`: 47 of 47 files handled, none left out, 799,392 loans read into 33,097 cells, of which 3,580 cells from 15 shelves had at least 50 loans (523,294 loans at or above their cell's floor).

**The expectation did not hold.** Pooled, the largest cliff index among the boundaries 1.00 to 3.50 is at 1.00 (1.325), not at 2.00 (1.080) or 2.50 (1.228). No boundary shows a pooled index above 1.33: there is no clear step in the pooled distances.

What the pooled figures show instead is how unlike the loans in one cell still are: half of the loans sit 3.45 points or more above their cell's floor and 38.9% sit more than 5 points above it. A distance of that size cannot be read as anything added to a rate.

The split by term that was fixed beforehand differs. For terms up to 60 months (288 cells, 33,313 loans): 26.4% of loans are at the floor, 16.4% are in (0.75, 1.00] against 2.5% in (1.00, 1.25] (index 6.525), and half are within 1.00 point of the floor. For terms over 60 months (3,292 cells, 489,981 loans) the largest index is 1.242 at 2.25. The short-term group is small and a lender's own rate sheet with one-point rows would produce the same picture, so this reading does not say what the step at 1.00 is.
