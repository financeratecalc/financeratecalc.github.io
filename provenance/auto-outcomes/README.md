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
