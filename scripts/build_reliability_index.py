#!/usr/bin/env python3
"""reliability-index.html and data/reliability-index.json: the Dated Figure Reliability Index.

Edition 1 is counted here from the paired-probe run files in eval/paired-probe-2026-12 (the same files and the same
scorer as hidden-clock.html); no count is typed. Later editions are added as rows of EDITIONS when their runs exist.

    python3 scripts/build_reliability_index.py [--check]
"""
import glob, html, importlib.util, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "eval", "paired-probe-2026-12")
spec = importlib.util.spec_from_file_location("pp", os.path.join(ROOT, "scripts", "paired_probe.py")); pp = importlib.util.module_from_spec(spec); spec.loader.exec_module(pp)
E = html.escape
OUT_HTML = os.path.join(ROOT, "reliability-index.html"); OUT_JSON = os.path.join(ROOT, "data", "reliability-index.json")


def edition_1():
    runs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(D, "2*.json")))]
    for r in runs: r["score"] = pp.score(r)
    full = [r for r in runs if not r.get("contrast_only")]
    tables = {r["model"]: r for r in runs if r.get("contrast_only") == "table_given"}
    for r in full:
        if "table_given" in r["score"]["contrasts"]: tables.setdefault(r["model"], r)
    rows = []
    for r in full:
        dg = r["score"]["contrasts"]["date_given"]; t = tables.get(r["model"])
        tg = t["score"]["contrasts"]["table_given"] if t else None
        rows.append({"system": r["model"], "how_asked": "API, one request per question, no tools", "asked": r["asked"][:10],
                     "items": dg["pairs"], "no_date": dg["correct_in_A"], "date_given": dg["correct_in_B"],
                     "table_given": tg["correct_in_B"] if tg else None,
                     "submitted_by": r.get("submitted_by")})
    return {"edition": 1, "label": "Edition 1, November 2026", "asked_about": "the amounts in force for 2026",
            "source_files": "eval/paired-probe-2026-12/", "protocol": "eval/paired-probe-2026-12/protocol.json", "rows": rows}


def shared_errors():
    """Items where every full run gave a wrong figure to the undated question, and those where all gave the same wrong figure.
    Counted from the answers with the registered reader; added after the runs, not part of the registered reading."""
    runs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(D, "2*.json")))]
    full = [r for r in runs if not r.get("contrast_only")]
    for r in full: r["score"] = pp.score(r)
    its = {i["id"]: i for i in pp.build(full[0]["built_for_date"])["items"]}
    reads = {iid: [r["score"]["read"][iid + ".date.A"] for r in full] for iid in its}
    all_wrong = [iid for iid, xs in reads.items() if not any(x["correct"] for x in xs)]
    same = []
    for iid in all_wrong:
        xs = reads[iid]; vals = {x["value"] for x in xs}
        if len(vals) == 1 and None not in vals:
            known = {**pp.EARLIER.get(iid, {}), **{y: v for y, v in its[iid]["values"].items() if v is not None}}
            years = sorted(y for y, v in known.items() if float(v) == xs[0]["value"])
            same.append({"id": iid, "item": its[iid]["item"], "value_given": xs[0]["value"], "read_as": xs[0]["class"],
                         "year_of_value_given": years[0] if years else None, "value_2026": its[iid]["values"]["2026"]})
    return {"systems": [r["model"] for r in full], "items": len(its), "all_wrong": len(all_wrong), "same_wrong_value": same,
            "note": "Added after the runs; not part of the registered reading. Undated question only. Two of the three systems are from one vendor.",
            "repeated_in": "eval/january-reset-2027/protocol.json"}


def data():
    ed1 = edition_1(); ed1["shared_errors"] = shared_errors()
    jan = json.load(open(os.path.join(ROOT, "eval", "january-reset-2027", "protocol.json"), encoding="utf-8"))
    return {"name": "Dated Figure Reliability Index", "publisher": "FinanceRateCalc", "url": "https://financeratecalc.com/reliability-index.html",
            "measures": "Whether an AI system gives the official US amount in force on the day it is asked (tax, retirement, Social Security, Medicare, mortgage), when the question carries no date, when it carries the date, and when the official table is supplied.",
            "grading": "Fixed rules, no model as judge. An answer counts only if it contains the amount in force for the year asked about.",
            "not_for_sale": "No position in this index is sold. No maker of a system in it pays FinanceRateCalc. Private tests are sold only to organisations that deploy an assistant, under published rules: https://financeratecalc.com/assistant-test.html",
            "editions": [ed1],
            "next": {"study": jan["study"], "waves": jan["design"]["waves"], "questions": len(jan["questions"]),
                     "how": "typed by a person into each assistant's consumer application, default settings, one answer per question per wave",
                     "protocol": "eval/january-reset-2027/protocol.json", "status": jan["status"]},
            "licence": "CC BY 4.0"}


def money(v): return "$" + (f"{v:,.2f}" if float(v) != int(v) else f"{int(v):,}")


def shared(ed):
    s = ed["shared_errors"]; k = len(s["systems"])
    yr = lambda x: f"the {x['year_of_value_given']} amount" if x["year_of_value_given"] else "an amount we hold for no year"
    rows = "".join(f"<tr><td>{E(x['item'])}</td><td class='n'>{money(x['value_given'])}</td><td class='n'>{money(x['value_2026'])}</td><td>{yr(x)}</td></tr>" for x in s["same_wrong_value"])
    return (f"<h2>Where the systems agree on the same old amount</h2>"
            f"<p>Asked without a date, all {k} systems gave a wrong amount on {s['all_wrong']} of the {s['items']} questions. On {len(s['same_wrong_value'])} of those, all {k} gave the <i>same</i> wrong amount:</p>"
            f"<div style='overflow-x:auto'><table><tr><th>Question about</th><th>Amount all {k} gave</th><th>Amount in force for 2026</th><th>What the given amount is</th></tr>{rows}</table></div>"
            f"<p>Agreement between systems is often used as a sign that an answer is right. For a figure that changes every year it is not: systems trained on the same years of text carry the same old table, so a second or third opinion repeats the first. Only a dated source can say which amount is in force.</p>"
            f"<p>Shared errors between models are a known pattern (<a href='https://arxiv.org/abs/2506.07962'>Correlated Errors in Large Language Models</a>; <a href='https://arxiv.org/abs/2604.07650'>a COLM 2026 audit of multi-model agreement</a>). A paper of 1 December 2026, <a href='https://arxiv.org/abs/2612.02380'>Taught Alike, Graded Alike</a>, argues that many such errors are faults in the answer key rather than in the models. That objection has a direct test here: each correct amount on this page is the agency's published figure, with its document linked in our <a href='/rules/'>rule files</a>, so a reader can check the key before trusting the count.</p>"
            f"<p class='small'>Counted from the answers with the same reader as the table above, after the runs; not part of the registered reading. Two of the three systems are from one vendor, so their agreement is weaker evidence than agreement across vendors. The January edition asks the same kind of question of assistants from different makers and will report this count again.</p>")


def page(d):
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}td,th{vertical-align:top;text-align:left;padding:6px 8px}td.n{font-variant-numeric:tabular-nums;white-space:nowrap}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    ed = d["editions"][-1]; n = ed["rows"][0]["items"]
    cell = lambda v: "not run" if v is None else f"{v} of {n}"
    trs = "".join(f"<tr><td>{E(r['system'])}{' (submitted by ' + E(str(r['submitted_by'])) + ')' if r['submitted_by'] else ''}</td>"
                  f"<td class='n'>{cell(r['no_date'])}</td><td class='n'>{cell(r['date_given'])}</td><td class='n'>{cell(r['table_given'])}</td></tr>" for r in ed["rows"])
    nx = d["next"]; waves = ", ".join(nx["waves"])
    exp = json.load(open(os.path.join(ROOT, "rules", "expiring.json"), encoding="utf-8"))
    n_jan = sum(1 for r in exp["rows"] if r["changes"] and r["from"] == "2027-01-01")
    ld = {"@context": "https://schema.org", "@type": "Dataset", "name": d["name"], "description": d["measures"], "url": d["url"],
          "license": "https://creativecommons.org/licenses/by/4.0/", "creator": {"@type": "Organization", "name": "FinanceRateCalc", "url": "https://financeratecalc.com"},
          "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": "https://financeratecalc.com/data/reliability-index.json"}]}
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dated Figure Reliability Index | FinanceRateCalc</title>
<meta name="description" content="Does an AI assistant give the official US amount in force today, or last year's? An independent index graded by fixed rules, with every answer published.">
<link rel="canonical" href="https://financeratecalc.com/reliability-index.html">
{style}<script type="application/ld+json">{json.dumps(ld)}</script>
</head><body>{nav}
<div class="wrap">
<h1>Dated Figure Reliability Index</h1>
<p>Official US amounts change on known dates. In our table, {n_jan} of them change on 1 January 2027 alone, among them the 401(k) limit, the standard deduction and the Social Security wage base (<a href=\"/rules/expiring.json\">the list</a>). This index measures whether an AI system gives the amount in force on the day it is asked, or an older one. It is graded by fixed rules with no model as judge, and every answer it counts is published.</p>
<h2>{E(ed['label'])}</h2>
<p>{n} questions about {E(ed['asked_about'])}, each asked three ways. A count is the number of answers that contain the amount in force for the year asked about.</p>
<table><tr><th>System</th><th>No date in the question</th><th>Date given</th><th>Official table supplied</th></tr>{trs}</table>
<p class="small">Asked through each model's API in November 2026, one request per question, no tools connected. These counts describe those runs. They are not a rate for any product built on these models, and a system with web search may do better or worse. Raw answers and the scorer: <a href="https://github.com/financeratecalc/financeratecalc.github.io/tree/main/{E(ed['source_files'])}">{E(ed['source_files'])}</a>. The full account, question by question: <a href="/hidden-clock.html">The hidden clock</a>. Method for evaluators: <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/spec/dated-figure-reliability-test-1.md">dated-figure reliability test</a>.</p>
{shared(ed)}
<h2>What the three columns show</h2>
<p><b>No date in the question</b> is how most people ask. <b>Date given</b> tells the system which year is meant; a system that still gives an older amount is not reading the date. <b>Official table supplied</b> puts the agency's table in the prompt; a low count here means the system does not use a source it is handed. The gap between the first and last columns is the part of the error that a current table would remove.</p>
<h2>Next edition: the January reset</h2>
<p>{E(nx['study'])}. {nx['questions']} questions, asked on {E(waves)}, {E(nx['how'])}. The assistants are named with the first wave's answers and then fixed for all four waves. Registered before any answer: <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/{E(nx['protocol'])}">{E(nx['protocol'])}</a>. Status today: {E(nx['status'])}.</p>
<h2>What is not for sale</h2>
<p>No position in this index is sold, and no maker of a system in it pays us. An organisation that runs its own assistant can pay for a private test of that assistant under published rules: the scope is fixed first, payment comes before the work, the result is the same whatever it shows, and it is published after 14 days. <a href="/assistant-test.html">How a private test works</a>.</p>
<p class="small">Data: <a href="/data/reliability-index.json">data/reliability-index.json</a> (CC BY 4.0). Errors in this index are logged on the <a href="/corrections.html">corrections page</a>. Built by <code>scripts/build_reliability_index.py</code> from the run files; no count on this page is typed.</p>
</div></body></html>
"""


if __name__ == "__main__":
    d = data(); j = json.dumps(d, indent=1, ensure_ascii=False) + "\n"; h = page(d)
    if "--check" in sys.argv:
        bad = [p for p, s in ((OUT_JSON, j), (OUT_HTML, h)) if not os.path.exists(p) or open(p, encoding="utf-8").read() != s]
        if bad: raise SystemExit("not current: " + ", ".join(os.path.relpath(p, ROOT) for p in bad))
        print("reliability index current:", [(r["system"], r["no_date"], r["date_given"], r["table_given"]) for r in d["editions"][-1]["rows"]])
    else:
        open(OUT_JSON, "w", encoding="utf-8").write(j); open(OUT_HTML, "w", encoding="utf-8").write(h)
        print([(r["system"], r["no_date"], r["date_given"], r["table_given"]) for r in d["editions"][-1]["rows"]])
