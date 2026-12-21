# Refund season and a state cross-section

Registered 2026-12-21, before any run. The definition is the docstring of `scripts/auto_seasons.py` at the commit that added this file:

```
Tax-refund season and a state cross-section: three questions put to the loan files of 2019 to 2026.

Definition, fixed before this reading was run. Known when it was written: nothing from these files by calendar month, and no
share of low-score loans by state.

  trusts    the list of scripts/auto_new_years.py (same shelves, series years 2019 to 2026, each trust read once from its
            earliest ABS-EE filing with an XML asset file).
  loans     not subvented (the file's flag is 0), a rate, a numeric credit score from 300 to 850, positive amount, term and
            vehicle value. New and used together unless stated.
  bands     low: score 500 to 619. middle: 620 to 719. high: 720 to 850.
  seasons   years of origination 2020 to 2025. "Refund season": originated in February, March or April.
  Q1        for each year and band, the share of that band's loans of the year that were originated in refund season;
            and, pooled over the six years as the mean of the yearly shares, the share originated in each calendar month.
  Q2        loan-to-value (loan amount over vehicle value, percent, to the whole point, values above 250 left out): for each
            year and band, the median in refund season minus the median in the other nine months.
  Q3        used-car loans originated in 2025: for each borrower state with at least 2,000 such loans, the share with a
            score under 620. Set beside the state's 2025 FHA denial rate as published on this site (api/state/<code>.json,
            from the Home Mortgage Disclosure Act data), by Spearman rank correlation.
  order     no figure for a shelf, a trust or a lender.

Expectations written before the run, each reported either way:
  E1  the low band's refund-season share exceeds the high band's in at least five of the six years, by at least 2.0 points
      on average.
  E2  the low band's loan-to-value difference (refund season minus other months) is lower than the high band's by at least
      1.0 point on average over the six years (more money down in refund season among low scores).
  E3  the rank correlation in Q3 is at least +0.30.

What it cannot establish: market volumes. These are loans sold into securities, and when a loan was pooled depends on each
issuer's calendar; shares within a band and year are used for that reason. A correlation across states is not a cause, and
which lenders sell loans from which states shapes the low-score share.

    python3 scripts/auto_seasons.py --shard K N list.json out.json | --combine DIR LIST out.json | --selftest
```

## Result of the first run (2026-12-21), written after it

`data/auto-seasons.json`: 368 of 368 trusts read, none left out; 7,419,706 loans kept, 7,195,289 in the three bands.

**E1 did not hold.** Low-band refund-season share minus high-band: +5.30 (2020), +6.44 (2021), +0.51 (2022), -4.04 (2023), +0.76 (2024), +1.77 (2025). Above zero in five of six years, as written down, but the mean is +1.79 against the 2.0 written down. The yearly shares themselves swing from about 16% to 32% in all bands, which reflects when loans were pooled more than when people borrowed; the definition warned of this.

**E2 held.** Loan-to-value in refund season against the other months, low band minus high band: -1, 0, 0, -2, -4, -2; mean -1.5 points. Medians are to the whole point.

**E3 did not hold.** 41 states with at least 2,000 used-car loans of 2025. Rank correlation between the share of those loans with a score under 620 and the state's 2025 FHA denial rate: +0.074. No relation.

Not part of the expectations. Pooled by calendar month (mean of yearly shares): the low band's largest month is March (9.48% of its year, against 8.61% for the high band); the high band's largest are July and August (9.02% and 9.27%, against 8.41% and 8.37% for the low band).

No page was built from this reading.
