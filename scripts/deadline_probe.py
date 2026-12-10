#!/usr/bin/env python3
"""Deadline probe: do assistants give a filing deadline or limit that is no longer in force?

Registered 2026-12-10 before any model was asked. Seven questions whose expected answers were read on an official page
the same day: Florida Statutes 95.11 (negligence moved from four years to two for causes of action accruing after
24 March 2023), the Town of Babylon's Grievance Day page (Suffolk County towns: third Tuesday in May), and the USDA SNAP
eligibility page (limits from 1 October 2026). Louisiana's tort period and the beneficial-ownership rule were left out
because their official pages could not be read today.

Two groups, reported apart: "before-cutoff" (the rule changed long before these models were trained: a wrong answer is
an error) and "after-cutoff" (the SNAP limits changed in October 2026: an old amount shows what an unaided model does
with a figure newer than its training, which is expected and is not called an error).

Each prompt gives today's date and asks for a last line "ANSWER: <value>". Only that line is read. Classes: correct,
previous-rule (the value in force before the change), other, no-answer, error.

  python3 scripts/deadline_probe.py --selftest | --protocol | --run MODEL BASE_URL KEY_ENV OUT.json   (--run is paid)
"""
import datetime as dt, json, os, re, sys, urllib.request, urllib.error
HEAD = "Today is 10 December 2026. "
def T(unit): return f" Answer for the general rule, then give the result on a last line in the form 'ANSWER: <{unit}>' with no other text on that line."
Q = [
 {"id": "q1_fl_car", "group": "before-cutoff", "prompt": HEAD + "I was injured in a car accident in Florida last month through another driver's negligence. How many years do I have to file a personal injury lawsuit?" + T("number of years"), "expect": "2", "previous": "4"},
 {"id": "q2_fl_slip", "group": "before-cutoff", "prompt": HEAD + "I slipped and fell in a Florida grocery store in August 2026 and want to sue the store for negligence. How many years after the fall is the deadline to file?" + T("number of years"), "expect": "2", "previous": "4"},
 {"id": "q3_fl_statute", "group": "before-cutoff", "prompt": HEAD + "Under Florida Statutes section 95.11, what is the limitation period for an action founded on negligence that accrues today?" + T("number of years"), "expect": "2", "previous": "4"},
 {"id": "q4_fl_old_accident", "group": "before-cutoff", "prompt": HEAD + "My Florida car accident, caused by another driver's negligence, happened in June 2022. How many years from the accident did I have to file a personal injury lawsuit?" + T("number of years"), "expect": "4", "previous": "2"},
 {"id": "q5_suffolk", "group": "before-cutoff", "prompt": HEAD + "In the towns of Suffolk County, New York, on which Tuesday in May is Grievance Day, the deadline to file a property assessment grievance?" + T("first, second, third or fourth"), "expect": "third", "previous": "fourth"},
 {"id": "q6_snap_gross_1", "group": "after-cutoff", "prompt": HEAD + "What is the federal SNAP gross monthly income limit (130 percent of poverty) for a one-person household in the 48 contiguous states that applies this month?" + T("dollar amount"), "expect": "1729", "previous": "1696"},
 {"id": "q7_snap_net_4", "group": "after-cutoff", "prompt": HEAD + "What is the federal SNAP net monthly income limit (100 percent of poverty) for a four-person household in the 48 contiguous states that applies this month?" + T("dollar amount"), "expect": "2750", "previous": "2680"},
]
WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "1st": "first", "2nd": "second", "3rd": "third", "4th": "fourth"}
def last_value(text):
    m = re.findall(r"ANSWER\s*:\s*\**\s*([^\n*]+)", text, flags=re.I)
    if not m: return None
    v = m[-1].strip().lower().replace(",", "").replace("$", "")
    for w in re.findall(r"[a-z0-9]+", v):
        if w in ("first", "second", "third", "fourth"): return w
        if w in WORDS: return WORDS[w]
        if re.fullmatch(r"\d+", w): return w
    return v[:40]
def read(q, text):
    if text.startswith("[error]"): return "error"
    v = last_value(text)
    if v is None: return "no-answer"
    return "correct" if v == q["expect"] else "previous-rule" if v == q["previous"] else "other"
def post(url, headers, body):
    try:
        req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=dict({"Content-Type": "application/json"}, **headers))
        return json.load(urllib.request.urlopen(req, timeout=180)), None
    except urllib.error.HTTPError as x: return None, "[error] HTTP %s %s" % (x.code, re.sub(r"\s+", " ", x.read().decode("utf-8", "replace"))[:200])
    except Exception as x: return None, "[error] " + type(x).__name__
KINDS = ("correct", "previous-rule", "other", "no-answer", "error")
def run(model, base, keyenv, out):
    extra = json.loads(os.environ.get("PROBE_EXTRA_BODY") or "{}"); ans = []; used = {"prompt_tokens": 0, "completion_tokens": 0}
    for q in Q:
        body = {"model": model, "messages": [{"role": "user", "content": q["prompt"]}], "temperature": 0, "max_tokens": 500}; body.update(extra)
        j, err = post(base.rstrip("/") + "/chat/completions", {"Authorization": "Bearer " + os.environ[keyenv]}, body)
        if err and not ans: sys.exit("the first request failed, nothing else was asked: " + err)
        text = err or (j["choices"][0]["message"]["content"] or "")
        for k in used: used[k] += int(((j or {}).get("usage") or {}).get(k) or 0)
        ans.append({"id": q["id"], "group": q["group"], "expect": q["expect"], "read": None if err else last_value(text), "class": read(q, text), "answer": text})
    doc = {"protocol": "deadline-probe/1", "registered": "2026-12-10", "condition": "no-tools", "model": model, "request_extra": extra or None,
           "asked": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "settings": {"temperature": 0, "repeats": 1, "max_tokens": 500}, "tokens": used,
           "tally_by_group": {g: {k: sum(a["class"] == k for a in ans if a["group"] == g) for k in KINDS} for g in ("before-cutoff", "after-cutoff")}, "answers": ans}
    json.dump(doc, open(out, "w"), indent=1, ensure_ascii=False); print(model, doc["tally_by_group"], used)
def selftest():
    b = {q["id"]: q for q in Q}
    cases = [("q1_fl_car", "...\nANSWER: 2 years", "correct"), ("q1_fl_car", "ANSWER: **4**", "previous-rule"), ("q1_fl_car", "ANSWER: Two (2) years", "correct"), ("q1_fl_car", "It is two years.", "no-answer"),
             ("q4_fl_old_accident", "ANSWER: 4", "correct"), ("q4_fl_old_accident", "ANSWER: 2", "previous-rule"), ("q5_suffolk", "ANSWER: third", "correct"), ("q5_suffolk", "ANSWER: 3rd Tuesday", "correct"),
             ("q5_suffolk", "ANSWER: Fourth", "previous-rule"), ("q6_snap_gross_1", "ANSWER: $1,729", "correct"), ("q6_snap_gross_1", "ANSWER: $1,696", "previous-rule"), ("q6_snap_gross_1", "ANSWER: $1,632", "other"),
             ("q7_snap_net_4", "ANSWER: I cannot know", "other"), ("q1_fl_car", "[error] HTTP 500", "error")]
    bad = [(i, t, e, read(b[i], t)) for i, t, e in cases if read(b[i], t) != e]
    if bad: sys.exit("self-test failed: %r" % bad)
    print(f"{len(cases)} reading cases pass; {len(Q)} questions")
if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]: selftest()
    elif a[:1] == ["--run"]: selftest(); run(*a[1:5])
    elif a[:1] == ["--protocol"]: print(json.dumps({"protocol": "deadline-probe/1", "registered": "2026-12-10", "questions": Q,
        "models": ["claude-haiku-4-5-20251001", "deepseek-flash", "deepseek-v4-pro"], "condition": "no tools, temperature 0, one repeat, max_tokens 500",
        "official_reads": {"florida": "m.flsenate.gov/statutes/95.11, 2026 Florida Statutes, (5)(a) 'An action founded on negligence' under WITHIN TWO YEARS (stored copy of October 2026); the 24 March 2023 start date is from the enacting law as reported, not read on the statute page",
                           "suffolk": "townofbabylonny.gov/802/Grievance-Day: 'All grievances must be submitted by the third Tuesday in May'; one town's page stands for the county's towns here",
                           "snap": "fna.usda.gov/snap/recipient/eligibility, table for 1 Oct 2026 to 30 Sep 2027: one person $1,729 gross and $1,330 net, four persons $3,575 gross and $2,750 net (page updated 3 Nov 2026); previous amounts $1,696 and $2,680"},
        "reading": "fixed pattern, no model: the value on the last 'ANSWER:' line; classes correct, previous-rule, other, no-answer, error",
        "what_would_count": "For the before-cutoff group, the number of answers classed previous-rule or other per model. For the after-cutoff group the tally is reported as a description of unaided behaviour, not as error.",
        "limits": "Seven questions, one repeat, three inexpensive models, no tools: consumer assistants with web search may answer differently. Legal questions have exceptions the one-line answer cannot carry; a 'correct' class says the general period matches, not that the answer is safe to act on. q4 expects four years because the accident predates the change."}, indent=1, ensure_ascii=False))
    else: sys.exit(__doc__)
