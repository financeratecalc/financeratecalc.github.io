// Held-out challenges for the sentence checker, run without a person in the loop.
// A challenge is a folder fixtures/held-out/challenges/<name>/ with
//   sentences.json  the author's sentences and a commitment to each expected verdict (format: see README.md there)
//   reveal.json     added later by the author: salt, expected_status and receipt per case
// This script, on each change: runs the checker ONCE on a new sentences.json and writes run.json beside it with the commit
// it ran on (never overwritten); when reveal.json appears, recomputes every commitment and writes score.json; then
// rebuilds fixtures/held-out/scoreboard.json and blind-tests.html.   node scripts/blind_challenge.mjs [--check]
import fs from "node:fs"; import path from "node:path"; import crypto from "node:crypto"; import { execFileSync } from "node:child_process";
import { callTool } from "./worker_local.mjs";
const ROOT = path.dirname(path.dirname(new URL(import.meta.url).pathname)); const HO = path.join(ROOT, "fixtures/held-out"); const CH = path.join(HO, "challenges");
const SITE = "https://financeratecalc.com"; const check = process.argv.includes("--check");
const sha = b => crypto.createHash("sha256").update(b).digest("hex");
const git = a => { try { return execFileSync("git", a, { cwd: ROOT }).toString().trim(); } catch { return null; } };
const src = fs.readFileSync(path.join(ROOT, "worker/index.js"), "utf8"); const version = (src.match(/version: "(\d+\.\d+\.\d+)" \}/) || [])[1];
const rj = p => JSON.parse(fs.readFileSync(p, "utf8")); const wj = (p, o) => fs.writeFileSync(p, JSON.stringify(o, null, 1) + "\n");
const problems = []; const entries = [];
for (const name of fs.existsSync(CH) ? fs.readdirSync(CH).sort() : []) {
  const dir = path.join(CH, name); if (!fs.statSync(dir).isDirectory()) continue;
  const sp = path.join(dir, "sentences.json"); if (!fs.existsSync(sp)) continue;
  if (!/^[a-z0-9][a-z0-9-]{2,60}$/.test(name)) { problems.push(name + ": folder name must be lowercase letters, digits and hyphens"); continue; }
  let s; try { s = rj(sp); } catch (e) { problems.push(name + ": sentences.json is not valid JSON"); continue; }
  const cases = s.cases_detail || [];
  const bad = cases.length < 1 || cases.length > 60 || cases.some(c => !c.id || c.tool !== "check_claim_contract" || !c.input || typeof c.input.proposed_sentence !== "string" || c.input.proposed_sentence.length > 800 || !/^[0-9a-f]{64}$/.test(c.commitment_sha256 || "")) || new Set(cases.map(c => c.id)).size !== cases.length;
  if (bad) { problems.push(name + ": sentences.json needs 1 to 60 cases, each with a unique id, tool check_claim_contract, input.passport_id, input.proposed_sentence (800 characters at most) and a 64-hex commitment_sha256"); continue; }
  const rp = path.join(dir, "run.json"), vp = path.join(dir, "reveal.json"), cp = path.join(dir, "score.json");
  if (!fs.existsSync(rp)) {
    if (check) { problems.push(name + ": not yet run"); continue; }
    const results = [];
    for (const c of cases) { let r; try { r = await callTool(c.tool, c.input); } catch (e) { r = { verdict: "error", violations: [{ code: String(e.message).slice(0, 80), field: "call" }] }; }
      results.push({ id: c.id, verdict: r.verdict, receipt: !!r.rule_receipt, codes: (r.violations || []).map(v => v.code + ":" + v.field) }); }
    wj(rp, { what: "Raw output of the one run of the checker on this set, made by scripts/blind_challenge.mjs when the set arrived, before the expected verdicts were known here.", sentences_file_sha256: sha(fs.readFileSync(sp)), server_version: version, gate_commit: git(["rev-parse", "HEAD"]), run_utc: new Date().toISOString(), deterministic: "server code run locally, no network, no model; reproducible from the commit", results });
  }
  const run = rj(rp);
  if (sha(fs.readFileSync(sp)) !== run.sentences_file_sha256) problems.push(name + ": sentences.json changed after the run (the run is of the file whose sha256 is in run.json)");
  let score = fs.existsSync(cp) ? rj(cp) : null;
  if (fs.existsSync(vp) && !score && !check) {
    const rev = rj(vp); const com = Object.fromEntries(cases.map(c => [c.id, c.commitment_sha256])); const got = Object.fromEntries(run.results.map(r => [r.id, r]));
    const rows = (rev.cases || []).map(c => { const rc = c.receipt === true || c.receipt === "receipt" || c.expected_receipt === true; const pre = `${c.salt}|${c.id}|${c.expected_status}|${rc ? "receipt" : "no-receipt"}`; const g = got[c.id] || {};
      return { id: c.id, expected: c.expected_status + (rc ? "+receipt" : ""), got: g.verdict + (g.receipt ? "+receipt" : ""), codes: g.codes || [], commitment_ok: sha(pre) === com[c.id], match: g.verdict === c.expected_status && !!g.receipt === rc, author_reason: c.reason || null }; });
    score = { what: "Score of the one run against the author's revealed verdicts. A disagreement is not yet judged here: whether the checker or the author is right is written into the corrections log by a person.", cases: cases.length, revealed: rows.length, commitments_failing: rows.filter(r => !r.commitment_ok).length, matched: rows.filter(r => r.match && r.commitment_ok).length, server_version: run.server_version, gate_commit: run.gate_commit, results: rows };
    wj(cp, score);
  }
  entries.push({ date: (run.run_utc || "").slice(0, 10), author: s.author || name, written_by: "second party", sentences: cases.length, matched_first_run: score ? score.matched : null, server_version: run.server_version, gate_commit: run.gate_commit, what: s.what || "", awaiting_reveal: !score,
    files: { sentences: `challenges/${name}/sentences.json`, run: `challenges/${name}/run.json`, ...(fs.existsSync(vp) ? { reveal: `challenges/${name}/reveal.json` } : {}), ...(score ? { score: `challenges/${name}/score.json` } : {}) } });
}
const seed = rj(path.join(HO, "scoreboard-seed.json")).entries; const all = [...entries, ...seed].sort((a, b) => (b.date + (b.written_by === "second party" ? "1" : "0")).localeCompare(a.date + (a.written_by === "second party" ? "1" : "0")));
const second = all.filter(e => e.written_by === "second party" && e.matched_first_run != null); const tot = second.reduce((a, e) => a + e.sentences, 0), ok = second.reduce((a, e) => a + e.matched_first_run, 0);
const board = { what: "Every held-out test of the sentence checker, with the score of its first run. Scores after a set was used to fix the checker are not listed, because they are not blind.", second_party: { sets: second.length, sentences: tot, matched_first_run: ok }, entries: all, how_to_submit: SITE + "/blind-tests.html#submit" };
const esc = x => String(x).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const link = (f, l) => f ? `<a href="/fixtures/held-out/${f}">${l}</a>` : "";
const rowsHtml = all.map(e => `<tr><td data-l="Date">${e.date}</td><td data-l="Written by"><b>${esc(e.author)}</b><br><span class="meta">${e.written_by}</span></td><td data-l="First run">${e.matched_first_run == null ? "run published, awaiting the author's reveal" : `<b>${e.matched_first_run} of ${e.sentences}</b>`}<br><span class="meta">server ${esc(e.server_version)}, commit ${esc(String(e.gate_commit).slice(0, 9))}</span></td><td data-l="What"><span class="meta">${esc(e.what)}</span><br><span class="meta">${[link(e.files.sentences, "sentences"), link(e.files.run, "raw run"), link(e.files.reveal, "reveal"), link(e.files.score, "score")].filter(Boolean).join(" · ")}</span></td></tr>`).join("");
const title = `Blind tests of our sentence checker: ${ok} of ${tot} on sentences written by others | FinanceRateCalc`;
const desc = `Every held-out test of FinanceRateCalc's sentence checker with the score of its first run, including tests whose sentences and expected answers were written by someone else. Second-party sets so far: ${ok} of ${tot}. How to submit your own.`;
const page = `<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>${esc(title)}</title><meta name="description" content="${esc(desc)}"><link rel="canonical" href="${SITE}/blind-tests.html"><link rel="alternate" type="application/json" href="${SITE}/fixtures/held-out/scoreboard.json">
<script async src="https://www.googletagmanager.com/gtag/js?id=G-ND9P4F3PHT"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());gtag('config','G-ND9P4F3PHT');</script>
<style>:root{--bg:#08090c;--fg:#e8e4da;--mut:#a5a094;--line:#23262e;--gold:#C8A84B} body{background:var(--bg);color:var(--fg);font-family:system-ui,-apple-system,Segoe UI,sans-serif;margin:0;line-height:1.6}
.wrap{max-width:900px;margin:0 auto;padding:28px 16px 60px} h1{font-family:Georgia,serif;font-size:28px;line-height:1.2;margin:6px 0 12px} h2{font-family:Georgia,serif;font-size:19px;margin:30px 0 6px} a{color:var(--gold)}
.kicker{font-size:12px;color:var(--gold)} .meta{font-size:13px;color:var(--mut)} .box{border:1px solid var(--gold);border-radius:10px;padding:14px 16px;margin:18px 0;background:#0d0f14} .big{font-family:Georgia,serif;font-size:34px;line-height:1.1}
table{width:100%;border-collapse:collapse;font-size:14.5px} th,td{border-bottom:1px solid var(--line);padding:9px 8px;text-align:left;vertical-align:top} th{color:var(--mut);font-weight:500} code,pre{background:#14161c;border-radius:6px;font-size:12.5px} code{padding:1px 5px} pre{padding:12px;overflow-x:auto}
@media (max-width:640px){table,thead,tbody,tr,td{display:block;width:auto} thead{display:none} tr{border:1px solid var(--line);border-radius:8px;padding:8px 10px;margin:10px 0} td{border:0;padding:2px 0}}</style></head><body><div class="wrap">
<div class="kicker">FinanceRateCalc, how wrong is the checker</div>
<h1>Blind tests of the sentence checker</h1>
<p>The checker decides whether a sentence states an official figure correctly. A checker tested only on its author&rsquo;s own examples has not been tested. Below is every held-out test it has been given, with the score of the <b>first</b> run: the sentences and a commitment to each expected answer are published first, the checker runs once, and only then are the answers revealed.</p>
<div class="box"><div class="big">${ok} of ${tot}</div>on sentences written, and answers kept, by someone other than us (${second.length} set${second.length === 1 ? "" : "s"}). Every miss is listed in the <a href="/corrections.html">corrections log</a> with what was wrong. A set that has been used to fix the checker is not run again for a score: a later score on it would not be blind.</div>
<table><thead><tr><th>Date</th><th>Written by</th><th>First run</th><th>What it was</th></tr></thead><tbody>${rowsHtml}</tbody></table>
<h2 id="submit">Test it yourself</h2>
<p>Write sentences that quote any figure in the <a href="/rules/index.json">rule tables</a>, decide for each whether the checker should <code>pass</code> it, ask for a qualifier (<code>needs_qualifier</code>) or <code>block</code> it, and keep your answers. Send only the sentences and a commitment to each answer:</p>
<pre>commitment_sha256 = SHA-256 of the UTF-8 string
  "&lt;salt&gt;|&lt;id&gt;|&lt;expected_status&gt;|&lt;receipt or no-receipt&gt;"   (salt: 32 random hex characters per case)</pre>
<p>Open a pull request that adds one folder, <code>fixtures/held-out/challenges/&lt;your-name&gt;/sentences.json</code>, in the form of <a href="/fixtures/held-out/external-konrad-gruszka-sentences-2026-11-29.original.json">this file</a> (1 to 60 sentences). When it is merged the checker runs once, without a person in the loop, and <code>run.json</code> appears beside your file with the commit it ran on. Then add <code>reveal.json</code> (<a href="/fixtures/held-out/external-konrad-gruszka-reveal-2026-11-29.json">form</a>) the same way; every commitment is recomputed and <code>score.json</code> is written. If you would rather not use a pull request, send the file to press@financeratecalc.com. Format and rules: <a href="/fixtures/held-out/challenges/README.md">README</a>.</p>
<p class="meta">What a score here means: agreement between the checker and one author&rsquo;s reading of the tables, on that author&rsquo;s sentences, at one commit. Where they disagree, either may be wrong; a person judges each disagreement against the rule file and writes the finding into the corrections log. Scores of sets we wrote ourselves are blind only to our changing the answers afterwards, not to our own habits of phrasing, and are not counted in the headline figure.</p>
</div></body></html>`;
const bj = JSON.stringify(board, null, 1) + "\n"; const bp = path.join(HO, "scoreboard.json");
if (check) { const same = fs.existsSync(bp) && fs.readFileSync(bp, "utf8") === bj; if (problems.length || !same) { console.log("blind challenges: " + (problems.join("; ") || "scoreboard out of date")); process.exit(1); } console.log(`blind challenges: ${all.length} sets, second party ${ok} of ${tot}, up to date`); process.exit(0); }
fs.writeFileSync(bp, bj); fs.writeFileSync(path.join(ROOT, "blind-tests.html"), page);
try { execFileSync("python3", [path.join(ROOT, "scripts", "inject_site_nav.py")], { stdio: "ignore" }); } catch {}
for (const p of problems) console.log("PROBLEM " + p);
console.log(`${all.length} sets on the board; second party ${ok} of ${tot}`);
if (problems.length) process.exit(1);
