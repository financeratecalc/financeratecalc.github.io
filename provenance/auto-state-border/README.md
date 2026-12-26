# The price of a state line

Registered 2026-12-26, before any run. The definition is the docstring of `scripts/auto_state_border.py` at the commit that added this file:

```
The price of a state line: used-car loans that match on everything filed but the state, on two sides of a border.

Definition, fixed before this reading was run. The files are the trusts and first filings of scripts/auto_new_years.py. Used
cars, not subvented, originated from 2025-01, term 12 to 96 months, positive amount and vehicle value. Two groups: low scores
(500 to 619) and high scores (720 to 850). Every pair of states that share a land or river border (corner points left out).
  match    same loan pool, quarter, 20-point score band, age of the car in years (year of the loan minus model year, 0 to 12),
           term band (up to 60, 61 to 72, over 72 months), amount against value (up to 100, 120, 140, over 140 percent) and
           value of the car (under 15,000, under 22,500, 22,500 dollars and over).
  gap      in each matching cell with loans on both sides, the mean rate of one side minus the other, weighted by
           nA x nB / (nA + nB) and averaged. Standard error from the pooled variance inside cells over the sum of weights.
  dollars  the difference in the level payment and in total interest on 20,000 dollars over 72 months at the two sides' mean rates.
  shown    pairs with at least 200 matched loans on each side. No figure for a shelf, a trust or a lender.
Known when this was written: rates by state and score without matching (data/auto-state-excess.json), where rates stop by state
(data/auto-rate-walls.json), the statutes in data/car-loan-ceilings.json. Not known: any matched gap between two states.

Expectations written before the run, each reported either way:
  P1  low scores: the widest gap among the pairs shown is at least 4 points.
  P2  high scores: the median of the absolute gaps among the pairs shown is at most 0.5 points.
  P3  low scores: where both statutes have been read and the ceilings for a three-year-old car over 72 months differ by 3 points
      or more (no ceiling counted as 30, where filed rates stop), the side with the higher ceiling has the higher rate in at
      least 80% of the pairs shown.
What it cannot establish: that the state line causes the gap. Income, the dealer, the price paid for the car and fees are not in
the match, and a lender that will not go above a ceiling may leave the riskiest borrowers out on that side, or let the dealer put
the cost into the price. The state is the borrower's as filed, not the distance to the border.

    python3 scripts/auto_state_border.py --list L | --shard K N L OUT | --combine DIR L OUT | --selftest
```

## Result (2026-12-26), written after it

368 of 368 trusts. **All three held.** P1: Missouri over Oklahoma, 4.46 points. P2: median 0.12 points over 84 pairs. P3: 28 of 31.
