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
