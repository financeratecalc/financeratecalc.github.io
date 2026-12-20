#!/usr/bin/env python3
"""car-loan-rate-record.html: a dated edition of the car loan rate record, one per refresh of the offer distribution.

Each time data/auto-offer-distribution.json is refreshed (monthly, by its own workflow), --archive writes a compact copy of the
pooled cells to data/auto-offer-record/YYYY-MM.json, named for the month of the file's 'generated' date. An edition is written
once and never changed: if a file for that month exists, --archive leaves it as it is, even when the data was read again later
in the same month.
The page prints the latest edition (new and used, by credit score band: loans, and the rate a quarter, half and three
quarters of them were at or below) and, when an earlier edition exists, the change in the middle rate since it.

What an edition is: the loans originated in the stated window that sit in the three latest trusts of each issuer, as filed
when the edition was read. Editions overlap heavily. A change between two editions mixes a change in rates with a change in
which trusts and loans are in the record; the page says so beside the figures. No figure for a lender.

    python3 scripts/build_car_loan_record_page.py [--archive] [--check]
"""
import glob, html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SRC = os.path.join(ROOT, "data", "auto-offer-distribution.json")
ARC = os.path.join(ROOT, "data", "auto-offer-record"); OUT = os.path.join(ROOT, "car-loan-rate-record.html")
BANDS = ["720 and over", "660-719", "620-659", "580-619", "under 580"]; MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def edition_of(d):
    cells = {k: {"n": v["n"], "p25": v["percentiles"]["25"], "p50": v["percentiles"]["50"], "p75": v["percentiles"]["75"]} for k, v in sorted(d["all_bureau_score_shelves"].items())}
    return {"id": "frc:data:auto-offer-record", "edition": d["generated"][:7], "read_on": d["generated"], "window": d["window"], "source_file": "data/auto-offer-distribution.json", "source_sha256": d["sha256"],
            "issuers": len([s for s in d["shelves"] if s["score_reads_as_bureau"]]), "cells": cells}


def archive():
    e = edition_of(json.load(open(SRC, encoding="utf-8"))); os.makedirs(ARC, exist_ok=True); p = os.path.join(ARC, e["edition"] + ".json")
    if os.path.exists(p):
        old = json.load(open(p, encoding="utf-8"))
        print("edition", e["edition"], "already archived" if old == e else "exists from an earlier reading in the same month; kept as it is, not rewritten"); return
    json.dump(e, open(p, "w", encoding="utf-8"), indent=1); print("archived edition", e["edition"])


def label(ed):
    y, m = ed.split("-"); return f"{MONTHS[int(m) - 1]} {y}"


def since_text(w):
    import re
    m = re.search(r"(\d{4})-(\d{2})", w); return f"written since {MONTHS[int(m.group(2)) - 1]} {m.group(1)}" if m else w


def page():
    eds = sorted((json.load(open(f, encoding="utf-8")) for f in glob.glob(os.path.join(ARC, "*.json"))), key=lambda e: e["edition"])
    if not eds: sys.exit("no edition archived; run with --archive first")
    cur = eds[-1]; prev = eds[-2] if len(eds) > 1 else None; n = lambda v: f"{v:,}"; r = lambda v: f"{v:.2f}%"
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}table{border-collapse:collapse;width:100%;margin:10px 0 18px}th,td{padding:7px 8px;border-bottom:1px solid rgba(255,255,255,.14);text-align:right}th:first-child,td:first-child{text-align:left}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]

    def table(nu):
        head = "<tr><th>Credit score</th><th>Loans</th><th>A quarter at or below</th><th>Half at or below</th><th>Three quarters at or below</th>" + (f"<th>Middle rate, change since {label(prev['edition'])}</th>" if prev else "") + "</tr>"
        rows = ""
        for b in BANDS:
            c = cur["cells"].get(f"{nu}|{b}")
            if not c: continue
            ch = ""
            if prev:
                pc = prev["cells"].get(f"{nu}|{b}"); ch = f"<td>{c['p50'] - pc['p50']:+.2f} points</td>" if pc else "<td>not in that edition</td>"
            rows += f"<tr><td>{html.escape(b)}</td><td>{n(c['n'])}</td><td>{r(c['p25'])}</td><td>{r(c['p50'])}</td><td>{r(c['p75'])}</td>{ch}</tr>"
        return f"<table>{head}{rows}</table>"
    total = sum(v["n"] for k, v in cur["cells"].items() if k.endswith("|all scores"))
    title = f"Car loan rate record, {label(cur['edition'])}: rates by credit score from loans filed with the SEC"
    desc = (f"The {label(cur['edition'])} edition of the car loan rate record: for new and used cars and five credit score bands, the rate a quarter, half and three quarters of "
            f"{n(total)} filed loans were at or below. Read from the loan-level files issuers file with the SEC. One dated edition a month, never rewritten.")
    change_note = ("<p>The last column compares this edition with the one before it. Editions overlap: most loans are in both. A change mixes a change in rates with a change in which trusts and loans are in the record, so it is not the change in what lenders charged from one month to the next.</p>"
                   if prev else "<p>This is the first edition. From the next one on, the table will also show the change in the middle rate since the edition before, with the same caution: editions overlap, so a change mixes rates with which loans are in the record.</p>")
    elist = "".join(f"<li>{label(e['edition'])}: read {e['read_on']}, <a href=\"/data/auto-offer-record/{e['edition']}.json\">{e['edition']}.json</a>, source sha256 {e['source_sha256'][:12]}…</li>" for e in reversed(eds))
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} | FinanceRateCalc</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="https://financeratecalc.com/car-loan-rate-record.html">
{style}</head><body>{nav}
<main style="max-width:920px;margin:0 auto;padding:24px 18px">
<h1>Car loan rate record, {label(cur['edition'])}</h1>
<p>Most published car loan rates are averages, or the ranges lenders advertise. This record is neither. It is the spread of rates on {n(total)} loans, {since_text(cur['window'])}, that {cur['issuers']} issuers of auto loan securities filed with the SEC, by credit score band: the rate a quarter of borrowers were at or below, the rate half were at or below, and the rate three quarters were at or below. Read on {cur['read_on']}.</p>
<h2>Used cars</h2>{table("used")}
<h2>New cars</h2>{table("new")}
{change_note}
<p>The same loans cut by how much of the car's value was financed: <a href="/car-loan-rates-by-amount-financed.html">car loan rates by amount financed</a>.</p>
<p>To place one quote in this record: <a href="/car-loan-letter.html">is the rate on my car loan quote high?</a></p>
<h2>What the record does not tell you</h2>
<ul><li>What anyone will be offered. A band's middle rate is not a rate a lender owes you.</li>
<li>Anything about lenders that keep their loans. Banks and credit unions that do not sell loans to investors are not in the files.</li>
<li>Why a loan was written at its rate. Income, the amount financed against the car's value, the term and the dealer all move it.</li>
<li>Loans with a manufacturer-paid low rate are left out, so 0% promotions do not pull the figures down.</li>
<li>An edition holds the three latest trusts of each issuer. It is a record of filed loans, not a survey of the market.</li></ul>
<h2>Editions</h2><ul>{elist}</ul>
<p class="small">An edition is written once, when the monthly reading is done, and is not changed afterwards. Percentiles are nearest rank. The full file with every filing read and its checksum: <a href="/data/auto-offer-distribution.json">auto-offer-distribution.json</a>. The longer series by month of origination: <a href="/car-loan-rates-history.html">car loan rates by credit score since 2016</a>. What became of like loans written at higher rates: <a href="/car-loan-outcomes-by-rate.html">car loan outcomes by rate</a>. Data CC BY 4.0. No lender funds this work.</p>
</main></body></html>
'''


import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import car_loan_meta as M

def main():
    if "--archive" in sys.argv: archive()
    h = M.inject(page())
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h
        print("car loan record page:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__":
    main()
