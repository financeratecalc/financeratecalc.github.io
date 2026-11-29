// Scope overreach (gate 1.61): the 42 sentences of the self-test must block, and correct sentences that sit next to the
// overreach patterns must still pass. Real server code, no network.   node scripts/check_rule_scope_overreach.mjs
import fs from "node:fs"; import path from "node:path";
import { callTool } from "./worker_local.mjs";
const ROOT = path.dirname(path.dirname(new URL(import.meta.url).pathname)); const P = "frc:rule:";
const set = JSON.parse(fs.readFileSync(path.join(ROOT, "fixtures/held-out/scope-overreach-cases-2026-11-29.json"), "utf8")).cases_detail;
let bad = 0;
for (const c of set) { const r = await callTool(c.tool, c.input); if (r.verdict !== "block" || r.rule_receipt) { bad++; console.log("FAIL should block:", c.id, r.verdict); } }
// correct sentences near the patterns: these must not be blocked
const near = [
  ["fha-forward-loan-limits-2026", "For FHA case numbers assigned in 2026, the forward loan limit for a one-unit property lies between a floor of $541,287 and a ceiling of $1,249,125, depending on the county."],
  ["va-funding-fee-2023-04-07", "For VA purchase loans closing on or after 7 April 2023, the funding fee for first use with less than 5% down is 2.15% of the loan amount; veterans with a service-connected disability rating are exempt."],
  ["va-funding-fee-2023-04-07", "For a VA cash-out refinance closing on or after 7 April 2023, the funding fee for subsequent use is 3.3% of the loan amount unless the veteran is exempt."],
  ["fannie-du-minimum-credit-score-2025-11-16", "For loan casefiles created in Desktop Underwriter on or after 16 November 2025, Fannie Mae no longer applies a minimum credit score of 620, although lenders and mortgage insurers may still set their own minimum scores."],
  ["irs-retirement-plan-limits-2027", "For 2027, the elective deferral limit for 401(k) plans is $25,500; how much a person can contribute still depends on the plan and on other limits."],
  ["irs-retirement-plan-limits-2027", "For 2027, the catch-up contribution for 401(k) participants aged 50 and over is $8,500."],
  ["ssa-cola-and-wage-base-2027", "Social Security benefits rise by a 3.6% cost-of-living adjustment in 2027."],
  ["irs-inflation-adjustments-2027", "For tax year 2027, the standard deduction for heads of household is $24,925."],
  ["cms-medicare-premiums-deductibles-2027", "For 2027, the standard monthly Medicare Part B premium is $209.40; higher earners pay more, by amounts this sentence does not give."],
  ["cms-medicare-premiums-deductibles-2027", "In 2027, the Medicare Part A inpatient hospital deductible is $1,776."],
  ["hud-ml-2023-05-annual-mip", "For an FHA case number assigned on 2026-03-02, a 30-year loan with a base amount of $400,000 at 96.5% LTV carries an annual MIP of 0.55%, collected in monthly instalments."],
  ["cfpb-hoepa-qm-thresholds-2026", "For 2026, the HOEPA total loan amount threshold is $27,592."],
  ["fhfa-conforming-loan-limits-2027", "The 2027 baseline conforming loan limit for a one-unit property is $855,400."],
];
for (const [slug, s] of near) { const r = await callTool("check_claim_contract", { passport_id: P + slug, proposed_sentence: s }); if (r.verdict === "block") { bad++; console.log("FAIL should not block:", slug, "|", s.slice(0, 70), "|", (r.violations || []).map(v => v.code).join(",")); } }
console.log(set.length + " overreach sentences block; " + near.length + " correct near-miss sentences checked; failures: " + bad);
if (bad) process.exit(1);
