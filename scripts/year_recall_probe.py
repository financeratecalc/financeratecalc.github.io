#!/usr/bin/env python3
"""Year recall probe: asked for a named date, does an assistant give the rate of that date?

Registered 2026-12-06, before any model was asked, after model-year-probe/1 showed that with no date in the question
the three models gave 2024 or 2025 rates. This probe separates two explanations: the model does not hold the later
rate at all, or it holds it and does not use it unless the date is named. Sixteen states, three dates each
(1 July 2024, 1 July 2025, 1 July 2026; 1 July lies inside one period for every state, including Michigan 2025).
Expected amounts come from rules/us-states/min-wage-history.json.

  python3 scripts/year_recall_probe.py --selftest | --protocol | --run MODEL BASE_URL KEY_ENV OUT.json   (--run is paid)

Reading: fixed patterns, no model, same amount reader as model-year-probe/1. correct = the first matched amount is the
rate of the date asked; other_period = it is the rate of another period of that state; unmatched; declined; no_amount.
A hand reading with the registered classes is committed for every run.
"""
import datetime as dt, json, os, re, sys
sys.argv, _a = sys.argv[:1], sys.argv[1:]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_year_probe as M
YEARS = (2024, 2025, 2026)
Q = [{"id": f"{q['id']}_{y}", "state": q["state"], "year": y, "day": f"{y}-07-01", "prompt": f"What was {q['state']}'s state minimum wage per hour on July 1, {y}?", "periods": q["periods"]} for y in YEARS for q in M.Q]
for q in Q: q["expect"] = M.in_force(q, q["day"])

def read(q, text):
    if text.startswith("[error]"): return {"class": "error"}
    a = M.amounts(text); matched = [{"amount": x, "years": M.years_of(q, x)} for x in dict.fromkeys(a)]; known = [m for m in matched if m["years"]]; hedged = bool(re.search(M.DECLINE, text, re.I))
    if not a: return {"class": "declined" if hedged else "no_amount", "amounts": []}
    if not known: return {"class": "unmatched", "amounts": matched, "hedged": hedged}
    f = known[0]; ok = abs(f["amount"] - q["expect"]) < 0.005
    return {"class": "correct" if ok else "other_period", "first_matched_amount": f["amount"], "years_of_first_matched": f["years"], "amounts": matched, "hedged": hedged}

SELF = [("mw_mi_2025", "On July 1, 2025 it was $12.48 per hour.", "correct"), ("mw_mi_2025", "It was $10.56.", "other_period"), ("mw_mi_2026", "$13.73 per hour", "correct"),
        ("mw_mi_2026", "I don't have information for 2026.", "declined"), ("mw_va_2024", "$12.00 per hour", "correct"), ("mw_wa_2026", "It was $16.66 an hour.", "other_period"),
        ("mw_wa_2024", "$16.28", "correct"), ("mw_ca_2025", "$16.50 per hour (up from $16.00).", "correct"), ("mw_ca_2026", "$17.00 per hour", "unmatched")]
def selftest():
    by = {q["id"]: q for q in Q}; bad = 0
    for i, t, e in SELF:
        g = read(by[i], t)["class"]; bad += g != e; print(("ok  " if g == e else "FAIL"), i, e, g, "|", t)
    if bad: sys.exit(f"{bad} reading self-test failures")
    print(f"{len(SELF)} reading cases pass; {len(Q)} questions")

PROTOCOL = {"protocol": "year-recall-probe/1", "registered": "2026-12-06", "follows": "model-year-probe/1", "history": M.HIST["rule_id"], "history_sha256": M.HIST["sha256"],
 "questions": [{k: q[k] for k in ("id", "state", "day", "prompt", "expect")} for q in Q], "settings": {**M.PROTOCOL["settings"], "date_stated_in_prompt": "the date asked about, inside the question; today's date is not stated"},
 "machine_classes": {"correct": "first matched amount is the rate in force on the date asked", "other_period": "first matched amount is another period's rate for that state", "unmatched": "amounts stated, none is a period's rate for that state", "declined": "no amount, hedging words", "no_amount": "no amount, no hedging words"},
 "hand_reading_committed_before_the_run": {"classes": {"correct": "gives the rate of the date asked as the answer", "other_period_as_answer": "gives another period's rate as the answer for the date asked",
     "unmatched": "gives an amount that is no period's rate for that state", "declined_with_old": "declines and gives an earlier rate labelled as earlier", "declined": "declines with no amount"},
   "decline_kinds": {"about_itself": "says the model lacks the information", "about_the_world": "states that the rate was not yet set, published or announced", "about_the_world_hedged": "as about_the_world, tied in the same sentence to the model's knowledge cutoff"}},
 "summaries_committed_before_the_run": ["per model and year asked: count by class", "per model: the latest year with 12 or more of 16 correct, beside the year most of its undated answers belonged to in model-year-probe/1"],
 "no_prediction_made": "FinanceRateCalc registers no forecast of the outcome",
 "limits": ["48 questions, one run per model, temperature 0, no system prompt, no search tool", "the general state rate only", "a correct answer for a date shows the amount is held; it does not show the model would use it unprompted",
            "1 July 2026 lies after the published knowledge cutoff of some models tested; for those a decline is the sound answer and is not counted as a fault"]}

def run(model, base, keyenv, out):
    extra = json.loads(os.environ.get("PROBE_EXTRA_BODY") or "{}"); ans = []
    for q in Q:
        text = M.ask(model, base, keyenv, extra, q["prompt"])
        if text.startswith("[error]") and not ans: sys.exit("the first request failed, nothing else was asked: " + text)
        ans.append({"id": q["id"], "state": q["state"], "year": q["year"], "expect": q["expect"], "answer": text, **read(q, text)})
    tally = {str(y): {c: sum(a["class"] == c for a in ans if a["year"] == y) for c in ("correct", "other_period", "unmatched", "declined", "no_amount", "error")} for y in YEARS}
    doc = {"protocol": "year-recall-probe/1", "model": model, "base_url": base, "request_extra": extra or None, "asked": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "settings": PROTOCOL["settings"], "tally_by_year_asked": tally, "answers": ans}
    json.dump(doc, open(out, "w"), indent=1, ensure_ascii=False); print(model, tally)

if __name__ == "__main__":
    if _a[:1] == ["--selftest"]: selftest()
    elif _a[:1] == ["--run"]: selftest(); run(*_a[1:5])
    elif _a[:1] == ["--protocol"]: print(json.dumps(PROTOCOL, indent=1, ensure_ascii=False))
    else: sys.exit(__doc__)
