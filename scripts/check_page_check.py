#!/usr/bin/env python3
"""Tests check-my-page.html's checker in a real browser (Playwright + Chrome) on a fixed sample page: a stale 401(k) limit
is out of date, the 2026 one is in force, a labelled 2025 amount is an old year's amount, an unrelated 23,500 and script
text are left alone. Run locally; rule-watch runs only build_page_check_page.py --check.

    python3 scripts/check_page_check.py
"""
import os, sys, threading, functools, http.server
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE = """<html><body><script>var x="401(k) limit 23,500";</script>
<p>The 401(k) elective deferral limit is $23,500 for employees.</p>
<p>For 2026 the 401(k) contribution limit is $24,500.</p>
<p>In 2025 the 401(k) limit was $23,500, up from 2024.</p>
<p>The warehouse covers 23,500 square feet.</p></body></html>"""
OURS = """<html><body><p>Lenders turn down many people.</p>
<p>About 22.1% of mortgage applications were denied, so you will probably be denied too. Source: <a href="https://financeratecalc.com/fha-denial-rate-2025.html">FinanceRateCalc</a></p>
<p>In 2025, 22.1% of FHA credit decisions were denials.</p>
<p>The house has 3 bedrooms.</p></body></html>"""
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=R))
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    p = b.new_page(); p.goto(f"http://127.0.0.1:{srv.server_address[1]}/check-my-page.html")
    r = p.evaluate("""s => window.FRC_PAGE_CHECK(new DOMParser().parseFromString(s, 'text/html')).map(h => [h.amount.replace(/\\s/g, ''), h.j.cls])""", SAMPLE)
    o = p.evaluate("""async s => { const d = new DOMParser().parseFromString(s, 'text/html'); const bl = await window.FRC_OUR_BLOCKS(d);
        const per = []; for (const t of bl) { const a = await window.FRC_ANALYZE(t); per.push(a.c); } return {n: bl.length, per}; }""", OURS)
    b.close()
srv.shutdown()
tests = {"stale found": ["$23,500", "stale"] in r, "current in force": any(a == "$24,500" and c in ("ok", "soon") for a, c in r),
         "labelled old year": ["$23,500", "dated"] in r, "square feet and script ignored": len(r) == 3,
         "our paragraphs found (2 of 4)": o["n"] == 2,
         "overstretched quote flagged (prediction, all-mortgage scope)": o["n"] == 2 and o["per"][0]["flags"] >= 2,
         "careful quote clean": o["n"] == 2 and o["per"][1]["flags"] == 0 and o["per"][1]["stale"] == 0 and o["per"][1]["verified"] >= 1}
for k, v in tests.items():
    if not v: print("FAIL", k, r, o)
print(f"page check: {sum(tests.values())}/{len(tests)}"); sys.exit(0 if all(tests.values()) else 1)
