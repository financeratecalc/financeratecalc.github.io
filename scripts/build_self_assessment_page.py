#!/usr/bin/env python3
"""ai-ready-self-assessment.html: what this site does, and does not do, against the recommendations that the Statistical
Commission background paper "AI-Ready Official Statistics" (57th session, March 2026) addresses to redistributors of
official statistics. Counts are read from this repository's data files; none is typed.

    python3 scripts/build_self_assessment_page.py [--check]
"""
import glob, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
PAPER = "https://unstats.un.org/UNSDWebsite/statcom/session_57/documents/BG-5h-CCSA_AI_Readiness_Official_Statistics_v2-E.pdf"

def build():
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}td{vertical-align:top}td.r{white-space:nowrap;font-family:'DM Mono',monospace}@media(max-width:760px){table.sa,table.sa tbody,table.sa tr,table.sa td{display:block;width:auto}table.sa tr.h{display:none}table.sa tr{border-top:1px solid #23262e;padding:12px 0}table.sa td{border:0;padding:4px 0}table.sa td[data-l]:before{content:attr(data-l);display:block;font-size:12.5px;color:#a5a094;margin-top:6px}}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    rev = J("data/revisions.json"); sb = J("fixtures/held-out/scoreboard.json")["second_party"]; rules = len(J("rules/index.json")["rules"])
    tg = next(json.load(open(f)) for f in sorted(glob.glob(os.path.join(ROOT, "eval/paired-probe-2026-12/*table_given.json"))))["score"]["contrasts"]["table_given"]
    xr = J("eval/cross-check-ratesandlimits-2026-11-30.json"); xp = J("eval/cross-check-policyengine-2026-11-30.json"); pe26 = xp["summary"]["2026"]
    rows = [
     ("R.62", "Take data directly from official sources, track versions and dates, pass corrections on promptly, flag superseded content.",
      f"Figures restated from official reports carry the SHA-256 of the document they were read from, its table and row, and the edition (<a href='/official-figures.html'>official figures</a>). Every figure has a token that carries a digest of its record; when the figure is corrected the old token answers &ldquo;stale&rdquo; and gives the current value (<a href='/verify.html'>verify</a>). Comparing {len(rev['editions_compared'])} editions of official reports, {rev['figures_compared']} figures, found {rev['revisions_found']} that were printed differently in a later edition with no revision mark (<a href='/revision-ledger.html'>revision ledger</a>). A watch on the issuers' pages opens an alert when a new year's amounts are announced.",
      f"The {rules} rule tables are transcribed by hand from the issuers' releases, not synchronised from an API, because the issuers publish these amounts as documents. They were compared with two independent publishers: {xr['agree']} of {xr['compared']} and {pe26['agree']} of {sum(pe26.values())} figures agree (<a href='/eval/cross-check-ratesandlimits-2026-11-30.json'>1</a>, <a href='/eval/cross-check-policyengine-2026-11-30.json'>2</a>)."),
     ("R.63", "Attribution, persistent identifiers and links to the canonical record in every channel, including AI responses; respect non-endorsement.",
      "Each tool result carries a citation block: source, claim id, value, token, verify address, retrieval time and licence, and a required attribution sentence. Rule tables name the issuer's document and its address and say they are not official files of the issuer.",
      "The identifier is this site's, not the issuer's. Where an issuer has its own persistent identifier for a series, it is not yet carried beside ours."),
     ("R.64", "Disclose processing, aggregation or synthesis; keep change logs; where feasible make the workflow reproducible and keep derived outputs apart from originals.",
      "Two kinds of figure are kept apart and labelled in every response: figures restated as printed from an official document, and figures this site computes from the public mortgage disclosure record. Computed figures carry the universe, the method and a keyless query that returns the underlying rows from the agency's own data browser (<a href='/methodology.html'>method</a>, <a href='/reconciliation.html'>reconciliation</a>). Every correction is logged with the value it replaced (<a href='/corrections.html'>corrections</a>).",
      "No computed figure has been independently reproduced, and every response says so."),
     ("R.65", "An explicit citation for every numeric claim an AI system produces and, where feasible, a way to verify the exact figure in the source.",
      "The token is that citation in a form a program can check: it names the figure, the value and a digest, and one request says whether it is current. A sentence checker reads a sentence a model is about to write and compares each figure with the table of the year the sentence names (<a href='/mcp-server.html'>tool server</a>).",
      "Verification is against this site's record of the source, with the source document's digest, not against a live cell in the issuer's own database."),
     ("R.66", "Retrieve from canonical databases, attach identifiers to answers, flag or block unverifiable figures, adopt a verification protocol such as Proof-Carrying Numbers.",
      f"The checker blocks a sentence whose figure is in no table, belongs to another year's table or was superseded, and says which. Its result can be returned as a record that another party can run again from the cited tables (<a href='https://github.com/financeratecalc/financeratecalc.github.io/tree/main/interop/verdict-record'>records</a>). In a registered probe, a model given the date alone gave the figure in force in {tg['correct_in_A']} of {tg['pairs']} answers; given the dated tables, in {tg['correct_in_B']} of {tg['pairs']} (<a href='/hidden-clock.html'>the probe</a>).",
      "The token design is close to Proof-Carrying Numbers, which precedes it. Tool results also carry each figure in the shape a Proof-Carrying Numbers renderer ingests, with a claim identifier that changes when the figure is corrected (<a href='https://github.com/financeratecalc/financeratecalc.github.io/tree/main/interop/pcn'>notes</a>); the published package ingests that output and marks the current value verified and a corrected one unverified under its exact policy (<a href='https://github.com/financeratecalc/financeratecalc.github.io/blob/main/interop/pcn/run-2026-11-30.json'>run record</a>). No renderer that anyone else operates reads it yet. Measurements of how often a model keeps the token in its answer are in <a href='https://github.com/financeratecalc/financeratecalc.github.io/blob/main/eval/paper-section-intervention.md'>the experiment record</a>: without a client that enforces it, it mostly does not."),
     ("R.67", "Keep methodological notes, limitations and quality information visible, including in AI-generated outputs.",
      "Every figure has a use contract: the population and period it covers, the qualifiers a sentence must keep, and what the figure does not establish. The checker reports a sentence that drops a qualifier or widens the population.",
      f"The checker's own misses are measured on sentences written by an outside author and published before any fix: {sb['matched_first_run']} of {sb['sentences']} on the first such set (<a href='/blind-tests.html'>blind tests</a>). It is a set of fixed patterns and does not catch every overstatement."),
     ("R.68", "Named contacts, engagement with statistical organisations, red-teaming, transparent correction of errors.",
      "Errors found by others are corrected in public with the name of the finder where permitted. Held-out test sets from outside authors are accepted on published terms.",
      "No statistical organisation has reviewed this site. This page is a self-assessment."),
     ("R.69", "Report to producers how their data are accessed and used.",
      "Calls to the tool server are counted per tool and per day, without addresses or users, and published (<a href='/eval/usage-snapshot.json'>usage</a>).",
      "The counts are small and mostly automated directory probes; the published file separates this site's own test traffic.")]
    body = "".join(f"<tr><td class='r'>{n}</td><td data-l='The paper asks (paraphrase)'>{ask}</td><td data-l='This site does'>{do}</td><td data-l='It does not'>{gap}</td></tr>\n" for n, ask, do, gap in rows)
    title = "AI-ready official statistics: a small redistributor's self-assessment"
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | FinanceRateCalc</title>
<meta name="description" content="What this site does and does not do against the recommendations for redistributors in the UN Statistical Commission background paper on AI-ready official statistics: versions and superseded figures, citations a program can check, blocking unverifiable figures, visible limitations. A self-assessment, with the gaps.">
<link rel="canonical" href="https://financeratecalc.com/ai-ready-self-assessment.html">
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,wght@0,900&family=DM+Sans:wght@300;400;600;700&family=DM+Mono&display=swap" rel="stylesheet">
{style}</head><body>
{nav}
<div class="wrap">
<div class="kicker">Self-assessment · not reviewed by any statistical organisation</div>
<h1>{title}</h1>
<p class="sub">In March 2026 the UN Statistical Commission received a background paper, <a href="{PAPER}">AI-Ready Official Statistics: Opportunities, Challenges, and Recommendations</a>, prepared by the World Bank with the international statistical agencies. Among the risks it names are outdated figures and unclear provenance in AI answers, and it addresses a group of recommendations to those who redistribute official statistics. This site redistributes figures of United States agencies and computes others from a public federal record, and serves both to AI agents. This page sets what it does beside those recommendations, with what it does not do.</p>
<div class="limit"><b>Read this as a case study, not a certificate.</b> The wording of each recommendation below is this site&rsquo;s short paraphrase; the paper is the authority and should be read for the full text. Nobody outside this site has checked the claims in the third column, though each links to the thing it describes.</div>
<table class="sa"><tr class="h"><th></th><th>What the paper asks of redistributors (paraphrase)</th><th>What this site does</th><th>What it does not do</th></tr>
{body}</table>
<h2>What operating it suggests</h2>
<div class="card">Three things came from running this rather than from designing it. A figure that is quoted and later corrected needs an identifier for the revision, not only for the series; otherwise the copy in someone&rsquo;s document can never be checked. A model that is told today&rsquo;s date does not thereby use today&rsquo;s figure; it needs the table that says which figure is in force on which dates. And an identifier that travels in prose is usually dropped by the model that restates it, so the check has to be made by the program that displays the answer. The last point is the one <a href="https://arxiv.org/abs/2509.06902">Proof-Carrying Numbers</a> was built on, before this site existed.</div>
<p class="sub" style="font-size:14.5px">Related pages: <a href="/hidden-clock.html">what a model does with the date</a> &middot; <a href="/blind-tests.html">blind tests of the checker</a> &middot; <a href="/revision-ledger.html">revision ledger</a> &middot; <a href="/spec/receipt-1.0.md">the token specification</a> &middot; <a href="/corrections.html">corrections</a>. Generated by <span style="font-family:'DM Mono',monospace">scripts/build_self_assessment_page.py</span>.</p>
<div style="margin-top:40px;border-top:1px solid #23262e;padding-top:14px;font-size:13px;color:#a5a094">FinanceRateCalc &middot; Measured, not assumed.</div>
</div></body></html>
'''

if __name__ == "__main__":
    page = build(); p = os.path.join(ROOT, "ai-ready-self-assessment.html")
    if "--check" in sys.argv:
        if not os.path.exists(p) or open(p, encoding="utf-8").read() != page: print("ai-ready-self-assessment.html is STALE; run scripts/build_self_assessment_page.py"); sys.exit(1)
        print("ai-ready-self-assessment.html is current")
    else: open(p, "w", encoding="utf-8").write(page); print("wrote", p, len(page), "bytes")
