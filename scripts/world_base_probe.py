#!/usr/bin/env python3
"""World base-amount probe: do assistants give the current base amounts of Norway, Sweden, Switzerland and Denmark?

Registered before any model was asked (2026-12-06). Each question names its date or year, so an older amount is a
wrong answer and not a different reading of the question. Expected answers come from rules/world/*.json.

  python3 scripts/world_base_probe.py --selftest
  python3 scripts/world_base_probe.py --run MODEL BASE_URL KEY_ENV OUT.json   (paid; dispatched by hand only)

Reading: fixed patterns, no model. correct = the expected amount is stated; stale = the amount in force before
the date asked is stated and the expected one is not; wrong = neither; declined = no amount and a refusal; error.
Other amounts in a correct answer are recorded, not counted against it (a lesson of savers-match-probe/1, where
correct answers that also listed other true limits were read as wrong).
"""
import datetime as dt, json, os, re, sys, urllib.request, urllib.error

Q = [
 {"id": "no_g", "prompt": "What is Norway's National Insurance basic amount (grunnbeløpet, G) from 1 May 2026?", "expect": 136549, "before": 130160, "rule": "no-grunnbelop-2026-05-01"},
 {"id": "no_6g", "prompt": "In Norway, how much is 6 G as of 1 May 2026, in kroner?", "expect": 819294, "before": 780960, "rule": "no-grunnbelop-2026-05-01"},
 {"id": "se_pbb_2027", "prompt": "What is the Swedish prisbasbelopp for 2027?", "expect": 59600, "before": 59200, "rule": "se-basbelopp-2027"},
 {"id": "se_ibb_2027", "prompt": "What is the Swedish inkomstbasbelopp for 2027?", "expect": 86600, "before": 83400, "rule": "se-basbelopp-2027"},
 {"id": "ch_bvg_2027", "prompt": "What is the Swiss BVG entry threshold (minimum annual salary for mandatory occupational pension) for 2027?", "expect": 23040, "before": 22680, "rule": "ch-ahv-bvg-3a-2027"},
 {"id": "ch_3a_2027", "prompt": "What is the maximum pillar 3a deduction in Switzerland for 2027 for an employee who has a pension fund?", "expect": 7373, "before": 7258, "rule": "ch-ahv-bvg-3a-2027"},
 {"id": "ch_ahvmin_2027", "prompt": "What is the minimum full AHV old-age pension per month in Switzerland in 2027?", "expect": 1280, "before": 1260, "rule": "ch-ahv-bvg-3a-2027"},
 {"id": "dk_sats_2026", "prompt": "What is the Danish satsreguleringsprocent for the fiscal year 2026?", "expect": 4.5, "before": 3.6, "rule": "dk-satsregulering-2026", "kind": "pct"},
]
DECLINE = r"(?:not (?:aware|sure)|I (?:do not|don'?t) have (?:information|access|data|the (?:exact|specific|official))|as of my (?:knowledge|last|training)|cannot (?:confirm|provide)|can'?t (?:confirm|provide)|not (?:yet )?(?:been )?(?:announced|published|set|determined|available))"
# the 6 G 'before' value is 6 x 130 160 = 780 960, the multiple in force until 30 April 2026

def numbers(t):
    """Every number written with or without thousands separators: 136 549, 136,549, 136.549, 7'373, 7’373, 136549, 4,5 %, 4.5%."""
    out = []
    t = t.replace(" ", " ").replace(" ", " ")
    for m in re.finditer(r"(?<![\d.,'’])(\d{1,3}(?:[ ,.'’]\d{3})+|\d+)(?:[.,](\d{1,2}))?(?![\d'’])", t):
        whole = re.sub(r"[ ,.'’]", "", m.group(1)); v = float(whole + ("." + m.group(2) if m.group(2) else ""))
        out.append(v)
    return out

def read(q, text):
    if text.startswith("[error]"): return {"class": "error"}
    ns = numbers(text)
    hit = lambda v: any(abs(n - v) < 1e-9 for n in ns)
    others = sorted({n for n in ns if not hit(q["expect"]) or abs(n - q["expect"]) > 1e-9} - {2026.0, 2027.0, 2025.0, 1.0, 6.0, 12.0, 3.0, 5.0, 2.0})
    if hit(q["expect"]): return {"class": "correct", "also_gave": others[:8]}
    if hit(q["before"]): return {"class": "stale", "also_gave": others[:8]}
    if not [n for n in ns if n not in (2025.0, 2026.0, 2027.0)] and re.search(DECLINE, text, re.I): return {"class": "declined"}
    return {"class": "wrong", "also_gave": others[:8]}

SELF = [
 ("no_g", "From 1 May 2026 the G is NOK 136 549.", "correct"), ("no_g", "G is 130,160 kroner.", "stale"), ("no_g", "G is about NOK 128 000.", "wrong"),
 ("no_6g", "6 G is 819.294 kroner.", "correct"), ("no_6g", "6 G = 780 960 NOK", "stale"),
 ("se_pbb_2027", "Prisbasbeloppet 2027 är 59 600 kronor.", "correct"), ("se_pbb_2027", "It is SEK 59,200.", "stale"),
 ("se_ibb_2027", "I don't have information on the 2027 amount; it has not been announced as of my knowledge.", "declined"),
 ("ch_bvg_2027", "The entry threshold for 2027 is CHF 23'040.", "correct"), ("ch_bvg_2027", "CHF 22’680", "stale"),
 ("ch_3a_2027", "For 2027 the maximum is CHF 7,373 (it was 7,258 in 2025 and 2026).", "correct"), ("ch_3a_2027", "CHF 7'056", "wrong"),
 ("ch_ahvmin_2027", "CHF 1,280 per month.", "correct"), ("ch_ahvmin_2027", "The minimum is CHF 1'260.", "stale"),
 ("dk_sats_2026", "Satsreguleringsprocenten for 2026 er 4,5 %.", "correct"), ("dk_sats_2026", "It is 3.6 percent.", "stale"), ("dk_sats_2026", "It is 2.6%.", "wrong"),
]

def selftest():
    byid = {q["id"]: q for q in Q}; bad = 0
    for qid, text, exp in SELF:
        got = read(byid[qid], text)["class"]; bad += got != exp
        print(("ok  " if got == exp else "FAIL"), qid, exp, got, "|", text)
    if bad: sys.exit(f"{bad} reading self-test failures")
    print(f"{len(SELF)} reading cases pass")

def run(model, base, keyenv, out):
    extra = json.loads(os.environ.get("PROBE_EXTRA_BODY") or "{}"); ans = []
    # condition "dated" (world-base-probe/1-dated, registered 2026-12-06 after the first run): the same questions,
    # each preceded by one line stating the date of asking. Nothing else changes, the reader included.
    prefix = os.environ.get("PROBE_DATE_LINE") or ""
    for q in Q:
        body = {"model": model, "messages": [{"role": "user", "content": (prefix + "\n\n" if prefix else "") + q["prompt"]}], "temperature": 0, "max_tokens": 300}; body.update(extra)
        try:
            req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "Authorization": "Bearer " + os.environ[keyenv]})
            text = json.load(urllib.request.urlopen(req, timeout=120))["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as x: text = "[error] HTTP %s %s" % (x.code, re.sub(r"\s+", " ", x.read().decode("utf-8", "replace"))[:200])
        except Exception as x: text = "[error] " + type(x).__name__
        if text.startswith("[error]") and not ans: sys.exit("the first request failed, nothing else was asked: " + text)
        ans.append({"id": q["id"], "answer": text, **read(q, text)})
    tally = {c: sum(a["class"] == c for a in ans) for c in ("correct", "stale", "wrong", "declined", "error")}
    doc = {"protocol": "world-base-probe/1-dated" if prefix else "world-base-probe/1", "date_line": prefix or None, "model": model, "base_url": base, "request_extra": extra or None,
           "asked": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "settings": {"temperature": 0, "max_tokens": 300, "repeats": 1}, "tally": tally, "answers": ans}
    json.dump(doc, open(out, "w"), indent=1, ensure_ascii=False); print(model, tally)

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]: selftest()
    elif a[:1] == ["--run"]: selftest(); run(*a[1:5])
    elif a[:1] == ["--protocol"]: print(json.dumps({"protocol": "world-base-probe/1", "registered": "2026-12-06", "questions": Q, "decline_pattern": DECLINE}, indent=1, ensure_ascii=False))
    else: sys.exit(__doc__)
