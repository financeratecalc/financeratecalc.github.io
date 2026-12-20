# Where the rates stop, state by state

Registered 2026-12-20, before any run. The definition below is the docstring of `scripts/auto_state_ceilings.py` at the commit that added this file. The first output stands; any later change goes in a dated addendum here.

```
Where the rates stop, state by state: the rate each state's filed car loans pile up on and how few lie above it.

Definition, fixed before this reading was run. Known when it was written: data/auto-loan-grid.json (no used-car loan above
30%; loans lie along lines at 18%, 21%, 24%, 25% and just under 30%; the files did not say why). Not known: any figure by state.

  files, loans   those of scripts/auto_rate_steps.py (same files, checksums, filter), further needing the borrower's state as
                 a two-letter code. Used cars only.
  per state      with at least 2,000 loans: the loans; the number of issuer shelves; the highest rate and the rate 99% of
                 loans are at or below; the "upper line": the highest exact rate (to two decimals) that by itself holds at
                 least 0.5% of the state's loans; the loans at exactly that rate, on how many shelves; the share of the state's
                 loans above it; and the count of loans in each quarter-point rate bin (as in auto_loan_grid.py).
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way, from my recollection that Arkansas limits consumer loan rates to 17%
a year (to be checked against a legal source when the result is written up, whatever the result): in Arkansas no used-car
loan in the files carries a rate above 17.00%, and Arkansas has at least 2,000 loans.

What it cannot establish: what the law of any state is. An upper line can be a legal ceiling, a ceiling in a lender's own
policy, or a common rate sheet; the files show where loans stop, not why. The state is the borrower's, as filed. Loans that
banks and credit unions kept are not in the files.

    python3 scripts/auto_state_ceilings.py --shard K N out.json   --combine DIR data/auto-state-ceilings.json   --selftest
```
