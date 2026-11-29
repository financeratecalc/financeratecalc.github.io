// The 2026 tables beside the 2027 ones: a value is right only under its own year, the other year's value is named as such,
// and get_rule with "on" lists the tables in force on a date.
import { callTool } from "./worker_local.mjs";
const T = [
 ["irs-retirement-plan-limits-2026", "For 2026, the 401(k) elective deferral limit is $24,500.", "pass", []],
 ["irs-retirement-plan-limits-2026", "For 2026, the 401(k) elective deferral limit is $25,500.", "block", ["VALUE_FROM_OTHER_RULE", "VALUE_MISMATCH"]],
 ["irs-retirement-plan-limits-2026", "For 2026, the 401(k) elective deferral limit is $23,500.", "block", ["STALE_VALUE", "VALUE_MISMATCH"]],
 ["irs-retirement-plan-limits-2027", "For 2027, the 401(k) elective deferral limit is $24,500.", "block", ["STALE_VALUE", "VALUE_MISMATCH"]],
 ["irs-retirement-plan-limits-2027", "For 2027, the 401(k) elective deferral limit is $25,500.", "pass", []],
 ["ssa-cola-and-wage-base-2026", "For 2026, the Social Security cost-of-living adjustment is 2.8%.", "pass", []],
 ["ssa-cola-and-wage-base-2026", "For 2026, the Social Security taxable maximum is $192,300.", "block", ["VALUE_FROM_OTHER_RULE", "VALUE_MISMATCH"]],
 ["ssa-cola-and-wage-base-2027", "For 2027, the Social Security taxable maximum is $184,500.", "block", ["STALE_VALUE", "VALUE_MISMATCH"]],
 ["cms-medicare-premiums-deductibles-2026", "For 2026, the standard monthly Medicare Part B premium is $202.90.", "pass", []],
 ["cms-medicare-premiums-deductibles-2026", "For 2026, the standard monthly Medicare Part B premium is $185.00.", "block", ["STALE_VALUE", "VALUE_MISMATCH"]],
 ["irs-inflation-adjustments-2026", "For tax year 2026, the standard deduction for married couples filing jointly is $32,200.", "pass", []],
 ["irs-inflation-adjustments-2026", "For tax year 2026, the annual exclusion for gifts is $20,000.", "block", ["VALUE_FROM_OTHER_RULE", "VALUE_MISMATCH"]],
 ["irs-inflation-adjustments-2027", "For tax year 2027, the annual exclusion for gifts is $19,000.", "block", ["STALE_VALUE", "VALUE_MISMATCH"]],
];
let bad = 0;
for (const [id, s, verdict, codes] of T) {
  const r = await callTool("check_claim_contract", { passport_id: "frc:rule:" + id, proposed_sentence: s });
  const ok = r.verdict === verdict && JSON.stringify(r.result_for_record.codes) === JSON.stringify(codes) && (verdict !== "pass" || !!r.rule_receipt);
  if (!ok) { bad++; console.log("FAIL " + id + " | " + s + " -> " + r.verdict + " " + JSON.stringify(r.result_for_record.codes)); }
}
const slugs = l => l.map(x => x.rule_id.split(":").pop());
const a = await callTool("get_rule", { on: "2026-11-30" }), b = await callTool("get_rule", { on: "2027-01-02" });
const want = (c, m) => { if (!c) { bad++; console.log("FAIL " + m); } };
want(slugs(a.in_force).includes("irs-retirement-plan-limits-2026") && slugs(a.announced_not_yet_in_force).includes("irs-retirement-plan-limits-2027"), "on 2026-11-30: 2026 in force, 2027 announced");
want(slugs(b.in_force).includes("irs-retirement-plan-limits-2027") && slugs(b.no_longer_in_force).includes("irs-retirement-plan-limits-2026"), "on 2027-01-02: 2027 in force, 2026 past");
want(slugs(a.in_force).includes("hud-ml-2023-05-annual-mip") && slugs(b.in_force).includes("hud-ml-2023-05-annual-mip"), "an open-ended table is in force on both dates");
let refused = false; try { const r = await callTool("get_rule", { on: "next year" }); refused = !!r._isError || !r.in_force; } catch { refused = true; } want(refused, "a value that is not a date is refused");
console.log(bad ? bad + " failures" : "2026 and 2027 tables: " + T.length + " sentences and 4 date queries as expected");
process.exit(bad ? 1 : 0);
