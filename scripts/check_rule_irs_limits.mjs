// The 2027 IRS retirement plan limits: the first rule table outside mortgages, through the real server code (no network).
//   node scripts/check_rule_irs_limits.mjs
import { callTool } from "./worker_local.mjs";
const ID = "frc:rule:irs-retirement-plan-limits-2027";
const check = s => callTool("check_claim_contract", { passport_id: ID, proposed_sentence: s });
const codes = r => (r.violations || []).map(v => v.code + ":" + v.field);
const t = [];
const want = async (name, sentence, verdict, mustHave = [], mustNot = [], receipt) => {
  const r = await check(sentence); const c = codes(r);
  const ok = r.verdict === verdict && mustHave.every(x => c.some(y => y.startsWith(x))) && mustNot.every(x => !c.some(y => y.startsWith(x))) && (receipt === undefined || !!r.rule_receipt === receipt);
  t.push([name + "  ->  " + r.verdict + " [" + c.join(", ") + "]" + (r.rule_receipt ? " receipt" : ""), ok]);
};
await want("401(k) limit, correct", "For 2027, the 401(k) elective deferral limit is $25,500.", "pass", [], [], true);
await want("401(k) limit given the 2026 value", "For 2027, the 401(k) elective deferral limit is $24,500.", "block", ["STALE_VALUE"]);
await want("IRA limit, correct (unchanged from 2026)", "For 2027, the IRA contribution limit is $7,500.", "pass", [], [], true);
await want("IRA limit given as the 401(k) value", "For 2027, the IRA contribution limit is $25,500.", "block", ["VALUE_MISMATCH"]);
await want("age-50 catch-up, correct", "In 2027 the catch-up contribution for 401(k) participants aged 50 and over is $8,500.", "pass", [], [], true);
await want("ages 60-63 catch-up, correct", "In 2027 the higher catch-up for 401(k) participants aged 60 to 63 is $11,750.", "pass", [], [], true);
await want("ages 60-63 catch-up given the age-50 value", "In 2027 the catch-up for 401(k) participants aged 60 to 63 is $8,500.", "block", ["VALUE_MISMATCH"]);
await want("year missing", "The 401(k) elective deferral limit is $25,500.", "needs_qualifier", ["QUALIFIER_DELETED:period"]);
await want("2027 value given as 2026", "For 2026, the 401(k) elective deferral limit is $25,500.", "block", ["PERIOD_MISMATCH"]);
await want("figure without a plan", "For 2027 the limit is $25,500.", "needs_qualifier", ["QUALIFIER_DELETED:qualifiers"]);
await want("turned into advice", "For 2027, the 401(k) elective deferral limit is $25,500, so you should max out your 401(k).", "block", ["INDIVIDUAL_PREDICTION_PROHIBITED"]);
await want("SIMPLE deferral, correct", "For 2027, the deferral limit for most SIMPLE plans is $17,500.", "pass", [], [], true);
// the mortgage rule files behave as before
const c = await callTool("check_claim_contract", { passport_id: "frc:rule:fhfa-conforming-loan-limits-2027", proposed_sentence: "The 2027 baseline conforming loan limit for a one-unit property is $855,400." });
t.push(["2027 conforming sentence still passes  ->  " + c.verdict, c.verdict === "pass"]);
// a mortgage sentence whose unrelated dollar figure happens to equal an IRS cell is not "another rule's value" (EV38, v1.53.1)
const m = await callTool("check_claim_contract", { passport_id: "frc:rule:hud-ml-2023-05-annual-mip", proposed_sentence: "For a case number assigned 2026-02-01, the base loan amount is $300,000 at 85% LTV over 15 years, and the upfront MIP would be about $5,250; the annual MIP is 0.15%." });
t.push(["MIP sentence with $5,250 (equal to an IRS cell) still passes  ->  " + m.verdict, m.verdict === "pass"]);
for (const [n, ok] of t) console.log(ok ? "ok  " : "FAIL", n);
if (t.some(x => !x[1])) process.exit(1);
