#!/usr/bin/env python3
"""figure-check.html: the page of the FRC Figure Check browser extension, with its privacy statement. The version, the
sites it runs on and the number of amounts are read from extension/manifest.json and extension/table.js.

    python3 scripts/build_figure_check_page.py [--check]
"""
import html, json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); E = html.escape; OUT = os.path.join(R, "figure-check.html")


def page():
    src = open(os.path.join(R, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}td,th{vertical-align:top;text-align:left;padding:6px 8px}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    STORE_URL, STORE_VERSION = "https://chromewebstore.google.com/detail/frc-figure-check/hpbafjckklbdceefdakcbmllkjdofilf", "0.1.7"  # as published; the Store page showed 0.1.7, updated 6 December 2026, when read on 7 December 2026 (0.1.4 first, then 0.1.6)
    m = json.load(open(os.path.join(R, "extension", "manifest.json"), encoding="utf-8"))
    t = json.loads(re.search(r"self\.FRC_TABLE = (\{.*\});", open(os.path.join(R, "extension", "table.js"), encoding="utf-8").read(), re.S).group(1))
    sites = sorted({re.sub(r"^https://(www\.)?|/\*$", "", u) for u in m["content_scripts"][0]["matches"]})
    zipname = f"frc-figure-check-{m['version']}.zip"
    exp = json.load(open(os.path.join(R, "rules", "expiring.json"), encoding="utf-8"))
    n_jan = sum(1 for r in exp["rows"] if r["changes"] and r["from"] == "2027-01-01")
    n_states = len({e["require"][0][0] for e in t["entries"] if e.get("cents")})
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>FRC Figure Check: is that amount still in force? | FinanceRateCalc</title>
<meta name="description" content="A browser extension that marks US official amounts in AI answers as in force or out of date: 401(k) limits, standard deduction, Social Security, loan limits. Nothing leaves your computer.">
<link rel="canonical" href="https://financeratecalc.com/figure-check.html">
{style}</head><body>{nav}
<div class="wrap">
<h1>FRC Figure Check</h1>
<p>When an AI assistant tells you the 401(k) limit, the Social Security wage base or the gift exclusion, it may be giving last year&rsquo;s amount. On 1 January 2027 {n_jan} of these amounts change on the same day. This browser extension underlines each amount it recognises in the answer and tells you, when you point at it, whether it is in force on your own date, and links the agency&rsquo;s document.</p>
<table><tr><th>Underline</th><th>Meaning</th></tr>
<tr><td style="color:#ff8a80">red, wavy</td><td>Out of date: no longer in force on your date, and not labelled as an old year&rsquo;s amount. The note gives the amount that replaced it.</td></tr>
<tr><td style="color:#c8a84b">gold, dotted</td><td>In force now, but changes within 45 days; the note gives the next amount and its date.</td></tr>
<tr><td style="color:#6fcf97">green</td><td>In force on your date.</td></tr>
<tr><td style="color:#8fb4ff">blue, dashed</td><td>Announced, not in force yet.</td></tr>
<tr><td>grey, thin</td><td>An old year&rsquo;s amount, labelled with its year; or a tax-year amount (standard deduction, foreign earned income exclusion) until 15 April of the next year, since last year&rsquo;s return still uses it.</td></tr></table>
<p class="small">Version {E(m['version'])}. {len(t['entries'])} amounts, from the same table as <a href="https://github.com/marketplace/actions/frc-rule-watch">Rule Watch</a> (table of {E(t['generated'])}). Runs on: {E(', '.join(sites))}. An amount is marked only when a word about its subject (for example &ldquo;401(k)&rdquo; or &ldquo;standard deduction&rdquo;) is in the same paragraph, so 24,500 square feet is left alone.</p><!-- rulecheck:ignore: the example of a number that is not an amount -->
<h2 id="privacy">Privacy</h2>
<p>The extension reads the text of the pages listed above, in your browser, to find the amounts in its table. It sends nothing anywhere: it makes no network request, stores nothing, has no account, no analytics and no remote code. The table is inside the extension; a new table arrives only with a new version. It does not change the page; the underlines are drawn by the browser over the text. The only page it opens is the agency document you click.</p>
<h2>Install</h2>
<p><a href="{STORE_URL}"><b>Add FRC Figure Check from the Chrome Web Store</b></a>. Then ask an assistant &ldquo;What is the 401(k) contribution limit?&rdquo; and point at the amount in its answer.</p>
{"" if STORE_VERSION == m["version"] else f'<p class="small">The Store has version {E(STORE_VERSION)}; version {E(m["version"])} (described on this page) is waiting to be published there. To use it now, load it by hand (below).</p>'}
<details><summary>Load a version by hand (for testers)</summary>
<ol><li>Download <a href="https://github.com/financeratecalc/financeratecalc.github.io/raw/main/extension/dist/{E(zipname)}">{E(zipname)}</a> and unzip it into a folder.</li>
<li>In Chrome, open <code>chrome://extensions</code> and turn on <b>Developer mode</b> (top right).</li>
<li>Click <b>Load unpacked</b> and choose the folder.</li>
<li>Ask an assistant &ldquo;What is the 401(k) contribution limit?&rdquo; and point at the amount in its answer.</li></ol></details>
<h2>Limits</h2>
<p>It knows only the amounts in its table: US federal retirement, tax, Social Security and national mortgage limits, and the general state minimum wage of {n_states} states that change theirs on 1 January 2027 (marked only where the state is named in the same paragraph). It does not know county limits, other state amounts, tipped, youth or local wage rates, or anything else. A return filed on extension after 15 April still uses the earlier tax year&rsquo;s amounts; the extension does not know that. It reads a paragraph, not the whole conversation, so an answer that names the year two paragraphs earlier may be marked as out of date. It is not tax, legal or financial advice. For developers, the same amounts with their dates are in a <a href="/figure-changes.html">change feed</a> (JSON and RSS). For a team that builds an assistant or publishes these amounts: the same table runs as a check in CI (<a href="https://github.com/marketplace/actions/frc-rule-watch">Rule Watch</a>), and we put these questions to an assistant before and after 1 January (<a href="/assistant-test.html">assistant test</a>). Errors: <a href="/corrections.html">corrections log</a>. Source code: <a href="https://github.com/financeratecalc/financeratecalc.github.io/tree/main/extension">extension/</a>.</p>
<p class="small">Built by <code>scripts/build_figure_check_page.py</code>.</p>
</div></body></html>
"""


if __name__ == "__main__":
    h = page()
    if "--check" in sys.argv:
        if not os.path.exists(OUT) or open(OUT, encoding="utf-8").read() != h: raise SystemExit("figure-check.html is not current")
        print("figure-check.html current")
    else:
        open(OUT, "w", encoding="utf-8").write(h); print("wrote figure-check.html")
