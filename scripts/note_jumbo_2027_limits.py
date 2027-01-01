#!/usr/bin/env python3
"""mortgage-calculator-jumbo-loans.html is a retired guide written in May 2026 (noindex). It stays as written, with its
2026 limits labelled 2026 wherever they stand alone, and a note above the text that gives the 2027 limits. Every amount
is read from the FHFA rule files; none is typed here.

  python3 scripts/note_jumbo_2027_limits.py [--check]
"""
import json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = os.path.join(R, "mortgage-calculator-jumbo-loans.html")
def rule(y): return json.load(open(os.path.join(R, "rules", f"fhfa-conforming-loan-limits-{y}.json"), encoding="utf-8"))
def cell(x, start): return next(int(c["limit_usd"]) for c in x["cells"] if c.get("units") == 1 and c.get("area", "").startswith(start))
def usd(v): return f"${v:,}"
q26, q27 = rule(2026), rule(2027)
b26, b27, h27 = usd(cell(q26, "baseline (most")), usd(cell(q27, "baseline (most")), usd(cell(q27, "high-cost ceiling"))
NOTE = (f'<div data-frc-2027-note style="max-width:760px;margin:16px auto;padding:12px 16px;border:1px solid #e0b64a;border-radius:8px;color:#f3e3b0;font-size:14px;line-height:1.6">'
        f'This guide was written in May 2026 and uses the 2026 limits. From 1 January 2027 the conforming loan limit is {b27} in most of the US '
        f'and up to {h27} in high-cost areas (<a style="color:#f3e3b0" href="{q27["source_url"]}">{q27["issuer_of_rule"]}</a>; '
        f'<a style="color:#f3e3b0" href="/rules/fhfa-conforming-loan-limits-2027.json">rule file</a>). A loan above that is a jumbo loan in 2027.</div>')
def build(s):
    s = re.sub(r'<div data-frc-2027-note.*?</div>\n?', "", s, flags=re.S)
    s = s.replace(f"Jumbo loans for homes above {b26} have", f"In 2026, jumbo loans for homes above {b26} have")
    s = s.replace(f"well above the {b26} conforming limit.", f"well above the 2026 conforming limit of {b26}.")
    i = s.index('<div class="scenario'); i = s.rfind("\n", 0, i) + 1
    return s[:i] + NOTE + "\n" + s[i:]
src = open(P, encoding="utf-8").read(); out = build(src)
assert b26 in out and out.count("data-frc-2027-note") == 1 and build(out) == out
if "--check" in sys.argv:
    if src != out: raise SystemExit("mortgage-calculator-jumbo-loans.html: 2027 note is not current")
    print("jumbo page: 2027 note current", b27, h27)
else:
    open(P, "w", encoding="utf-8").write(out); print("jumbo page: note written", b27, h27)
