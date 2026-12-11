// Offline check of where_car_loan_sits on a made-up record in the shape scripts/auto_offer_distribution.py writes.
import fs from "node:fs";
const w = fs.readFileSync(new URL("../worker/index.js", import.meta.url), "utf8");
const src = w.slice(w.indexOf("// car-loan:begin"), w.indexOf("async function getJSON(path) {"));
const P = Object.fromEntries(Array.from({ length: 19 }, (_, i) => [String((i + 1) * 5), 5 + i * 0.5]));
const D = { window: "loans originated from 2025-06 on", min_loans_per_cell: 100, sha256: "s", figure: "f", percentile_method: "m", order: "shelf name; no ranking field", does_not_establish: ["a", "b"],
  all_bureau_score_shelves: { "used|660-719": { n: 9000, percentiles: P }, "used|all scores": { n: 20000, percentiles: P } },
  shelves: [{ shelf: "Example Auto Receivables", score_described_as: "FICO", score_reads_as_bureau: true, loans_kept: 5000, trusts: [{ trust: "Example Auto Receivables Trust 2026-1", filed: "2026-11-15", accession: "a", file: "u", sha256: "h" }], cells: { "used|all scores": { n: 5000, percentiles: P }, "used|660-719": { n: 900, percentiles: P } } },
            { shelf: "Other Auto Owner", score_described_as: "Custom score", score_reads_as_bureau: false, loans_kept: 800, trusts: [], cells: { "used|all scores": { n: 800, percentiles: P } } }] };
let fail = false; const f = new Function("getJSON", "BASE", src + "; return whereCarLoanSits;")(async () => { if (fail) throw new Error("404"); return D; }, "https://financeratecalc.com");
let ok = 0, n = 0; const t = (name, c) => { n++; if (c) ok++; else console.log("FAIL", name); };
let r = await f({ lender: "example", rate_pct: 12, credit_score: 700 });
t("band position with sentence, filings and limits", r.cell === "used|660-719" && r.position.among_issuer.below_at_least === 70 && /carried a lower figure/.test(r.position.among_issuer.sentence) && r.position.among_all.n === 9000 && r.filings_read[0].sha256 === "h" && r.does_not_establish.length === 2 && r.check_url.includes("score=700"));
r = await f({ lender: "other auto owner", rate_pct: 12, credit_score: 700 }); t("own-score issuer: all scores", r.cell === "used|all scores" && r.score_band_used === null);
r = await f({}); t("no lender lists the issuers", r.verdict === "needs" && r.issuers.length === 2);
r = await f({ lender: "auto" }); t("ambiguous asks", r.reason_code === "LENDER_AMBIGUOUS");
r = await f({ lender: "zzz" }); t("unknown blocks", r.reason_code === "LENDER_NOT_IN_FILE");
r = await f({ lender: "example", new_or_used: "new" }); t("no such cell blocks", r.reason_code === "CELL_TOO_SMALL");
r = await f({ lender: "example" }); t("quartiles without a rate", r.quartiles.median === 9.5 && !r.position);
fail = true; r = await f({ lender: "example" }); t("no record yet blocks", r.reason_code === "RECORD_NOT_PUBLISHED");
console.log(`where_car_loan_sits: ${ok} of ${n} checks`); process.exit(ok === n ? 0 : 1);
