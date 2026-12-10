// Offline check of the where_offer_sits tool: the function is cut from worker/index.js and run against the data file.
import fs from "node:fs";
const w = fs.readFileSync(new URL("../worker/index.js", import.meta.url), "utf8");
const src = w.slice(w.indexOf("// offer-position:begin"), w.indexOf("async function getJSON(path) {"));
const data = JSON.parse(fs.readFileSync(new URL("../data/offer-distribution-2025.json", import.meta.url), "utf8"));
const f = new Function("getJSON", "BASE", src + "; return whereOfferSits;")(async () => data, "https://financeratecalc.com");
let ok = 0, n = 0; const t = (name, c) => { n++; if (c) ok++; else console.log("FAIL", name); };
const big = data.lenders.filter(L => L.name && L.cells.purchase && L.cells.purchase.origination_charges_usd).sort((a, b) => b.cells.purchase.origination_charges_usd.n - a.cells.purchase.origination_charges_usd.n)[0];
let r = await f({ lender: big.lei, origination_charges: 6000, loan_amount: 300000, apr_pct: 7.1, apor_pct: 6.3 });
t("three positions", Object.keys(r.positions).length === 3 && r.positions.rate_spread_pp.value === 0.8);
t("sentence + check url + seal", /carried a lower figure/.test(r.positions.origination_charges_usd.among_lender.sentence) && r.check_url.includes("lei=" + big.lei) && r.source.sha256 === data.sha256);
t("limits returned", r.does_not_establish.length >= 4);
r = await f({ lender: big.lei, apr_pct: 7.1 }); t("APR without APOR blocks", r.verdict === "block" && r.missing[0] === "apor_pct");
r = await f({}); t("no lender blocks", r.verdict === "block");
r = await f({ lender: "zzzz no such lender" }); t("unknown lender blocks", r.reason_code === "LENDER_NOT_IN_FILE");
r = await f({ lender: "mortgage" }); t("ambiguous name asks", r.verdict === "needs" && r.candidates.length > 1);
r = await f({ lender: big.name.toLowerCase(), purpose: "refinance" }); t("name match, quartiles only", r.quartiles && Object.keys(r.positions).length === 0 || r.reason_code === "CELL_TOO_SMALL");
t("no ranking words in output", !/\b(rank|best|worst|cheapest)\b/i.test(JSON.stringify(await f({ lender: big.lei, origination_charges: 1000 })).replace(/no ranking field|nearest rank/g, "")));
console.log(`where_offer_sits: ${ok} of ${n} checks`); process.exit(ok === n ? 0 : 1);
