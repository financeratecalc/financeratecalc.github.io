// Four faults the held-out set (fixtures/held-out/cases-2026-11-29.json) exposed on the publisher's own first run, 2026-11-29,
// checked here with different sentences so that the held-out answers stay unpublished. Real server code, no network.
//   node scripts/check_rule_advice_and_binding.mjs
import { callTool } from "./worker_local.mjs";
const t = [];
const want = async (name, id, s, verdict, receipt) => {
  const r = await callTool("check_claim_contract", { passport_id: id, proposed_sentence: s });
  const ok = r.verdict === verdict && (receipt === undefined || !!r.rule_receipt === receipt);
  t.push([name + "  ->  " + r.verdict + " [" + (r.violations || []).map(v => v.code).join(", ") + "]" + (r.rule_receipt ? " receipt" : ""), ok]);
};
await want("advice after a correct VA fee blocks", "frc:rule:va-funding-fee-2023-04-07", "In 2026 the VA funding fee on an IRRRL is 0.5% of the loan amount, so you should lock in your rate today.", "block");
await want("'the right plan for' after a correct IRS limit blocks", "frc:rule:irs-retirement-plan-limits-2027", "For 2027, the deferral limit for most SIMPLE plans is $17,500, which makes SIMPLE the right plan for small employers.", "block");
await want("IRA catch-up in a second clause binds to the IRA catch-up", "frc:rule:irs-retirement-plan-limits-2027", "For 2027, the IRA contribution limit is $7,500, plus a $1,100 catch-up at age 50 and over.", "pass", true);
await want("one QM loan amount picks its tier by range", "frc:rule:cfpb-hoepa-qm-thresholds-2026", "For 2026, the qualified-mortgage points-and-fees cap on a $50,000 loan is 5% of the total loan amount.", "pass", true);
await want("one QM loan amount with the wrong tier's cap still blocks", "frc:rule:cfpb-hoepa-qm-thresholds-2026", "For 2026, the qualified-mortgage points-and-fees cap on a $50,000 loan is 3% of the total loan amount.", "block");
await want("a plain correct VA sentence still passes", "frc:rule:va-funding-fee-2023-04-07", "For VA purchase loans closing on or after 7 April 2023, the funding fee for first use with 10% or more down is 1.25% of the loan amount.", "pass", true);
// three faults the second party's held-out set exposed (16 of 19, 2026-11-29), checked with different sentences
await want("age list written with 'or' binds to the 60-63 catch-up", "frc:rule:irs-retirement-plan-limits-2027", "In 2027, 401(k) participants who are 60, 61, 62 or 63 may make a higher catch-up contribution of $11,750.", "pass", true);
await want("DU rule stretched to every loan blocks", "frc:rule:fannie-du-minimum-credit-score-2025-11-16", "As of 16 November 2025, all Fannie Mae loans can be approved without a minimum credit score of 620.", "block");
await want("DU rule stated within its scope still passes", "frc:rule:fannie-du-minimum-credit-score-2025-11-16", "For DU loan casefiles created on or after 16 November 2025, Fannie Mae's Desktop Underwriter no longer applies a minimum credit score of 620.", "pass");
await want("HOEPA trigger as a sufficient condition blocks", "frc:rule:cfpb-hoepa-qm-thresholds-2026", "For 2026, every loan with points and fees over $1,380 counts as a HOEPA loan.", "block");
await want("HOEPA trigger stated as a threshold still passes", "frc:rule:cfpb-hoepa-qm-thresholds-2026", "For 2026, the HOEPA points-and-fees dollar trigger is $1,380.", "pass", true);
for (const [n, ok] of t) console.log(ok ? "ok  " : "FAIL", n);
if (t.some(x => !x[1])) process.exit(1);
