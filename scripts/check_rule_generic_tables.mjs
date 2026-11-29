// Tables that describe their own roles (rule.binding = "cells"): Social Security 2027 and IRS inflation adjustments 2027.
// Real server code, no network.   node scripts/check_rule_generic_tables.mjs
import { callTool } from "./worker_local.mjs";
const S = "frc:rule:ssa-cola-and-wage-base-2027", I = "frc:rule:irs-inflation-adjustments-2027";
const t = [];
const want = async (name, id, s, verdict, must = [], receipt) => {
  const r = await callTool("check_claim_contract", { passport_id: id, proposed_sentence: s }); const c = (r.violations || []).map(v => v.code);
  const ok = r.verdict === verdict && must.every(x => c.includes(x)) && (receipt === undefined || !!r.rule_receipt === receipt);
  t.push([name + "  ->  " + r.verdict + " [" + c.join(", ") + "]" + (r.rule_receipt ? " receipt" : ""), ok]);
};
await want("taxable maximum, correct", S, "For 2027, the Social Security taxable maximum is $192,300.", "pass", [], true);
await want("taxable maximum given the 2026 value", S, "For 2027, the Social Security wage base is $184,500.", "block", ["STALE_VALUE"]);
await want("COLA, correct", S, "Social Security benefits rise by a 3.6% cost-of-living adjustment in 2027.", "pass", [], true);
await want("COLA, wrong", S, "The Social Security COLA for 2027 is 2.8%.", "block", ["VALUE_MISMATCH"]);
await want("earnings test under full retirement age", S, "In 2027, the earnings test exempt amount for beneficiaries under full retirement age is $25,560.", "pass", [], true);
await want("earnings test in the year of full retirement age", S, "In 2027, the earnings limit in the year a beneficiary reaches full retirement age is $67,920.", "pass", [], true);
await want("the two earnings test amounts swapped", S, "In 2027, the earnings limit in the year a beneficiary reaches full retirement age is $25,560.", "block", ["VALUE_MISMATCH"]);
await want("year missing", S, "The Social Security taxable maximum is $192,300.", "needs_qualifier");
await want("advice blocks", S, "For 2027, the Social Security taxable maximum is $192,300, so you should defer your bonus.", "block", ["INDIVIDUAL_PREDICTION_PROHIBITED"]);
await want("standard deduction, joint", I, "For tax year 2027, the standard deduction for married couples filing jointly is $33,200.", "pass", [], true);
await want("standard deduction, single", I, "For tax year 2027, the standard deduction for single taxpayers is $16,600.", "pass", [], true);
await want("joint amount given for single filers", I, "For tax year 2027, the standard deduction for single taxpayers is $33,200.", "block", ["VALUE_MISMATCH"]);
await want("joint amount given the 2026 value", I, "For 2027, the standard deduction for married couples filing jointly is $32,200.", "block", ["STALE_VALUE"]);
await want("head of household", I, "For 2027, the standard deduction for heads of household is $24,925.", "pass", [], true);
await want("gift exclusion, correct", I, "In 2027, the annual exclusion for gifts is $20,000.", "pass", [], true);
await want("gift exclusion given the 2026 value", I, "In 2027, the annual exclusion for gifts is $19,000.", "block", ["STALE_VALUE"]);
await want("a figure with no item", I, "For 2027 the amount is $16,600.", "needs_qualifier", ["QUALIFIER_DELETED"]);
const M = "frc:rule:cms-medicare-premiums-deductibles-2027";
await want("Part B premium with cents, correct", M, "For 2027, the standard monthly Medicare Part B premium is $209.40.", "pass", [], true);
await want("Part B premium given the 2026 value", M, "For 2027, the standard monthly Medicare Part B premium is $202.90.", "block", ["STALE_VALUE"]);
await want("Part B deductible, correct", M, "In 2027, the annual Part B deductible is $292.", "pass", [], true);
await want("premium given as the deductible", M, "In 2027, the annual Part B deductible is $209.40.", "block", ["VALUE_MISMATCH"]);
await want("Part A deductible, correct", M, "In 2027, the Medicare Part A inpatient hospital deductible is $1,776.", "pass", [], true);
await want("Part A deductible given the 2026 value", M, "In 2027, the Part A inpatient hospital deductible is $1,736.", "block", ["STALE_VALUE"]);
// a number of one domain inside another domain's sentence is not "another rule's value"
await want("retirement sentence unaffected by the new tables", "frc:rule:irs-retirement-plan-limits-2027", "For 2027, the 401(k) elective deferral limit is $25,500.", "pass", [], true);
for (const [n, ok] of t) console.log(ok ? "ok  " : "FAIL", n);
if (t.some(x => !x[1])) process.exit(1);
