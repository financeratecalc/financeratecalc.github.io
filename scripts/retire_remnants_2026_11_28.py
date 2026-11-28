#!/usr/bin/env python3
"""Retire the pages left over from the OFI family and the lender-matching tools, found 2026-11-28 by searching the site
for the retired index's name after the family itself was retired; remove its last mentions elsewhere. Idempotent.

    python3 scripts/retire_remnants_2026_11_28.py [--check]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from legacy_research_pages import shell  # noqa: E402

ANCHOR = "/corrections.html#2026-11-28-remnants"
PAGES = {
    "approval-twin.html": ("Approval Twin", "This tool took a reader&rsquo;s credit score, debt-to-income ratio, income type and state and showed &ldquo;how borrowers like you did&rdquo; at each large lender, as an approval percentage adjusted by the retired Overlay Friction Index. An approval figure for one person&rsquo;s profile, lender by lender, is an individual prediction and a lender recommendation, which this site does not make."),
    "market-signal.html": ("Market Signal", "This page told brokers &ldquo;which files to submit this week&rdquo; from a composite score that included the retired Overlay Friction Index. When to submit one file is advice this site does not give."),
    "frc-certified.html": ("FRC Certified", "This page described a certification for loan officers in &ldquo;overlay detection&rdquo;, &ldquo;borrower routing&rdquo; and &ldquo;OFI interpretation&rdquo;, with priority access to index data. The index has been retired and this site does not certify anyone or sell to lenders&rsquo; staff."),
    "state-compare.html": ("State comparison", "This tool compared two states&rsquo; FHA denial rates, marked one with a tick as better for &ldquo;your borrower&rdquo;, and showed an index value made by multiplying the state&rsquo;s rate by 47/26, a formula with no source. Receipted state rates are at <a href=\"/fha-denial-rates-by-state.html\">FHA denial rates by state</a>."),
    "market-pulse.html": ("Mortgage Market Pulse", "This page combined application volume, rate momentum and the retired Overlay Friction Index into a weekly &ldquo;signal&rdquo;."),
    "lender-trends.html": ("FHA lender denial rate trends 2018&ndash;2024", "This page showed named lenders&rsquo; yearly rates through 2024 from an earlier set of applications, with notes such as &ldquo;review carefully for borderline FHA profiles in high-OFI markets&rdquo;. Current rates, with receipts, are at <a href=\"/fha-denial-rates-top-100.html\">FHA denial rates, 100 largest lenders</a>."),
    "2025-fha-lender-report.html": ("2025 FHA Lender Report", "This report gave CrossCountry&rsquo;s 2025 FHA denial rate as 6.37% and NewRez&rsquo;s as 53.27%, values from an earlier set of applications (the receipted rates are 6.2% and 52.8%), said the two faced &ldquo;the same borrower pool&rdquo;, and scored lenders with the retired Lender Stress Index."),
    "lender-stress-index.html": ("Lender Stress Index", "This page scored named lenders on how much they &ldquo;restrict FHA approvals when market friction rises&rdquo;, using the retired Overlay Friction Index as the measure of friction. A score built on an index with no traceable source cannot be published here."),
    "rocket-mrcooper-dna-analysis.html": ("Rocket and Mr. Cooper &ldquo;DNA&rdquo;", "This article compared two named lenders&rsquo; &ldquo;DNA&rdquo; by cosine similarity over 15 features, among them retired index scores, and explained an acquisition with it. The similarity engine behind it was withdrawn earlier the same day."),
    "financial-personality-test.html": ("Financial Personality Test", "This quiz sorted a reader into a financial &ldquo;type&rdquo; and told each type how lenders would treat them (&ldquo;you likely qualify at the best rates&rdquo;, &ldquo;you might qualify &mdash; but at higher rates&rdquo;). A statement of how one person would be approved is an individual prediction, which this site does not make."),
    "dti-death-zone.html": ("The DTI 2-Point Death Zone", "This page asked a reader to &ldquo;slide to find yours&rdquo;, told them what each named lender&rsquo;s debt-to-income &ldquo;cliff&rdquo; meant &ldquo;for your file&rdquo;, and ended &ldquo;route to a lender whose surface is flat where you stand&rdquo;. It stated the cliffs as lender overlays, which the record does not show, from data whose script is not published. The Federal Reserve Bank of St. Louis study it cited is real: <a href=\"https://www.stlouisfed.org/publications/review/2026/may/determinants-of-mortgage-denial\">Garcia and Garriga, The Determinants of Mortgage Denial</a>."),
    "denial-genome-project.html": ("The Mortgage Genome Project", "This page gave lenders &ldquo;decision genes&rdquo; and said &ldquo;same borrower, different outcome&rdquo;. Several of its &ldquo;genes&rdquo; described credit scores (&ldquo;near-zero approvals below 620&rdquo;, &ldquo;580-score borrowers&rdquo;), which the public HMDA record does not contain, so those statements had no possible source."),
    "fha-trends.html": ("FHA denial rate trends 2018&ndash;2025", "This page, shown to search engines, charted named lenders&rsquo; and states&rsquo; FHA denial rates for 2018&ndash;2025 computed as denied over originated plus denied, a narrower denominator than the one every receipted figure on this site uses, without receipts; it named a &ldquo;most consistent winner&rdquo; and offered to &ldquo;route your borrowers to the right lender&rdquo;. Receipted 2025 rates: <a href=\"/fha-denial-rates-top-100.html\">FHA denial rates, 100 largest lenders</a> and <a href=\"/fha-denial-rates-by-state.html\">by state</a>."),
    "approval-topology-definition.html": ("Approval Topology", "This page defined a term describing how &ldquo;the same borrower profile&rdquo; looks at different kinds of lender, and pointed to the retired index and reverse-underwriting tools."),
}
DICT_DROP = {"Denial Gene", "CSS", "LSI", "Decision DNA", "Fed Sensitivity Gene", "Recession Paradox", "Lender Similarity Score",
             "Black Box Report", "Composite Borrower", "Approval Twin"}


def notice(fname, title, what):
    plain = re.sub(r"<[^>]+>|&[a-z]+;", "", what)[:150].replace('"', "")
    body = f'''<h1>This page has been retired.</h1>
<!-- rulecheck:ignore: describes the retired page --><div class="box">{what} The page was withdrawn on 28 November 2026 and now records that.</div>
<p>What this site does instead: it shows what the record supports and where the evidence ends &mdash; <a href="/fha-loan-denied-now-what.html">The Denial Map</a> &middot; <a href="/fha-denial-rates-top-100.html">FHA denial rates by lender, with receipts</a> &middot; <a href="{ANCHOR}">Corrections log</a>.</p>
<p style="font-size:13px;color:#8a8678">The data behind everything remains free.</p>'''
    return shell(f"{title} — Retired | FinanceRateCalc", f"Retired page. {plain}", body, fname=fname)


def main():
    check = "--check" in sys.argv
    changed = []

    def put(rel, new):
        p = os.path.join(ROOT, rel)
        if open(p, encoding="utf-8").read() != new:
            changed.append(rel)
            if not check:
                open(p, "w", encoding="utf-8").write(new)

    for fname, (title, what) in PAGES.items():
        if os.path.exists(os.path.join(ROOT, fname)):
            put(fname, notice(fname, title, what))
    p = os.path.join(ROOT, "mortgage-dictionary.html")
    s = open(p, encoding="utf-8").read()
    m = re.search(r"var TERMS = (\[.*?\]);", s, re.S)
    terms = json.loads(m.group(1))
    keep = [t for t in terms if t.get("term") not in DICT_DROP]
    if len(keep) != len(terms):
        s = s[:m.start(1)] + json.dumps(keep, ensure_ascii=False) + s[m.end(1):]
    s = s.replace(" FRC-specific terms (OFI, CSS, LSI, Decision DNA, denial genes) are proprietary analytical frameworks based on public data.", "")
    s = re.sub(r"\b72 Terms\b", f"{len(keep)} Terms", s)
    put("mortgage-dictionary.html", s)
    p = os.path.join(ROOT, "dti-culture-clash.html")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"<[^<>]*>\s*OFI 52 · Moderate Friction\s*</[^<>]*>", "", s)
    put("dti-culture-clash.html", s)
    print(f"files rewritten: {len(changed)}")
    for c in changed:
        print("  ", c)
    return 1 if (check and changed) else 0


if __name__ == "__main__":
    sys.exit(main())
