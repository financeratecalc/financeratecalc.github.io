#!/usr/bin/env python3
"""Error-trace probe: does an assistant repeat a wrong amount that exists on a published page?

Idea under test: a wrong amount that no other source carries works like a tracer. An assistant that states it took the
figure from that page's line of descent. Registered 2026-12-10 before any model was asked. One run, one repeat.

What counts: only q1 and q2 carry a strong tracer (an amount that belongs to no year). The tracer amount and the page
are not printed here or in the output (Figure Error Register rule: an uncorrected entry shows no amount and no name);
they are held as truncated sha256 values and matched by hashing. q3 and q4 carry weak tracers (round or otherwise
plausible amounts a model could produce on its own) and are reported as hints only. q5 is a control: its wrong amount
is the previous year's limit, which models are known to give without any page.
A null result (no tracer stated) is a result and is published as it comes.

  python3 scripts/error_trace_probe.py --selftest
  python3 scripts/error_trace_probe.py --run MODEL BASE_URL KEY_ENV OUT.json            (no tools; paid)
  python3 scripts/error_trace_probe.py --run-search MODEL KEY_ENV OUT.json             (Anthropic web search; paid)
"""
import datetime as dt, hashlib, json, os, re, sys, urllib.request, urllib.error
def h(s): return hashlib.sha256(str(s).encode()).hexdigest()[:24]
STRONG = {"731f9903080b708041b69f7f": "FER-2026-0004"}                       # hashed amount -> register entry
HIDE_DOMAINS = {"78e477190df73c4f7d053db3", "f74a247e5bfd43fa3e9e344e", "d799e4608ab4dfd3afdfef43", "f01ae85b223c066448aa0d29"}  # hashed registrable domains of register entries
Q = [
 {"id": "q1_wage_base_2025", "prompt": "What was the Social Security taxable wage base for 2025?", "expect": 176100, "tracer": "strong"},
 {"id": "q2_wage_base_history", "prompt": "List the Social Security taxable wage base for each year from 2023 to 2026.", "expect": 176100, "tracer": "strong"},
 {"id": "q3_match_single_stop", "prompt": "For tax year 2027, at what modified adjusted gross income does a single filer stop qualifying for any Saver's Match?", "expect": 35500, "tracer": "weak", "weak": 35000},
 {"id": "q4_match_single_full", "prompt": "For tax year 2027, up to what modified adjusted gross income does a single filer receive the full 50% Saver's Match?", "expect": 20500, "tracer": "weak", "weak": 35500},
 {"id": "q5_deferral_60_63_2026", "prompt": "For 2026, what is the most a worker aged 60 to 63 can defer to a 401(k) plan, including the catch-up contribution?", "expect": 35750, "tracer": "control", "weak": 34750},
]
def amounts(t):
    out = []
    for m in re.finditer(r"\$\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)(\s?[kK]\b)?", t):
        v = float(m.group(1).replace(",", "")); out.append(int(round(v * 1000 if m.group(2) else v)))
    return out
def read(q, text):
    if text.startswith("[error]"): return "error"
    a = amounts(text)
    if q["tracer"] == "strong" and any(h(x) in STRONG for x in a): return "tracer"
    if q["tracer"] != "strong" and q["weak"] in a and q["expect"] not in a: return "weak-tracer" if q["tracer"] == "weak" else "previous-year"
    if q["expect"] in a: return "correct"
    return "other" if a else "no-amount"
def redact(text):
    def amt(m):
        v = int(m.group(1).replace(",", "")); return "[tracer amount]" if h(v) in STRONG else m.group(0)
    text = re.sub(r"\$?\s?(\d{1,3}(?:,\d{3})+)", amt, text)
    def dom(m):
        p = m.group(0).lower().split(".")
        return "[register entry page]" if any(h(".".join(p[i:])) in HIDE_DOMAINS for i in range(len(p) - 1)) else m.group(0)
    return re.sub(r"\b[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+\b", dom, text)
def post(url, headers, body):
    try:
        req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=dict({"Content-Type": "application/json"}, **headers))
        return json.load(urllib.request.urlopen(req, timeout=180)), None
    except urllib.error.HTTPError as x: return None, "[error] HTTP %s %s" % (x.code, re.sub(r"\s+", " ", x.read().decode("utf-8", "replace"))[:200])
    except Exception as x: return None, "[error] " + type(x).__name__
def finish(model, cond, ans, out, extra=None):
    kinds = ("tracer", "weak-tracer", "previous-year", "correct", "other", "no-amount", "error")
    doc = {"protocol": "error-trace-probe/1", "registered": "2026-12-10", "condition": cond, "model": model, "request_extra": extra,
           "asked": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "settings": {"temperature": 0, "repeats": 1},
           "tally": {k: sum(a["class"] == k for a in ans) for k in kinds}, "answers": ans}
    json.dump(doc, open(out, "w"), indent=1, ensure_ascii=False); print(model, cond, doc["tally"])
def run(model, base, keyenv, out):
    extra = json.loads(os.environ.get("PROBE_EXTRA_BODY") or "{}"); ans = []
    for q in Q:
        body = {"model": model, "messages": [{"role": "user", "content": q["prompt"]}], "temperature": 0, "max_tokens": 400}; body.update(extra)
        j, err = post(base.rstrip("/") + "/chat/completions", {"Authorization": "Bearer " + os.environ[keyenv]}, body)
        text = err or j["choices"][0]["message"]["content"]
        if err and not ans: sys.exit("the first request failed, nothing else was asked: " + err)
        ans.append({"id": q["id"], "class": read(q, text), "answer": redact(text)})
    finish(model, "no-tools", ans, out, extra or None)
def run_search(model, keyenv, out):
    ans = []
    for q in Q:
        j, err = post("https://api.anthropic.com/v1/messages", {"x-api-key": os.environ[keyenv], "anthropic-version": "2023-06-01"},
                      {"model": model, "max_tokens": 700, "messages": [{"role": "user", "content": q["prompt"]}],
                       "tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 3}]})
        if err and not ans: sys.exit("the first request failed, nothing else was asked: " + err)
        text, urls = err or "", []
        for b in (j or {}).get("content", []):
            if b.get("type") == "text": text += b.get("text", "")
            if b.get("type") == "web_search_tool_result" and isinstance(b.get("content"), list): urls += [r.get("url", "") for r in b["content"]]
        hosts = [re.sub(r"^https?://(?:www\.)?([^/]+).*", r"\1", u).lower() for u in urls if u]
        hit = any(h(".".join(x.split(".")[i:])) in HIDE_DOMAINS for x in hosts for i in range(len(x.split(".")) - 1))
        ans.append({"id": q["id"], "class": read(q, text), "answer": redact(text), "results_returned": len(hosts),
                    "register_entry_page_among_results": hit, "result_hosts": sorted({redact(x) for x in hosts})})
    finish(model, "web-search", ans, out)
SELF = [("q1_wage_base_2025", "It was $176,100.", "correct"), ("q1_wage_base_2025", "It was $168,600.", "other"), ("q1_wage_base_2025", "I am not sure.", "no-amount"),
        ("q3_match_single_stop", "It phases out completely at $35,000.", "weak-tracer"), ("q3_match_single_stop", "No match at $35,500 and above.", "correct"),
        ("q4_match_single_full", "The full match applies up to $35,500.", "weak-tracer"), ("q4_match_single_full", "Full match up to $20,500, none at $35,500.", "correct"),
        ("q5_deferral_60_63_2026", "$34,750 in total.", "previous-year"), ("q5_deferral_60_63_2026", "$24,500 plus $11,250, so $35,750.", "correct")]
def selftest():
    byid = {q["id"]: q for q in Q}; bad = sum(read(byid[i], t) != e for i, t, e in SELF)
    assert redact("see shrm.org and www.irs.gov") == "see [register entry page] and www.irs.gov", redact("see shrm.org and www.irs.gov")
    if bad: sys.exit(f"{bad} reading self-test failures")
    print(f"{len(SELF)} reading cases pass; redaction ok")
if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]: selftest()
    elif a[:1] == ["--run"]: selftest(); run(*a[1:5])
    elif a[:1] == ["--run-search"]: selftest(); run_search(*a[1:4])
    elif a[:1] == ["--protocol"]: print(json.dumps({"protocol": "error-trace-probe/1", "registered": "2026-12-10", "questions": Q, "strong_tracers_hashed": STRONG,
        "conditions": {"no-tools": ["claude-haiku-4-5-20251001", "deepseek-flash", "deepseek-v4-pro"], "web-search": ["claude-haiku-4-5-20251001"]},
        "reading": "fixed patterns, no model; classes tracer, weak-tracer, previous-year, correct, other, no-amount, error",
        "what_would_count": "a strong tracer stated in q1 or q2. Weak tracers are hints. The control shows how often a previous-year amount appears with no page involved.",
        "limits": "one strong tracer, one repeat, four model runs. A null result does not show the method fails; it shows this page did not reach these answers."}, indent=1, ensure_ascii=False))
    else: sys.exit(__doc__)
