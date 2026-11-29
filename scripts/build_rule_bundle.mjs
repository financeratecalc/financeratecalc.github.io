// Builds rules/bundle.json: the rule index and every rule file it names, in one file. The bundle is the evidence item a
// verdict record (draft-wright-verdict-record) cites for a sentence check, so that a re-run reads the same tables the
// check read. Format: spec/rule-bundle-1.md. Bytes: JSON with members sorted by name and no whitespace.
//   node scripts/build_rule_bundle.mjs          write the bundle
//   node scripts/build_rule_bundle.mjs --check  fail when the committed bundle differs from the rule files
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";
const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const sortKeys = x => Array.isArray(x) ? x.map(sortKeys) : x && typeof x === "object" ? Object.fromEntries(Object.keys(x).sort().map(k => [k, sortKeys(x[k])])) : x;
const index = JSON.parse(fs.readFileSync(path.join(ROOT, "rules/index.json"), "utf8"));
const files = {};
for (const r of index.rules) { const p = new URL(r.url).pathname; files[p] = JSON.parse(fs.readFileSync(path.join(ROOT, p), "utf8")); if (files[p].sha256 !== r.sha256) { console.error("index and file disagree on sha256: " + p); process.exit(1); } }
const bytes = JSON.stringify(sortKeys({ format: "frc-rule-bundle/1", index, files }));
const out = path.join(ROOT, "rules/bundle.json");
const digest = crypto.createHash("sha256").update(bytes).digest("hex");
if (process.argv.includes("--check")) {
  const have = fs.existsSync(out) ? fs.readFileSync(out, "utf8") : "";
  if (have !== bytes) { console.error("rules/bundle.json is not the bundle of the current rule files; run node scripts/build_rule_bundle.mjs"); process.exit(1); }
  console.log("rule bundle current: " + index.rules.length + " rule files, sha256 " + digest);
} else { fs.writeFileSync(out, bytes); console.log("wrote rules/bundle.json: " + index.rules.length + " rule files, " + bytes.length + " chars, sha256 " + digest); }
