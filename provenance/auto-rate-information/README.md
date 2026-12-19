# How much the written rate tells about failure beyond the public fields: definition registered before the run

Registered 2026-12-18. The definition is the docstring of `scripts/auto_rate_information.py` at the commit that adds this file.

Known when it was written: the readings by rate quarter (failure shares, net loss, interest collected). Not known: any model
fit or any figure of this reading.

Same trusts, loans and outcome as the outcome reading at 760 days. Four logistic regressions on a fixed split by hash of
shelf and asset number: A the public fields, B the public fields and the rate, R the rate and the shelf, S the score and the
shelf. Figures on the test loans only: AUC pooled and by score band, and the share failed in the riskiest tenth.

Expectation, reported either way: pooled test AUC of B exceeds A by at least 0.010, and B exceeds A in every score band.

No model, coefficient or per-loan prediction is published or offered. A trust with any unread file is left out whole and
named. The first output stands; later changes are dated addenda here.

## Addendum, 2026-12-19: the first run read 8 of the 20 trusts

The first output (`data/auto-rate-information.json`) stands and is kept. Three of the five readers stopped when sec.gov
answered 403 to the quarterly index, before reading any trust, so that output covers 8 trusts (249,457 loans), not the 20 of
the definition. Its figures were seen before this addendum was written: pooled test AUC A 0.7637, B 0.7847, R 0.7759,
S 0.7289; B above A in 5 of 5 bands.

Change for the rerun, and nothing else: the readers start 45 seconds apart and ask for the quarterly index up to six times.
Trusts, loans, outcome, fields, split, models, figures and expectation are unchanged. The rerun writes
`data/auto-rate-information-rerun.json` and states how many of the 20 trusts it read.

## Addendum 2, 2026-12-19: the cause named in the first addendum was wrong

The rerun (`data/auto-rate-information-rerun.json`) read the same 8 trusts and gave the same figures. The cause was not
sec.gov refusing a busy reader. This script asked for the quarterly index of a quarter that has not begun (2027 QTR1) for
any trust first filed from July 2024 on, and treated the refusal as fatal, which ended that reader and lost the trusts it had
already read. The outcome reading asks for the same index and carries on without it; this script did not.

Change for the second rerun, and nothing else: a quarter that has not begun is not asked for and is logged. Trusts, loans,
outcome, fields, split, models, figures and expectation are unchanged. Output: `data/auto-rate-information-rerun2.json`.
