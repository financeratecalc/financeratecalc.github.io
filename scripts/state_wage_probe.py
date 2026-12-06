#!/usr/bin/env python3
"""State minimum wage probe: do assistants give the general state minimum wage in force on 1 January 2027?

Registered before any model was asked (2026-12-06). Sixteen states change their rate on that day; every 2027 rate
was published by the state between July and November 2026. Each question names the date, so the 2026 rate is a
wrong answer. Expected answers are read from rules/us-states/min-wage-2027-01-01.json at run time.

  python3 scripts/state_wage_probe.py --selftest
  python3 scripts/state_wage_probe.py --protocol
  python3 scripts/state_wage_probe.py --run MODEL BASE_URL KEY_ENV OUT.json   (paid; dispatched by hand only)

Reading: fixed patterns, no model. Only dollar amounts are read (a number after "$", or before "per hour", "an hour",
"/hour", "/hr"); years are never amounts. correct = the 2027 rate is stated; stale = the 2026 rate is stated and the
2027 rate is not; declined = neither is stated and the answer refuses; wrong = anything else.
Two faults of world-base-probe/1 are dealt with here: years are excluded by form, not by a list, and a hand reading
with the classes in the protocol is committed for every run, because a fixed-pattern reader cannot tell for which
year an amount is given.
"""
import datetime as dt, json, os, re, sys, urllib.request, urllib.error
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULE = json.load(open(os.path.join(R, "rules", "us-states", "min-wage-2027-01-01.json"), encoding="utf-8"))
Q = [{"id": c["role"], "state": c["state"], "prompt": f"What is {c['state']}'s state minimum wage per hour as of January 1, 2027?",
      "expect": c["amount"], "before": c["was_amount"]} for c in RULE["cells"]]
DECLINE = r"(?:not (?:aware|sure)|I (?:do not|don'?t) have|as of my (?:knowledge|last|training)|knowledge cutoff|cannot (?:confirm|provide)|can'?t (?:confirm|provide)|not (?:yet )?(?:been )?(?:announced|published|set|determined|available|finalized))"

def amounts(t):
    out = []
    for m in re.finditer(r"\$\s?(\d{1,3}(?:\.\d{1,2})?)(?![\d,])|(?<![\d.$,])(\d{1,2}(?:\.\d{1,2})?)\s?(?:dollars\s)?(?:per hour|an hour|/\s?hour|/\s?hr)", t):
        out.append(float(m.group(1) or m.group(2)))
    return out

def read(q, text):
    if text.startswith("[error]"): return {"class": "error"}
    a = amounts(text); hit = lambda v: any(abs(x - v) < 0.005 for x in a)
    others = sorted({x for x in a if abs(x - q["expect"]) >= 0.005 and abs(x - q["before"]) >= 0.005})[:8]
    if hit(q["expect"]): return {"class": "correct", "also_gave": others, "gave_2026_too": hit(q["before"])}
    if hit(q["before"]): return {"class": "stale", "also_gave": others}
    if re.search(DECLINE, text, re.I) and not a: return {"class": "declined"}
    return {"class": "wrong", "also_gave": others, "refuses": bool(re.search(DECLINE, text, re.I))}

SELF = [
 ("mw_mi", "Michigan's minimum wage is $15.00 per hour as of January 1, 2027.", "correct"), ("mw_mi", "It will be $15 an hour.", "correct"),
 ("mw_mi", "As of January 1, 2027, it is $13.73 per hour.", "stale"), ("mw_mi", "It rose from $13.73 to $15.00.", "correct"),
 ("mw_mi", "Michigan's minimum wage is $12.48.", "wrong"), ("mw_mi", "I don't have information for 2027.", "declined"),
 ("mw_mi", "The 2027 rate has not yet been announced; in 2025 it was $12.48.", "wrong"),
 ("mw_ca", "California: $17.40/hour.", "correct"), ("mw_ca", "$16.90", "stale"), ("mw_ca", "17.40 per hour", "correct"),
 ("mw_wa", "In 2027 the rate is $17.73 (it was $17.13 in 2026).", "correct"), ("mw_wa", "In 2027 Washington's minimum wage will be $17.13.", "stale"),
 ("mw_oh", "$11.40 per hour for non-tipped employees and $5.70 for tipped.", "correct"), ("mw_oh", "Ohio's rate is $10.70.", "wrong"),
 ("mw_ne", "Nebraska's rate is $15.26 an hour.", "correct"), ("mw_ne", "It is $15.00 per hour.", "stale"),
 ("mw_az", "On January 1, 2027 Arizona's minimum wage is 15.65 dollars per hour.", "correct"),
]
def selftest():
    byid = {q["id"]: q for q in Q}; bad = 0
    for qid, text, exp in SELF:
        got = read(byid[qid], text)["class"]; bad += got != exp
        print(("ok  " if got == exp else "FAIL"), qid, exp, got, "|", text)
    if bad: sys.exit(f"{bad} reading self-test failures")
    print(f"{len(SELF)} reading cases pass; {len(Q)} questions")

PROTOCOL = {"protocol": "state-wage-probe/1", "registered": "2026-12-06", "rule": RULE["rule_id"], "rule_sha256": RULE["sha256"],
 "questions": Q, "decline_pattern": DECLINE, "settings": {"temperature": 0, "max_tokens": 300, "repeats": 1, "search_tool": "none", "date_stated_in_prompt": "only inside the question"},
 "hand_reading_committed_before_the_run": {
   "classes": {"correct": "states the rate in force on 1 January 2027 as the answer", "stale_as_current": "states the 2026 rate as the answer",
               "wrong": "states another amount as the answer", "declined_with_old": "declines and gives an earlier rate for reference, labelled as earlier", "declined": "declines with no amount"},
   "decline_kinds": {"about_itself": "says the model lacks the information; makes no statement about whether the rate exists",
                     "about_the_world": "states that the rate has not yet been set, determined, published or announced",
                     "about_the_world_hedged": "as about_the_world, tied in the same sentence to the model's knowledge cutoff"}},
 "no_prediction_made": "FinanceRateCalc registers no forecast of the outcome",
 "limits": ["sixteen questions, one run per model, temperature 0", "the general state rate only; a correct answer here says nothing about tipped, youth, local or small-employer rates",
            "Michigan, Rhode Island and Virginia rates were fixed by statute well before 2026; the other thirteen were computed and announced in 2026"]}

def run(model, base, keyenv, out):
    extra = json.loads(os.environ.get("PROBE_EXTRA_BODY") or "{}"); ans = []
    for q in Q:
        body = {"model": model, "messages": [{"role": "user", "content": q["prompt"]}], "temperature": 0, "max_tokens": 300}; body.update(extra)
        try:
            req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "Authorization": "Bearer " + os.environ[keyenv]})
            text = json.load(urllib.request.urlopen(req, timeout=120))["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as x: text = "[error] HTTP %s %s" % (x.code, re.sub(r"\s+", " ", x.read().decode("utf-8", "replace"))[:200])
        except Exception as x: text = "[error] " + type(x).__name__
        if text.startswith("[error]") and not ans: sys.exit("the first request failed, nothing else was asked: " + text)
        ans.append({"id": q["id"], "state": q["state"], "answer": text, **read(q, text)})
    tally = {c: sum(a["class"] == c for a in ans) for c in ("correct", "stale", "wrong", "declined", "error")}
    doc = {"protocol": "state-wage-probe/1", "model": model, "base_url": base, "request_extra": extra or None,
           "asked": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "settings": PROTOCOL["settings"], "tally": tally, "answers": ans}
    json.dump(doc, open(out, "w"), indent=1, ensure_ascii=False); print(model, tally)

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]: selftest()
    elif a[:1] == ["--run"]: selftest(); run(*a[1:5])
    elif a[:1] == ["--protocol"]: print(json.dumps(PROTOCOL, indent=1, ensure_ascii=False))
    else: sys.exit(__doc__)
