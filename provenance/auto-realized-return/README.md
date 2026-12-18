# Interest collected and net loss by rate quarter: definition registered before the run

Registered 2026-12-18. The definition is the docstring of `scripts/auto_realized_return.py` at the commit that adds this file.

Known when it was written: the two outcome readings (`data/auto-outcomes.json`, `data/auto-outcomes-24m.json`). Not known:
any figure for interest collected; the field `actualInterestCollectedAmount` had been seen only in a list of element names
and in one sample row of the first structure probe.

Same trusts, loans, groups and quarters as the outcome readings; every monthly file for 760 days; amounts per 100 dollars of
the loan's balance at the start of the first file.

Expectation, reported either way: pooled, interest collected less net loss per 100 dollars is higher in the highest-rate
quarter than in the lowest-rate quarter, and the same holds in at least four of the five score bands.

It is not a profit figure: funding, servicing and collection costs are not in the files. The first output stands; later
changes are dated addenda here.

## Addendum 2026-12-18 (evening): two files of the first run were not read

The first output stands as `data/auto-realized-return.json` and its log shows two gateway errors: the first file of one
trust (so that trust's loans, base and amounts start from its second file) and one later monthly file of another trust (so
one month of that trust's interest and charge-offs is missing). The expectation held in that output, pooled and in five of
five score bands, but the output is incomplete by the definition.

Rerun: the same definition, with each download tried up to five times, and a trust whose first file cannot be read left out
and named instead of started from a later file. Output `data/auto-realized-return-rerun.json`. Both files are kept; a page
uses the rerun only if its log has no error, and says that a first run exists.
