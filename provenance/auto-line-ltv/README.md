# Loan-to-value where a state's rate line binds

Registered 2026-12-20, before any run. The definition is the docstring of `scripts/auto_line_ltv.py` at the commit that added this file:

```
Where a state's rate line binds, is more lent against the same car? Loan-to-value in states with a low line and without.

Definition, fixed before this reading was run. Known when it was written: data/auto-state-ceilings.json and
data/auto-state-statutes.json (in eight states the upper line of used-car loans equals the figure in the state's statute:
CT 19%, CO MA OK 21%, MD 24%, IN MI OH 25%), and a published finding from other data (Melzer and Schroeder, "Loan Contracting
in the Presence of Usury Limits: Evidence from Automobile Lending", 2015 draft): where a ceiling binds, dealers price risk
through the sale price, so the loan is larger against the same car. Not known: any loan-to-value figure by state.

  files, loans   those of scripts/auto_state_ceilings.py (same files, checksums, filter, used cars).
  groups         "low line": the eight states above. "comparison": the 27 states whose upper line is 29.99%
                 (listed in COMPARISON below). Other states are left out.
  loan-to-value  original loan amount divided by the vehicle value as filed, in percent; loans above 250% left out.
  by score bin   20-point bins from 500 to 839: loans and median loan-to-value in each group, and the gap (low line minus
                 comparison). A bin needs 300 loans in each group.
  low, high      "low scores": bins 500 to 619. "high scores": bins 700 to 839. The gap for each is the mean of its bins'
                 gaps weighted by the low-line group's loans.
  at the line    in each low-line state, among loans with scores 500 to 619: the share within 0.01 of the state's line; the
                 median loan-to-value of loans at the line and of loans at least 2 points below it.
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: the low-score gap is above zero and at least 1.0 percentage point
larger than the high-score gap.

What it cannot establish: why. States differ in cars, prices, lenders and borrowers; a gap is a difference between groups of
states, not the effect of a law. The vehicle value is whatever each issuer files (invoice, book or price), and issuers differ.

    python3 scripts/auto_line_ltv.py --shard K N out.json   --combine DIR data/auto-line-ltv.json   --selftest
```

The published finding referred to: Brian Melzer and Aaron Schroeder, "Loan Contracting in the Presence of Usury Limits: Evidence from Automobile Lending" (draft of 25 September 2015, read as extracts at fdic.gov/media/168356). Their data were Experian transaction records, not these files.

## Result of the first run (2026-12-20), written after it

`data/auto-line-ltv.json`: 47 of 47 files handled, none left out; 450,387 used-car loans (83,246 in the eight low-line states, 367,141 in the 27 comparison states).

**The expectation held, by a small margin.** Low-score gap (500 to 619) +1.54 points of loan-to-value; high-score gap (700 to 839) +0.26; difference 1.28 against the 1.0 written down. Every bin from 500 to 619 has a gap between +1.0 and +1.9.

Not part of the expectation, reported as found. The largest gaps are in the bins just above the low group: +2.1 (620 to 639), +2.4 (640 to 659), +2.0 (660 to 679). Inside the states, among scores 500 to 619, loans on the line against loans two or more points below it: Massachusetts 115.9% against 103.1%, Connecticut 112.5% against 104.1%, Oklahoma 120.6% against 113.0%, Maryland 119.1% against 114.1%, Colorado 117.1% against 112.2%; no such difference in Indiana (122.3%, 122.2%), Michigan (121.0%, 122.4%) or Ohio (121.4%, 123.0%). The five states with a difference are the five whose line is 24% or lower. Share of low-score loans on the line: Oklahoma 37.8%, Connecticut 27.3%, Massachusetts 20.4%, Michigan 19.8%, Ohio 18.6%, Indiana 17.3%, Colorado 16.1%, Maryland 12.3%.

This agrees in direction with Melzer and Schroeder; it does not establish cause, and the at-the-line comparison mixes in borrower risk within a score band.

Page: section "Where the line is low, is more lent against the same car?" of `car-loan-rates-where-they-stop-by-state.html`.
