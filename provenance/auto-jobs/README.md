# Local jobs and car loans

Registered 2026-12-21, before any run. The definition is the docstring of `scripts/auto_jobs.py` at the commit that added this file:

```
Local jobs and car loans: when a state's unemployment moves against the country's, do its car loan rates move too?

Definition, fixed before this reading was run. Known when it was written: data/external/state-unemployment.json (monthly
unemployment rate by state, Bureau of Labor Statistics) and nothing from the loan files by state and month.

  trusts    the list of scripts/auto_new_years.py (same shelves, series years 2019 to 2026, each trust read once from its
            earliest ABS-EE filing with an XML asset file).
  loans     not subvented, a rate, a numeric credit score from 500 to 619, positive amount, term and vehicle value, a
            two-letter borrower state, originated 2019-01 to 2025-12. Loan-to-value above 250 percent left out of that measure.
  premium   within one shelf and month of origination: a state's mean rate minus the mean rate of all states (cells of at
            least 30 loans). A state's premium for a month is the mean of those differences over shelves, weighted by the
            state's loans, where the state has at least 200 loans that month. The same for loan-to-value. Working within a
            shelf keeps the mix of lenders from standing in for a difference between states. No shelf figure is written out.
  jobs gap  the state's unemployment rate minus the median of all states' rates that month.
  changes   twelve-month changes of the premium and of the jobs gap, for every state and month that has both.
  figures   the Spearman rank correlation between the two changes over all state-months; and the mean change of the premium
            in state-months whose jobs gap rose by one point or more, fell by one point or more, or moved less.
  order     no figure for a shelf, a trust or a lender.

Expectations written before the run, each reported either way:
  E1  the rank correlation for the rate premium lies between -0.10 and +0.10 (these lenders do not price the local job market).
  E2  the rank correlation for the loan-to-value premium lies between -0.10 and +0.10.

What it cannot establish: that lenders ignore local conditions. A correlation near zero can also come from noise in monthly
state means, and lenders can respond by refusing loans, which these files of loans made cannot show.

    python3 scripts/auto_jobs.py --shard K N list.json out.json | --combine DIR LIST out.json | --selftest
```
