#!/usr/bin/env python3
"""Writes the directory-listing line and the TRTS 2027 finding into mcp-server.html between <!-- trts:begin/end -->
markers, generated from provenance/trts-2027/summary.json (counts exported from the private run files; the questions
are held back). python3 scripts/build_trts_note.py [--check]"""
import json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PAGE = os.path.join(R, "mcp-server.html")
S = json.load(open(os.path.join(R, "provenance/trts-2027/summary.json")))
def row(model, form): return next(r for r in S["rows"] if r["model"].startswith(model) and r["form"] == form)
sc, so, hc, ho = row("claude-sonnet-4-6", "closed book"), row("claude-sonnet-4-6", "open book"), row("claude-haiku-4-5", "closed book"), row("claude-haiku-4-5", "open book")
j = lambda p: ", ".join(str(x) for x in p[:-1]) + " and " + str(p[-1])
q = sc["questions"]
note = (f'<p><b>Listed in the Claude connectors directory</b> since 13 December 2026: one address, no account, the same 24 read-only tools.</p>\n'
        f'<p><b>Why a dated source matters, measured.</b> We asked {q} questions about US official amounts that change around 1 January 2027 '
        f'(401(k) and IRA limits, the standard deduction, Social Security, Medicare, conforming and FHA loan limits, state minimum wages), three times each. '
        f'Without a source, Claude Sonnet 4.6 gave an earlier year&rsquo;s official amount as the answer in {j(sc["older_year_answers_per_repeat"])} of {q} answers; '
        f'with the 2026 and 2027 values and the agency&rsquo;s rule on what each applies to placed before the question, in {j(so["older_year_answers_per_repeat"])}. '
        f'Claude Haiku 4.5 mostly declined to answer without a source ({hc["no_answer"]} of {hc["answers"]} attempts) and gave an earlier year&rsquo;s amount in {j(hc["older_year_answers_per_repeat"])} of {q}; with the source, {j(ho["older_year_answers_per_repeat"])}. '
        f'Graded by code, no judge model; an earlier-year answer is counted only when it matches a dated official amount we hold, so the counts are a lower bound. '
        f'The questions are held back from publication so they stay unseen; counts, method and result-file hashes: '
        f'<a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/trts-2027/summary.json" style="color:#C8A84B">summary.json</a>.</p>')
src = open(PAGE, encoding="utf-8").read(); B, E = "<!-- trts:begin -->", "<!-- trts:end -->"
if B not in src:
    a = src.index("<p>This is the fourth option:"); src = src[:a] + B + "\n" + E + "\n" + src[a:]
new = src[:src.index(B) + len(B)] + "\n" + note + "\n" + src[src.index(E):]
if "--check" in sys.argv:
    sys.exit(0 if new == open(PAGE, encoding="utf-8").read() else (print("mcp-server.html trts note out of date: run scripts/build_trts_note.py") or 1))
open(PAGE, "w", encoding="utf-8").write(new); print("wrote trts note")
