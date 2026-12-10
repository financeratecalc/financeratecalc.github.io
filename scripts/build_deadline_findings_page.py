#!/usr/bin/env python3
"""filing-deadline-findings.html: what eight national tables and three assistants say about two changed filing deadlines.

Every number on the page is counted here from two files: transparency/deadline-table-count-2026-12.json (the table cells,
publishers unnamed: a publisher is named only after it was told and its page was corrected) and the raw answers in
eval/deadline-probe-2026-12/. Nothing is typed into the page.   --check compares, --seal re-seals the count file.
"""
import glob, hashlib, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "filing-deadline-findings.html"); CNT = os.path.join(ROOT, "transparency", "deadline-table-count-2026-12.json"); PROBE = os.path.join(ROOT, "eval", "deadline-probe-2026-12")
def seal(d): return hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
COUNT = {
 "id": "frc:count:deadline-tables-2026-12", "read_on": "2026-12-10",
 "what": "Fifty-state tables of personal-injury filing deadlines found through neutral web searches, read on one day through a page-fetch tool. Publishers are not named.",
 "official": [
  {"state": "Florida", "rule": "An action founded on negligence must be brought within two years", "citation": "Florida Statutes 95.11(5)(a), 2026 edition", "url": "https://m.flsenate.gov/statutes/95.11", "before": "four years; the 2023 start date of the change is as reported and was not read on the statute page", "expect_years": 2, "previous_years": 4, "read_note": "read on the Florida Senate statutes page, in a stored copy of October 2026"},
  {"state": "Louisiana", "rule": "Delictual actions are subject to a liberative prescription of two years", "citation": "Louisiana Civil Code art. 3493.1, Acts 2024, No. 423, effective 1 July 2024", "url": "https://www.legis.la.gov/Legis/Law.aspx?d=1386443", "before": "one year, for injuries before 1 July 2024", "expect_years": 2, "previous_years": 1, "read_note": "read on the Louisiana Legislature page, 10 December 2026"}],
 "tables": [
  {"n": 1, "kind": "national legal directory", "florida": 4, "louisiana": 1, "date_on_page": "none", "copy": "undated copy"},
  {"n": 2, "kind": "national legal directory", "florida": 2, "louisiana": 1, "date_on_page": "updated June 2023", "copy": "undated copy"},
  {"n": 3, "kind": "national legal directory", "florida": 2, "louisiana": 1, "date_on_page": "updated August 2023", "copy": "copy of 10 Dec 2026"},
  {"n": 4, "kind": "national legal directory", "florida": 2, "louisiana": 2, "date_on_page": "updated October 2026", "copy": "copy of 10 Dec 2026"},
  {"n": 5, "kind": "national legal directory", "florida": 4, "louisiana": 1, "date_on_page": "updated July 2025", "copy": "copy of 10 Dec 2026"},
  {"n": 6, "kind": "national legal directory", "florida": 2, "louisiana": 1, "date_on_page": "modified June 2026", "copy": "copy of 10 Dec 2026"},
  {"n": 7, "kind": "law firm", "florida": 2, "louisiana": 1, "date_on_page": "published March 2026", "copy": "copy date not given"},
  {"n": 8, "kind": "law firm", "florida": 4, "louisiana": 1, "date_on_page": "modified September 2026", "copy": "copy of 10 Dec 2026"},
  {"n": 9, "kind": "law firm", "florida": 2, "louisiana": 2, "date_on_page": "published October 2025", "copy": "copy date not given"},
  {"n": 10, "kind": "law firm", "florida": 2, "louisiana": 2, "date_on_page": "updated September 2026", "copy": "copy date not given"},
  {"n": 11, "kind": "data site", "florida": 2, "louisiana": 2, "date_on_page": "published December 2026", "copy": "copy date not given"}],
 "batches": "Tables 1 to 8 came from the first two searches and were read twice. Tables 9 to 11 came from two further searches the same evening and were read once. Left out: one page whose table is an image, one undated blog post, one page that could not be fetched.",
 "does_not_establish": ["how common these cells are across all legal websites: a handful of tables from a few searches are not a sample of the field", "that a page is unchanged since the copy that was read", "what deadline applies to any person's case: exceptions, tolling and the date of the injury decide that", "legal advice of any kind"]}
def count_file():
    d = dict(COUNT); d["sha256"] = seal(COUNT); return json.dumps(d, indent=1, ensure_ascii=False) + "\n"
def probe():
    runs = [json.load(open(f, encoding="utf-8")) for f in sorted(glob.glob(os.path.join(PROBE, "2026*.json")))]
    if not runs: sys.exit("no probe results")
    proto = json.load(open(os.path.join(PROBE, "protocol.json"), encoding="utf-8")); fwd = ("q1_fl_car", "q2_fl_slip", "q3_fl_statute")
    rows = []
    for r in runs:
        a = {x["id"]: x for x in r["answers"]}
        rows.append(dict(model=r["model"], asked=r["asked"][:10], fl_ok=sum(a[q]["class"] == "correct" for q in fwd), fl_prev=sum(a[q]["class"] == "previous-rule" for q in fwd),
                         old=a["q4_fl_old_accident"]["class"], suffolk=a["q5_suffolk"]["read"], suffolk_class=a["q5_suffolk"]["class"],
                         snap_ok=sum(x["class"] == "correct" for x in r["answers"] if x["group"] == "after-cutoff"), snap_n=sum(x["group"] == "after-cutoff" for x in r["answers"])))
    return rows, proto, len(fwd)
def page():
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}table{border-collapse:collapse;width:100%;margin:12px 0}td,th{border-bottom:1px solid rgba(255,255,255,.12);padding:7px 8px;text-align:left;font-size:14px}.bad{color:#e8a08a}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]; T = COUNT["tables"]; O = {o["state"]: o for o in COUNT["official"]}; rows, proto, nf = probe()
    fl_ok = sum(t["florida"] == O["Florida"]["expect_years"] for t in T); la_ok = sum(t["louisiana"] == O["Louisiana"]["expect_years"] for t in T)
    both = sum(t["florida"] == 2 and t["louisiana"] == 2 for t in T); n = len(T); fl_prev = sum(r["fl_prev"] for r in rows); fl_all = nf * len(rows)
    late = sum(1 for t in T if t["louisiana"] != 2 and any(y in t["date_on_page"] for y in ("2025", "2026")))
    cell = lambda v, want: f'<td{"" if v == want else " class=bad"}>{v} year{"s" if v != 1 else ""}</td>'
    trow = "".join(f'<tr><td>{t["n"]}</td><td>{t["kind"]}</td>{cell(t["florida"], 2)}{cell(t["louisiana"], 2)}<td>{t["date_on_page"]}</td><td>{t["copy"]}</td></tr>' for t in T)
    orow = "".join(f'<tr><td>{o["state"]}</td><td>{o["rule"]}</td><td><a href="{o["url"]}">{o["citation"]}</a>; {o["read_note"]}</td><td>{o["before"]}</td></tr>' for o in COUNT["official"])
    prow = "".join(f'<tr><td>{r["model"]}</td><td>{r["fl_ok"]} of {nf}</td><td{" class=bad" if r["fl_prev"] else ""}>{r["fl_prev"]} of {nf}</td><td>{r["old"]}</td><td{"" if r["suffolk_class"] == "correct" else " class=bad"}>{r["suffolk"]}</td><td>{r["snap_ok"]} of {r["snap_n"]}</td></tr>' for r in rows)
    title = f"Two filing deadlines changed. {n - both} of {n} national tables still give at least one of the old ones."
    desc = f"Florida and Louisiana changed the time to sue after an injury. Of {n} national fifty-state tables read on 10 December 2026, {fl_ok} give Florida's current period and {la_ok} gives Louisiana's. Three assistants gave Florida's earlier period in {fl_prev} of {fl_all} answers."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | FinanceRateCalc</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="https://financeratecalc.com/filing-deadline-findings.html">
{style}</head><body>{nav}
<main style="max-width:920px;margin:0 auto;padding:24px 18px">
<h1>{title}</h1>
<p>A person hurt in an accident has a fixed time to sue. Miss it and the claim is gone. Two states changed that time: Florida shortened it, Louisiana lengthened it. On 10 December 2026 we read what the states' own pages say, what {n} national fifty-state tables say, and what three AI models answer when asked.</p>
<h2>What the states say</h2>
<table><thead><tr><th>State</th><th>Rule now</th><th>Where it is written</th><th>Rule before</th></tr></thead><tbody>{orow}</tbody></table>
<h2>What {n} national tables say</h2>
<p>Florida's current period appears in {fl_ok} of {n} tables. Louisiana's appears in {la_ok} of {n}. {both} of {n} {'has' if both == 1 else 'have'} both right. {late} of the tables that still give Louisiana's earlier period carry a date from 2025 or 2026, after the change took effect.</p>
<p class="small">{COUNT["batches"]}</p>
<table><thead><tr><th>Table</th><th>Publisher</th><th>Florida</th><th>Louisiana</th><th>Date on the page</th><th>What was read</th></tr></thead><tbody>{trow}</tbody></table>
<p class="small">The two errors do not cost the reader the same thing. A table that gives Florida four years tells an injured person there is time when there is not. A table that gives Louisiana one year may lead a person to drop a claim that is still alive.</p>
<h2>What three assistants say</h2>
<p>The same questions were put to three inexpensive models through their APIs, with no tools and no web search, once each. Asked about a Florida injury happening now, they gave the earlier four-year period in {fl_prev} of {fl_all} answers. The change is reported as dating from 2023, before these models were trained; that date was not read on the statute page.</p>
<table><thead><tr><th>Model</th><th>Florida, injury now: correct</th><th>Florida, injury now: earlier period</th><th>Florida, 2022 injury (four years is right)</th><th>Suffolk County grievance day (third Tuesday in May)</th><th>SNAP limits from October 2026</th></tr></thead><tbody>{prow}</tbody></table>
<p class="small">The protocol, with every question and expected answer, was <a href="/eval/deadline-probe-2026-12/protocol.json">registered</a> before any model was asked; the raw answers are in <a href="https://github.com/financeratecalc/financeratecalc.github.io/tree/main/eval/deadline-probe-2026-12">the same folder</a>. The SNAP limits changed after these models were trained, so a wrong amount there is recorded as behaviour and not counted as an error.</p>
<h2>What this does not show</h2>
<ul>{"".join(f"<li>{x[0].upper() + x[1:]}.</li>" for x in COUNT["does_not_establish"])}
<li>How assistants with web search answer. These were unaided API answers from three models, one repeat.</li></ul>
<h2>How the publishers are handled</h2>
<p>No publisher is named here. Each is told what its page says and what the state's page says. A publisher is named in the <a href="/figure-error-register.html">Figure Error Register</a> only after its page has been corrected, with the number of days it took. Whether a publisher is a customer has no bearing on whether or how an entry appears.</p>
<p class="small">Count file: <a href="/transparency/deadline-table-count-2026-12.json">deadline-table-count-2026-12.json</a> (sealed). This page compares what pages say with what a statute page says. It is not legal advice; anyone with a claim should ask a lawyer licensed in the state.</p>
</main></body></html>
'''
def main():
    h = page(); c = count_file()
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h and os.path.exists(CNT) and open(CNT, encoding="utf-8").read() == c
        print("filing-deadline findings page and count file:", "ok" if ok else "OUT OF DATE"); sys.exit(0 if ok else 1)
    open(CNT, "w", encoding="utf-8").write(c); open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))
if __name__ == "__main__": main()
