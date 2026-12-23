---
license: cc-by-4.0
language: [en]
pretty_name: Written before the data (pre-registered expectations on public US data, with outcomes and model forecasts)
tags: [forecasting, pre-registration, evaluation, calibration, finance, auto-loans, electricity]
configs:
- config_name: questions
  data_files: questions.jsonl
- config_name: model_answers
  data_files: model_answers.jsonl
- config_name: open_forecasts
  data_files: open_forecasts.jsonl
---
# Written before the data

Questions whose answers did not exist when the questions were written.

Before FinanceRateCalc reads a public file (lenders' loan-level car loan filings with the SEC, the EIA's monthly electricity
files), it commits a definition and an expectation to a public git repository. Then a script anyone can run reads the file,
and the first result stands. This dataset is that record: 26 expectations, of which 16 held and 10 did not, each with
the definition as registered, what the data said, and the verdict; plus the answers of three language models asked, from
the definition alone, how likely each expectation was to hold; plus 4 dated forecasts that are still open.

- `questions.jsonl`: one row per expectation. `prompt_as_put_to_models` is the registered definition with the question;
  it contains no result. `held` is the verdict from the reading's data file.
- `model_answers.jsonl` (the same rows as `model_answers.csv`): one row per run, model and question; the model's probability (0 to 100) that the expectation held.
  The first run allowed too short a reply and is kept as it came out (blank where no answer was given, and its numbers for
  claude-sonnet-5-5 are not that model's answers; see the definition file); `addendum-1` is the usable run.
- `open_forecasts.jsonl`: forecasts about dates not yet reached. No outcome exists yet, anywhere.

Second run, Brier score (lower is better):

| Model | Brier | On the right side of 50 |
|---|---|---|
| claude-haiku-4-5-20251001 | 0.263 | 13 of 26 |
| claude-haiku-5-5 | 0.226 | 18 of 26 |
| claude-sonnet-5-5 | 0.229 | 18 of 26 |
| Answering 100 every time | 0.385 | 16 of 26 |
| Answering 62 every time | 0.237 | 16 of 26 |

## What it is good for, and what it is not

The 26 closed questions are now published with their answers, so they are a record and a worked example, not a held-out
test: a model trained on text from after 21 December 2026 may have seen them. The open forecasts are the part no model can
have seen, and each new reading adds questions before its result exists.

It is not a score of anyone's skill. The thresholds were the author's own, several expectations rest on the same files, and
an expectation with several parts counts once, as held only if every part held. 26 questions and one attempt per model
are too few to rank models: one model asked twice scored 0.243 and then 0.263. All three models are one maker's.

## How to check it

Each definition is the opening comment of a script in a commit older than the commit that carries its result; the
repository history shows the order. Source: https://github.com/financeratecalc/financeratecalc.github.io
(`scripts/build_forecast_record_page.py`, `scripts/forecast_record_models.py`, `provenance/forecast-record-models/`).
Page: https://financeratecalc.com/written-before-the-data.html

Cite as: Yetiş, Z. (2026), Written before the data, FinanceRateCalc. No lender, utility or data company funds this work.
