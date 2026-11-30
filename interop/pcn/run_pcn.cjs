// Runs the World Bank's published package @pcn-js/core on a few cases and records what it returns. Nothing is asserted:
// the file is a record of the package's behaviour on the day, to go with the questions in README.md.
//   npm install @pcn-js/core && node interop/pcn/run_pcn.cjs <out.json>
const fs = require("fs");
const pcn = require("@pcn-js/core");
const version = JSON.parse(fs.readFileSync(require("path").join(process.cwd(), "node_modules", "@pcn-js", "core", "package.json"), "utf8")).version;
const cmp = (innerText, value, policy) => { try { return pcn.compareByPolicy(innerText, { value }, policy); } catch (e) { return "error: " + e.message; } };
const cases = [
  // their own fixtures (specs/fixtures/cases.json at 80ffbb3), as a check that the package is being called correctly
  { group: "their fixtures", innerText: "3.2B", claim: 3200000000, policy: { type: "abbr" }, their_expect: true },
  { group: "their fixtures", innerText: "12%", claim: "0.12", policy: { type: "percent" }, their_expect: true },
  { group: "their fixtures", innerText: "102", claim: 100, policy: { type: "tolerance", tolerance: 0.02 }, their_expect: true },
  { group: "their fixtures", innerText: "10-20", claim: 15, policy: { type: "range" }, their_expect: true },
  // a corrected figure: this site published 21.7% and corrected it to 22.1%
  { group: "corrected figure", innerText: "21.7", claim: 22.1, policy: { type: "auto" } },
  { group: "corrected figure", innerText: "21.7", claim: 22.1, policy: { type: "exact" } },
  { group: "corrected figure", innerText: "21.7", claim: 22.1, policy: { type: "rounded", decimals: 1 } },
  // adjacent years: the 2020 standard deduction for single filers against the 2021 amount
  { group: "adjacent years", innerText: "12,400", claim: 12550, policy: { type: "auto" } },
  { group: "adjacent years", innerText: "12,400", claim: 12550, policy: { type: "exact" } },
  // 2026 and 2027 401(k) limits, for contrast: 4 percent apart
  { group: "adjacent years", innerText: "24,500", claim: 25500, policy: { type: "auto" } },
  // currency symbol inside the tag
  { group: "currency symbol", innerText: "$24,500", claim: 24500, policy: { type: "exact" } },
  { group: "currency symbol", innerText: "$24,500", claim: 24500, policy: { type: "auto" } },
  { group: "currency symbol", innerText: "24,500", claim: 24500, policy: { type: "exact" } },
  // trailing zero: a figure displayed as 23.0 against a numeric claim of 23
  { group: "trailing zero", innerText: "23.0", claim: 23, policy: { type: "exact" } },
  { group: "trailing zero", innerText: "23.0", claim: "23.0", policy: { type: "exact" } },
  // a tolerance chosen in the tag
  { group: "tolerance from the tag", innerText: "15", claim: 22.1, policy: { type: "tolerance", tolerance: 0.5 } },
];
const rows = cases.map(c => ({ ...c, returned: cmp(c.innerText, c.claim, c.policy) }));
// tags as a model would write them, through the HTML path: policy and tolerance are read from the tag
const m = new pcn.ClaimsManager();
m.registerExtractor("frc", pcn.createDataPointExtractor({ dataKey: "pcn_data", claimIdKey: "claim_id", valueKey: "OBS_VALUE", countryKey: "REF_AREA", dateKey: "TIME_PERIOD" }));
m.ingest("frc", { pcn_data: [{ claim_id: "frc.national-fha-denial-rate-2025.ebf6b00b", OBS_VALUE: "22.1", OBS_VALUE_NUMBER: 22.1, UNIT_MEASURE: "%", REF_AREA: "USA", TIME_PERIOD: "2025" }] });
const id = "frc.national-fha-denial-rate-2025.ebf6b00b";
const tags = [
  ["our tag, exact, current value", `<claim id="${id}" policy="exact">22.1</claim>%`],
  ["our tag, exact, corrected value", `<claim id="${id}" policy="exact">21.7</claim>%`],
  ["no policy attribute, corrected value", `<claim id="${id}">21.7</claim>%`],
  ["tolerance 0.5 written in the tag", `<claim id="${id}" policy="tolerance" tolerance="0.5">15</claim>%`],
  ["an id from before a correction (no such claim)", `<claim id="frc.national-fha-denial-rate-2025.00000000" policy="exact">21.7</claim>%`],
];
const html = tags.map(([what, tag]) => { let out; try { out = pcn.processPCNClaims(tag, m.getAll()); } catch (e) { out = "error: " + e.message; } return { what, tag, rendered: out }; });
const doc = { what: "Behaviour of @pcn-js/core on cases drawn from this site's figures", package: "@pcn-js/core", version, node: process.version, run: new Date().toISOString(),
  ingested_claims: m.getAll(), compare: rows, tags: html, exports: Object.keys(pcn).sort() };
fs.writeFileSync(process.argv[2], JSON.stringify(doc, null, 1) + "\n");
for (const r of rows) console.log(r.group.padEnd(24), String(r.innerText).padEnd(9), "vs", String(r.claim).padEnd(11), JSON.stringify(r.policy).padEnd(38), "->", r.returned, r.their_expect === undefined ? "" : "(their fixture expects " + r.their_expect + ")");
for (const h of html) console.log(h.what, "\n   ", h.rendered);
