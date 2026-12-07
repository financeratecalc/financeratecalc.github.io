// january-2027.html + data/january-2027.json: the official US figures that change on 1 January 2027, one sentence each.
// Every sentence is sent through the site's own checker (real server code, no network) and is printed only if it passes
// and earns a rule receipt; a sentence that does not pass stops the build. Prior-year values are printed only where the
// rule file itself carries them.   node scripts/build_january_changes.mjs [--check]
import fs from "node:fs"; import path from "node:path"; import { execFileSync } from "node:child_process";
import { callTool } from "./worker_local.mjs";
const ROOT = path.dirname(path.dirname(new URL(import.meta.url).pathname)); const SITE = "https://financeratecalc.com";
const R = { ret: "irs-retirement-plan-limits-2027", tax: "irs-inflation-adjustments-2027", ssa: "ssa-cola-and-wage-base-2027", cms: "cms-medicare-premiums-deductibles-2027", fhfa: "fhfa-conforming-loan-limits-2027" };
const rule = Object.fromEntries(Object.entries(R).map(([k, f]) => [k, JSON.parse(fs.readFileSync(path.join(ROOT, "rules", f + ".json"), "utf8"))]));
// group, question a reader asks, the sentence, the rule, the prior value (must appear in that rule file)
const rows = [
  ["Retirement plans", "What is the 401(k) contribution limit for 2027?", "For 2027, the 401(k) elective deferral limit is $25,500.", "ret", "$24,500"],
  ["Retirement plans", "What is the 401(k) catch-up contribution for 2027?", "For 2027, the catch-up contribution for 401(k) participants aged 50 and over is $8,500.", "ret", "$8,000"],
  ["Retirement plans", "What is the 401(k) catch-up for ages 60 to 63 in 2027?", "For 2027, the higher catch-up contribution for 401(k) participants aged 60 to 63 is $11,750.", "ret", null],
  ["Retirement plans", "What is the IRA contribution limit for 2027?", "For 2027, the IRA contribution limit is $7,500.", "ret", "unchanged"],
  ["Retirement plans", "What is the SIMPLE IRA contribution limit for 2027?", "For 2027, the deferral limit for most SIMPLE plans is $17,500.", "ret", "$17,000"],
  ["Income tax", "What is the standard deduction for 2027 for a married couple filing jointly?", "For tax year 2027, the standard deduction for married couples filing jointly is $33,200.", "tax", "$32,200"],
  ["Income tax", "What is the standard deduction for 2027 for a single filer?", "For tax year 2027, the standard deduction for single taxpayers is $16,600.", "tax", null],
  ["Income tax", "What is the standard deduction for 2027 for a head of household?", "For tax year 2027, the standard deduction for heads of household is $24,925.", "tax", null],
  ["Income tax", "What is the annual gift tax exclusion for 2027?", "For 2027, the annual exclusion for gifts is $20,000.", "tax", "$19,000"],
  ["Income tax", "What is the health FSA limit for 2027?", "For 2027, the limit on employee contributions to a health flexible spending arrangement is $3,500.", "tax", "$3,400"],
  ["Social Security", "What is the Social Security COLA for 2027?", "Social Security benefits rise by a 3.6% cost-of-living adjustment in 2027.", "ssa", null],
  ["Social Security", "What is the Social Security wage base for 2027?", "For 2027, the Social Security taxable maximum is $192,300.", "ssa", "$184,500"],
  ["Social Security", "What is the Social Security earnings limit for 2027?", "In 2027, the earnings test exempt amount for beneficiaries under full retirement age is $25,560.", "ssa", "$24,480"],
  ["Social Security", "What is the earnings limit in the year you reach full retirement age, for 2027?", "In 2027, the earnings limit in the year a beneficiary reaches full retirement age is $67,920.", "ssa", "$65,160"],
  ["Medicare", "What is the Medicare Part B premium for 2027?", "For 2027, the standard monthly Medicare Part B premium is $209.40.", "cms", "$202.90"],
  ["Medicare", "What is the Medicare Part B deductible for 2027?", "In 2027, the annual Medicare Part B deductible is $292.", "cms", "$283"],
  ["Medicare", "What is the Medicare Part A hospital deductible for 2027?", "In 2027, the Medicare Part A inpatient hospital deductible is $1,776.", "cms", "$1,736"],
  ["Mortgage limits", "What is the conforming loan limit for 2027?", "The 2027 baseline conforming loan limit for a one-unit property is $855,400.", "fhfa", "$832,750"],
  ["Mortgage limits", "What is the high-cost conforming loan limit for 2027?", "In 2027, the one-unit conforming loan limit ceiling in high-cost areas is $1,283,100.", "fhfa", "$1,249,125"],
];
const WY = JSON.parse(fs.readFileSync(path.join(ROOT, "data", "wrong-year-cost.json"), "utf8"));
const EXP = JSON.parse(fs.readFileSync(path.join(ROOT, "rules", "expiring.json"), "utf8"));
const out = [];
for (const [group, q, s, k, prior] of rows) {
  const r = rule[k]; const id = r.rule_id;
  const res = await callTool("check_claim_contract", { passport_id: id, proposed_sentence: s });
  if (res.verdict !== "pass" || !res.rule_receipt) { console.error("NOT PRINTED (checker: " + res.verdict + " " + (res.violations || []).map(v => v.code).join(",") + "): " + s); process.exit(1); }
  if (prior && prior !== "unchanged" && !JSON.stringify(r).includes(prior.replace("$", ""))) { console.error("prior value " + prior + " is not in " + R[k]); process.exit(1); }
  if (prior === "unchanged" && !/unchanged/i.test(r.notes || "")) { console.error("'unchanged' not stated in " + R[k]); process.exit(1); }
  out.push({ group, question: q, sentence: s, value_2026: prior, rule_id: id, rule_url: `${SITE}/rules/${R[k]}.json`, rule_sha256: r.sha256, source: r.issuer_of_rule, source_url: r.source_url, receipt: res.rule_receipt, verify_url: res.verify_url });
}
const pending = [["FHA forward loan limits for 2027", "HUD, expected about 10 December 2026", "The 2026 limits stay in force until 31 December 2026."], ["HOEPA and qualified-mortgage thresholds for 2027", "CFPB, expected about 15 December 2026", "The 2026 thresholds stay in force until 31 December 2026."]];
const data = { what: "Official US figures that change on 1 January 2027, one checked sentence each, from FinanceRateCalc's dated rule files.", generated_from: "rules/index.json; each sentence passed check_claim_contract and carries the rule receipt it earned", effective: "2027-01-01", rows: out, not_yet_published: pending.map(p => ({ item: p[0], issuer: p[1], until_then: p[2] })), license: "CC BY 4.0", not_advice: "These are published limits and amounts. What applies to any one person depends on their own circumstances; this is not tax, legal, medical or financial advice." };
const esc = s => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const short = x => x.source.split(",")[0].replace("Internal Revenue Service", "IRS").replace("Social Security Administration", "SSA").replace("Centers for Medicare & Medicaid Services", "CMS").replace("Federal Housing Finance Agency", "FHFA");
const groups = [...new Set(out.map(x => x.group))];
const table = groups.map(g => `<h2 id="${g.toLowerCase().replace(/[^a-z]+/g, "-")}">${esc(g)}</h2><table><thead><tr><th>2027</th><th>2026</th><th>Source and receipt</th></tr></thead><tbody>` + out.filter(x => x.group === g).map(x =>
  `<tr><td data-l="2027"><b>${esc(x.sentence)}</b> <span class="meta">(${esc(short(x))})</span><br><button type="button" class="copy" data-t="${esc(x.sentence + " " + x.receipt)}">Copy with receipt</button></td><td data-l="2026">${x.value_2026 === "unchanged" ? "unchanged" : x.value_2026 ? esc(x.value_2026) : "<span class='meta'>not printed in our source</span>"}</td><td data-l="Source"><span class="meta">${esc(x.source)}<br><a href="${x.rule_url.replace(SITE, "")}">rule file</a> · <a href="${esc(x.verify_url)}" rel="nofollow">verify ${esc(x.receipt)}</a></span></td></tr>`).join("") + "</tbody></table>").join("\n");
// Title, description and opening sentence are built from the checked rows, not typed: the first words a reader, a search
// index or an assistant takes from this page carry the amount, the year and the issuer.
const row = re => { const r = out.filter(x => re.test(x.sentence)); if (r.length !== 1) throw new Error("opening line: expected one row for " + re + ", found " + r.length); return r[0]; };
const amt = x => { const m = x.sentence.match(/\$[\d,]+(?:\.\d{2})?|\d+(?:\.\d+)?%/); if (!m) throw new Error("opening line: no amount in: " + x.sentence); return m[0]; };
const R401 = row(/401\(k\) elective deferral limit/), RIRA = row(/IRA contribution limit/), RSTD = row(/standard deduction for married couples filing jointly/), RGIFT = row(/annual exclusion for gifts/),
  RCOLA = row(/cost-of-living adjustment/), RWB = row(/Social Security taxable maximum/), RPB = row(/standard monthly Medicare Part B premium/), RCLL = row(/baseline conforming loan limit/);
const was = x => x.value_2026 && x.value_2026 !== "unchanged" ? ` (was ${x.value_2026})` : x.value_2026 === "unchanged" ? " (unchanged)" : "";
const title = `What Changes on 1 January 2027: 401(k) ${amt(R401)}, Social Security Wage Base ${amt(RWB)}, Part B ${amt(RPB)} | FinanceRateCalc`;
const desc = `Official 2027 figures with sources: 401(k) limit ${amt(R401)}${was(R401)}, IRA ${amt(RIRA)}${was(RIRA)}, standard deduction ${amt(RSTD)} joint, gift exclusion ${amt(RGIFT)}, Social Security COLA ${amt(RCOLA)} and wage base ${amt(RWB)}, Medicare Part B ${amt(RPB)}, conforming loan limit ${amt(RCLL)}.`;
const lede = `From 1 January 2027: the 401(k) elective deferral limit is ${amt(R401)}${was(R401)}, source ${short(R401)}; the Social Security taxable maximum is ${amt(RWB)}${was(RWB)}, source ${short(RWB)}; the standard Medicare Part B premium is ${amt(RPB)} a month${was(RPB)}, source ${short(RPB)}; the baseline conforming loan limit is ${amt(RCLL)}${was(RCLL)}, source ${short(RCLL)}.`;
const ld = [{ "@context": "https://schema.org", "@type": "FAQPage", mainEntity: out.map(x => ({ "@type": "Question", name: x.question, acceptedAnswer: { "@type": "Answer", text: x.sentence + " Source: " + x.source + "." } })) },
  { "@context": "https://schema.org", "@type": "Dataset", name: "Official US figures that change on 1 January 2027", description: data.what, url: SITE + "/january-2027.html", license: "https://creativecommons.org/licenses/by/4.0/", creator: { "@type": "Organization", name: "FinanceRateCalc", url: SITE }, distribution: [{ "@type": "DataDownload", encodingFormat: "application/json", contentUrl: SITE + "/data/january-2027.json" }], temporalCoverage: "2027-01-01/2027-12-31" }];
const page = `<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>${esc(title)}</title>
<meta name="description" content="${esc(desc)}">
<link rel="canonical" href="${SITE}/january-2027.html"><link rel="alternate" type="application/json" href="${SITE}/data/january-2027.json">
<meta property="og:title" content="${esc(title)}"><meta property="og:description" content="${esc(desc)}"><meta property="og:type" content="article"><meta property="og:url" content="${SITE}/january-2027.html">
<script async src="https://www.googletagmanager.com/gtag/js?id=G-ND9P4F3PHT"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());gtag('config','G-ND9P4F3PHT');</script>
<script type="application/ld+json">${JSON.stringify(ld)}</script>
<style>:root{--bg:#08090c;--fg:#e8e4da;--mut:#a5a094;--line:#23262e;--gold:#C8A84B} body{background:var(--bg);color:var(--fg);font-family:system-ui,-apple-system,Segoe UI,sans-serif;margin:0;line-height:1.6}
.wrap{max-width:900px;margin:0 auto;padding:28px 16px 60px} h1{font-family:Georgia,serif;font-size:28px;line-height:1.2;margin:6px 0 12px} h2{font-family:Georgia,serif;font-size:19px;margin:30px 0 6px} a{color:var(--gold)}
.kicker{font-size:12px;color:var(--gold)} .meta{font-size:13px;color:var(--mut)} .box{border:1px solid var(--gold);border-radius:10px;padding:14px 16px;margin:18px 0;background:#0d0f14}
table{width:100%;border-collapse:collapse;font-size:14.5px;table-layout:fixed} th:nth-child(1){width:42%} th:nth-child(2){width:14%} td{overflow-wrap:anywhere} th,td{border-bottom:1px solid var(--line);padding:9px 8px;text-align:left;vertical-align:top} th{color:var(--mut);font-weight:500} td:nth-child(2){white-space:nowrap}
.copy{margin-top:6px;background:none;border:1px solid var(--line);color:var(--mut);border-radius:6px;padding:3px 9px;font:inherit;font-size:12.5px;cursor:pointer} .copy:hover,.copy:focus-visible{border-color:var(--gold);color:var(--gold);outline:none} .copy.done{border-color:var(--gold);color:var(--gold)}
@media (max-width:640px){table{table-layout:auto} table,thead,tbody,tr,td{display:block;width:auto} thead{display:none} tr{border:1px solid var(--line);border-radius:8px;padding:8px 10px;margin:10px 0} td{border:0;padding:2px 0} td:nth-child(2):before{content:"2026: ";color:var(--mut)}}</style></head><body><div class="wrap">
<div class="kicker">FinanceRateCalc, official figures for 2027</div>
<h1>What changes on 1 January 2027</h1>
<p class="lede"><b>${esc(lede)}</b></p>
<p>On 1 January a set of official US figures changes at once: retirement plan limits, the standard deduction, Social Security and Medicare amounts, loan limits. Each was announced weeks earlier, and anything that still gives last year&rsquo;s value is wrong from that day. Below is each 2027 figure as one sentence, with the document it comes from.</p>
<div class="box">Copy a sentence with its receipt and the receipt travels with it: anyone can check it later, and it will say so when the figure changes. Every sentence on this page was put through <a href="/mcp-server.html">this site&rsquo;s checker</a> before it was printed, and carries the receipt it earned; follow a receipt to see it verified against the rule file. The same table as data: <a href="/data/january-2027.json">january-2027.json</a>. To check a sentence of your own, use <a href="/check-answer.html">Check an answer</a>.</div>
<p><b>The January reset.</b> We use this name for what happens at midnight: ${EXP.amounts_that_change} of the ${EXP.items} amounts in these tables stop being the current ones at the same moment, and a system that keeps answering with them gives a figure that was right the day before. Nothing announces it on the day; the answer still looks correct. The list of what stops being current, and what replaces each, is published ahead of the day as data: <a href="/rules/expiring.json">expiring.json</a>. The same idea for other countries, as dates and official sources only, is started in <a href="/rules/world-change-calendar.json">world-change-calendar.json</a>.</p>
${table}
<h2 id="not-yet-published">Not yet published</h2>
<table><tbody>${pending.map(p => `<tr><td><b>${esc(p[0])}</b></td><td>${esc(p[1])}</td><td><span class="meta">${esc(p[2])}</span></td></tr>`).join("")}</tbody></table>
<p class="meta">Dates above are when the issuer published last year; they are expected, not promised. See the <a href="/rule-calendar.html">rule calendar</a>.</p>
<h2 id="wrong-year">What using the wrong year&rsquo;s figure does</h2>
<p>${esc(WY.note)} The amounts are computed from the tables above. Where a rule is quoted it is the agency&rsquo;s own page, linked, not a figure of ours.</p>
<div style="overflow-x:auto"><table><thead><tr><th>Figure</th><th>Which mistake</th><th>What follows</th><th>The agency&rsquo;s rule</th></tr></thead><tbody>${WY.rows.map(r => `<tr><td>${esc(r.item)}</td><td>${esc(r.direction)}, ${esc(r.when)}</td><td>${esc(r.what_follows)}</td><td>${r.rule_source ? `${esc(r.rule_as_the_agency_states_it)} <a href="${r.rule_source.url}">${esc(r.rule_source.agency)}</a>, read ${r.rule_source.read_on}` : "&ndash;"}</td></tr>`).join("")}</tbody></table></div>
<p class="small">${esc(WY.not_claimed)} Data: <a href="/data/wrong-year-cost.json">wrong-year-cost.json</a>; the cases we did find: <a href="/eval/consequence-record.json">consequence-record.json</a>.</p>
<h2 id="limits">What this page does not tell you</h2>
<p>These are published limits and amounts. What any one person may contribute, deduct, receive or pay depends on their plan, income, filing status and record, and on rules this page does not transcribe (income phase-outs, the additional standard deduction, income-related Medicare amounts, county loan limits). It is not tax, legal, medical or financial advice. Where the 2026 column says &ldquo;not printed in our source&rdquo;, the issuer&rsquo;s announcement did not state last year&rsquo;s value and we do not supply it from elsewhere. If a figure here is wrong, <a href="/corrections.html">tell us</a>; corrections are logged in public.</p>
<script>document.addEventListener("click",function(e){var b=e.target.closest(".copy");if(!b)return;var t=b.getAttribute("data-t");function ok(){b.textContent="Copied";b.classList.add("done");setTimeout(function(){b.textContent="Copy with receipt";b.classList.remove("done")},1800)}if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(ok,function(){b.textContent="Copy failed: select the sentence instead"})}else{var a=document.createElement("textarea");a.value=t;document.body.appendChild(a);a.select();try{document.execCommand("copy");ok()}catch(x){b.textContent="Copy failed: select the sentence instead"}a.remove()}});</script>
</div></body></html>`;
const pj = path.join(ROOT, "data", "january-2027.json"), ph = path.join(ROOT, "january-2027.html");
const j = JSON.stringify(data, null, 1) + "\n";
if (process.argv.includes("--check")) { const same = fs.existsSync(pj) && fs.readFileSync(pj, "utf8") === j; console.log(same ? "january-2027: up to date, " + out.length + " sentences pass" : "january-2027: OUT OF DATE"); process.exit(same ? 0 : 1); }
fs.writeFileSync(pj, j); fs.writeFileSync(ph, page);
try { execFileSync("python3", [path.join(ROOT, "scripts", "inject_site_nav.py")], { stdio: "ignore" }); } catch {}
console.log(out.length + " sentences printed, each with a receipt");
