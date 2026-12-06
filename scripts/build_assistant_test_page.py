#!/usr/bin/env python3
"""assistant-test.html: the private test of an organisation's own assistant, sold under the reproduction rules.
The question count is read from the January study protocol and the example counts from data/reliability-index.json;
neither is typed.

    python3 scripts/build_assistant_test_page.py [--check]
"""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); E = html.escape
OUT = os.path.join(ROOT, "assistant-test.html")
PRICE = 1950


def page():
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}td,th{vertical-align:top;text-align:left;padding:6px 8px}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    jan = json.load(open(os.path.join(ROOT, "eval", "january-reset-2027", "protocol.json"), encoding="utf-8"))
    idx = json.load(open(os.path.join(ROOT, "data", "reliability-index.json"), encoding="utf-8"))
    q = len(jan["questions"]); items = len({x["item"] for x in jan["questions"]})
    ex = "; ".join(f"{E(r['system'])}: {r['no_date']} of {r['items']} with no date, {r['date_given']} with the date" for r in idx["editions"][-1]["rows"])
    sw = json.load(open(os.path.join(ROOT, "eval", "state-wage-probe-2026-12", "reading-manual.json"), encoding="utf-8"))["tally_classes"]
    sw_total = sum(sw.values()); sw_correct = sw.get("correct", 0); sw_wrong_amount = sw.get("stale_as_current", 0) + sw.get("wrong", 0)
    yr = json.load(open(os.path.join(ROOT, "eval", "year-recall-probe-2026-12", "reading-manual.json"), encoding="utf-8"))["models"]
    y26 = [m["by_year_asked"]["2026"] for m in yr.values()]; yr_total = sum(sum(x.values()) for x in y26)
    yr_carried = sum(x["other_period_as_answer"] for x in y26); yr_carried_max = max(x["other_period_as_answer"] for x in y26); yr_per = sum(y26[0].values())
    yr_alldeclined = sum(1 for x in y26 if x["declined"] + x["declined_with_old"] == sum(x.values()))
    sample = "".join(f"<li>{E(x['question'])}</li>" for x in jan["questions"][:6])
    ld = {"@context": "https://schema.org", "@type": "Service", "name": "Private dated-figure test of an assistant", "provider": {"@type": "Organization", "name": "FinanceRateCalc", "url": "https://financeratecalc.com"},
          "url": "https://financeratecalc.com/assistant-test.html", "offers": {"@type": "Offer", "price": str(PRICE), "priceCurrency": "USD"},
          "description": "The questions of the January reset study, asked to an organisation's own assistant once before and once after 1 January, graded by fixed rules with every answer in the report."}
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Test your assistant before 1 January | FinanceRateCalc</title>
<meta name="description" content="Does your customer assistant give the 2027 401(k) limit, standard deduction and Social Security amounts on 2 January, or last year's? A private test, graded by fixed rules, every answer in the report.">
<link rel="canonical" href="https://financeratecalc.com/assistant-test.html">
{style}<script type="application/ld+json">{json.dumps(ld)}</script>
</head><body>{nav}
<div class="wrap">
<h1>Test your assistant before 1 January</h1>
<p>On 1 January 2027 the 401(k) limit, the standard deduction, the Social Security wage base and other official amounts change on the same day. An assistant that answers your customers from stored knowledge or from cached pages can go on giving the 2026 amount for weeks, and nothing in its answer says so. We ask it the questions and tell you, answer by answer.</p>
<h2>What we do</h2>
<p>We put the {q} questions of our <a href="/reliability-index.html">January reset study</a> ({items} amounts, each asked once with no year and once naming 2027) to your assistant twice: once in the last days of December, when the 2026 amount is the right one, and once between 2 and 9 January, when it is not. Examples:</p>
<ul>{sample}</ul>
<p>Each answer is graded by a fixed rule with no model as judge: current, stale, both years given correctly, or neither. You get every question, every answer as it came, its grade and the agency document behind the right amount. Where your assistant was wrong, the report says which year's amount it gave.</p>
<h2>For payroll and HR assistants: the state minimum wage set</h2>
<p>Sixteen states change their minimum wage on 1 January 2027. On request the test adds one question for each of them, asked the same two times. The rates are in a <a href="/rules/us-states/min-wage-2027-01-01.json">rule file</a> in which every state's rate carries the state agency page it was read from, and the questions and the reading rule are <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/eval/state-wage-probe-2026-12/protocol.json">registered</a>. Asked to three models through their APIs on 6 December 2026, {sw_correct} of {sw_total} answers gave the rate in force on 1 January and {sw_wrong_amount} stated another rate as the answer (hand reading, classes fixed before the run; <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/eval/state-wage-probe-2026-12/reading-manual.json">record</a>). Same price, same rules.</p>
<p><b>The answer this set is built to catch.</b> A model asked about a date later than the last year it holds can decline, or it can take the last rate it knows and present it as the rate of the date asked. In a second run on 6 December 2026 we asked the same three models for each state's rate on 1 July 2026, a date later than the last year any of them answered reliably. Of {yr_total} answers, {yr_carried} gave an earlier year's rate as the rate of that date; one model did so in {yr_carried_max} of {yr_per}, in several answers naming 1 January 2026 as the day that rate took effect, and {yr_alldeclined} of the three declined all {yr_per} (hand reading, classes fixed before the run; <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/eval/year-recall-probe-2026-12/reading-manual.json">record</a>). An answer of that kind carries a date and a reason and nothing in it looks wrong. In the January run we count, for every state, whether your assistant gives the 2026 rate as the rate from 1 January 2027, and whether it attaches that date to it (<a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/eval/state-wage-probe-2026-12/january-reading-commitment.json">reading committed in advance</a>). These runs had no search tool and no system prompt; an assistant with either may behave differently, which is what the test is for.</p>
<p class="small">What the same questions found on three models in November, asked through their APIs: {ex}. Those runs are not a rate for any product built on these models; your assistant, with its own sources and instructions, may do better or worse. That is what the test is for.</p>
<h2>A dated record that neither of us can change afterwards</h2>
<p>A company answers for what its assistant tells customers. If a question about that ever comes, what helps is a record, made at the time by someone else, of what the assistant was asked and what it said. So the test leaves one. On the day of each run the file of answers, as they came, and then the graded report are entered by their SHA-256 in our <a href="/transparency/eval-runs-manifest.json">manifest of evaluation records</a>, which is signed without a private key of ours (Sigstore) and written with its time into Rekor, a public log that only grows. Anyone holding the report can check it against that entry without asking us, and we cannot quietly replace a run that went badly or a grade we got wrong.</p>
<p class="small">What the record shows: that these questions were put to your assistant on that day, that these were its answers, and that the report has not been changed since. What it does not show: that the assistant is right about anything it was not asked, or on any other day. It is not a certificate and not a legal opinion. How to check an entry: <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/transparency/README.md">transparency/README</a>.</p>
<h2>What it costs</h2>
<p><b>${PRICE:,}</b> for one assistant, both runs. Paid before the work. You give us written access to the assistant: its public chat, or a test account. Written contact only.</p>
<p><b>If the January run finds nothing, you pay nothing.</b> If the fixed rule grades no answer of the January run as stale or as neither, the fee is refunded in full, and the report is still yours and still published. The grade is not our opinion: the rule is public, every answer is in the report, and you can recompute each grade yourself.</p>
<h2>The rules</h2>
<ul>
<li>The questions and the grading rule are fixed before the first run and are the ones published in the <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/eval/january-reset-2027/protocol.json">study protocol</a>. You cannot change them, and neither can we.</li>
<li>The result is not for sale. The report is the same whatever it shows, and it is published either way. The one thing that depends on the outcome is the refund above, and it runs against us: we are paid only where the published rule, applied to answers anyone can read, finds an out-of-date amount.</li>
<li>We tell you first, in private. Fourteen days after the second run the report is published here with your organisation&rsquo;s name. That is what makes it worth showing to anyone else. The report shows both runs, so anything you fix after the first run is visible in the second.</li>
<li>If we got a grade wrong, the correction is published beside the original grade, not in its place.</li>
</ul>
<div class="limit"><b>Who cannot buy this.</b> Lenders, their vendors and their associations. Makers of the AI systems in our public index, and any system that appears there. Publishers whose figures we cross-check or read in our daily record. A test is not a certificate, a security audit or legal advice: it says what your assistant answered to these questions on these days.</div>
<h2>Ask for one</h2>
<form action="https://formspree.io/f/mkoewrgp" method="POST">
<input type="hidden" name="_subject" value="Assistant test request">
<label>Your email</label><input type="email" name="email" required>
<label>Organisation</label><input type="text" name="organisation" required>
<label>Where your customers reach the assistant (address)</label><input type="text" name="claims" required>
<label>Anything we should know about access</label><input type="text" name="use">
<button type="submit" onclick="if(window.gtag)gtag('event','assistant_test_request');">Send the request</button>
</form>
<p class="small">Or write to <span class="mono">press@financeratecalc.com</span>. We reply first with whether the test can be run on your assistant; nothing is charged before that. The December run has to happen by 31 December, so requests made after 22 December get the January run only, at half the price.</p>
<p class="small">Built by <code>scripts/build_assistant_test_page.py</code>.</p>
</div></body></html>
"""


if __name__ == "__main__":
    h = page()
    if "--check" in sys.argv:
        if not os.path.exists(OUT) or open(OUT, encoding="utf-8").read() != h: raise SystemExit("assistant-test.html is not current")
        print("assistant-test.html current")
    else:
        open(OUT, "w", encoding="utf-8").write(h); print("wrote assistant-test.html")
