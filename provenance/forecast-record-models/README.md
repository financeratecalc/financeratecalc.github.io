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
