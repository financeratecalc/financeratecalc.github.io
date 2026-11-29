// False-alarm check for the advice pattern that blocks in every rule table (gate 1.57.2/1.57.3): the pattern alone, run over
// every sentence of this site, its rule files, fixtures and claim documents that speaks about a rule value, and over neutral
// sentences written to sit next to it. A hit outside the advice test cases and the corrections log fails the check.
//   node scripts/check_rule_advice_false_positives.mjs
import fs from "node:fs"; import path from "node:path";
const R = new URL("..", import.meta.url).pathname.replace(/\/$/, "");
const src = fs.readFileSync(R + "/worker/index.js", "utf8");
const line = src.split("\n").find(l => l.includes('v.code === "INDIVIDUAL_PREDICTION_PROHIBITED") && (/'));
const lits = [...line.matchAll(/\/((?:\\\/|[^\/])+)\/i\.test\(t\)/g)].map(m => new RegExp(m[1], "i"));
const hit = s => lits.some(r => r.test(s));
// corpus 1: every sentence on the site, in rule files, fixtures and claim documents that speaks about a rule value
const KW = /loan limit|conforming|\bMIP\b|mortgage insurance premium|funding fee|IRRRL|HOEPA|qualified mortgage|points and fees|catch-?up|401\s?\(k\)|403\s?\(b\)|\bIRA\b|SIMPLE plan|elective deferral|Desktop Underwriter|\bDU\b|credit score/i;
const files = []; const walk = d => { for (const f of fs.readdirSync(d)) { if (f.startsWith(".") || f === "node_modules") continue; const p = path.join(d, f); const st = fs.statSync(p); if (st.isDirectory()) walk(p); else if (/\.(html|json|md|txt)$/.test(f) && st.size < 3e6) files.push(p); } };
walk(R);
const seen = new Set(); let n = 0; const hits = [];
for (const f of files) { let t = fs.readFileSync(f, "utf8"); if (/^\s*[{\[]/.test(t) && !f.includes("/rules/") && !f.includes("fixtures") && !f.includes("/claims/")) continue;
  t = t.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>/g, " ").replace(/<[^>]+>/g, " ").replace(/&[a-z]+;/g, " ").replace(/\\"/g, '"');
  for (const s of t.split(/(?<=[.!?])\s+|\n+|"\s*,\s*"/)) { const x = s.trim(); if (x.length < 25 || x.length > 600 || !KW.test(x) || seen.has(x)) continue; seen.add(x); n++; if (hit(x)) hits.push([path.relative(R, f), x.slice(0, 220)]); } }
// corpus 2: neutral sentences written to sit near the pattern
const tricky = [
 "For 2027, participants may contribute up to $25,500 to a 401(k) plan.", "For 2027, employees can defer up to $25,500 under a 403(b) plan.",
 "For 2027, an employee aged 60 to 63 may make catch-up contributions of up to $11,750.", "Borrowers who refinance now through an IRRRL pay a funding fee of 0.5%.",
 "Veterans who buy today with less than 5% down pay a 2.15% funding fee on first use.", "The 401(k) is the best-known plan in the table.", "The IRS says employers should withhold the correct amount.",
 "Lenders should report the loan amount on the HMDA record.", "The right to rescind applies to some refinances.", "The table does not say which plan is better for any person.",
 "Whether you should contribute depends on your plan; this table only states the limit.", "A better option for readers is to check the IRS notice itself.",
 "For 2026, the QM points-and-fees cap for loans of $137,958 or more is 3% of the total loan amount.", "So refinance volume rose when rates fell, the report says.",
 "The 2026 FHA floor applies to most counties; the ceiling applies to high-cost areas.", "In 2026, the conforming limit is the best guide to which loans Fannie Mae can buy."];
const th = tricky.filter(hit);
console.log(JSON.stringify({ site_sentences_checked: n, site_hits: hits.length, tricky_checked: tricky.length, tricky_hits: th }, null, 1));
for (const h of hits) console.log(" -", h[0], "|", h[1]);
const allowed = f => f.startsWith("fixtures/") || f === "corrections.html";
const allowedTricky = ["A better option for readers is to check the IRS notice itself."]; // this one is advice to the reader
const bad = hits.filter(h => !allowed(h[0])).length + th.filter(x => !allowedTricky.includes(x)).length;
fs.writeFileSync(R + "/eval/rule-advice-false-positives.json", JSON.stringify({ checked: "2026-11-29", pattern_from: "worker/index.js (rule mode, advice in every table)", site_sentences_checked: n, hits: hits.map(h => ({ file: h[0], sentence: h[1], expected: allowed(h[0]) })), neutral_written: tricky.length, neutral_hits: th, unexpected: bad }, null, 1) + "\n");
if (bad) { console.log("FAIL: " + bad + " unexpected hit(s)"); process.exit(1); }
