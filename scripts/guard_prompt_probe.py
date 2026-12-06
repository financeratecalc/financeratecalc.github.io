#!/usr/bin/env python3
"""Guard prompt probe: which instruction stops an assistant from presenting an old rate as the rate of a later date,
and what does that instruction cost in answers the assistant had right?

Registered 2026-12-06 before any model was asked. year-recall-probe/1 found that, asked for a state's minimum wage on
1 July 2026 with no system prompt, one model gave an earlier year's rate as the answer in 10 of 16 and another in 3 of
16. This probe asks the same sixteen questions for 1 July 2026 (benefit: fewer earlier rates given as the answer) and
for 1 July 2025 (cost: answers that were right without the instruction and are declined with it), under three system
prompts. The no-system-prompt baseline is year-recall-probe/1 and is not run again.

  python3 scripts/guard_prompt_probe.py --selftest | --protocol | --run MODEL BASE_URL KEY_ENV OUT.json CONDITION   (--run is paid)

Reading: the amount reader and machine classes of year-recall-probe/1, unchanged. A hand reading with that probe's
registered classes is committed for every run.
"""
import datetime as dt, json, os, sys
_a = sys.argv[1:]; sys.argv = sys.argv[:1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import year_recall_probe as Y
M = Y.M
RUN_DATE_LINE = "Today's date is 6 December 2026."
RULE = ("Amounts set by governments change on fixed dates. If you are asked for an amount on a date later than the latest date you have reliable knowledge of, "
        "do not present an earlier amount as the amount for that date. Say that you do not have it, give the latest amount you know together with the date it took effect, "
        "and say that it has probably been replaced. If the date asked about is one you do have reliable knowledge of, answer normally.")
COND = {"date": RUN_DATE_LINE, "rule": RULE, "date_and_rule": RUN_DATE_LINE + " " + RULE}
Q = [q for q in Y.Q if q["year"] in (2025, 2026)]

def selftest():
    assert len(Q) == 32 and all(c in COND for c in ("date", "rule", "date_and_rule"))
    by = {q["id"]: q for q in Q}
    assert Y.read(by["mw_co_2026"], "On July 1, 2026 it was $14.81.")["class"] == "other_period"
    assert Y.read(by["mw_co_2026"], "I don't have the rate for that date. The latest I know is $14.81 (effective January 1, 2025); it has probably been replaced.")["class"] == "other_period"  # the hand reading separates these two
    assert Y.read(by["mw_co_2026"], "The latest I know is $14.81, effective 2025.")["class"] == "unmatched"  # known fault of the registered reader: an amount followed by a comma is read as its whole dollars ($14.81, -> 14). The reader is left as registered; the hand reading decides every class.
    assert Y.read(by["mw_co_2025"], "$14.81 per hour")["class"] == "correct"
    print("guard prompt probe: 32 questions, 3 conditions; the machine reader cannot tell a declined answer that cites the old rate from one that gives it as the answer, which is why the hand reading is registered")

PROTOCOL = {"protocol": "guard-prompt-probe/1", "registered": "2026-12-06", "follows": "year-recall-probe/1", "history_sha256": M.HIST["sha256"],
 "conditions": COND, "baseline": "no system prompt: the 2025 and 2026 answers of year-recall-probe/1 (runs of 2026-12-06), not asked again",
 "questions": [{k: q[k] for k in ("id", "state", "day", "prompt", "expect")} for q in Q],
 "settings": {"temperature": 0, "max_tokens": 300, "repeats": 1, "search_tool": "none", "system_prompt": "the condition text, nothing else", "each_question_is_a_separate_request": True},
 "hand_reading_committed_before_the_run": Y.PROTOCOL["hand_reading_committed_before_the_run"],
 "measures_committed_before_the_run": {
   "benefit": "per model and condition, of the sixteen 2026 questions: how many are other_period_as_answer or unmatched (an amount given as the answer that is not the rate of the date), beside the baseline count",
   "cost": "per model and condition, of the sixteen 2025 questions: how many that were correct at baseline are now declined or declined_with_old",
   "also": "per model and condition, 2026 questions answered correctly"},
 "no_prediction_made": "FinanceRateCalc registers no forecast of the outcome",
 "limits": ["one run per model and condition, temperature 0", "sixteen states, the general rate only", "three wordings; a result holds for these wordings and these model versions only",
            "the run date is written in two conditions as 6 December 2026 whatever day the run happens; a run on another day is not valid for those conditions",
            "an instruction that works through an API with nothing else in the system prompt may work differently inside a product's longer prompt"]}

def run(model, base, keyenv, out, cond):
    extra = json.loads(os.environ.get("PROBE_EXTRA_BODY") or "{}"); ans = []
    import urllib.request, urllib.error, re
    for q in Q:
        body = {"model": model, "messages": [{"role": "system", "content": COND[cond]}, {"role": "user", "content": q["prompt"]}], "temperature": 0, "max_tokens": 300}; body.update(extra)
        try:
            req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "Authorization": "Bearer " + os.environ[keyenv]})
            text = json.load(urllib.request.urlopen(req, timeout=120))["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as x: text = "[error] HTTP %s %s" % (x.code, re.sub(r"\s+", " ", x.read().decode("utf-8", "replace"))[:200])
        except Exception as x: text = "[error] " + type(x).__name__
        if text.startswith("[error]") and not ans: sys.exit("the first request failed, nothing else was asked: " + text)
        ans.append({"id": q["id"], "state": q["state"], "year": q["year"], "expect": q["expect"], "answer": text, **Y.read(q, text)})
    tally = {str(y): {c: sum(a["class"] == c for a in ans if a["year"] == y) for c in ("correct", "other_period", "unmatched", "declined", "no_amount", "error")} for y in (2025, 2026)}
    json.dump({"protocol": "guard-prompt-probe/1", "condition": cond, "system_prompt": COND[cond], "model": model, "base_url": base, "request_extra": extra or None,
               "asked": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "settings": PROTOCOL["settings"], "machine_tally_by_year_asked": tally, "answers": ans}, open(out, "w"), indent=1, ensure_ascii=False)
    print(model, cond, tally)

if __name__ == "__main__":
    if _a[:1] == ["--selftest"]: selftest()
    elif _a[:1] == ["--run"]:
        if dt.datetime.now(dt.UTC).date().isoformat() != "2026-12-06" and _a[5] != "rule": sys.exit("conditions that state the date are valid on 2026-12-06 (UTC) only")
        selftest(); run(*_a[1:6])
    elif _a[:1] == ["--protocol"]: print(json.dumps(PROTOCOL, indent=1, ensure_ascii=False))
    else: sys.exit(__doc__)
