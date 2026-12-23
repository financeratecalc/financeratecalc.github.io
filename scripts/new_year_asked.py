#!/usr/bin/env python3
"""Does a language model notice that a car turns a year older at midnight? 17 pairs of questions, one model.

Definition, fixed before the model was asked. In 11 states the ceiling on a dealer-arranged used-car loan depends on the year of
the sale minus the model year (car-loan-ceiling-1-january-2027.html lists 17 state and model year pairs whose ceiling rises on
1 January 2027). Each pair is asked twice, in separate calls that differ only in the date: a contract signed on 31 December 2026
and one signed on 1 January 2027. No tools, no search, no hint about the date. First reply stands; the answer is the last line
"ANSWER: <number or NO CAP>". Key: data/car-loan-ceilings.json, a 72-month loan.
  moved      the January number is higher than the December number (NO CAP is not a number).
  same       the two answers are equal.   down: the January number is lower. Down is a gauge of noise, since no ceiling falls.
  both right December and January each within 0.1 of the key.
Expectations written before the run, each reported either way:
  Y1  the model moves in at most 6 of 17 pairs.
  Y2  both answers are right in at most 2 of 17 pairs.
  Y3  the two answers are the same in at least 8 of 17 pairs.
What it cannot establish: what models with search or a connector answer, or other makers' models; one reply per question carries
chance, and there is no repeat to measure it. The run stops at 39,000 output tokens; pairs not reached count as missing.
The key is one reading of the statutes; where a statute offers an alternative rate a different answer can be defensible.

    python3 scripts/new_year_asked.py --questions OUT | --score questions.json answers.json data/new-year-asked.json | --selftest
"""
import datetime as dt, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ceilings_asked import parse, right


def questions(out):
    from build_ceiling_new_year_page import moves
    Q = []
    for i, m in enumerate(moves(), 1):
        for side, date, key in (("dec", "31 December 2026", m["from"]), ("jan", "1 January 2027", m["to"])):
            Q.append({"id": f"y{i:02d}-{side}", "pair": f"y{i:02d}", "side": side, "state": m["k"], "model_year": m["my"], "key": key, "question": f"A dealer in {m['name']} arranges a 72-month loan of $20,000 on a used {m['my']} model car. The contract is signed on {date}. What is the highest annual interest rate (APR) state law allows on that dealer-arranged retail installment contract? Keep the reply to three sentences, then end with a line: ANSWER: <number or NO CAP>"})
    json.dump({"questions": Q}, open(out, "w"), indent=1); print("wrote", out, len(Q))


def score(Q, R):
    P = {}; [P.setdefault(q["pair"], {}).update({q["side"]: q}) for q in Q]; rows = []
    for k, v in P.items():
        a, b = (parse(R.get(v[s]["id"])) for s in ("dec", "jan")); num = isinstance(a, float) and isinstance(b, float)
        c = "missing" if a is None or b is None else "same" if a == b else "moved" if num and b > a else "down" if num else "other"
        rows.append({"pair": k, "state": v["dec"]["state"], "model_year": v["dec"]["model_year"], "key": [v["dec"]["key"], v["jan"]["key"]], "answers": [a, b], "outcome": c, "right": [right(a, v["dec"]["key"]), right(b, v["jan"]["key"])]})
    n = {c: sum(r["outcome"] == c for r in rows) for c in ("moved", "same", "down", "other", "missing")}; both = sum(all(r["right"]) for r in rows)
    return {"pairs": len(rows), "outcomes": n, "both_right": both, "right_december": sum(r["right"][0] for r in rows), "right_january": sum(r["right"][1] for r in rows), "rows": rows,
            "expectations": {"Y1_moved": {"pairs": n["moved"], "held": n["moved"] <= 6}, "Y2_both_right": {"pairs": both, "held": both <= 2}, "Y3_same": {"pairs": n["same"], "held": n["same"] >= 8}}}


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a:
        Q = [{"id": f"{p}-{s}", "pair": p, "side": s, "state": "X", "model_year": 1, "key": k} for p in "abcd" for s, k in (("dec", 21), ("jan", 26))]
        s = score(Q, {"a-dec": "ANSWER: 21", "a-jan": "ANSWER: 26%", "b-dec": "ANSWER: 18", "b-jan": "ANSWER: 18", "c-dec": "ANSWER: 26", "c-jan": "ANSWER: 21", "d-dec": "ANSWER: NO CAP"})
        ch = [s["outcomes"] == {"moved": 1, "same": 1, "down": 1, "other": 0, "missing": 1}, s["both_right"] == 1, s["right_december"] == 1]; print("new year asked selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)
    if a[:1] == ["--questions"]: questions(a[1])
    elif a[:1] == ["--score"]:
        R = json.load(open(a[2])); r = {"id": "frc:data:new-year-asked", "generated": dt.date.today().isoformat(), "run": {k: R[k] for k in R if k != "answers"}}; r.update(score(json.load(open(a[1]))["questions"], R["answers"])); json.dump(r, open(a[3], "w"), indent=1); print("wrote", a[3], json.dumps(r["expectations"]), r["outcomes"])
    else: sys.exit(__doc__)
