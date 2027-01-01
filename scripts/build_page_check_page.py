#!/usr/bin/env python3
"""check-my-page.html: a reader enters a public page's address; the worker fetches it (/page-fetch) and the reader's
browser looks for the official amounts in extension/table.js with the extension's own rules. judge(), blockText() and
the amount patterns are copied from extension/content.js at build time. Definition: provenance/page-check/DEFINITION.md

    python3 scripts/build_page_check_page.py [--check]
"""
import html, json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(R, "check-my-page.html")
WORKER = "https://frc-mcp.ziyetis.workers.dev"


def cut(src, start, end):
    i = src.index(start); j = src.index(end, i); return src[i:j].rstrip()


def page():
    src = open(os.path.join(R, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", """.small{font-size:13px;color:#a5a094}
form.pc{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0}form.pc input{flex:1 1 280px;padding:10px;font-size:16px;border-radius:6px;border:1px solid #555;background:#1b1a17;color:inherit}
form.pc button{padding:10px 18px;font-size:16px;border-radius:6px;border:0;background:#c8a84b;color:#1b1a17;font-weight:600;cursor:pointer}
form.pc button:focus-visible,form.pc input:focus-visible{outline:2px solid #8fb4ff;outline-offset:2px}
.hit{border-left:4px solid #666;padding:8px 12px;margin:10px 0;background:rgba(255,255,255,.03)}
.hit.stale{border-color:#ff8a80}.hit.soon{border-color:#c8a84b}.hit.ok{border-color:#6fcf97}.hit.future{border-color:#8fb4ff}.hit.dated{border-color:#888}
.s{border-left:3px solid #444;padding:8px 12px;margin:10px 0;background:rgba(255,255,255,.03)}.s.ok{border-left-color:#5fb4a2}.s.warn{border-left-color:#e8c25a}.s.bad{border-left-color:#e8845a}.s p{margin:0 0 6px}
.tag{display:inline-block;font-size:11px;padding:2px 7px;border-radius:5px;margin:2px 6px 2px 0;border:1px solid #444;color:#a5a094}.tag.ok{color:#5fb4a2}.tag.warn{color:#e8c25a}.tag.bad{color:#e8845a}
.f{font-size:13.5px;color:#cfcbc0;margin:3px 0}.meta{font-size:13px;color:#a5a094}
.hit q{display:block;font-size:14px;color:#c9c4b6;margin-top:4px}td,th{vertical-align:top;text-align:left;padding:6px 8px}</style>""")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    cs = open(os.path.join(R, "extension", "content.js"), encoding="utf-8").read()
    consts = "\n".join(l for l in cs.splitlines() if re.match(r"\s*const (DAY|today|BLOCK|CURRENT_WORD) =", l))
    ents = cut(cs, "  const ents = T.entries.map", "\n\n")
    judge = cut(cs, "  function judge(e, ctx) {", "\n  function blockText")
    block = cut(cs, "  function blockText(node) {", "\n  function skip")
    ca = open(os.path.join(R, "check-answer.html"), encoding="utf-8").read()
    ca_fns = cut(ca, "var RX={", "async function run(){")
    ca_loop = cut(ca, " var today=new Date().toISOString().slice(0,10), S=sentences(text)", " var verdict=")
    t = json.loads(re.search(r"self\.FRC_TABLE = (\{.*\});", open(os.path.join(R, "extension", "table.js"), encoding="utf-8").read(), re.S).group(1))
    n = len(t["entries"])
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Check my page: are the official amounts on it still in force? | FinanceRateCalc</title>
<meta name="description" content="Enter the address of a page you publish. Every US official amount on it that we track (401(k) limit, standard deduction, Social Security, loan limits, state minimum wages) is marked in force or out of date, with the agency source.">
<link rel="canonical" href="https://financeratecalc.com/check-my-page.html">
{style}</head><body>{nav}
<div class="wrap">
<h1>Check my page</h1>
<p>Enter the address of a page you publish, or one you rely on. We read it once and mark every official US amount on it that we track &mdash; {n} amounts, such as the 401(k) limit, the standard deduction, the Social Security wage base, FHA and conforming loan limits and state minimum wages &mdash; as in force on today&rsquo;s date or out of date, with the agency document. On 1 January 2027 many of these amounts change on the same day.</p>
<p>If the page cites FinanceRateCalc or uses one of our figures (such as the 2025 FHA denial rate), each such paragraph is also checked against our published figure: is it our current value, does it keep the year and the &ldquo;FHA&rdquo; it needs, and does the sentence ask the number to say something it cannot, such as one applicant&rsquo;s odds.</p>
<form class="pc" id="pc-form"><label for="pc-url" class="small" style="flex-basis:100%">Page address</label>
<input id="pc-url" type="url" required placeholder="https://www.example.com/401k-limits" autocomplete="url">
<button type="submit">Check this page</button></form>
<div id="pc-status" role="status" aria-live="polite"></div>
<div id="pc-out"></div>
<h2>What is checked, and what is not</h2>
<p>Only the amounts in our table, and only where a word about the subject (for example &ldquo;401(k)&rdquo; or &ldquo;standard deduction&rdquo;) is in the same paragraph or table row, so 24,500 square feet is left alone.<!-- rulecheck:ignore: the example of a number that is not an amount --> An amount labelled with its own past year (&ldquo;the 2025 limit was&rdquo;) is reported as an old year&rsquo;s amount, not as an error. A page with no finding is not certified correct: other numbers and sentences on it are not looked at. These are the same rules as the <a href="figure-check.html">FRC Figure Check</a> browser extension, and for our own figures the same rules as <a href="check-answer.html">Check an answer</a>; the definition is <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/page-check/DEFINITION.md">published</a>.</p>
<h2 id="privacy">Privacy</h2>
<p>The address you enter is sent to our server, which fetches that one page and sends its text back to your browser; the checking happens in your browser. We do not store the address or the page, and keep only a daily count of how many pages were fetched. Pages behind a sign-in, pages over 2&nbsp;MB and pages that are drawn entirely by script after loading cannot be read; you will be told so. See <a href="privacy.html">privacy</a>.</p>
<p class="small">Free, no account. No ads, no affiliates, no lead generation.</p>
</div>
<script src="extension/table.js"></script>
<script>
(() => {{
  "use strict";
  const T = self.FRC_TABLE; if (!T) return;
{consts}
// --- copied from extension/content.js at build time ---
{ents}
{judge}
{block}
// --- end of copied code ---
// --- copied from check-answer.html at build time ---
  var VERIFY = "{WORKER}/verify?r=", IX = null;
  {ca_fns}
// --- end of copied code ---
  async function analyze(text) {{
{ca_loop}
    return {{ html: html, c: c, n: S.length }};
  }}
  // paragraphs that cite FinanceRateCalc, carry a receipt, or hold one of our figures (with its subject) or a value we corrected
  function ourBlocks(doc) {{
    const out = [], seen = new Set();
    doc.querySelectorAll("p,li,td,th,h1,h2,h3,h4,blockquote,figcaption,dd").forEach((el) => {{
      if (el.querySelector("p,li,td")) return;
      const t = (el.textContent || "").replace(/\\s+/g, " ").trim(); if (t.length < 15 || seen.has(t)) return;
      const linked = [...el.querySelectorAll("a[href]")].some((a) => /financeratecalc\\.com/i.test(a.getAttribute("href")));
      let ours = linked || /financeratecalc|\u27e6?FRC:/i.test(t);
      if (!ours) for (const sn of sentences(t)) {{ RX.num.lastIndex = 0; let m; const sr = sn.replace(RX.receipt, " ");
        while ((m = RX.num.exec(sr))) {{ const n = normNum(m[0]); if (n && (matchFigure(n, sr) || staleHit(n))) {{ ours = true; break; }} }} if (ours) break; }}
      if (ours) {{ seen.add(t); out.push(t); }}
    }});
    return out;
  }}
  window.FRC_OUR_BLOCKS = async (doc) => {{ if (!IX) IX = await (await fetch("/assets/check-index.json")).json(); return ourBlocks(doc); }};
  window.FRC_ANALYZE = analyze;
  const E = (s) => String(s).replace(/[&<>"]/g, (c) => ({{"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}})[c]);
  const ORDER = {{ stale: 0, soon: 1, future: 2, dated: 3, ok: 4 }};
  function check(doc) {{
    doc.querySelectorAll("script,style,noscript,template,svg,textarea,select,code,pre").forEach((n) => n.remove());
    const out = [], seen = new Set();
    const w = doc.createTreeWalker(doc.body || doc.documentElement, 4);
    let tn;
    while ((tn = w.nextNode())) {{
      const text = tn.nodeValue;
      if (!text || text.length < 4 || !/\\d{{4}}/.test(text.replace(/[,_]/g, ""))) continue;
      const bt = blockText(tn).replace(/\\s+/g, " ");
      for (const e of ents) {{
        e.rx.lastIndex = 0; let m;
        while ((m = e.rx.exec(text))) {{
          const at = bt.indexOf(m[0]);
          const ctx = at >= 0 ? bt.slice(Math.max(0, at - 160), at + m[0].length + 160) : bt.slice(0, 400);
          const j = judge(e, ctx); if (!j) continue;
          const key = e.meaning + "|" + ctx; if (seen.has(key)) continue; seen.add(key);
          out.push({{ amount: m[0].trim(), j, src: e.source, ctx: (at > 160 ? "\\u2026" : "") + ctx.trim() + "\\u2026" }});
        }}
      }}
    }}
    return out.sort((a, b) => ORDER[a.j.cls] - ORDER[b.j.cls]);
  }}
  window.FRC_PAGE_CHECK = check;
  const form = document.getElementById("pc-form"), st = document.getElementById("pc-status"), box = document.getElementById("pc-out");
  form.addEventListener("submit", async (ev) => {{
    ev.preventDefault(); box.innerHTML = ""; st.textContent = "Reading the page\\u2026";
    const url = document.getElementById("pc-url").value.trim();
    let r;
    try {{ r = await (await fetch("{WORKER}/page-fetch?url=" + encodeURIComponent(url))).json(); }}
    catch {{ st.textContent = "Our server could not be reached. Try again in a minute."; return; }}
    if (!r.ok) {{ st.textContent = r.error || "The page could not be read."; return; }}
    const doc = new DOMParser().parseFromString(r.html, "text/html");
    const links = [...doc.querySelectorAll("a[href]")].map((a) => a.getAttribute("href")).filter((h) => /financeratecalc\\.com/i.test(h));
    let ours = [], an = null;
    try {{ ours = await window.FRC_OUR_BLOCKS(doc.cloneNode(true)); if (ours.length) an = await analyze(ours.join("\\n")); }} catch {{ ours = []; }}
    const ourHtml = (links.length || an) ? `<h2>FinanceRateCalc on this page</h2><p class="small">${{links.length ? `The page links to FinanceRateCalc ${{links.length}} time${{links.length > 1 ? "s" : ""}}: ${{[...new Set(links)].map((h) => E(h)).join(", ")}}.` : "The page does not link to FinanceRateCalc."}}</p>` +
      (an ? `<p>${{an.c.stale || an.c.flags ? `Our figures are made to carry more than they can in ${{an.c.stale + an.c.flags}} place${{an.c.stale + an.c.flags === 1 ? "" : "s"}}.` : an.c.verified ? "Every figure of ours found here is current and stays inside what it measures." : "No figure of ours could be matched in these paragraphs."}}</p>` + an.html
          : `<p class="small">No sentence on the page quotes one of our figures; the link is a citation only.</p>`) : "";
    const words = ((doc.body && doc.body.textContent) || "").trim().split(/\\s+/).length;
    const hits = check(doc);
    const cnt = (c) => hits.filter((h) => h.j.cls === c).length;
    box.innerHTML = ourHtml;
    if (!hits.length) {{
      st.textContent = (ourHtml ? "Official amounts: " : "") + words < 150 ? "Very little text came back from this page (it may be drawn by script after loading, or need a sign-in), so it could not be checked properly."
        : "None of the amounts we track were found on this page. That does not mean the page is correct; only those amounts are looked at.";
      return;
    }}
    st.textContent = `${{hits.length}} amount${{hits.length > 1 ? "s" : ""}} found: ${{cnt("stale")}} out of date, ${{cnt("soon")}} changing within 45 days, ${{cnt("ok")}} in force, ${{cnt("future")}} not yet in force, ${{cnt("dated")}} labelled with an old year.` + (r.truncated ? " Only the first 2 MB of the page was read." : "");
    box.innerHTML = (ourHtml ? "<h2>Official amounts</h2>" : "") + hits.map((h) => `<div class="hit ${{h.j.cls}}"><strong>${{E(h.amount)}} &mdash; ${{E(h.j.head)}}</strong><br>${{E(h.j.text)}} <a href="${{E(h.src)}}" rel="noopener">Agency source</a><q>${{E(h.ctx)}}</q></div>`).join("") + ourHtml;
  }});
}})();
</script>
</body></html>
"""


if __name__ == "__main__":
    p = page()
    if "--check" in sys.argv:
        cur = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        if cur != p: print("check-my-page.html is out of date: run scripts/build_page_check_page.py"); sys.exit(1)
        print("check-my-page.html up to date"); sys.exit(0)
    open(OUT, "w", encoding="utf-8").write(p); print("wrote", OUT)
