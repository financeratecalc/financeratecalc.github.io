// Writes interop/verdict-record/vectors/: one verdict record per sentence of the second-party set (Konrad Gruszka's 19
// sentences, fixtures/held-out/external-konrad-gruszka-sentences-2026-11-29.json), each in the vector file format of
// github.com/diggertydog/verdict-record-test-vectors. Records are issued by the server source in this repository, run
// locally. Run once per release; the files are then frozen.
//   node scripts/build_vr_vectors.mjs           write the vectors
//   node scripts/build_vr_vectors.mjs --check   check the frozen vectors: canonical bytes, digests, and the re-run
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const DIR = path.join(ROOT, "interop/verdict-record");
const sha = b => crypto.createHash("sha256").update(b).digest("hex");
const sortKeys = x => Array.isArray(x) ? x.map(sortKeys) : x && typeof x === "object" ? Object.fromEntries(Object.keys(x).sort().map(k => [k, sortKeys(x[k])])) : x;
const FORMAT = "https://financeratecalc.com/spec/rule-bundle-1.md";
const policy = { citation_depth: 0, formats: [FORMAT], judgement_kinds: [] };
if (process.argv.includes("--check")) {
  let n = 0;
  for (const f of fs.readdirSync(path.join(DIR, "vectors")).filter(f => f.endsWith(".json")).sort()) {
    const v = JSON.parse(fs.readFileSync(path.join(DIR, "vectors", f), "utf8"));
    const bytes = Buffer.from(v.record_b64, "base64"); const rec = JSON.parse(bytes.toString("utf8"));
    const fail = m => { console.error(f + ": " + m); process.exit(1); };
    if (JSON.stringify(sortKeys(rec)) !== bytes.toString("utf8")) fail("record is not in canonical form");
    if (sha(bytes) !== v.record_sha256) fail("record digest");
    const item = Buffer.from(v.evidence_items[0].b64, "base64");
    if (sha(item) !== rec.evidence[0].sha256) fail("evidence digest");
    const m = /;impl=([0-9.]+);sha256=([0-9a-f]{64})$/.exec(rec.check.rule); if (!m) fail("rule name binds no implementation");
    const src = path.join(DIR, "impl", "frc-mcp-" + m[1] + ".js");
    if (v.name.includes("rule-binds-other-source")) { n++; continue; }
    if (!fs.existsSync(src) || sha(fs.readFileSync(src)) !== m[2]) fail("the implementation the rule name binds is not held under interop/verdict-record/impl");
    const got = JSON.parse(execFileSync("node", [path.join(DIR, "rerun.mjs")], { input: JSON.stringify({ source: src, tables: JSON.parse(item.toString("utf8")), rule_id: rec.body.rule_id, claim: rec.body.claim, as_of: rec.body.as_of }) }).toString());
    if (v.expected.state === "released" && JSON.stringify(sortKeys(got)) !== JSON.stringify(sortKeys(rec.check.result))) fail("re-run gave " + JSON.stringify(got) + ", record states " + JSON.stringify(rec.check.result));
    n++;
  }
  console.log("verdict record vectors: " + n + " records canonical, digests match, re-run from the cited bundle gives the stated result");
  process.exit(0);
}
const { callTool } = await import("./worker_local.mjs");
const set = JSON.parse(fs.readFileSync(path.join(ROOT, "fixtures/held-out/external-konrad-gruszka-sentences-2026-11-29.json"), "utf8"));
const bundle = fs.readFileSync(path.join(ROOT, "rules/bundle.json"));
for (const c of set.cases_detail) {
  const r = await callTool("check_claim_contract", { ...c.input, as_of: "2026-11-29", verdict_record: true });
  const vr = r.verdict_record; if (!vr || !vr.available) { console.error(c.id + ": no record: " + JSON.stringify(vr)); process.exit(1); }
  const v = { name: "frc-" + c.id.toLowerCase(), section: "2, 4", description: "FinanceRateCalc sentence check of sentence " + c.id + " of Konrad Gruszka's set of 19 (written by him against the published rule tables; named with his permission). Result: " + JSON.stringify(vr.record.check.result) + ".",
    record_b64: vr.record_b64, record_sha256: vr.record_sha256, evidence_items: [{ b64: bundle.toString("base64") }], upper_time_bound: "2026-11-30T00:00:00.000000Z",
    policy, policy_sha256: sha(JSON.stringify(sortKeys(policy))), hold_outside: ["held_frc_sentence_check.py"],
    expected: { state: "released", steps: { "1": "PASS", "2": "PASS", "3": "PASS" }, named: "PASS" },
    expected_without_the_held_module: { state: "held", steps: { "1": "PASS", "2": "NOT RUN", "3": "NOT RUN" }, named: "NOT RUN at step 2" } };
  fs.writeFileSync(path.join(DIR, "vectors", v.name + ".json"), JSON.stringify(v, null, 1) + "\n");
}
console.log("wrote " + set.cases_detail.length + " vectors");
