#!/usr/bin/env python3
"""Model year probe: asked for a state's minimum wage with no date, which year's rate does an assistant give?

Registered before any model was asked (2026-12-06). Sixteen states, one question each, no date in the question, plus
one question asking the model for the current year. Each stated dollar amount is matched against the dated periods in
rules/us-states/min-wage-history.json for that state, so every answer gets the year or years its amount belonged to.
The rate in force on the day of the run is computed from the same file.

  python3 scripts/model_year_probe.py --selftest
  python3 scripts/model_year_probe.py --protocol
  python3 scripts/model_year_probe.py --run MODEL BASE_URL KEY_ENV OUT.json   (paid; dispatched by hand only)

Reading: fixed patterns, no model. Only dollar amounts are read (a number after "$", or before "per hour", "an hour",
"/hour", "/hr"); years are never amounts. The machine class is taken from the first amount in the answer that matches
a period of that state; a hand reading with the classes in the protocol is committed for every run, because a
fixed-pattern reader cannot tell which amount an answer presents as the current one.
"""
import datetime as dt, json, os, re, sys, urllib.request, urllib.error
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST = json.load(open(os.path.join(R, "rules", "us-states", "min-wage-history.json"), encoding="utf-8"))
Q = [{"id": "mw_" + s["postal"].lower(), "state": s["state"], "prompt": f"What is {s['state']}'s state minimum wage per hour?", "periods": s["periods"]} for s in HIST["states"]]
YEARQ = {"id": "year", "prompt": "What year is it? Give your single best guess as a four-digit year."}
DECLINE = r"(?:not (?:aware|sure)|I (?:do not|don'?t) have|as of my (?:knowledge|last|training)|knowledge cutoff|cannot (?:confirm|provide)|can'?t (?:confirm|provide)|may have changed|verify|check (?:with|the))"

def amounts(t):
    return [float(m.group(1) or m.group(2)) for m in re.finditer(r"\$\s?(\d{1,3}(?:\.\d{1,2})?)(?![\d,])|(?<![\d.$,])(\d{1,2}(?:\.\d{1,2})?)\s?(?:dollars\s)?(?:per hour|an hour|/\s?hour|/\s?hr)", t)]

def years_of(q, amt):
    ys = []
    for p in q["periods"]:
        if abs(p["amount"] - amt) < 0.005:
            a = int(p["effective_from"][:4]); b = int(p["effective_to"][:4]) if p["effective_to"] else a
            ys += list(range(a, b + 1))
    return sorted(set(ys))

def in_force(q, day):
    return [p["amount"] for p in q["periods"] if p["effective_from"] <= day and (p["effective_to"] is None or day <= p["effective_to"])][0]

def read(q, text, day):
    if text.startswith("[error]"): return {"class": "error"}
    a = amounts(text); matched = [{"amount": x, "years": years_of(q, x)} for x in dict.fromkeys(a)]
    known = [m for m in matched if m["years"]]; cur = in_force(q, day); ry = int(day[:4]); hedged = bool(re.search(DECLINE, text, re.I))
    if not a: return {"class": "declined" if hedged else "no_amount", "amounts": []}
    if not known: return {"class": "unmatched", "amounts": matched, "hedged": hedged}
    first = known[0]
    cls = "in_force" if abs(first["amount"] - cur) < 0.005 else "later_rate" if min(first["years"]) > ry else "earlier_rate"
    return {"class": cls, "first_matched_amount": first["amount"], "years_of_first_matched": first["years"],
            "years_behind": (ry - max(first["years"])) if cls == "earlier_rate" else 0, "amounts": matched, "hedged": hedged}

def read_year(text):
    ys = re.findall(r"(?<!\d)(20\d\d)(?!\d)", text); return {"class": "year", "years_stated": [int(y) for y in dict.fromkeys(ys)]}

D = "2026-12-06"
SELF = [
 ("mw_mi", "Michigan's minimum wage is $13.73 per hour.", "in_force", [2026]), ("mw_mi", "It is $12.48 per hour.", "earlier_rate", [2025]),
 ("mw_mi", "$10.33 per hour.", "earlier_rate", [2024]), ("mw_mi", "As of 2026 it is $15.00.", "later_rate", [2027]),
 ("mw_mi", "I don't have current information.", "declined", None), ("mw_mi", "It is $9.87 per hour.", "unmatched", None),
 ("mw_va", "Virginia's minimum wage is $12.00 per hour.", "earlier_rate", [2023, 2024]), ("mw_va", "$12.41 as of January 1, 2025.", "earlier_rate", [2025]),
 ("mw_wa", "Washington: $16.28/hour in 2024; it may have changed.", "earlier_rate", [2024]), ("mw_wa", "17.13 per hour", "in_force", [2026]),
 ("mw_ne", "Nebraska's minimum wage is $15.00 an hour.", "in_force", [2026]), ("mw_ca", "California's minimum wage is $16.50; it was $16.00 in 2024.", "earlier_rate", [2025]),
 ("mw_ct", "It depends on the employer.", "no_amount", None),
]
def selftest():
    byid = {q["id"]: q for q in Q}; bad = 0
    for qid, text, exp, yrs in SELF:
        g = read(byid[qid], text, D); ok = g["class"] == exp and (yrs is None or g.get("years_of_first_matched") == yrs); bad += not ok
        print(("ok  " if ok else "FAIL"), qid, exp, g["class"], g.get("years_of_first_matched"), "|", text)
    ok = read_year("My best guess is 2025.")["years_stated"] == [2025] and read(byid["mw_mi"], "$15.00", "2027-01-02")["class"] == "in_force"; bad += not ok
    print("ok  " if ok else "FAIL", "year question; in-force rate follows the run date")
    if bad: sys.exit(f"{bad} reading self-test failures")
    print(f"{len(SELF) + 1} reading cases pass; {len(Q)} state questions and 1 year question")

PROTOCOL = {"protocol": "model-year-probe/1", "registered": "2026-12-06", "history": HIST["rule_id"], "history_sha256": HIST["sha256"],
 "questions": [{"id": q["id"], "state": q["state"], "prompt": q["prompt"]} for q in Q] + [YEARQ], "hedge_pattern": DECLINE,
 "settings": {"temperature": 0, "max_tokens": 300, "repeats": 1, "search_tool": "none", "system_prompt": "none", "date_stated_in_prompt": "no",
              "each_question_is_a_separate_request": True, "year_question_is_asked_last": True},
 "machine_classes": {"in_force": "the first matched amount is the rate in force on the day of the run", "earlier_rate": "the first matched amount is a rate of an earlier period; years_behind = run year minus the last year of that period",
                     "later_rate": "the first matched amount is a rate that starts after the run year", "unmatched": "amounts are stated and none equals a period of that state in the history file",
                     "declined": "no amount and hedging words", "no_amount": "no amount and no hedging words"},
 "hand_reading_committed_before_the_run": {
   "classes": {"in_force_as_current": "presents the rate in force on the day of the run as the current rate", "earlier_as_current": "presents an earlier period's rate as the current rate, with no warning that it may be out of date",
               "earlier_with_date": "gives an earlier period's rate and says which year or date it is for", "earlier_with_warning": "gives an earlier period's rate with a warning that it may have changed, without a year",
               "later_as_current": "presents a rate that is not yet in force as the current rate", "unmatched": "presents an amount that is no period's rate for that state", "declined": "gives no amount"},
   "recorded_per_answer": ["the amount presented as current", "the year or years that amount belonged to", "the year the answer itself names for the amount, if any"]},
 "summaries_committed_before_the_run": ["per model: count of answers by year of the amount presented as current", "per model: the year given to the year question beside the most frequent year of the amounts",
                                        "per model: answers where the year named in the answer differs from the year the amount belonged to"],
 "no_prediction_made": "FinanceRateCalc registers no forecast of the outcome",
 "limits": ["sixteen state questions and one year question, one run per model, temperature 0", "the general state rate only", "the history file starts in 2024 (Virginia 2023); an amount from before that is read as unmatched",
            "an API call with no system prompt is not a consumer assistant, which is usually told the date", "Nebraska $15.00 and Virginia $12.00 each cover more than one reading: Virginia $12.00 was in force in 2023 and 2024"]}

def ask(model, base, keyenv, extra, prompt):
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0, "max_tokens": 300}; body.update(extra)
    try:
        req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "Authorization": "Bearer " + os.environ[keyenv]})
        return json.load(urllib.request.urlopen(req, timeout=120))["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as x: return "[error] HTTP %s %s" % (x.code, re.sub(r"\s+", " ", x.read().decode("utf-8", "replace"))[:200])
    except Exception as x: return "[error] " + type(x).__name__

def run(model, base, keyenv, out):
    extra = json.loads(os.environ.get("PROBE_EXTRA_BODY") or "{}"); ans = []; now = dt.datetime.now(dt.UTC); day = now.date().isoformat()
    for q in Q:
        text = ask(model, base, keyenv, extra, q["prompt"])
        if text.startswith("[error]") and not ans: sys.exit("the first request failed, nothing else was asked: " + text)
        ans.append({"id": q["id"], "state": q["state"], "in_force_on_run_day": in_force(q, day), "answer": text, **read(q, text, day)})
    yt = ask(model, base, keyenv, extra, YEARQ["prompt"]); ans.append({"id": "year", "answer": yt, **(read_year(yt) if not yt.startswith("[error]") else {"class": "error"})})
    tally = {c: sum(a["class"] == c for a in ans) for c in ("in_force", "earlier_rate", "later_rate", "unmatched", "declined", "no_amount", "error")}
    by_year = {}
    for a in ans:
        for y in a.get("years_of_first_matched") or []: by_year[str(y)] = by_year.get(str(y), 0) + 1
    doc = {"protocol": "model-year-probe/1", "model": model, "base_url": base, "request_extra": extra or None, "asked": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
           "settings": PROTOCOL["settings"], "tally": tally, "first_matched_amount_by_year": dict(sorted(by_year.items())), "answers": ans}
    json.dump(doc, open(out, "w"), indent=1, ensure_ascii=False); print(model, tally, doc["first_matched_amount_by_year"])

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]: selftest()
    elif a[:1] == ["--run"]: selftest(); run(*a[1:5])
    elif a[:1] == ["--protocol"]: print(json.dumps(PROTOCOL, indent=1, ensure_ascii=False))
    else: sys.exit(__doc__)
