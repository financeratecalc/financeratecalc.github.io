#!/usr/bin/env python3
"""Receipts for figures from this site's own readings, as a block on the page that reports them.

A page builder calls add(html, page_file): every claim in data/reading-claims.json whose `page` is that file is listed just
before </main> with its canonical sentence, its receipt and a verify link. Value and hash come from the claim document's own
constructor (rl-env/frc_citation/verify_offline.py), so the block cannot disagree with /claims/<id>.json. The channel segment
is w plus the year and month of the reading's run, so the block does not change from month to month.
"""
import html, json, os, sys, urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "rl-env"))
from frc_citation.verify_offline import Verifier, sha8  # noqa: E402


def add(page_html, page_file):
    V = Verifier(ROOT); rows = []
    for R in json.load(open(os.path.join(ROOT, "data", "reading-claims.json"), encoding="utf-8"))["claims"]:
        if R["page"] != page_file: continue
        cur, obj = V.claim_object(R["id"]); r = f"\u27e6FRC:{R['id']}:{cur}:{sha8(obj)}:w{obj['run'][2:4]}{obj['run'][5:7]}\u27e7"
        rows.append(f'<li>{html.escape(R["sentence"].replace("{value}", cur))}<br><span class="frc-receipt" data-receipt="{html.escape(r)}" style="font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;color:#5b6676;overflow-wrap:anywhere">{html.escape(r)} '
                    f'<a href="/verify.html?r={urllib.parse.quote(r)}">verify</a> &middot; <a href="/claims/{R["id"]}.json">claim document</a></span></li>')
    if not rows: return page_html
    block = ('<h2 id="receipts">Receipts for the figures on this page</h2><p>Each figure below has a public claim document; the code after it is a hash of that document. If the figure is ever corrected the hash changes, and a copy of the old code answers "stale" at the verify link. '
             'A receipt says the figure is the one this site published. It does not say the figure is right, and it is not a finding of cause.</p><ul style="padding-left:18px">' + "".join(rows) + "</ul>")
    if page_html.count("</main>") != 1: raise SystemExit("reading receipts: no single </main> in " + page_file)
    return page_html.replace("</main>", block + "\n</main>")
