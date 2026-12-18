# Loan outcomes in the SEC auto loan files: definition registered before any outcome was tabulated

Registered 2026-12-16. The definition is the docstring of `scripts/auto_outcomes.py` at the commit that adds this file.

What was known when it was written: only the structure probe of the same day (`provenance/auto-performance-probe/report.json`),
which counts status fields per file and tabulates no outcome by rate, score, vehicle or state.

In short: one trust per shelf (the earliest first filed in 2024), every monthly file for about twelve months, loans of the
first file only. Like loans are the groups of `scripts/auto_state_excess.py`; inside a group loans are cut into four equal
quarters by original rate. For each quarter: share failed (charged off or repossessed), share 60 days late at any point,
net loss per 100 dollars of original loan, mean original rate.

Expectation, written before the run and reported either way: pooled, the top rate quarter fails more often than the bottom
one, and does so in more than half of the groups.

Earlier work this does not replace: the CFPB's 2021 report on subprime auto loan outcomes by lender type compared rates and
default across kinds of lender with credit bureau data; this reading compares loans inside one issuer's own book, from the
public files, for loans securitized in 2024.

What it cannot establish is in the docstring and must go on any page: a higher failure share among higher-rate loans is what
pricing for risk predicts, so the reading is the size of the loss gap against the size of the rate gap, over twelve months only.

The first output stands. Later changes are dated addenda here, with the earlier file kept.

## Addendum 2026-12-18: a second reading over about two years

The first reading stands unchanged: `data/auto-outcomes.json`, window 395 days, built 2026-12-15. Its pooled figures were
known when this addendum was written: failed 3.01% in the lowest-rate quarter and 7.69% in the highest; net loss per $100
lent $1.17 and $3.85; mean contract rates 10.33% and 17.56%.

Second reading: the same trusts, the same loans, the same groups and quarters, with every monthly file from the first
filing to 760 days after it (`--days 760`). Output `data/auto-outcomes-24m.json`. Nothing else changes; the script takes
the window as an argument and the loop over quarterly indexes is lengthened to cover it.

Expectation, written before this run and reported either way: the gap in net loss per $100 between the two end quarters
is larger than the first reading's $2.68 and smaller than twice the first reading's rate gap (2 x 7.23 = 14.46).

A trust first filed late in 2024 may not yet have 760 days of files; the number of files read per trust is in the log and
the page must say so if any trust is short.
