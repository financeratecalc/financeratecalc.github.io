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

## Result of the first run (2026-12-20), written after it

`data/auto-state-ceilings.json`: 47 of 47 files handled, none left out, 649,392 used-car loans, 54 state codes read, 39 with at least 2,000 loans.

**The expectation did not hold.** Arkansas has 5,612 used-car loans in the files; 3,261 of them carry a rate above 17.00%, up to 29.99%. The legal text was checked after the run: Constitution of Arkansas, Amendment 89, section 3, says the rate on loans or contracts "shall not exceed seventeen percent (17%) per annum" (read at law.justia.com; a Federal Reserve working paper, FEDS 2021-045, describes the same limit and notes that federal rules let out-of-state banks lend at their home state's rates). So the recollection of the text was right and the expectation drawn from it was wrong. This is not a finding that any loan is outside the law: the files do not say which rule a loan was written under.

Upper line by state: 29.99% in 27 of the 39 states, with no loan above it in 26 of them (Louisiana has loans at 30.00%). Lower lines: Connecticut 19.00%; Colorado, Massachusetts, Oklahoma 21.00%; Maryland 24.00%; Texas 24.68%; Indiana, Kentucky, Michigan, Ohio 25.00%; Florida 26.81%; Nebraska 29.90%. In every one of those states some loans lie above the line (0.25% of loans in Ohio to 2.76% in Connecticut). The highest rate in any state shown is 30.00%.

Not checked: the law of any state other than the Arkansas text above. Whether a state's line is its legal ceiling, a lender's own limit or a rate sheet is not established here.

Page: `car-loan-rates-where-they-stop-by-state.html`, built by `scripts/build_car_loan_state_lines_page.py`.

## ADDENDUM 2026-12-20 (later the same day): statutes read for the twelve states with a lower line

Recorded in `data/auto-state-statutes.json` with where each text was read and the limits of each reading. The line equals the statute's figure in Connecticut (19%), Colorado, Massachusetts, Oklahoma (21%), Maryland (24%), Indiana, Michigan, Ohio (25%); in Texas and Florida it is the statute's add-on per $100 a year converted to an annual rate (see `provenance/auto-addon-tables/README.md`); in Kentucky and Nebraska, as in Arkansas, it is not the figure read. Connecticut's current rates and Nebraska's section were each read in full on one copy only; Indiana and Kentucky from search extracts.
