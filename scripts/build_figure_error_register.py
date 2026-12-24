#!/usr/bin/env python3
"""figure-error-register.html and transparency/figure-error-register.json: a register of errors found in published
official figures. Rule of the register: a publisher is named only after it was told and the page was corrected.
Entries not yet corrected carry no name, no address and no printed amount, only the topic, the kind of error and the dates.

  python3 scripts/build_figure_error_register.py [--check]
"""
import datetime as dt, hashlib, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = os.path.join(ROOT, "transparency", "figure-error-register.json"); H = os.path.join(ROOT, "figure-error-register.html")
KINDS = {"stale-figure": "an earlier year's amount shown as the current one", "stale-date": "a date that has passed shown as upcoming",
         "estimate-as-official": "an estimate shown as the official amount", "stale-citation": "a citation to a renumbered or replaced text",
         "wrong-arithmetic": "a row or formula that does not agree with itself", "wrong-cell": "an amount in the wrong row or column",
         "wrong-date": "a date or deadline that is not the one the issuing office gives"}
STATUS = {"found": "found, publisher not yet told", "told": "publisher told, not yet corrected", "corrected": "corrected"}
# (id, found, topic, kind, publisher class, told, corrected, publisher name [only when corrected], rule id or None, note)
E = [
 ("FER-2026-0001", "2026-12-06", "Saver's Match income limit for 2027", "wrong-cell", "payroll and HR firm", "2026-12-06", None, None, "irs-savers-match-2027", ""),
 ("FER-2026-0002", "2026-12-06", "Saver's Match income limit for 2027", "wrong-cell", "continuing-education provider for accountants", "2026-12-06", None, None, "irs-savers-match-2027", ""),
 ("FER-2026-0003", "2026-12-07", "401(k) elective deferral limit", "stale-figure", "calculator platform for advisers", None, None, None, "irs-retirement-plan-limits-2026", ""),
 ("FER-2026-0004", "2026-12-07", "Social Security wage base", "stale-figure", "calculator site", None, None, None, "ssa-cola-and-wage-base-2026", ""),
 ("FER-2026-0005", "2026-12-07", "federal poverty guidelines", "stale-figure", "benefits information site", None, None, None, None, "amounts two years old on a page about the current year"),
 ("FER-2026-0006", "2026-12-07", "federal poverty guidelines", "stale-figure", "news blog", None, None, None, None, "table headed with one year holding an earlier year's amounts"),
 ("FER-2026-0007", "2026-12-07", "HSA contribution limits", "stale-figure", "investment adviser", None, None, None, None, "every column one year behind"),
 ("FER-2026-0008", "2026-12-07", "HDHP minimum deductible and out-of-pocket maximum", "stale-figure", "calculator site", None, None, None, None, "the page's table and its own FAQ disagree"),
 ("FER-2026-0009", "2026-12-10", "401(k) elective deferral limits, yearly chart", "wrong-arithmetic", "membership association", "2026-12-10", None, None, "irs-retirement-plan-limits-2026", "two rows do not agree with their own change column"),
 ("FER-2026-0010", "2026-12-10", "Property assessment grievance deadline, one New York county, in a table of county deadlines", "wrong-date", "property-tax appeal service", "2026-12-10", None, None, None, "the printed date fell after the deadline the town gives; the day named in the note and the date printed do not agree either"),
 ("FER-2026-0011", "2026-12-10", "Personal-injury filing deadlines for two states, in a fifty-state table", "wrong-date", "national legal directory", "2026-12-10", "2026-12-24", "LegalMatch", None, "both rows gave the period that applied before the state changed it; the page carried a later update date and a fact-checked label. Read again on 2026-12-24: both rows give the current period. The day of the change is not known, so the count of days is an upper limit; whether the note led to it is not known either"),
 ("FER-2026-0012", "2026-12-10", "Residential clean energy (solar) tax credit: last year available", "stale-figure", "personal finance publisher", "2026-12-10", None, None, None, "the article says the credit runs for years after the date the IRS page gives as its end"),
]
def data():
    items = []
    for i, found, topic, kind, cls, told, corr, name, rule, note in E:
        st = "corrected" if corr else ("told" if told else "found")
        assert kind in KINDS and (name is None or st == "corrected"), i
        items.append({"id": i, "found": found, "topic": topic, "kind": kind, "publisher_class": cls, "told": told, "corrected": corr,
                      "status": st, "publisher": name if st == "corrected" else None, "frc_rule": rule, "note": note,
                      "days_to_correction": (dt.date.fromisoformat(corr) - dt.date.fromisoformat(told)).days if corr else None})
    c = {s: sum(1 for x in items if x["status"] == s) for s in STATUS}
    d = {"register": "FRC Figure Error Register", "version": "0.1", "as_of": max(d for x in E for d in (x[1], x[5], x[6]) if d),
         "rule": "A publisher is named only after it was told and the page was corrected. Until then an entry carries no name, no address and no printed amount.",
         "kinds": KINDS, "counts": dict(c, total=len(items)), "items": items}
    d["sha256"] = hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    return d
def page(d):
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}td{vertical-align:top}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]; c = d["counts"]
    rows = "".join(f"<tr><td>{x['id']}</td><td>{x['found']}</td><td>{x['topic']}" + (f"<br><span class=\"small\">{x['note']}</span>" if x["note"] else "") +
                   f"</td><td>{KINDS[x['kind']]}</td><td>{x['publisher'] or x['publisher_class']}</td><td>{STATUS[x['status']]}" +
                   (f"<br><span class=\"small\">told {x['told']}</span>" if x["told"] and not x["corrected"] else "") + (f"<br><span class=\"small\">told {x['told']}, seen corrected {x['corrected']}, within {x['days_to_correction']} days</span>" if x["corrected"] else "") + "</td></tr>" for x in d["items"])
    title = "Figure Error Register: errors found in published official figures"
    desc = (f"{c['total']} errors recorded in published official figures as of {d['as_of']}: {c['corrected']} corrected, {c['told']} reported to the publisher and waiting, "
            f"{c['found']} found and not yet reported. A publisher is named only after its page is corrected.")
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | FinanceRateCalc</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="https://financeratecalc.com/figure-error-register.html">
{style}</head><body>{nav}
<main style="max-width:920px;margin:0 auto;padding:24px 18px">
<h1>Figure Error Register</h1>
<p>When a published page states an official amount wrongly, the error is usually fixed without a trace, or not fixed at all. This register keeps the trace: what kind of error it was, when it was found, when the publisher was told and how long the correction took.</p>
<p><strong>As of {d['as_of']}: {c['total']} entries. {c['corrected']} corrected, {c['told']} reported to the publisher and waiting, {c['found']} found and not yet reported.</strong></p>
<h2>How the register works</h2>
<ul><li>The publisher is told first, in writing, with the official source of the right amount.</li>
<li>A publisher is named here only after its page is corrected, together with the number of days the correction took.</li>
<li>Until then an entry shows the topic, the kind of error and the dates. It shows no name, no address and no printed amount, so the page cannot be found from this list.</li>
<li>An entry is an error in one published page on one date. It is not a judgement of the publisher.</li></ul>
<h2>Entries</h2>
<table><thead><tr><th>Id</th><th>Found</th><th>Figure</th><th>Kind of error</th><th>Publisher</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table>
{'<p class="small">No entry has been corrected yet, so no publisher is named.</p>' if c['corrected'] == 0 else ''}
<h2>For publishers</h2>
<p>If an entry is yours and the page is now right, write to press@financeratecalc.com with the page address. The entry is re-read and marked corrected with the date. A free first finding and the full reading of a site are described on <a href="/claim-audit.html">the audit page</a>.</p>
<p class="small">Machine-readable copy: <a href="/transparency/figure-error-register.json">/transparency/figure-error-register.json</a> (sha256 {d['sha256'][:16]}…). Generated from that file; no row on this page is typed.</p>
</main></body></html>
'''
def main():
    d = data(); j = json.dumps(d, indent=1, ensure_ascii=False) + "\n"; h = page(d)
    if "--check" in sys.argv:
        ok = open(J, encoding="utf-8").read() == j and open(H, encoding="utf-8").read() == h
        print("figure error register:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(J, "w", encoding="utf-8").write(j); open(H, "w", encoding="utf-8").write(h); print("written", d["counts"])
main()
