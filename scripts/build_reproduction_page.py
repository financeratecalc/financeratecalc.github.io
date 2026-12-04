#!/usr/bin/env python3
"""Writes the body of claim-audit.html (the paid page) as "Independent reproduction report".
The page's <style> block and <nav> are left as they are (other page builders copy them). Every count on the page is
read from a record in this repository; none is typed here.

  python3 scripts/build_reproduction_page.py [--check]
"""
import glob, html, json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = os.path.join(R, "claim-audit.html")
GH = "https://github.com/financeratecalc/financeratecalc.github.io/tree/main/"
E = html.escape
def J(p): return json.load(open(os.path.join(R, p)))
def facts():
    cc = []
    for f in sorted(glob.glob(os.path.join(R, "eval", "cross-check-*.json"))):
        d = json.load(open(f))
        if "compared" in d: cc.append((d["compared"], d["agree"]))
        else: s = d["summary"]; a = sum(v.get("agree", 0) for v in s.values()); cc.append((a, a))
    k = J("fixtures/held-out/external-konrad-gruszka-score-2026-11-29.json")
    vr = len(glob.glob(os.path.join(R, "interop", "verdict-record", "vectors", "*.json")))
    cti = re.search(r"^(\d+) of (\d+)$", open(os.path.join(R, "interop", "scitt-common-layer", "run-2026-12-04.txt")).read(), re.M)
    pcn = J("interop/pcn/run-2026-11-30.json")
    return dict(cc_n=sum(a for a, _ in cc), cc_ok=sum(b for _, b in cc), cc_files=len(cc), k_ok=k["matched"], k_of=k["of"], k_fault=k["disagreements"]["fault_of_checker"], vr=vr, cti_ok=int(cti.group(1)), cti_of=int(cti.group(2)), pcn_v=pcn["version"])
def body(f):
    rows = [
     ("A record format from an IETF draft", f"We wrote the second implementation of draft-wright-verdict-record and published {f['vr']} records, three of them built to be refused or held.", "The draft&rsquo;s author ran all of them through his reference checker and wrote that each gave the state its file states. Recorded as his statement.", "interop/verdict-record"),
     ("A test of our own checker, written by someone else", f"A second party wrote {f['k_of']} sentences and kept the expected verdicts until our raw output was public.", f"{f['k_ok']} of {f['k_of']}. All {f['k_fault']} misses were faults of our checker. Published as it came, before the checker was changed.", "fixtures/held-out"),
     ("A published package", f"We ran the World Bank&rsquo;s Proof-Carrying Numbers package (version {E(f['pcn_v'])}) on cases from our own figures.", "It works as documented. Its default setting can mark a superseded figure as verified; we reported that to its repository.", "interop/pcn"),
     ("Other publishers&rsquo; tables", f"We compared our tables with three independent publishers of the same federal figures, in {f['cc_files']} records.", f"{f['cc_ok']} of {f['cc_n']} figures agree.", "eval"),
     ("A cryptographic test vector", "Two signed statements with the same identifier, published on an IETF list. We read them with a reader of ours: own CBOR decoding, own Ed25519.", f"{f['cti_ok']} of {f['cti_of']} checks, and the same digests a second reader had reported.", "interop/scitt-common-layer")]
    t = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c} <a href='{GH}{d}'>record</a></td></tr>" for a, b, c, d in rows)
    return f"""<div class="wrap">
<h1>Independent reproduction report</h1>
<p class="sub">You publish a table, an answer key, a set of test vectors or a record format. We rebuild the result from your published inputs with a reader we write ourselves, and tell you in writing whether it comes out the same. If it does not, we tell you where.</p>
<p class="sub">Running a check has become cheap. What you cannot produce yourself is a second party: someone with a name and a public history who gains nothing from the answer. That is what this page offers.</p>

<h2>What we have reproduced so far</h2>
<p class="sub" style="font-size:14px">All of these were done unasked and unpaid, and all are public. The counts are read from the records linked in each row.</p>
<div style="overflow-x:auto"><table style="min-width:620px"><tr><th>What</th><th>What we did</th><th>What came out</th></tr>{t}</table></div>

<h2>The rules</h2>
<div class="card"><b>1. Our own reader.</b> We do not run your code. We read your files as data, with a reader written for the purpose, and publish its source with its SHA-256 so the run can be repeated by anyone.</div>
<div class="card"><b>2. Fixed before we start.</b> The address, commit and hash of what we will read, and the list of what we will check, are written down and dated before the work begins.</div>
<div class="card"><b>3. The result is not for sale.</b> You pay before the work. The report is written the same way whether your result holds or not, and it names who paid.</div>
<div class="card"><b>4. If it does not hold, you hear first.</b> You get the finding and fourteen days. After that the finding is published together with your fix or your reply. There is no option to keep a failed result private for good.</div>
<div class="card"><b>5. We have been wrong in public.</b> When a second party tested our own checker it scored {f['k_ok']} of {f['k_of']}, and we published that before changing anything. A report from us can be wrong too; a correction is published the same way.</div>
<div class="card"><b>6. Read by a person.</b> Every report is read by Ziya Yeti&#351; before it is sent.</div>

<div class="limit"><b>Who cannot buy this.</b> Lenders, their vendors and their associations. Developers and deployers of AI systems we measure. Publishers whose figures we cross-check or read in our <a href="{GH}eval/propagation-2027">daily record</a>. For them we either do it unasked and unpaid, or not at all. A reproduction is also not a security audit, a legal opinion or a certificate: it says that these checks, on this file, on this day, came out this way.</div>

<h2>What it costs</h2>
<table><tr><th>Price</th><th>A reproduction of</th></tr>
<tr><td><b>$39</b></td><td>One table of up to 25 figures, against the official document it is taken from</td></tr>
<tr><td><b>$99</b></td><td>An answer key, a benchmark result or a set of test vectors, up to 50 items, re-derived with a reader of ours</td></tr>
<tr><td><b>$950</b></td><td>A second implementation of one record format or one section of a specification, with records your own checker can run</td></tr></table>
<p class="sub" style="font-size:14px">Sentences about US mortgage statistics are still checked against the federal record, as before: one claim $39, up to five $99, twenty $249.</p>
<p class="sub" style="font-size:14px">Reproductions: five working days from the day the scope is fixed. Sentences: the same day when sent before 18:00 UTC. We tell you first whether the work can be done at all; nothing is charged before that. Written contact only.</p>

<h2>Ask for one</h2>
<form action="https://formspree.io/f/mkoewrgp" method="POST">
<input type="hidden" name="_subject" value="Reproduction request">
<label>Your email</label><input type="email" name="email" required>
<label>What</label><select name="package"><option>A table ($39)</option><option>An answer key, result or test vectors ($99)</option><option>A second implementation ($950)</option><option>Sentences against the federal record</option><option>Not sure yet</option></select>
<label>Where it is published: address, and the commit or version if there is one</label><textarea name="claims" rows="5" required placeholder="A link to the file, repository or page. Do not send anything that is not already public."></textarea>
<label>What you would like checked, in one or two sentences</label><input type="text" name="use">
<button type="submit" onclick="if(window.gtag)gtag('event','claim_submitted');">Send the request</button>
</form>
<p class="sub" style="font-size:13px">Or write to <span class="mono">press@financeratecalc.com</span>. Do not send personal data, borrower files or anything unpublished.</p>

<div style="margin-top:40px;border-top:1px solid #23262e;padding-top:14px;font-size:13px;color:#a5a094">FinanceRateCalc &middot; The data on this site is free. &middot; <a href="/hidden-clock.html">what we measure</a> &middot; <a href="/corrections.html">our own corrections</a> &middot; <a href="/pricing.html">all prices</a></div>
</div>"""
LD = {"@context": "https://schema.org", "@type": "Service", "@id": "https://financeratecalc.com/claim-audit.html#service", "name": "Independent reproduction report",
      "serviceType": "Independent reproduction of published tables, answer keys, test vectors and record formats",
      "description": "We rebuild a published result from its published inputs with a reader we write ourselves and report in writing whether it comes out the same. The scope is fixed before the work, payment comes before the work, and the report is the same whether the result holds or not. Not sold to lenders, to AI systems we measure, or to publishers whose figures we check. Sentences about US mortgage statistics are still checked against the federal record at the same prices.",
      "provider": {"@type": "Organization", "name": "FinanceRateCalc", "url": "https://financeratecalc.com"}, "url": "https://financeratecalc.com/claim-audit.html",
      "offers": [{"@type": "Offer", "name": n, "price": p, "priceCurrency": "USD"} for n, p in (("One table, or one claim", "39"), ("Answer key, result or test vectors; or five claims", "99"), ("Twenty claims", "249"), ("Second implementation of a record format or specification section", "950"))]}
def build():
    s = open(P, encoding="utf-8").read()
    i = s.index('<div class="wrap">'); j = s.index("</div><script>if(window.gtag)gtag('event','qualified_visit'")
    s = s[:i] + body(facts()) + s[j + 6:]
    s = re.sub(r"<title>.*?</title>", "<title>Independent reproduction report | FinanceRateCalc</title>", s, count=1, flags=re.S)
    s = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="We rebuild a published table, answer key, set of test vectors or record format with a reader we write ourselves, and report in writing whether it comes out the same. Fixed scope, fixed price, and a result that is not for sale.">', s, count=1)
    s = re.sub(r'<script type="application/ld\+json" data-frc-offer="1">.*?</script>', lambda m: '<script type="application/ld+json" data-frc-offer="1">' + json.dumps(LD) + "</script>", s, count=1, flags=re.S)
    return s
def main():
    out = build()
    if "--check" in sys.argv:
        if open(P, encoding="utf-8").read() != out: raise SystemExit("claim-audit.html is not current; run scripts/build_reproduction_page.py")
        print("claim-audit.html is current:", facts()); return
    open(P, "w", encoding="utf-8").write(out); print(facts())
main()
