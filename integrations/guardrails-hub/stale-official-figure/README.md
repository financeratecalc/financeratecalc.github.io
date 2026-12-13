# Stale official figure: a validator for Guardrails AI

| | |
|---|---|
| Developed by | FinanceRateCalc |
| Date of development | 2026-12-14 |
| Validator type | Factuality, rule based |
| Licence | MIT (code); CC BY 4.0 (the table) |
| Input/Output | Output |

## What it does

On 1 January many official US amounts are replaced. A model, a cached answer or a document that still holds last
year's amount states it with the same confidence. The amount is not invented: it was the right one until that date.

This validator fails a text that states, for a date on or after the change, the amount that was in force before it,
for the item the sentence names. It reports the amount in force, the issuer and the rule file, and with
`on_fail="fix"` it replaces the amount. No model is called and the validator sends nothing anywhere. (The
Guardrails AI library has its own telemetry setting; that is separate from this validator.)

| Sentence, answered for 2027-03-01 | Result |
|---|---|
| The 401(k) contribution limit is $24,500. | fail; in force from 2027-01-01: $25,500 |
| For 2027, the 401(k) limit is $25,500, up from $24,500 in 2026. | pass |
| In 2026 the 401(k) limit was $24,500. | pass |
| We sold 24,500 units of the device. | pass |

## What it covers

The table is `rules/expiring.json` of FinanceRateCalc, copied unchanged (`validator/expiring.json`, SHA-256
`9990bdb871d25fbae347767540bdaad46d54469c91814de39897965ccf146cb9`): 35 amounts at the change of 1 January 2027, of which 31 change. Five families: IRS retirement plan limits,
IRS inflation adjustments (standard deduction, gift exclusion, health FSA, foreign earned income exclusion), Social
Security COLA, taxable maximum and earnings test, Medicare Part A and B amounts, FHFA conforming loan limits. Each row
names the issuer's document and two rule files with their hashes.

## Use

```python
from guardrails import Guard, OnFailAction
from validator.main import StaleOfficialFigure

guard = Guard().use(StaleOfficialFigure(as_of="2027-03-01", on_fail=OnFailAction.EXCEPTION))
guard.validate("The 401(k) contribution limit is $24,500.")      # raises, naming $25,500 and the IRS release
```

`as_of` is the date the answer is for; without it, today (UTC). It can also be passed per call in
`metadata={"as_of": "..."}`. Without Guardrails AI, `validator/core.py` has no dependencies:
`find_stale(text, as_of)` returns the findings and `fix(text, findings)` the corrected text.

## Tests and first measurement

- `python3 tests/test_core.py`: 19 sentences, no network.
- `tests/test_in_guardrails.py`: the validator inside guardrails-ai 0.11.0 with no model (fail, pass, fix,
  exception). Result in `library-test.json`.
- On 540 saved model replies to questions about the amounts in force in 2027 (two models; the questions are not
  published): 8 replies had been graded as giving the previous year's amount. The validator reported 4 of them. The
  other 4 were all one item that is not in the table (a state minimum wage). It reported none of the other 532
  replies: 300 correct answers given with the official table, and 232 closed-book replies that were correct, declined
  to answer or gave some other wrong amount.

## Limits

- It knows one change: the amount in force until 2026-12-31 and the one from 2027-01-01. An amount from an earlier
  year, or any other wrong amount, passes. In the saved replies above, 96 gave a wrong amount that was not the
  previous year's; none of those is reported.
- Only the 31 changing amounts in the table. Nothing for states, counties or other countries.
- The item is recognised from words in the same sentence. An amount whose item is named only in another sentence
  passes.
- A finding says the amount was replaced on that date. It does not say what applies to any one person: several of
  these amounts depend on which year a return, a loan or a benefit belongs to.
- The measurement is small: four reportable cases. It shows the validator works as written, not a detection rate.
- The table has to be replaced each year. Current files: https://financeratecalc.com/rules/expiring.json

Corrections: https://financeratecalc.com/corrections.html
