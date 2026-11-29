// worker/release.json must name the version and the SHA-256 of worker/index.js as committed: the rule name in a verdict
// record binds that digest (spec/sentence-check-rule-1.md).   --write updates the file.
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";
const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const src = fs.readFileSync(path.join(ROOT, "worker/index.js"));
const version = /const SERVER_INFO = \{[^}]*version: "([0-9.]+)"/.exec(src.toString("utf8"))[1];
const want = { version, source: "worker/index.js", sha256: crypto.createHash("sha256").update(src).digest("hex") };
const f = path.join(ROOT, "worker/release.json");
if (process.argv.includes("--write")) { fs.writeFileSync(f, JSON.stringify(want, null, 1) + "\n"); console.log("wrote worker/release.json: " + version + " " + want.sha256); process.exit(0); }
const have = JSON.parse(fs.readFileSync(f, "utf8"));
if (have.version !== want.version || have.sha256 !== want.sha256) { console.error("worker/release.json does not name the committed source (" + want.version + " " + want.sha256 + "); run node scripts/check_worker_release.mjs --write"); process.exit(1); }
console.log("worker/release.json names the committed source: " + version + " " + want.sha256);
