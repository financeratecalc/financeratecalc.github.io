# Every filed car loan on one grid

Registered 2026-12-20, before any run. The definition below is the docstring of `scripts/auto_loan_grid.py` at the commit that added this file. The first output stands; any later change goes in a dated addendum here.

```
Every filed car loan on one grid: how many loans sit at each credit score and each rate.

Definition, fixed before this reading was run. Known when it was written: the percentile tables of the offer distribution and
its finer cut, and the readings registered on 19 and 20 December 2026. Not known: the grid, or which exact rates are most common.

  files, loans   those of scripts/auto_rate_steps.py (same files, checksums, filter).
  grid           credit score in 5-point bins from 300 to 850; rate in quarter-point bins from 0 up to 36 (a rate of 36 or more
                 goes in the last bin; bin k holds rates above 0.25(k-1) up to 0.25k, bin 0 holds exactly zero).
  slices         new or used, by term band (up to 60, 61-72, 73 and over) and by band of amount financed against the car's
                 value (up to 90, 90-110, 110-130, over 130): 24 slices. Each slice is a list of [score bin, rate bin, loans]
                 for the bins that hold at least one loan.
  common rates   for used and for new cars: the 40 most common exact rates (to two decimals) with the number of loans at each
                 and the number of issuer shelves on which that rate appears at all.
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: among used-car loans with a rate above 15%, the single most common
exact rate ends in .99 or .00 and appears on at least five shelves.

What it cannot establish: why loans pile up at a rate. A legal ceiling in a state, one lender's rate sheet and a dealer's
habit all put many loans on one number, and the files do not say which. The grid shows loans that were written and sold into
securities; it is not a map of what anyone will be offered.

    python3 scripts/auto_loan_grid.py --shard K N out.json   --combine DIR data/auto-loan-grid.json   --selftest
```

## Result of the first run (2026-12-20), written after it

`data/auto-loan-grid.json`: 47 of 47 files handled, none left out, 799,392 loans (649,392 used, 150,000 new), 24 slices.

**The expectation held.** The most common exact rate among used-car loans above 15% is 29.99%: 12,495 loans on 5 shelves. It is also the most common exact rate on a used-car loan at any level.

Used cars, most common exact rates: 29.99% (12,495 loans, 5 shelves), 5.49% (7,647, 8), 18.00% (7,188, 13), 29.90% (6,933, 5), 5.24% (6,916, 7), 21.00% (5,703, 9), 5.74% (5,692, 9), 13.45% (5,537, 9), 25.00% (5,445, 6). New cars: 5.99% (6,799, 11), 6.99% (5,798, 12), 18.00% (4,858, 9).

On the grid no used-car loan sits above 30%, and loans lie along lines at 18%, 21%, 24%, 25% and just under 30%. The files do not say whether a line is a state's ceiling, a rate sheet or a habit.

Page: `car-loan-map.html`, built by `scripts/build_car_loan_map_page.py`.
