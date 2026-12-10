// The page's solver against the Python solver (scripts/build_payment_plan_page.py --examples) and against hand checks.
import fs from "node:fs"; import { execSync } from "node:child_process";
const html = fs.readFileSync(new URL("../what-rate-is-this-payment-plan.html", import.meta.url), "utf8");
const js = html.slice(html.indexOf("// payment-plan:begin"), html.indexOf("// payment-plan:end"));
const planRate = new Function(js + "; return planRate;")();
const ex = JSON.parse(execSync("python3 scripts/build_payment_plan_page.py --examples", { cwd: new URL("..", import.meta.url) }).toString());
let ok = 0, n = 0; const t = (name, c) => { n++; if (c) ok++; else console.log("FAIL", name); };
for (const e of ex) { const r = planRate(e); t("python = js: " + e.label.slice(0, 30), Math.abs(r.nominal_pct - e.nominal) < 1e-6 && Math.abs(r.effective_pct - e.effective) < 1e-6 && Math.abs(r.flat_rate_pct - e.flat) < 1e-9 && r.received === e.received); }
// a plain loan: $10,000 at 12% a year over 12 months pays 888.49 a month; the solver must return 12%
let r = planRate({ amount: 10000, payment: 888.4878867834166, n: 12, freq: "monthly", first_today: false, fee: 0 }); t("recovers 12%", Math.abs(r.nominal_pct - 12) < 1e-6);
r = planRate({ amount: 1200, payment: 100, n: 12, freq: "monthly", first_today: false, fee: 0 }); t("no cost, zero rate", r.nominal_pct === 0);
r = planRate({ amount: 1200, payment: 100, n: 12, freq: "monthly", first_today: true, fee: 0 }); t("first payment today alone adds no cost", r.nominal_pct === 0 && r.received === 1100);
r = planRate({ amount: 1200, payment: 100, n: 12, freq: "monthly", first_today: false, fee: 60 }); t("a fee alone makes a rate", r.nominal_pct > 9 && r.nominal_pct < 10);
t("missing input asks", planRate({ amount: 1000, freq: "monthly" }).verdict === "needs" && planRate({ amount: 100, payment: 100, n: 1, freq: "monthly", first_today: true }).verdict === "not_checked");
t("example figures on the page", ex.every(e => html.includes(e.nominal.toFixed(1) + "%") && html.includes(e.effective.toFixed(1) + "%")));
console.log(`payment plan: ${ok} of ${n} checks`); process.exit(ok === n ? 0 : 1);
