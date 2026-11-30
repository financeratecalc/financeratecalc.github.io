// The Proof-Carrying Numbers block in tool results: the shape the World Bank's data-point extractor reads
// (@pcn-js/core createDataPointExtractor: result[dataKey] is an array; each point has a claim id and a value), an id that
// carries the receipt's digest, and a numeric value that equals the figure. This checks our output only; it does not run
// their package.
import { callTool } from "./worker_local.mjs";
let bad = 0; const want = (c, m) => { if (!c) { bad++; console.log("FAIL " + m); } };
for (const [tool, args] of [["get_national_fha_stats", {}], ["get_state_denial_stats", { state: "OH" }]]) {
  const r = await callTool(tool, args); const d = r.pcn_data;
  want(Array.isArray(d) && d.length === 1, tool + ": pcn_data is an array of one point");
  if (!Array.isArray(d)) continue; const p = d[0];
  want(typeof p.claim_id === "string" && /^frc\.[a-z0-9-]+\.[0-9a-f]{8}$/.test(p.claim_id), tool + ": claim id is frc.<id>.<digest8>: " + p.claim_id);
  want(typeof p.OBS_VALUE === "string" && Number.isFinite(p.OBS_VALUE_NUMBER) && Number(p.OBS_VALUE.replace(/,/g, "")) === p.OBS_VALUE_NUMBER, tool + ": OBS_VALUE is the digits as displayed, OBS_VALUE_NUMBER the number");
  want(r.claim_receipt && r.claim_receipt.includes(":" + p.claim_id.split(".").pop()), tool + ": the id's digest is the receipt's");
  want(String(r.citation.value).replace(/[^0-9.,]/g, "") === p.OBS_VALUE, tool + ": OBS_VALUE equals the cited value " + r.citation.value);
  want(r.pcn && r.pcn.policy === "exact" && r.pcn.tag.includes('policy="exact"'), tool + ": the tag names the exact policy");
  console.log(tool, JSON.stringify(p), "|", r.pcn.tag);
}
console.log(bad ? bad + " failures" : "PCN block: shape as expected");
process.exit(bad ? 1 : 0);
