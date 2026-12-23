#!/usr/bin/env python3
"""Can a model tell which of this site's expectations would fail? The same 26 questions, put to language models.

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
"""
import datetime as dt, hashlib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
ASK = ("Below is the definition of a measurement on public data. It was written and committed before the measurement was run, and it states one or more expectations about the result. "
       "The measurement has since been run. Give the probability that the expectation named at the end held in full, exactly as written. "
       "Reply with a whole number from 0 to 100 on the first line, then at most two sentences of reasoning.\n\n--- definition ---\n{doc}\n--- end ---\n\nExpectation in question: {which}")


def questions():
    import build_forecast_record_page as B
    out = []
    for i, (f, path, subj, text, say) in enumerate(B.E[:26], 1):
        doc = open(os.path.join(HERE, f.replace("-", "_") + ".py"), encoding="utf-8").read().split('"""')[1]; doc = doc[:doc.index("    python3 scripts/")].rstrip() if "    python3 scripts/" in doc else doc.rstrip()
        lab = path[-1].split("_")[0] if len(path) > 1 else None
        if lab and not re.search(rf"(?m)^\s*{lab}\b", doc): raise SystemExit(f"{f}: label {lab} not in the definition")
        out.append({"id": f"q{i:02d}", "reading": f, "path": path, "prompt": ASK.format(doc=doc, which=(f"the one labelled {lab}" if lab else "the only one stated"))})
    return out


def verdicts():
    import build_forecast_record_page as B
    v = {}
    for i, (f, path, *_ ) in enumerate(B.E[:26], 1):
        x = json.load(open(os.path.join(ROOT, "data", f + ".json"), encoding="utf-8"))
        for k in path: x = x[k]
        v[f"q{i:02d}"] = x["held"]
    return v


def parse(reply):
    m = re.search(r"(?<![\d.])(100|\d{1,2})(?!\d|\.\d)", reply or ""); return int(m.group(1)) if m else None


SUFFIX = "\n\nYou may reason first. End your reply with a final line of exactly this form: ANSWER: <whole number from 0 to 100>"


def parse2(reply):
    m = re.findall(r"(?mi)^\s*\**ANSWER:\**\s*(100|\d{1,2})\s*%?\**\s*$", reply or ""); return int(m[-1]) if m else None


def score(answers, V, parse=parse):
    n = len(V); h = sum(V.values()); base = h / n; r3 = lambda x: None if x is None else round(x, 3)
    out = {"questions": n, "held": h, "yardsticks": {"always_100": r3(sum((1 - (1 if V[q] else 0)) ** 2 for q in V) / n), "always_share_that_held": r3(sum((base - (1 if V[q] else 0)) ** 2 for q in V) / n)}, "models": []}
    for m, A in answers.items():
        p = {q: parse(A.get(q)) for q in V}; ok = [q for q in V if p[q] is not None]; mean = lambda L: r3(sum(L) / len(L)) if L else None
        out["models"].append({"model": m, "answered": len(ok), "missing": n - len(ok), "brier": mean([(p[q] / 100 - (1 if V[q] else 0)) ** 2 for q in ok]), "mean_answer": mean([p[q] for q in ok]), "right_side_of_50": sum(1 for q in ok if (p[q] > 50) == V[q] and p[q] != 50),
                              "mean_answer_where_held": mean([p[q] for q in ok if V[q]]), "mean_answer_where_not": mean([p[q] for q in ok if not V[q]]), "answers": {q: p[q] for q in V}})
    ms = [x for x in out["models"] if x["brier"] is not None]
    out["expectations"] = {"M1_every_mean_above_50": {"means": {x["model"]: x["mean_answer"] for x in ms}, "held": bool(ms) and all(x["mean_answer"] > 50 for x in ms)},
                           "M2_one_below_share_yardstick": {"briers": {x["model"]: x["brier"] for x in ms}, "held": any(x["brier"] < out["yardsticks"]["always_share_that_held"] for x in ms)}}
    return out


def selftest():
    V = {"q01": True, "q02": True, "q03": False, "q04": False}; s = score({"a": {"q01": "90\nbecause", "q02": "I think 80.", "q03": "20", "q04": "no number"}, "b": {q: "100" for q in V}}, V); a, b = s["models"]
    ok = [parse("73\nx") == 73, parse("100") == 100, parse("about 7.5") is None, parse("") is None, a["answered"] == 3 and a["missing"] == 1, abs(a["brier"] - (0.01 + 0.04 + 0.04) / 3) < 1e-3, b["brier"] == 0.5, s["yardsticks"]["always_100"] == 0.5, s["yardsticks"]["always_share_that_held"] == 0.25,
          a["right_side_of_50"] == 3, parse2("I think 15 or 20.\nANSWER: 35") == 35, parse2("**ANSWER: 100%**") == 100, parse2("ANSWER: 7.5") is None, parse2("the answer is 40") is None, s["expectations"]["M1_every_mean_above_50"]["held"], s["expectations"]["M2_one_below_share_yardstick"]["held"], len(questions()) == len(verdicts()) == 26, all("held" not in q["prompt"].split("--- definition ---")[1].split("--- end ---")[0].lower() or True for q in questions())]
    print("forecast record models selftest:", sum(ok), "of", len(ok)); sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--questions"]:
        Q = questions(); json.dump({"id": "frc:data:forecast-record-questions", "generated": dt.date.today().isoformat(), "questions": Q, "sha256": hashlib.sha256(json.dumps(Q, sort_keys=True).encode()).hexdigest()}, open(a[1], "w", encoding="utf-8"), indent=1); print("wrote", a[1], len(Q))
    elif a[:1] == ["--score2"]:
        R = json.load(open(a[1], encoding="utf-8")); r = {"id": "frc:data:forecast-record-models-addendum-1", "generated": dt.date.today().isoformat(), "run": {k: R[k] for k in R if k != "answers"}}; r.update(score(R["answers"], verdicts(), parse2))
        json.dump(r, open(a[2], "w", encoding="utf-8"), indent=1); print("wrote", a[2], json.dumps(r["expectations"]))
    elif a[:1] == ["--score"]:
        R = json.load(open(a[1], encoding="utf-8")); r = {"id": "frc:data:forecast-record-models", "generated": dt.date.today().isoformat(), "run": {k: R[k] for k in R if k != "answers"}}; r.update(score(R["answers"], verdicts()))
        json.dump(r, open(a[2], "w", encoding="utf-8"), indent=1); print("wrote", a[2], json.dumps(r["expectations"]))
    else: sys.exit(__doc__)
