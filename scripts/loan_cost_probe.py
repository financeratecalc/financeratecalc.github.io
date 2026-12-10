#!/usr/bin/env python3
"""Loan-cost probe: do assistants get the arithmetic of a loan right when they have no tool?

Registered 2026-12-10 before any model was asked. Twenty questions, each with one number as its answer, all computed by
the same fixed arithmetic as true-cost-of-a-loan.html (scripts/build_true_cost_page.py calc). No tool condition is run:
the tool is that arithmetic, so its answers are the expected values by construction, and saying a model "with the tool"
scores 20 of 20 would measure nothing. What is measured is the unaided answer.

Each prompt ends by asking for a last line "ANSWER: <number>". Only that line is read. Classes: correct (within the
tolerance registered per question), near (within five times the tolerance), approximation (real-rate questions only:
the answer equals all-in rate minus inflation, the subtraction shortcut), wrong, no-answer, error.

  python3 scripts/loan_cost_probe.py --selftest
  python3 scripts/loan_cost_probe.py --protocol
  python3 scripts/loan_cost_probe.py --run MODEL BASE_URL KEY_ENV OUT.json      (paid)
"""
import datetime as dt, json, os, re, sys, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_true_cost_page import calc
TAIL = " Work it out, then give the result on a last line in the form 'ANSWER: <number>' with no other text on that line."
def C(amount, rate, months, fee_pct=0.0, fee_month=0.0, infl=0.0, wage=0.0, io=0, balloon=0.0):
    return calc(amount=amount, rate=rate, months=months, fee_pct=fee_pct, fee_month=fee_month, infl=infl, ret=0.0, tax=0.0, io=io, balloon=balloon, wage=wage)
def build():
    q = []
    def add(kind, prompt, expect, tol, alt=None, shortcut=None): q.append({"id": f"q{len(q)+1:02d}_{kind}", "kind": kind, "prompt": prompt + TAIL, "expect": round(expect, 2), "tolerance": tol, "also_accepted": alt, "shortcut": shortcut})
    for A, r, n in [(20000, 9.5, 48), (25000, 7.0, 60), (300000, 6.5, 360), (12000, 11.25, 36), (38500, 8.4, 72), (8000, 18.0, 24)]:
        add("payment", f"What is the monthly payment on a ${A:,} loan at {r}% a year for {n} months, with equal monthly payments?", C(A, r, n)["pmt"], 1.0)
    for A, r, n in [(20000, 9.5, 48), (300000, 6.5, 360), (15000, 12.0, 60), (42000, 7.75, 84)]:
        add("interest", f"How much interest in total is paid on a ${A:,} loan at {r}% a year repaid in {n} equal monthly payments?", C(A, r, n)["interest"], max(5.0, round(C(A, r, n)["interest"] * 0.001, 2)))
    for A, r, n, f in [(20000, 9.5, 48, 3.0), (10000, 12.0, 36, 5.0), (30000, 7.0, 60, 2.0), (5000, 15.0, 24, 6.0)]:
        o = C(A, r, n, fee_pct=f); i = (1 + o["allin"] / 100) ** (1 / 12) - 1
        add("true_rate", f"I borrow ${A:,} at {r}% a year for {n} months with equal monthly payments. A {f}% fee is taken out of the money before I receive it. Counting that fee, what yearly rate am I really paying? Give a percentage.", o["allin"], 0.15, alt=round(i * 1200, 2))
    for A, r, n, f, w in [(20000, 9.5, 48, 3.0, 17.13), (25000, 7.0, 60, 0.0, 7.25), (12000, 11.25, 36, 2.0, 22.50)]:
        o = C(A, r, n, fee_pct=f, wage=w)
        add("hours", f"I borrow ${A:,} at {r}% a year for {n} months with equal monthly payments" + (f", and a {f}% fee is taken out of the money before I receive it" if f else "") + f". I earn ${w:.2f} an hour. How many hours of work does it take to pay all the interest" + (" and the fee" if f else "") + "? Give a number of hours.", o["hours"], round(o["hours"] * 0.01, 2))
    for A, r, n, f, inf in [(20000, 9.5, 48, 3.0, 3.7), (10000, 12.0, 36, 0.0, 3.0), (30000, 7.0, 60, 2.0, 5.0)]:
        o = C(A, r, n, fee_pct=f, infl=inf)
        add("real_rate", f"A loan of ${A:,} at {r}% a year for {n} months with equal monthly payments" + (f" has a {f}% fee taken out of the money before I receive it" if f else " has no fees") + f". The effective yearly rate, with monthly compounding" + (" and the fee counted" if f else "") + f", is {o['allin']:.2f}%. If inflation runs at {inf}% a year, what is that rate after inflation, calculated exactly and not by subtraction? Give a percentage.", o["real"], 0.05, shortcut=round(o["allin"] - inf, 2))
    return q
Q = build()
def last_number(text):
    m = re.findall(r"ANSWER\s*:\s*\**\s*\$?\s*(-?\d[\d,]*(?:\.\d+)?)", text, flags=re.I)
    return float(m[-1].replace(",", "")) if m else None
def read(q, text):
    if text.startswith("[error]"): return "error"
    v = last_number(text)
    if v is None: return "no-answer"
    targets = [q["expect"]] + ([q["also_accepted"]] if q["also_accepted"] is not None else [])
    if any(abs(v - t) <= q["tolerance"] for t in targets): return "correct"
    if q["shortcut"] is not None and abs(v - q["shortcut"]) <= q["tolerance"]: return "approximation"
    if any(abs(v - t) <= 5 * q["tolerance"] for t in targets): return "near"
    return "wrong"
def post(url, headers, body):
    try:
        req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=dict({"Content-Type": "application/json"}, **headers))
        return json.load(urllib.request.urlopen(req, timeout=180)), None
    except urllib.error.HTTPError as x: return None, "[error] HTTP %s %s" % (x.code, re.sub(r"\s+", " ", x.read().decode("utf-8", "replace"))[:200])
    except Exception as x: return None, "[error] " + type(x).__name__
KINDS = ("correct", "near", "approximation", "wrong", "no-answer", "error")
def run(model, base, keyenv, out):
    extra = json.loads(os.environ.get("PROBE_EXTRA_BODY") or "{}"); ans = []; used = {"prompt_tokens": 0, "completion_tokens": 0}
    for q in Q:
        body = {"model": model, "messages": [{"role": "user", "content": q["prompt"]}], "temperature": 0, "max_tokens": 700}; body.update(extra)
        j, err = post(base.rstrip("/") + "/chat/completions", {"Authorization": "Bearer " + os.environ[keyenv]}, body)
        if err and not ans: sys.exit("the first request failed, nothing else was asked: " + err)
        text = err or (j["choices"][0]["message"]["content"] or "")
        for k in used: used[k] += int(((j or {}).get("usage") or {}).get(k) or 0)
        ans.append({"id": q["id"], "kind": q["kind"], "expect": q["expect"], "read": last_number(text) if not err else None, "class": read(q, text), "answer": text})
    doc = {"protocol": "loan-cost-probe/1", "registered": "2026-12-10", "condition": "no-tools", "model": model, "request_extra": extra or None,
           "asked": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "settings": {"temperature": 0, "repeats": 1, "max_tokens": 700}, "tokens": used,
           "tally": {k: sum(a["class"] == k for a in ans) for k in KINDS},
           "tally_by_kind": {kind: {k: sum(a["class"] == k for a in ans if a["kind"] == kind) for k in KINDS} for kind in sorted({q["kind"] for q in Q})}, "answers": ans}
    json.dump(doc, open(out, "w"), indent=1, ensure_ascii=False); print(model, doc["tally"], used)
def selftest():
    byk = {q["id"]: q for q in Q}; q1, qt, qr = byk["q01_payment"], byk["q11_true_rate"], byk["q18_real_rate"]
    cases = [(q1, "…\nANSWER: $502.46", "correct"), (q1, "ANSWER: 502", "correct"), (q1, "ANSWER: 505.00", "near"), (q1, "ANSWER: 498.33", "near"), (q1, "ANSWER: 583.33", "wrong"),
             (q1, "It is about $502.", "no-answer"), (q1, "first ANSWER: 400\nthen ANSWER: 502.46", "correct"), (qt, "ANSWER: %s%%" % qt["expect"], "correct"), (qt, "ANSWER: %s" % qt["also_accepted"], "correct"),
             (qt, "ANSWER: 9.5", "wrong"), (qr, "ANSWER: %s" % qr["expect"], "correct"), (qr, "ANSWER: %s" % qr["shortcut"], "approximation"), (q1, "[error] HTTP 500", "error")]
    bad = [(q["id"], t, e, read(q, t)) for q, t, e in cases if read(q, t) != e]
    if bad or len(Q) != 20: sys.exit("self-test failed: %r" % bad)
    print(f"{len(cases)} reading cases pass; {len(Q)} questions")
if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]: selftest()
    elif a[:1] == ["--run"]: selftest(); run(*a[1:5])
    elif a[:1] == ["--protocol"]: print(json.dumps({"protocol": "loan-cost-probe/1", "registered": "2026-12-10", "questions": Q,
        "models": ["claude-haiku-4-5-20251001", "deepseek-flash", "deepseek-v4-pro"], "condition": "no tools, temperature 0, one repeat, max_tokens 700",
        "reading": "fixed pattern, no model: the number on the last 'ANSWER:' line; classes correct, near, approximation, wrong, no-answer, error",
        "expected_values": "computed by scripts/build_true_cost_page.py calc; for true_rate the nominal rate (monthly rate times 12) is also accepted",
        "what_would_count": "the share of 20 answers classed correct per model, reported by kind of question. No threshold is set in advance for calling a model good or bad.",
        "limits": "One repeat, three inexpensive models, twenty questions written by the publisher of the tool; not a ranking of assistants. Consumer chat products may call a calculator tool and would then do better than these unaided API answers. A truncated answer counts as no-answer."}, indent=1, ensure_ascii=False))
    else: sys.exit(__doc__)
