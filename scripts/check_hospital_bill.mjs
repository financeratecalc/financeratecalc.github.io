// Tests the hospital-bill JS (hbRows, hbCompare, hbLetter) on a small document shaped like data/hospital-rates/*.json,
// and, when the page exists, that the page carries the same JS as the builder.
import fs from "fs";
const src = fs.readFileSync("scripts/build_hospital_bill_page.py", "utf8");
const js = src.slice(src.indexOf("// hospital-bill:begin"), src.indexOf("// hospital-bill:end"));
const { hbRows, hbCompare, hbLetter } = new Function(js + "; return { hbRows, hbCompare, hbLetter };")();
const doc = { strings: ["", "Aetna", "PPO", "HMO", "fee schedule", "Cigna", "OAP", "percent of billed charges"],
  rows: [["CPT 70553", "outpatient", "", 1, 2, 1200, null, 0, 4], ["CPT 70553", "outpatient", "", 1, 3, 1000, null, 0, 4],
         ["CPT 70553", "outpatient", "26", 1, 2, 300, null, 0, 4], ["CPT 70553", "outpatient", "", 5, 6, null, 55, 0, 7], ["MS-DRG 470", "inpatient", "", 1, 2, 31000.5, null, 0, 4]] };
let ok = 0, n = 0; const t = (name, c) => { n++; if (c) ok++; else console.log("FAIL", name); };
t("rows by payer", hbRows(doc, { code: "CPT 70553", payer: "Aetna" }).length === 3);
t("rows by plan", hbRows(doc, { code: "CPT 70553", payer: "Aetna", plan: "PPO" }).length === 2);
t("setting filter", hbRows(doc, { code: "MS-DRG 470", payer: "Aetna", setting: "outpatient" }).length === 0);
t("match", hbCompare(1200, 1, hbRows(doc, { code: "CPT 70553", payer: "Aetna", plan: "PPO" })).verdict === "matches_a_posted_rate");
const above = hbCompare(1500, 1, hbRows(doc, { code: "CPT 70553", payer: "Aetna" }));
t("above", above.verdict === "above_every_posted_rate" && above.highest === 1200 && above.lowest === 300);
t("between", hbCompare(1100, 1, hbRows(doc, { code: "CPT 70553", payer: "Aetna" })).verdict === "between_posted_rates");
t("units", hbCompare(2400, 2, hbRows(doc, { code: "CPT 70553", payer: "Aetna", plan: "PPO" })).verdict === "matches_a_posted_rate");
t("percentage only", hbCompare(900, 1, hbRows(doc, { code: "CPT 70553", payer: "Cigna" })).verdict === "no_dollar_rate");
t("none", hbCompare(900, 1, hbRows(doc, { code: "CPT 99213", payer: "Aetna" })).verdict === "no_posted_row");
t("needs allowed", hbCompare(NaN, 1, hbRows(doc, { code: "CPT 70553", payer: "Aetna" })).verdict === "needs_allowed");
const L = hbLetter({ hospital: "Example Hospital", file_date: "2026-03-31", code_label: "MRI brain", code: "CPT 70553", payer: "Aetna", plan: "PPO", setting: "outpatient", allowed: 1500, posted: 1200, service_date: "" });
t("letter asks, does not accuse", L.includes("$1500.00") && L.includes("$1200.00") && L.includes("which rate") && !/overcharg|violat|illegal|wrong/i.test(L));
if (fs.existsSync("check-a-hospital-bill.html")) t("page carries builder JS", fs.readFileSync("check-a-hospital-bill.html", "utf8").includes(js.trim()));
console.log("hospital bill check:", ok, "of", n); process.exit(ok === n ? 0 : 1);
