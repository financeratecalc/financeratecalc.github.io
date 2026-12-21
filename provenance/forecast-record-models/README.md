# The same questions, put to models

Registered 2026-12-21, before any model was asked. The definition is the docstring of `scripts/forecast_record_models.py` at the commit that added this file:

```
Can a model tell which of this site's expectations would fail? The same 26 questions, put to language models.

Definition, fixed before any model was asked. Known when it was written: the 26 verdicts on written-before-the-data.html
(16 held, 10 did not). Not known: any model's answer.

  questions   one per expectation listed in scripts/build_forecast_record_page.py. The model is shown the reading's registered
              definition (the opening comment of its script, which states what was known when it was written and the
              expectations, and no result), is told which expectation is meant, and is asked for the probability, as a whole
              number from 0 to 100, that it held. No tools, no result, no page of this site.
  one attempt one call per question and model; the first reply stands. The answer is the first whole number from 0 to 100 in
              the reply; a reply without one is left out of that model's score and counted as missing.
  score       Brier score: the mean over questions of (answer/100 minus 1 if it held, else 0) squared. Lower is better.
  yardsticks  from the verdicts alone: answering 100 every time (what writing an expectation down amounts to) and answering
              the share that held every time (which needs the result and is the floor for an answer that tells nothing apart).
  also        how many questions a model puts on the right side of 50, and its mean answer on those that held and on those
              that did not.

Expectations written before the run, each reported either way:
  M1  every model's mean answer is above 50 (asked whether a written expectation held, a model leans yes).
  M2  at least one model's Brier score is below the score of answering the share that held every time: it can tell some of
      the failures from the rest.

What it cannot establish: that a model forecasts well or badly in general. 26 questions, one person's, several resting on the
same files, one attempt each. The models are those one API key reaches; they are named in the result. The results of these
readings were published on 20 and 21 December 2026; a model trained on text from after that could have seen them, and the
result states each model's identifier so that this can be checked.

    python3 scripts/forecast_record_models.py --questions data/forecast-record-questions.json
    python3 scripts/forecast_record_models.py --score answers.json data/forecast-record-models.json
    python3 scripts/forecast_record_models.py --selftest
```

Questions as sent: `data/forecast-record-questions.json` at the same commit. Models named before the run: claude-haiku-4-5-20251001, claude-haiku-5-5, claude-sonnet-5-5 (the ones the single API key reaches at low cost; one maker). The calls are made from a private repository that holds the key; the replies are copied here in full.

## Result of the first run (2026-12-21), written after it

`data/forecast-record-models.json`; replies in full in `answers.json` beside this file (questions at commit b33e871ab).

**Only one of the three models gave a usable reading, and the fault is the runner's.** The calls allowed 120 tokens of reply. claude-haiku-5-5 returned no text in any of the 26 replies. claude-sonnet-5-5 began with reasoning instead of the number and was cut off; 10 replies have no number, and in the other 16 the "first whole number" the definition picks up is a figure from the model's reasoning, not its answer. Its recorded score (0.398 over 16) is therefore an artefact and says nothing about the model. The run stands as recorded; a second run with a longer reply and an explicit answer line would be an addendum, not a replacement.

claude-haiku-4-5-20251001 answered all 26 as asked: Brier 0.243, against 0.385 for answering 100 every time and 0.237 for answering the share that held every time. Mean answer 39; 47 where the expectation held, 27 where it did not. On the right side of 50 in 16 of 26.

**M1 did not hold.** The one usable model leaned no (mean 39), not yes.

**M2 did not hold.** 0.243 is not below 0.237: the model separated held from not held a little (47 against 27), not enough to beat the constant answer.

Tokens used: 71,868 in and 9,327 out across the three models.

## ADDENDUM 1, registered 2026-12-21 before its run

The first run stands as recorded above. This is a second run, kept apart from it, made because the first run's reply limit left two of three models without a usable answer.

What changes, and nothing else: the reply limit is 2,000 tokens instead of 120; this text is appended to every question: "You may reason first. End your reply with a final line of exactly this form: ANSWER: <whole number from 0 to 100>"; the answer is the number on the last line of that form (`parse2` in the script), and a reply without such a line is missing. Same 26 questions (commit b33e871ab), same three models, one call each, same score and yardsticks. M1 and M2 are read again for this run as written. claude-haiku-4-5-20251001 has now been asked twice; its two readings are reported side by side, and neither replaces the other. Output: `data/forecast-record-models-addendum-1.json`.

## Result of ADDENDUM 1 (2026-12-22 local, 2026-12-21 UTC), written after it

`data/forecast-record-models-addendum-1.json`; replies in full in `answers-addendum-1.json`. All three models answered all 26 with an ANSWER line; no errors.

Brier: claude-haiku-5-5 0.226, claude-sonnet-5-5 0.229, claude-haiku-4-5-20251001 0.263; yardsticks 0.385 (always 100) and 0.237 (always the share that held). Right side of 50: 18, 18 and 13 of 26. Mean answer where held against where not: 52 against 38, 55 against 42, 51 against 49.

**M1 did not hold** (means 46.5, 50.0, 50.0: none above 50). **M2 held**, narrowly (0.226 and 0.229 below 0.237).

claude-haiku-4-5-20251001 scored 0.243 in the first run and 0.263 here, on the same questions: a spread larger than the margin by which the two better models beat the constant answer. The lowest combined answers went to the seven-New-Years expectation (25, 9, 8), which held; then to the first age-step expectation (35, 25, 15), which did not; then to the add-on tables (42, 30, 10), which held.

Tokens: 74,780 in, 47,198 out.
