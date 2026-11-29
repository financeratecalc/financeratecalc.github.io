// Run a held-out set (fixtures/held-out/cases-*.json) through the server code of any checkout, with no network, and print
// the verdicts. With a revealed key, also check each commitment and compare.
//   node scripts/run_held_out.mjs [--root <checkout>] [--cases <file>] [--key <file>]
// To reproduce the blind run of 2026-11-29 on the server as it was before the fixes (1.57.1):
//   git worktree add /tmp/frc-blind 4e2b1094e && node scripts/run_held_out.mjs --root /tmp/frc-blind --key fixtures/held-out/key-2026-11-29.json
import fs from "node:fs"; import path from "node:path"; import crypto from "node:crypto"; import { pathToFileURL } from "node:url";
const arg = k => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : null; };
const here = path.dirname(path.dirname(new URL(import.meta.url).pathname));
const root = path.resolve(arg("--root") || here);
const cases = JSON.parse(fs.readFileSync(arg("--cases") || path.join(here, "fixtures/held-out/cases-2026-11-29.json"), "utf8"));
const key = arg("--key") ? Object.fromEntries(JSON.parse(fs.readFileSync(arg("--key"), "utf8")).key.map(x => [x.id, x])) : null;
const { callTool } = await import(pathToFileURL(path.join(root, "scripts/worker_local.mjs")).href);
const src = fs.readFileSync(path.join(root, "worker/index.js"), "utf8"); const ver = (src.match(/version: "(\d+\.\d+\.\d+)" \}/) || [])[1];
const rows = []; let match = 0, badCommit = 0;
for (const c of cases.cases_detail) {
  const r = await callTool(c.tool, c.input);
  const row = { id: c.id, verdict: r.verdict, receipt: !!r.rule_receipt, codes: (r.violations || []).map(v => v.code + ":" + v.field) };
  if (key) { const k = key[c.id]; const pre = `${k.salt}|${c.id}|${k.expected_status}|${k.expected_receipt ? "receipt" : "no-receipt"}`;
    row.commitment_ok = crypto.createHash("sha256").update(pre).digest("hex") === c.commitment_sha256; if (!row.commitment_ok) badCommit++;
    row.expected = k.expected_status + (k.expected_receipt ? "+receipt" : ""); row.match = r.verdict === k.expected_status && row.receipt === k.expected_receipt; if (row.match) match++; }
  rows.push(row);
}
const out = { server_version: ver, root, cases: rows.length, ...(key ? { matched: match, commitments_failing: badCommit } : {}), results: rows };
console.log(JSON.stringify(out, null, 1));
