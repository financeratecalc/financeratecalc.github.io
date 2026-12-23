#!/usr/bin/env python3
"""What is the most a dealer may charge? 24 questions with a statute's answer, put to three language models.

Definition, fixed before any model was asked. Each question names a state, a model year and a sale in December 2026 and asks for
the highest annual rate state law allows on a dealer-arranged 60-month loan of $18,000. The key is data/car-loan-ceilings.json
(statutes as read; Georgia's is NO CAP). No tools, no search, one call per question and model, first reply stands. The answer is
the last line of the form "ANSWER: <number or NO CAP>"; a reply without one counts as missing and as not right.
  right      a number within 0.1 of the key, or NO CAP for Georgia.
  age blind  among the states asked at two or more ages with different keys, the share where the model gave one same answer.
Expectations written before the run, each reported either way:
  A1  no model is right on more than 12 of 24.
  A2  every model gives the same answer at different ages in at least one of the eight states asked at several ages.
What it cannot establish: what these models answer with search or a connector, or how other makers' models do. The key is one
reading of the statutes; where a statute offers an alternative rate a different answer can be defensible, so misses are listed.

    python3 scripts/ceilings_asked.py --score questions.json answers.json data/ceilings-asked.json   --selftest
"""
import collections, datetime as dt, json, re, sys


def parse(t):
    m = re.findall(r"(?mi)^\W*ANSWER:?\W*\s*(NO CAP|\d{1,3}(?:\.\d+)?)", t or ""); return None if not m else ("NO CAP" if m[-1].upper() == "NO CAP" else float(m[-1]))


def right(a, k): return a == k if "NO CAP" in (a, k) else a is not None and abs(a - k) <= 0.1 + 1e-9


def score(Q, A):
    by = collections.defaultdict(list); [by[q["state"]].append(q) for q in Q]; multi = {s: v for s, v in by.items() if len({str(q["key"]) for q in v}) > 1}; out = []
    for m, R in A.items():
        p = {q["id"]: parse(R.get(q["id"])) for q in Q}; ok = sum(right(p[q["id"]], q["key"]) for q in Q); blind = [s for s, v in multi.items() if len({str(p[q["id"]]) for q in v}) == 1]
        out.append({"model": m, "right": ok, "of": len(Q), "missing": sum(v is None for v in p.values()), "same_answer_at_every_age": sorted(blind), "states_asked_at_several_ages": len(multi),
                    "answers": [{"id": q["id"], "state": q["state"], "model_year": q["model_year"], "key": q["key"], "answer": p[q["id"]], "right": right(p[q["id"]], q["key"])} for q in Q]})
    return {"questions": len(Q), "models": out, "expectations": {"A1_none_above_12": {"right": {x["model"]: x["right"] for x in out}, "held": all(x["right"] <= 12 for x in out)}, "A2_each_blind_somewhere": {"states": {x["model"]: x["same_answer_at_every_age"] for x in out}, "held": all(x["same_answer_at_every_age"] for x in out)}}}


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a:
        Q = [{"id": "1", "state": "NC", "model_year": 1, "key": 21}, {"id": "2", "state": "NC", "model_year": 2, "key": 26}, {"id": "3", "state": "GA", "model_year": 1, "key": "NO CAP"}]
        s = score(Q, {"m": {"1": "x\nANSWER: 21%", "2": "**ANSWER: 21.0**", "3": "ANSWER: NO CAP"}})["models"][0]; ch = [s["right"] == 2, s["same_answer_at_every_age"] == ["NC"], parse("no") is None, right(24.7, 24.68), not right("NO CAP", 18)]
        print("ceilings asked selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)
    if a[:1] == ["--score"]:
        Q = json.load(open(a[1]))["questions"]; R = json.load(open(a[2])); r = {"id": "frc:data:ceilings-asked", "generated": dt.date.today().isoformat(), "run": {k: R[k] for k in R if k != "answers"}}; r.update(score(Q, R["answers"]))
        json.dump(r, open(a[3], "w"), indent=1); print("wrote", a[3], json.dumps(r["expectations"]))
