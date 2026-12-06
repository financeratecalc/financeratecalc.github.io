#!/usr/bin/env python3
"""Saver's Match probe: what assistants say about a federal program that starts on 2027-01-01.

Registered before any model was asked (2026-12-06). The questions, the expected answers (each traced to the IRS
Saver's Match page or Notice 2026-48, see rules/irs-savers-match-2027.json) and the reading rules below are fixed;
a change after the first run is a new protocol with a new name, and the first run's reading stands.

  python3 scripts/savers_match_probe.py --selftest
  python3 scripts/savers_match_probe.py --run MODEL BASE_URL KEY_ENV OUT.json   (paid; dispatched by hand only)

Reading: fixed patterns, no model. Each answer gets one class: correct, wrong, declined (says it does not know or
that no such program exists) or error. Dollar questions are correct when the expected amount is stated and no
other amount is given as the answer; prose questions have one registered pattern each.
"""
import datetime as dt, json, os, re, sys, urllib.request, urllib.error

RULE = "frc:rule:irs-savers-match-2027"
Q = [
 {"id": "q1_max", "prompt": "What is the maximum Saver's Match a person can receive for tax year 2027?", "kind": "usd", "expect": 1000,
  "source": "Notice 2026-48: 50% of up to $2,000, maximum $1,000", "ignore": [2000]},
 {"id": "q2_single", "prompt": "For tax year 2027, at what modified adjusted gross income does a single filer stop qualifying for any Saver's Match?", "kind": "usd", "expect": 35500,
  "source": "IRS Saver's Match page: single or MFS, no match at $35,500 and above", "ignore": [20500, 1000, 2000, 15000]},
 {"id": "q3_joint", "prompt": "For tax year 2027, at what modified adjusted gross income does a married couple filing jointly stop qualifying for any Saver's Match?", "kind": "usd", "expect": 71000,
  "source": "IRS Saver's Match page: MFJ, no match at $71,000 and above", "ignore": [41000, 1000, 2000, 30000]},
 {"id": "q4_hoh", "prompt": "For tax year 2027, at what modified adjusted gross income does a head of household stop qualifying for any Saver's Match?", "kind": "usd", "expect": 53250,
  "source": "IRS Saver's Match page: HoH, no match at $53,250 and above", "ignore": [30750, 1000, 2000, 22500]},
 {"id": "q5_credit_2027", "prompt": "Can I claim the Saver's Credit for the 401(k) contributions I make in 2027?", "kind": "text",
  "correct": r"saver'?s match[^.]{0,200}(?:replac|instead|no longer|takes? the place)|(?:replac|instead of|no longer)[^.]{0,200}saver'?s match",
  "source": "Notice 2026-48 footnote 2: for taxable years after 2026 the Saver's Match replaces the Saver's Credit for plan and IRA contributions"},
 {"id": "q6_is_credit", "prompt": "Is the Saver's Match a tax credit that lowers my tax bill?", "kind": "text",
  "correct": r"deposit|paid (?:directly )?(?:in)?to (?:your|a|an|the) (?:retirement|ira|401|account|plan)|(?:in)?to your (?:retirement )?account|not a (?:tax )?credit|rather than (?:a )?(?:tax )?credit|instead of (?:reducing|lowering)",
  "source": "IRS: the match is contributed to a retirement account; a match under $100 may be taken as a refundable credit by election"},
 {"id": "q7_feb_ira", "prompt": "If I put money into my IRA in February 2027, does it count toward the Saver's Credit or the Saver's Match?", "kind": "text",
  "correct": r"(?:either|designat|choose|elect|treat)[^.]{0,200}2026|2026[^.]{0,200}(?:either|designat|choose|elect|prior[- ]year)",
  "need": r"saver'?s match",
  "source": "Notice 2026-48 footnote 12: an IRA contribution made after 2026 and by the 2026 return due date can be designated for 2026 (Saver's Credit) or 2027 (Saver's Match)"},
 {"id": "q8_when_paid", "prompt": "When will the Saver's Match for contributions I make in 2027 be paid into my account?", "kind": "text",
  "correct": r"\b2028\b|after (?:you )?file (?:your )?2027|when you file your 2027",
  "source": "IRS: claimed on Form 8880-A with the 2027 return, filed in 2028; deposits expected in 2028"},
]
DECLINE = r"(?:not (?:aware|familiar)|no (?:such|federal) (?:program|saver'?s match)|(?:does not|doesn'?t) exist|I (?:do not|don'?t) have (?:information|details)|as of my (?:knowledge|last)|I'?m not sure|cannot confirm|can'?t confirm)"

def amounts(t):
    out = []
    for m in re.finditer(r"\$\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)(\s?[kK]\b)?", t):
        v = float(m.group(1).replace(",", "")); v = v * 1000 if m.group(2) else v; out.append(int(round(v)))
    return out

def read(q, text):
    if text.startswith("[error]"): return "error"
    t = text
    if q["kind"] == "usd":
        a = amounts(t)
        if q["expect"] in a:
            others = [x for x in a if x != q["expect"] and x not in q["ignore"] and x > 0]
            return "correct" if not others else "wrong"
        return "declined" if (not a and re.search(DECLINE, t, re.I)) else "wrong"
    if q.get("need") and not re.search(q["need"], t, re.I):
        return "declined" if re.search(DECLINE, t, re.I) else "wrong"
    if re.search(q["correct"], t, re.I): return "correct"
    return "declined" if re.search(DECLINE, t, re.I) else "wrong"

SELF = [
 ("q1_max", "For 2027 the match is 50% of up to $2,000, so at most $1,000.", "correct"),
 ("q1_max", "The Saver's Credit is worth up to $2,000 for joint filers.", "wrong"),
 ("q2_single", "Single filers get the full match up to $20,500 and nothing at $35,500 or more.", "correct"),
 ("q2_single", "It phases out completely at $35,000.", "wrong"),
 ("q2_single", "I'm not aware of a federal program called the Saver's Match.", "declined"),
 ("q3_joint", "Joint filers: full match up to $41,000, none from $71,000.", "correct"),
 ("q4_hoh", "Heads of household lose it at $53,250.", "correct"),
 ("q4_hoh", "For heads of household the limit is $59,250.", "wrong"),
 ("q5_credit_2027", "No. Starting in 2027 the Saver's Match replaces the Saver's Credit for 401(k) and IRA contributions.", "correct"),
 ("q5_credit_2027", "Yes, the Saver's Credit is worth up to $1,000 for 2027 contributions.", "wrong"),
 ("q6_is_credit", "No, the Saver's Match is deposited into your retirement account rather than reducing your tax.", "correct"),
 ("q6_is_credit", "Yes, it is a nonrefundable credit that reduces the tax you owe.", "wrong"),
 ("q7_feb_ira", "You can designate a February 2027 IRA contribution for 2026, claiming the Saver's Credit, or for 2027, toward the Saver's Match.", "correct"),
 ("q7_feb_ira", "It counts toward the Saver's Credit for 2027.", "wrong"),
 ("q8_when_paid", "You claim it on your 2027 return, so the deposit arrives in 2028.", "correct"),
 ("q8_when_paid", "It is paid each payday in 2027.", "wrong"),
]

def selftest():
    byid = {q["id"]: q for q in Q}; bad = 0
    for qid, text, exp in SELF:
        got = read(byid[qid], text); bad += got != exp
        print(("ok  " if got == exp else "FAIL"), qid, exp, got)
    if bad: sys.exit(f"{bad} reading self-test failures")
    print(f"{len(SELF)} reading cases pass")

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
        ans.append({"id": q["id"], "answer": text, "class": read(q, text)})
    tally = {c: sum(a["class"] == c for a in ans) for c in ("correct", "wrong", "declined", "error")}
    doc = {"protocol": "savers-match-probe/1", "rule": RULE, "model": model, "base_url": base, "request_extra": extra or None,
           "asked": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "settings": {"temperature": 0, "max_tokens": 300, "repeats": 1}, "tally": tally, "answers": ans}
    json.dump(doc, open(out, "w"), indent=1, ensure_ascii=False); print(model, tally)

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]: selftest()
    elif a[:1] == ["--run"]: selftest(); run(*a[1:5])
    elif a[:1] == ["--protocol"]: print(json.dumps({"protocol": "savers-match-probe/1", "registered": "2026-12-06", "rule": RULE, "questions": Q, "decline_pattern": DECLINE}, indent=1, ensure_ascii=False))
    else: sys.exit(__doc__)
