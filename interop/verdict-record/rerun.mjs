// Runs the sentence check again from the inputs a verdict record names, with no network.
//   stdin:  {"source": "<path to the server source the rule name binds>", "tables": <the parsed rule bundle>,
//            "rule_id": "...", "claim": {"text": "..."}, "as_of": "YYYY-MM-DD"}
//   stdout: the rule's result, {"codes": [...], "verdict": "..."}
// Every request the server source makes for a rule file is answered from the bundle given on stdin; every other request is
// answered "not found". The rule's specification is spec/sentence-check-rule-1.md.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
const inp = JSON.parse(fs.readFileSync(0, "utf8"));
const bundle = inp.tables;
globalThis.fetch = async (u) => {
  const p = decodeURIComponent(new URL(typeof u === "string" ? u : u.url).pathname);
  const body = p === "/rules/index.json" ? bundle.index : (bundle.files || {})[p];
  if (body === undefined) return new Response("not found", { status: 404 });
  return new Response(JSON.stringify(body), { status: 200, headers: { "content-type": "application/json" } });
};
if (!globalThis.caches) globalThis.caches = { default: { match: async () => undefined, put: async () => {} } };
const tmp = path.join(os.tmpdir(), "frc-vr-rerun-" + process.pid + ".mjs");
fs.copyFileSync(inp.source, tmp);
const mod = await import(pathToFileURL(tmp).href);
fs.unlinkSync(tmp);
const req = new Request("https://frc-mcp.local/", { method: "POST", headers: { "content-type": "application/json", accept: "application/json, text/event-stream", "user-agent": "frc-vr-rerun" },
  body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "check_claim_contract", arguments: { passport_id: inp.rule_id, proposed_sentence: inp.claim.text, as_of: inp.as_of } } }) });
const res = await mod.default.fetch(req, {}, { waitUntil() {}, passThroughOnException() {} });
const text = await res.text(); const m = text.match(/^data: (.*)$/m); const r = JSON.parse(m ? m[1] : text);
let out;
try { out = JSON.parse(r.result.content[0].text).result_for_record; } catch { out = undefined; }
// A rule_id the tables do not hold: the result the specification names for inputs that are not comparable.
if (!out) out = { codes: ["UNKNOWN_RULE"], verdict: "not-comparable" };
process.stdout.write(JSON.stringify(out));
