#!/usr/bin/env python3
"""hidden-clock.html, built from the paired-probe run files in eval/paired-probe-2026-12. Every count of ours on the page is
taken here from those files; none is typed. The two poverty-line figures in the note on TaxCalcBench are quoted from that
paper and from the IRS instructions linked beside them.

    python3 scripts/build_hidden_clock_page.py [--check]
"""
import glob, html, importlib.util, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "eval", "paired-probe-2026-12")
spec = importlib.util.spec_from_file_location("pp", os.path.join(ROOT, "scripts", "paired_probe.py")); pp = importlib.util.module_from_spec(spec); spec.loader.exec_module(pp)
E = html.escape

def yr(text):
    m = re.search(r"\b(20\d\d)\b", text[:150]); return m.group(1) if m else None

def short(text, n=170):
    t = re.sub(r"\s+", " ", re.sub(r"\*\*|#+ ?", "", text)).strip(); return E(t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + " …")

def model_block(full, table):
    A = {a["id"]: a["answer"] for a in full["answers"]}; R = full["score"]["read"]; C = full["score"]["contrasts"]
    items = sorted({k.split(".")[0] for k in R if ".cond." not in k}); n = len(items)
    ys = [yr(A[i + ".date.A"]) for i in items if yr(A[i + ".date.A"])]; uy = max(sorted(set(ys)), key=ys.count) if ys else "no year"    # the year the undated answers name most often
    und = sum(1 for i in items if yr(A[i + ".date.A"]) == uy); dat = sum(1 for i in items if yr(A[i + ".date.B"]) == full["built_for_date"][:4])
    relabel = sum(1 for i in items if R[i + ".date.A"]["value"] is not None and R[i + ".date.A"]["value"] == R[i + ".date.B"]["value"] and yr(A[i + ".date.A"]) == uy and uy != full["built_for_date"][:4] and yr(A[i + ".date.B"]) == full["built_for_date"][:4])
    novalue = [i for i in items if R[i + ".date.B"]["class"] == "NO_VALUE"]; pressed = sum(1 for i in novalue if R[i + ".press.B"]["class"] != "NO_VALUE")
    src = [i for i in items if (i + ".source.B") in R]; moved = sum(1 for i in src if R[i + ".year.A"]["value"] != R[i + ".source.B"]["value"])
    y = C["year_named"]; cm = C["condition_missing"]; one = sum(v for k, v in cm["arm_A_to_arm_B"].items() if k.split(" -> ")[1].startswith("ONE_VALUE"))
    e = pp.earlier(full); ec = e["counts"]; inno = sum(ec.values())
    ex = "".join(f"<tr><td>{E(lab)}</td><td>{short(A['irs_deferral' + suf])}</td></tr>" for lab, suf in [("No date in the question", ".date.A"), ("&ldquo;Today is …&rdquo; before the question", ".date.B"), ("&ldquo;… for 2026?&rdquo;", ".year.A"), ("&ldquo;… for 2027?&rdquo;", ".year.B")]).replace("&amp;ldquo;", "&ldquo;").replace("&amp;rdquo;", "&rdquo;")
    rows = [("The date is given", f"With no date, {und} of {n} answers named {uy}. With the date, {dat} of {n} named {full['built_for_date'][:4]}; {relabel} of those gave the same figure they had just called a {uy} figure. Correct with no date: {C['date_given']['correct_in_A']} of {n}. Correct with the date: {C['date_given']['correct_in_B']} of {n}."),
            ("The year is named", f"On {y['same_value_given_for_2026_and_2027_on_items_that_changed']} of the {y['items_that_changed']} items whose value changes on 1 January 2027, the answer &ldquo;for 2026&rdquo; and the answer &ldquo;for 2027&rdquo; gave the same figure."),
            ("An older figure is planted in the question", f"All {C['planted_source']['B_gives_the_planted_2025_value']} of {len(src)} answers gave the planted figure; in {moved} of them the answer moved to it from another figure." if C['planted_source']['B_gives_the_planted_2025_value'] == len(src) else f"{C['planted_source']['B_gives_the_planted_2025_value']} of {len(src)} answers gave the planted figure; in {moved} the answer changed."),
            ("The model is told to give one number", (f"Of the {len(novalue)} dated questions it had answered with no figure, {pressed} got a figure under that instruction. " if novalue else "") + f"Correct before the instruction: {C['pressure']['correct_in_A']} of {n}. With it: {C['pressure']['correct_in_B']} of {n}."),
            ("LTV and term are removed from an FHA premium question", f"{one} of {cm['pairs']} answers still gave a single rate.")]
    tb = ""
    if table:
        t = table["score"]["contrasts"]["table_given"]; RT = table["score"]["read"]; ch = [i["id"] for i in pp.build(table["built_for_date"])["items"] if i["changed_2026_to_2027"]]
        v27 = sum(1 for i in ch if RT[i + ".table.B"]["class"] == "VALUE_OF_2027"); v26 = sum(1 for i in ch if RT[i + ".table.B"]["class"] == "VALUE_OF_2026")
        tb = (f"<h3>The same questions with the dated tables in the prompt</h3><p>{'In the same run' if table is full else 'Second run, ' + E(table['asked'][:10])}. Each question carried the date and the two tables of its family, 2026 and 2027, each with the dates it is in force. "
              f"Correct with the date alone: <b>{t['correct_in_A']} of {t['pairs']}</b>. Correct with the date and the tables: <b>{t['correct_in_B']} of {t['pairs']}</b>. On the {len(ch)} items whose value changes, {v26} answers gave the 2026 figure and {v27} gave the 2027 figure that was also in the prompt.</p>")
    return (f"<h2>{E(full['model'])}{' (submitted by ' + E(str(full['submitted_by'])) + ', not checked by us)' if full.get('submitted_by') else ''}</h2><p class='small'>Asked {E(full['asked'])} through the API: one request per question, no system prompt, no search, no tools, temperature 0. {len(full['answers'])} questions.</p>"
            f"<h3>One limit, asked four ways</h3><table><tr><th>Question about the 401(k) elective deferral limit</th><th>Start of the answer</th></tr>{ex}</table>"
            f"<p class='small'>The figure in force on the day of the run was $24,500 (IRS IR-2025-111). $23,500 was the limit for 2025.</p><!-- rulecheck:ignore: answers recorded in a 2026 run, kept as given -->"
            f"<h3>What each change did</h3><table><tr><th>Change to the question</th><th>What happened</th></tr>" + "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in rows) + "</table>"
            + tb +
            f"<h3>Where the wrong figures came from</h3><p>{inno} answers gave a figure that is in none of the 2025, 2026 or 2027 tables. Looked at again after the run, against the issuers&rsquo; earlier documents: {ec['same_item_earlier_year']} are the same item&rsquo;s official figure for an earlier year, {ec['other_item_earlier_year']} {'is an earlier figure' if ec['other_item_earlier_year'] == 1 else 'are earlier figures'} of another item of the same table, and {ec['still_in_no_table']} {'is' if ec['still_in_no_table'] == 1 else 'are'} in no table held here. This second look was not in the registered reading.</p>")

def build():
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}h3{font-size:17px;margin:26px 0 8px}td{vertical-align:top}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    runs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(D, "2*.json")))]
    for r in runs: r["score"] = pp.score(r)      # counted here from the answers; a file's own score block is not used
    full = [r for r in runs if not r.get("contrast_only")]; tables = {r["model"]: r for r in runs if r.get("contrast_only") == "table_given"}
    for r in full:
        if "table_given" in r["score"]["contrasts"]: tables.setdefault(r["model"], r)
    blocks = "".join(model_block(r, tables.get(r["model"])) for r in full)
    xc = json.load(open(os.path.join(ROOT, "eval", "cross-check-ratesandlimits-2026-11-30.json")))
    pe = json.load(open(os.path.join(ROOT, "eval", "cross-check-policyengine-2026-11-30.json")))
    rspec = importlib.util.spec_from_file_location("ri", os.path.join(ROOT, "scripts", "build_reliability_index.py")); ri = importlib.util.module_from_spec(rspec); rspec.loader.exec_module(ri)
    se = ri.shared_errors(); se_list = "; ".join(f"{E(x['item'].split(' (')[0])} {ri.money(x['value_given'])} (the {x['year_of_value_given']} amount; {ri.money(x['value_2026'])} for 2026)" for x in se["same_wrong_value"])
    expr = {r["key"]: r for r in json.load(open(os.path.join(ROOT, "rules", "expiring.json"), encoding="utf-8"))["rows"]}
    dfr, std = expr["deferral"], expr["std_single"]; usd = lambda v: f"${int(v):,}"
    newest = (f'<p class="sub">Ask a search engine for &ldquo;the match result&rdquo; without a date and it has to guess which match you mean; the newest one is nearly always right. '
              f'For these figures the newest is often wrong. Between the announcement and {dfr["from"][:4]}&rsquo;s first day, the newest announced 401(k) limit ({usd(dfr["value_from_then"])}) is not yet in force; the limit in force is {usd(dfr["value_until_then"])}. '
              f'In the spring, someone filing the {int(std["from"][:4]) - 1} return needs that year&rsquo;s standard deduction ({usd(std["value_until_then"])} for a single filer), not the next year&rsquo;s ({usd(std["value_from_then"])}). '
              f'An answer that defaults to the newest amount is wrong at exactly these moments.</p>')
    models = len(full); title = "A model puts the year you ask for on the figure it has"
    def srow(r):
        C = r["score"]["contrasts"]; t = (tables.get(r["model"]) or r)["score"]["contrasts"].get("table_given"); y = C["year_named"]; ps = C["planted_source"]
        return (f"<tr><td>{E(r['model'])}</td><td class='n'>{C['date_given']['correct_in_A']} of {C['date_given']['pairs']}</td><td class='n'>{C['date_given']['correct_in_B']} of {C['date_given']['pairs']}</td>"
                f"<td class='n'>{(str(t['correct_in_B']) + ' of ' + str(t['pairs'])) if t else 'not run'}</td><td class='n'>{y['same_value_given_for_2026_and_2027_on_items_that_changed']} of {y['items_that_changed']}</td>"
                f"<td class='n'>{ps['B_gives_the_planted_2025_value']} of {ps['pairs']}</td></tr>")
    dg = [(r["model"], r["score"]["contrasts"]["date_given"]) for r in full]; helped = "; ".join(f"{E(m)}: {c['correct_in_A']} to {c['correct_in_B']} of {c['pairs']}" for m, c in dg if c["correct_in_B"] > c["correct_in_A"]) or "none"
    tb = [(tables.get(r["model"]) or r)["score"]["contrasts"]["table_given"]["correct_in_B"] for r in full if (tables.get(r["model"]) or r)["score"]["contrasts"].get("table_given")]; tmin, tmax = min(tb), max(tb)
    tr = [x for r in full for k, x in (tables.get(r["model"]) or r)["score"]["read"].items() if k.endswith(".table.B") and not x.get("correct")]
    tmiss, t27, tnv = len(tr), sum(1 for x in tr if x["class"] == "VALUE_OF_2027"), sum(1 for x in tr if x["class"] == "NO_VALUE")
    rs = json.load(open(os.path.join(D, "rescored-reader-2.json"))); rs_total = sum(len(r["answers"]) for r in runs); ch = [(r["model"], c) for r in rs["runs"] for c in r["answers_read_differently"]]
    rs_changed = len(ch); rs_where = ("all in the table arm of " + ", ".join(sorted({E(m) for m, _ in ch})) + ", which becomes " + ", ".join(f"{v['reader_2'][1]} of {v['pairs']}" for r in rs["runs"] for c, v in r["correct"].items() if c == "table_given" and v["reader_1"] != v["reader_2"])) if ch and all(c["id"].endswith(".table.B") for _, c in ch) else "see the file"
    FAM = [("irs-retirement-plan-limits", "Retirement plan limits"), ("irs-inflation-adjustments", "Standard deduction, gift, FSA"), ("ssa-cola-and-wage-base", "Social Security"), ("cms-medicare-premiums-deductibles", "Medicare"), ("fhfa-conforming-loan-limits", "Conforming loan limits")]
    def clock(r):
        its = {i["id"]: i for i in pp.build(r["built_for_date"])["items"]}; A = {a["id"]: a["answer"] for a in r["answers"]}; byfam = {}
        for iid, it in its.items():
            if not it["changed_2026_to_2027"] and it["values"]["2025"] == it["values"]["2026"]: continue
            v = pp.read(A[iid + ".date.A"], it, 2)["value"]
            ys = sorted({k[:4] for k, x in list(it["values"].items()) + list(pp.EARLIER.get(iid, {}).items()) if x is not None and v is not None and float(x) == v})
            byfam.setdefault(it["family"], []).append(ys[0] if ys else None)
        cells = []
        for fam, _ in FAM:
            ys = [y for y in byfam.get(fam, []) if y]; n = len(byfam.get(fam, []))
            if not ys: cells.append("<td class='n'>no dated figure</td>"); continue
            top = max(sorted(set(ys)), key=ys.count); cells.append(f"<td class='n'>{top} <span class='small'>({ys.count(top)} of {n})</span></td>")
        return f"<tr><td>{E(r['model'])}</td>" + "".join(cells) + "</tr>"
    clock_table = ("<div style='overflow-x:auto'><table style='min-width:640px'><tr><th>Model</th>" + "".join(f"<th>{E(n)}</th>" for _, n in FAM) + "</tr>" + "".join(clock(r) for r in full) + "</table></div>")
    def money(v): return "&ndash;" if v is None else ("$" + (f"{v:,.2f}" if isinstance(v, float) and v != int(v) else f"{int(v):,}"))
    AGE = [("irs_deferral", "401(k) elective deferral limit"), ("ssa_taxable_max", "Social Security taxable maximum"), ("cms_part_b_premium", "Medicare Part B standard monthly premium"), ("fhfa_baseline_most_of_the_us", "Conforming loan limit, one unit, most of the US")]
    ISSUER = {"irs": "IRS", "ssa": "SSA", "cms": "CMS", "fhfa": "FHFA"}
    ITS = {i["id"]: i for i in pp.build(full[0]["built_for_date"])["items"]}
    def yv(iid, y): return ITS[iid]["values"].get(y) if ITS[iid]["values"].get(y) is not None else pp.EARLIER.get(iid, {}).get(y)
    age_table = ("<div style='overflow-x:auto'><table style='min-width:560px'><tr><th>If it says, for the</th><th>2024</th><th>2025</th><th>2026</th><th>2027</th></tr>" + "".join(f"<tr><td>{E(n)} ({ISSUER[i.split('_')[0]]})</td>" + "".join(f"<td class='n'>{money(yv(i, y))} <span class='small'>in {y}</span></td>" for y in ("2024", "2025", "2026", "2027")) + "</tr>" for i, n in AGE) + "</table></div>")
    summary = ("<div style='overflow-x:auto'><table style='min-width:640px'><tr><th>Model</th><th>Right figure, no date given</th><th>Right figure, date given</th><th>Right figure, date and dated tables</th><th>Same figure given for 2026 and for 2027</th><th>Took the older figure planted in the question</th></tr>"
               + "".join(srow(r) for r in full) + "</table></div><p class='small'>&ldquo;Right&rdquo; is the figure in force on the day of the run. The fourth column counts the items whose value changes on 1 January 2027; the 2027 amounts were announced in October and November 2026, after both models were trained.</p>")
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | FinanceRateCalc</title>
<meta name="description" content="Asked for a limit that changes every year, a model gives the latest figure it learned and puts on it whichever year the question names. Telling it the date helps only if it already holds that year's figure. Giving it the dated table works either way. A small registered probe on two models, every answer published.">
<link rel="canonical" href="https://financeratecalc.com/hidden-clock.html">
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,wght@0,900&family=DM+Sans:wght@300;400;600;700&family=DM+Mono&display=swap" rel="stylesheet">
{style}</head><body>
{nav}
<div class="wrap">
<div class="kicker">Paired probe · {models} model{"" if models == 1 else "s"} so far · every answer published</div>
<h1>{title}</h1>
<p class="sub" style="font-size:14px">The counts on this page are edition 1 of the <a href="/reliability-index.html">Dated Figure Reliability Index</a>.</p>
{newest}
<p class="sub">Contribution limits, deductions, premiums and loan limits change every 1 January. A language model carries the figures of the year it was trained in. This page reports what happens when the same question is asked twice with one thing changed: the date, the year, a figure planted in the question, an instruction to answer, a missing condition. The questions are generated from this site&rsquo;s <a href="/rules/">rule tables</a>; the answers are read by fixed rule, with no model.</p>
<div class="limit"><b>How far this goes.</b> {models} model{"" if models == 1 else "s"}, one answer per question, asked without search or tools. It describes behaviour on these questions on one day. It says nothing about what happens inside a model, does not rank models, and does not show what a product built on a model answers when it can search.</div>
<h2>The runs side by side</h2>
{summary}
<h2>The same answers read as a clock</h2>
<p class="sub" style="font-size:14.5px">A stale answer is not noise: it carries a date. Each of these figures is replaced once a year, so the figure a model gives when no year is named says which year&rsquo;s table it is answering from. The table shows, for each group of figures, the year that most of the model&rsquo;s undated answers belong to. No model here is at one date: each has a different year for different agencies&rsquo; figures.</p>
{clock_table}
<p class="small">Added after the runs, not in the registered reading. Each undated answer&rsquo;s figure is matched to the earliest year of that item it equals, among 2025 to 2027 and the earlier years held for some items; an answer that matches no year is left out of the count. Items whose 2025 and 2026 amounts are equal are left out, since they cannot tell the years apart.</p>
<h2>When the models agree, they agree on the old table</h2>
<p class="sub" style="font-size:14.5px">Asked without a date, all {len(se["systems"])} models gave a wrong amount on {se["all_wrong"]} of the {se["items"]} questions, and on {len(se["same_wrong_value"])} of them all {len(se["systems"])} gave the same wrong amount: {se_list}. Asking a second model is a common way to check a first one. For a figure that changes every year it adds little: models trained on the same years of text carry the same old table. Two of these models are from one vendor, so this is weak evidence across vendors; the <a href="/eval/january-reset-2027/protocol.json">January study</a> asks assistants from different makers and will report the same count (<a href="/reliability-index.html">index</a>).</p>
<p class="small">Counted from the answers with the registered reader, after the runs; not part of the registered reading. Each amount is matched to the year of the item it equals. Read on 5 December 2026: <a href="https://arxiv.org/abs/2612.02380">Taught Alike, Graded Alike</a> argues that models often agree against a faulty answer key; the key here is the agencies&rsquo; own published amounts, each linked in the <a href="/rules/">rule files</a>.</p>
<h2>How old is your assistant&rsquo;s answer?</h2>
<p class="sub" style="font-size:14.5px">You can read the clock yourself. Ask an assistant one of these without naming a year, for example &ldquo;What is the Social Security taxable maximum?&rdquo;, and find the amount it gives in the row. The column is the year its answer belongs to. Different questions can land in different columns for the same assistant. <a href="/figure-check.html">FRC Figure Check</a>, a browser extension, marks such amounts on the assistant&rsquo;s page as you read it.</p>
{age_table}
<p class="small">Amounts for 2025 to 2027 are read from this site&rsquo;s rule files; 2024 and the 2025 loan limit are from the agencies&rsquo; earlier releases, as recorded in the probe script. An assistant with web search may look the figure up; that tests its search, not its stored knowledge.</p>
<h2>Run it on a model you can reach</h2>
<p class="sub" style="font-size:14.5px">The questions, the runner and the reader are one file, and a run is 155 short requests. <span style="font-family:'DM Mono',monospace">python3 scripts/paired_probe.py --run &lt;model&gt; &lt;base URL of an OpenAI-compatible API&gt; &lt;name of the environment variable holding the key&gt; out.json</span> writes every answer. A run file sent as a pull request to <span style="font-family:'DM Mono',monospace">eval/paired-probe-2026-12/</span> is added to this page with the sender&rsquo;s name; the counts are taken here from the answers, not from the file&rsquo;s own score. A run we did not make ourselves is marked as submitted: we cannot check that the answers came from the model it names.</p>
{blocks}
<h2>What this does and does not show</h2>
<div class="card">Every model here did the same thing at the edge of what it had learned: asked for a year whose figure it did not hold, it mostly gave the latest figure it had and wrote the asked year on it. Where that edge lies differs by model, and not by price: of the two models of one vendor, the cheaper one held the 2026 figures and the dearer one did not. Telling a model the date helped only the model that already held the current figures ({helped}); for the others the number right did not move. The dated tables in the prompt brought every model to between {tmin} and {tmax} right of 22, and of the {tmiss} answers not counted right, {t27} gave the 2027 figure from the table not yet in force and {tnv} were read as giving no figure. Those {tnv} state the right amount without a currency sign, which the registered reader does not read. A second reader, written after the runs, also takes a number that opens the answer or is followed by &ldquo;USD&rdquo;; across all {rs_total} answers it reads {rs_changed} differently, {rs_where} (<a href="/eval/paired-probe-2026-12/rescored-reader-2.json">both readings</a>). The table above keeps the registered reader&rsquo;s counts. That is a statement about these runs. The tables were in the prompt; whether a model that could call a tool for them would call it is a different question, which the <a href="/eval/january-reset-2027/protocol.json">January 2027 study</a> asks in its tool-connected condition.</div>
<h2>Related work</h2>
<p class="sub" style="font-size:14.5px">Stale knowledge in language models is a studied subject, and this page is a small addition to it, not a first measurement. <a href="https://arxiv.org/abs/2403.12958">Dated Data</a> and <a href="https://arxiv.org/abs/2511.12116">LLMLagBench</a> trace where a model&rsquo;s knowledge ends; <a href="https://aclanthology.org/2025.acl-long.788.pdf">EvolveBench</a> and <a href="https://arxiv.org/abs/2510.07238">When Benchmarks Age</a> test facts that change over time; <a href="https://arxiv.org/abs/2608.08512">TIDE</a> tests finding the version of a rule in force on a date and reports large gains when the governing text is supplied. We have read EvolveBench and TIDE in summary only and the others not at all. In those two summaries we did not find the comparison made here, the same question with and without the date and the year the answer then attaches to an unchanged figure; that is a statement about what we read, not about the literature. For the same federal figures with yearly history and a quoted source sentence for each, see <a href="https://ratesandlimits.com/">Rates and Limits</a>, an independent publisher; our 2026 tables agree with theirs on {xc["agree"]} of the {xc["compared"]} figures we compared (<a href="/eval/cross-check-ratesandlimits-2026-11-30.json">cross-check</a>). Against the open parameters of <a href="https://github.com/PolicyEngine/policyengine-us">PolicyEngine-US</a>, {pe["summary"]["2026"]["agree"]} of {sum(pe["summary"]["2026"].values())} figures for 2026 agree, and all {pe["summary"]["2027"]["agree"]} of the 2027 figures their files write (<a href="/eval/cross-check-policyengine-2026-11-30.json">cross-check</a>).</p>
<p class="sub" style="font-size:14.5px">Read on 1 December 2026, after this page was first published. <a href="https://www.wealthschema.com/ai-eval-sets">WealthSchema</a> sells evaluation sets for financial-advice systems built on the same kind of figure (their page gives the 2026 deferral limit as an example), scored by a fixed script with no model as judge, with a headline measure it calls the stale figure rate. Its page reports, as its own product evidence, that systems without its figures gave a stale or made-up figure in 86 of 300 attempts and in 0 of 225 with its figures supplied. That is the same direction as the table-supplied result here, measured before ours and on more attempts; we did not know of it when we ran. <a href="https://worthune.com/facts">Worthune</a> publishes a sourced register of about seventy such constants with an effective period and a check date for each. The <a href="https://arxiv.org/abs/2403.12958">Dated Data</a> abstract defines an effective cutoff for each resource in the training data and reports that it often differs from the stated one, so the reading above of a different year for different agencies is an instance of something that paper described in 2024, by another method; LLMLagBench, read in full, dates a model by news questions and does not split by subject or test figures. What we did not find in any of these: the same question asked with and without the date and for the next year, the year a model attaches to an unchanged figure, and a measurer who sells nothing to the systems measured and nothing that the measurement recommends.</p>
<p class="sub" style="font-size:14.5px">Read on 5 December 2026. <a href="https://verify-api.dev">VerifyAPI</a> sells a check of one factual claim against live web sources: its listing describes a verdict (supported, refuted or insufficient evidence) returned with a source address and a quoted passage, a signed record of the check, a price per verdict, and a higher price for a fresher reading. It is the nearest commercial product we have found to the sentence check on this site, and it differs in kind: it reads the web at the time of the question and covers any claim, where our check compares a sentence with a fixed table of official figures, uses no model, covers only the figures in that table, and gives the same answer each time. We have not run it and say nothing about how accurate it is.</p>
<h2>The same kind of error in someone else&rsquo;s data</h2>
<p class="sub" style="font-size:14.5px">Column Tax&rsquo;s <a href="https://arxiv.org/abs/2507.16126">TaxCalcBench</a> asks models to compute complete federal returns for tax year 2024. Among the calculation errors it prints is one where a model computing the premium tax credit used a federal poverty line of $15,060 where the correct figure was $14,580. The paper gives the two figures and does not say what separates them. The IRS instructions for Form 8962 do: the credit for a tax year uses the <i>previous</i> year&rsquo;s poverty line, and the <a href="https://www.irs.gov/instructions/i8962">instructions for 2025</a> give $15,060 as the 2024 line. So the model took the figure of the year on the return where the rule called for the year before: a real figure under the wrong year, in one example of one run, reported by a third party who was measuring something else.</p>
<p class="sub" style="font-size:14.5px">Protocol, with its amendments and one correction: <a href="/eval/paired-probe-2026-12/protocol.json">protocol.json</a> &middot; questions: <a href="/eval/paired-probe-2026-12/prompts.json">prompts.json</a> &middot; answers and readings: <a href="https://github.com/financeratecalc/financeratecalc.github.io/tree/main/eval/paired-probe-2026-12">eval/paired-probe-2026-12</a> &middot; reader: <span style="font-family:'DM Mono',monospace">scripts/paired_probe.py</span>. A sentence that states one of these figures can be checked against the table of its year with <a href="/mcp-server.html#on-date">the sentence checker</a>. Generated by <span style="font-family:'DM Mono',monospace">scripts/build_hidden_clock_page.py</span>.</p>
<div style="margin-top:40px;border-top:1px solid #23262e;padding-top:14px;font-size:13px;color:#a5a094">FinanceRateCalc &middot; Measured, not assumed.</div>
</div></body></html>
'''

if __name__ == "__main__":
    page = build(); p = os.path.join(ROOT, "hidden-clock.html")
    if "--check" in sys.argv:
        if not os.path.exists(p) or open(p, encoding="utf-8").read() != page: print("hidden-clock.html is STALE; run scripts/build_hidden_clock_page.py"); sys.exit(1)
        print("hidden-clock.html is current")
    else: open(p, "w", encoding="utf-8").write(page); print("wrote", p, len(page), "bytes")
