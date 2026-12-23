#!/usr/bin/env python3
"""data/hf-mirrors/written-before-the-data/: the forecast record as a dataset (questions, verdicts, model answers, open forecasts).

Everything is read from the files the record page reads: the registered definitions (script docstrings), the readings' data
files, and the two model runs. Nothing is typed except the card's prose. --check compares the folder with what this script
would write.
"""
import csv, io, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE); OUT = os.path.join(ROOT, "data", "hf-mirrors", "written-before-the-data")
import build_forecast_record_page as B, forecast_record_models as F


def files():
    Q = F.questions(); R = {r["written"]: r for r in B.rows()}; A1 = json.load(open(os.path.join(ROOT, "data", "forecast-record-models.json"))); A2 = json.load(open(os.path.join(ROOT, "data", "forecast-record-models-addendum-1.json")))
    raw2 = json.load(open(os.path.join(ROOT, "provenance", "forecast-record-models", "answers-addendum-1.json")))["answers"]; qs = []
    for q, e in zip(Q, B.E):
        r = R[e[3]]; qs.append({"id": q["id"], "reading": q["reading"], "subject": e[2], "run_date": r["date"], "expectation_in_short": e[3], "prompt_as_put_to_models": q["prompt"], "what_the_data_said": r["said"], "held": r["held"],
                                "definition_url": B.GH + q["reading"] + "/README.md"})
    buf = io.StringIO(); w = csv.writer(buf, lineterminator="\n"); w.writerow(["run", "model", "question_id", "answer_0_to_100", "held"])
    ma = []
    for run, A in (("first", A1), ("addendum-1", A2)):
        for m in A["models"]:
            for q in qs:
                w.writerow([run, m["model"], q["id"], "" if m["answers"][q["id"]] is None else m["answers"][q["id"]], int(q["held"])])
                ma.append({"run": run, "model": m["model"], "question_id": q["id"], "answer_0_to_100": m["answers"][q["id"]], "held": q["held"]})
    op = [{"reading": f, "subject": s, "forecast": t, "to_be_read": wh, "registered_text_url": B.GH + f + "/README.md"} for f, s, t, wh in B.OPEN]
    n = len(qs); h = sum(q["held"] for q in qs); Y = A2["yardsticks"]; tb = "\n".join(f"| {m['model']} | {m['brier']:.3f} | {m['right_side_of_50']} of {m['answered']} |" for m in A2["models"])
    card = f"""---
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
and the first result stands. This dataset is that record: {n} expectations, of which {h} held and {n - h} did not, each with
the definition as registered, what the data said, and the verdict; plus the answers of three language models asked, from
the definition alone, how likely each expectation was to hold; plus {len(op)} dated forecasts that are still open.

- `questions.jsonl`: one row per expectation. `prompt_as_put_to_models` is the registered definition with the question;
  it contains no result. `held` is the verdict from the reading's data file.
- `model_answers.jsonl` (the same rows as `model_answers.csv`): one row per run, model and question; the model's probability (0 to 100) that the expectation held.
  The first run allowed too short a reply and is kept as it came out (blank where no answer was given, and its numbers for
  claude-sonnet-5-5 are not that model's answers; see the definition file); `addendum-1` is the usable run.
- `open_forecasts.jsonl`: forecasts about dates not yet reached. No outcome exists yet, anywhere.

Second run, Brier score (lower is better):

| Model | Brier | On the right side of 50 |
|---|---|---|
{tb}
| Answering 100 every time | {Y['always_100']:.3f} | {h} of {n} |
| Answering {100 * h / n:.0f} every time | {Y['always_share_that_held']:.3f} | {h} of {n} |

## What it is good for, and what it is not

The {n} closed questions are now published with their answers, so they are a record and a worked example, not a held-out
test: a model trained on text from after 21 December 2026 may have seen them. The open forecasts are the part no model can
have seen, and each new reading adds questions before its result exists.

It is not a score of anyone's skill. The thresholds were the author's own, several expectations rest on the same files, and
an expectation with several parts counts once, as held only if every part held. {n} questions and one attempt per model
are too few to rank models: one model asked twice scored {next(m['brier'] for m in A1['models'] if m['answered'] == n):.3f} and then {next(m2['brier'] for m2 in A2['models'] if m2['model'] == next(m['model'] for m in A1['models'] if m['answered'] == n)):.3f}. All three models are one maker's.

## How to check it

Each definition is the opening comment of a script in a commit older than the commit that carries its result; the
repository history shows the order. Source: https://github.com/financeratecalc/financeratecalc.github.io
(`scripts/build_forecast_record_page.py`, `scripts/forecast_record_models.py`, `provenance/forecast-record-models/`).
Page: https://financeratecalc.com/written-before-the-data.html

Cite as: Yetiş, Z. (2026), Written before the data, FinanceRateCalc. No lender, utility or data company funds this work.
"""
    return {"questions.jsonl": "".join(json.dumps(q, ensure_ascii=False) + "\n" for q in qs), "model_answers.csv": buf.getvalue(), "model_answers.jsonl": "".join(json.dumps(x) + "\n" for x in ma), "open_forecasts.jsonl": "".join(json.dumps(o, ensure_ascii=False) + "\n" for o in op), "README.md": card}


if __name__ == "__main__":
    Fs = files()
    if "--check" in sys.argv:
        ok = all(os.path.exists(os.path.join(OUT, k)) and open(os.path.join(OUT, k), encoding="utf-8").read() == v for k, v in Fs.items()); print("hf forecast mirror:", "ok" if ok else "STALE"); sys.exit(0 if ok else 1)
    os.makedirs(OUT, exist_ok=True)
    for k, v in Fs.items(): open(os.path.join(OUT, k), "w", encoding="utf-8").write(v)
    print("wrote", OUT, {k: len(v) for k, v in Fs.items()})
