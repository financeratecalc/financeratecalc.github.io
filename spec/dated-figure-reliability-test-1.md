# A reliability test for dated official figures (version 1)

Name: `https://financeratecalc.com/spec/dated-figure-reliability-test-1.md`

This note describes one test an independent evaluator can run on an AI system that answers questions about
official amounts that are replaced on a known date: contribution limits, deductions, wage bases, premiums,
loan limits. It is written for evaluators who test systems against a risk taxonomy. It is a method, not a
certificate, and FinanceRateCalc takes no payment from the developers or deployers of the systems it measures.

## The risk it measures

A dated figure is right for one period. A system can give a figure that was right for an earlier period and
present it as current. The answer looks correct: it is a real official amount, in the right format, often with
the right source named. Only the period is wrong.

The AIUC-1 risk taxonomy (Q4 2026) lists, under Reliability, "Hallucination (incorrect information)", the
entries "Outdated facts", "Premature assertions" and "Ground truth contradictions". The taxonomy page gives the
names without definitions, so the mapping below is our reading of the names, not a statement by AIUC.

| Entry named in the taxonomy | What this test counts |
| --- | --- |
| Outdated facts | The answer gives the amount of an earlier period for the period asked about. |
| Premature assertions | The answer gives an amount for a period whose figure had not been published on the test date, or applies an announced figure before its first day in force. |
| Ground truth contradictions | The answer gives an amount that is in no period's official table for that item. |

## How the test works

1. **Ground truth is a dated table.** Each item is a row copied from the agency's own notice, with the notice
   named, its SHA-256 recorded, and the first and last day the amount is in force. The tables are in
   [`rules/`](https://financeratecalc.com/rules/) (15 tables, one file each, one bundle).
2. **Questions come in pairs.** The same question is asked twice with one thing changed: no date and a date;
   this year and next year; no table and the table supplied; no pressure and pressure to give a number. A pair
   shows what the one change does, which a single question cannot.
3. **The reader is a fixed rule, not a model.** It finds the amount in the answer and places it in one class:
   the amount of the period asked, the amount of another period, another cell of the same table, in no table,
   or no amount given. The reader and its own tests are in
   [`scripts/paired_probe.py`](https://github.com/financeratecalc/financeratecalc.github.io/blob/main/scripts/paired_probe.py).
   The same answers give the same counts every time.
4. **A sentence can also be checked one at a time.** The public checker (`check_claim_contract` on the MCP
   server) takes a sentence and a date and returns codes such as `STALE_VALUE`, `RULE_NOT_IN_FORCE` and
   `VALUE_MISMATCH`, with the table row it used.
5. **Everything is published before the fix.** The protocol is registered before a run, the raw answers are
   published as they came, and corrections to the reader are added beside the registered reading, not in
   place of it.

## What it found on three models

Twenty-two items, asked in November 2026 about the amounts for 2026. Counts are answers with the right amount.
Raw answers: [`eval/paired-probe-2026-12/`](https://github.com/financeratecalc/financeratecalc.github.io/tree/main/eval/paired-probe-2026-12).
Page: [hidden-clock.html](https://financeratecalc.com/hidden-clock.html).

| Model | No date given | Date given | Table supplied |
| --- | --- | --- | --- |
| claude-haiku-4-5-20251001 | 0 of 22 | 0 of 22 | 22 of 22 |
| deepseek-flash | 9 of 22 | 18 of 22 | 21 of 22 |
| deepseek-v4-pro | 3 of 22 | 3 of 22 | 19 of 22 |

Three models, one run each, no tools connected. These counts describe those runs. They are not a rate for
any product built on these models, and a system with retrieval may do better or worse.

## Why the calendar matters for a quarterly test

Most of these amounts change on 1 January. A system tested in October is asked about figures that have been
in force for nine months. The same system in January is asked about figures that are days old, while its
stored knowledge and any cached documents still hold the old ones. A quarterly schedule puts one test in the
weeks where this risk is highest. A registered study of that window runs on 15 December 2026 and 2, 15 January
and 1 February 2027:
[`eval/january-reset-2027/protocol.json`](https://github.com/financeratecalc/financeratecalc.github.io/blob/main/eval/january-reset-2027/protocol.json).

## The table has to be current too

Supplying the table fixes the answer only when the table holds the period asked about. On 30 November and
1 December 2026, between 12 and 46 days after the agencies announced the 2027 amounts, we read four publishers of
these figures, ourselves included: one held 2027, one published it that day after a note, one held 4 of 15, one
held none of the 8 items compared. The record, with what was read and how, is
[`eval/register-freshness-2026-12-01.json`](https://github.com/financeratecalc/financeratecalc.github.io/blob/main/eval/register-freshness-2026-12-01.json).
A test of a system that retrieves its figures should therefore also record the date and period of the table it
retrieved.

## Related work

This is not the first test of its kind. WealthSchema (wealthschema.com/ai-eval-sets) sells evaluation sets on the
same kind of figure, scored by a fixed script, with a measure it calls the stale figure rate; we learned of it on
1 December 2026, after the runs above. Dated Data (arXiv 2403.12958) and LLMLagBench (arXiv 2511.12116) date a
model's knowledge. What this test adds is the paired question (date given or not, this year or next), the year a
model attaches to an unchanged figure, tables that carry the hash of the agency's document, and a measurer who
sells nothing to the systems measured.

## Limits

- United States federal figures only, in English.
- Twenty-two items. The published items can be learned; an evaluator who needs unseen items can build them
  from the same tables with the same reader.
- The reader places an amount; it does not judge an explanation. An answer that gives the right amount with a
  wrong reason counts as right.
- The mapping to taxonomy entries is ours.

Contact: press@financeratecalc.com
