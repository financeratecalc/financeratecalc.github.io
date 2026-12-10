// The true_cost_of_loan tool in worker/index.js, run offline against the repository's own files. The arithmetic is the page's
// (copied by scripts/build_true_cost_page.py); this checks the tool around it: official figures, refusals and the stated check.
import fs from "fs"; import path from "path"; import crypto from "crypto"; import { fileURLToPath } from "url";
const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url))), s = fs.readFileSync(path.join(ROOT, "worker/index.js"), "utf8");
const a = s.indexOf("// true-cost-calc:begin"), b = s.indexOf("async function sha256Hex(text) {"); if (a < 0 || b < a) { console.error("tool source not found"); process.exit(1); }
const f = new Function("BASE", "SERVER_INFO", "getJSON", "sha256Hex", s.slice(a, b) + "\nreturn trueCostOfLoan;")("https://financeratecalc.com", { version: "check" },
  async p => JSON.parse(fs.readFileSync(path.join(ROOT, p), "utf8")), async t => crypto.createHash("sha256").update(t).digest("hex"));
const base = { amount: 20000, rate_pct: 9.5, term_months: 48, upfront_fee_pct: 3, monthly_charge: 12 }; let bad = 0;
const ok = (label, cond) => { if (!cond) { bad++; console.error("FAIL " + label); } };
let o = await f({ ...base, state: "wa", on: "2026-12-10", inflation_pct: 3 });
ok("payment", o.payment.regular_payment === 514.46 && o.payment.total_interest === 4118.21 && o.rates.all_in_rate_pct === 13.1 && o.rates.all_in_rate_after_inflation_pct === 9.81);
ok("WA 2026 wage and hours", o.hours_of_work.hourly_pay === 17.13 && o.hours_of_work.interest_and_charges_hours === 309 && o.official_figures_used.length === 1 && /^[0-9a-f]{64}$/.test(o.official_figures_used[0].rule_sha256));
o = await f({ ...base, state: "WA", on: "2027-01-01" }); ok("WA 2027 wage", o.hours_of_work.hourly_pay === 17.73 && o.hours_of_work.interest_and_charges_hours === 299);
ok("official CPI when inflation is omitted", o.inputs.inflation_basis.startsWith("official") && o.official_figures_used.some(x => x.figure.startsWith("CPI-U") && x.source_url.includes("bls.gov")));
o = await f({ ...base, state: "GA" }); ok("federal rate", o.hours_of_work.hourly_pay === 7.25 && o.hours_of_work.interest_and_charges_hours === 730);
o = await f({ ...base, state: "OR", on: "2027-08-01" }); ok("no wage after an announced change without an amount", o.hours_of_work.reason_code === "WAGE_NOT_ON_FILE" && !("hourly_pay" in o.hours_of_work));
o = await f({ amount: 20000 }); ok("missing condition blocks", o.verdict === "block" && o.missing.join() === "rate_pct,term_months" && !o.payment);
o = await f({ ...base, hourly_wage: 20, stated: { monthly_payment: 514.46, total_interest: 4500, all_in_rate_pct: 9.5 } });
ok("stated check", o.verdict === "calculated_stated_mismatch" && o.stated_check.checks.map(c => c.verdict).join() === "match,mismatch,mismatch");
o = await f({ ...base, interest_only_months: 12, balloon_pct: 20 }); ok("interest-only and balloon", o.payment.interest_only_payment === 170.33 && o.payment.due_with_last_payment === 4000 && o.rates.all_in_rate_pct === 12.35 && o.check_url.includes("io=12&balloon=20"));
let threw = false; try { await f({ ...base, state: "DC" }); } catch { threw = true; } ok("unknown state is an error", threw);
console.log(bad ? bad + " check(s) failed" : "true_cost_of_loan: 10 checks pass"); process.exit(bad ? 1 : 0);
