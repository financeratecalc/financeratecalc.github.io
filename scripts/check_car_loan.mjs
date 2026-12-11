// The car loan page's cell choice and note, run on a small made-up record in the shape scripts/auto_offer_distribution.py writes.
import fs from "node:fs";
const html = fs.readFileSync(new URL("../where-does-my-car-loan-sit.html", import.meta.url), "utf8");
const a = html.slice(html.indexOf("// offer-position:begin"), html.indexOf("// offer-position:end")), b = html.slice(html.indexOf("// car-loan:begin"), html.indexOf("// car-loan:end"));
const { offerPosition, scoreBand, carCell, carNote } = new Function(a + "\n" + b + "; return {offerPosition, scoreBand, carCell, carNote};")();
const P = Object.fromEntries(Array.from({ length: 19 }, (_, i) => [String((i + 1) * 5), 5 + i * 0.5]));   // p5 = 5.0 ... p50 = 9.5 ... p95 = 14.0
const bureau = { shelf: "Example Auto Receivables", score_reads_as_bureau: true, cells: { "used|all scores": { n: 5000, percentiles: P }, "used|660-719": { n: 900, percentiles: P } } };
const own = { shelf: "Own Score Auto", score_reads_as_bureau: false, cells: { "used|all scores": { n: 800, percentiles: P }, "used|660-719": { n: 300, percentiles: P } } };
let ok = 0, n = 0; const t = (name, c) => { n++; if (c) ok++; else console.log("FAIL", name); };
t("bands", scoreBand(579) === "under 580" && scoreBand(580) === "580-619" && scoreBand(719) === "660-719" && scoreBand(720) === "720 and over" && scoreBand(200) === null && scoreBand("") === null);
t("band cell when the shelf reports a bureau score", carCell(bureau, "used", 700).key === "used|660-719");
t("all scores when the band has no cell", carCell(bureau, "used", 600).key === "used|all scores" && carCell(bureau, "used", NaN).band === null);
t("all scores for a shelf with its own score", carCell(own, "used", 700).key === "used|all scores");
t("nothing when the shelf has no such loans", carCell(bureau, "new", 700) === null);
const hi = offerPosition(P && { n: 900, percentiles: P }, 12), lo = offerPosition({ n: 900, percentiles: P }, 6);
const note = carNote({ shelf: "Example Auto Receivables", newUsed: "used", rate: 12, pos: hi, band: "660-719", window: "loans originated from 2025-06 on", url: "u" });
t("note: figures and the ask", /offered a rate of 12.00%/.test(note) && /credit scores in my range \(660-719\)/.test(note) && /9.50% or less/.test(note) && /before any dealer addition/.test(note));
t("note: none below the middle", carNote({ shelf: "E", newUsed: "used", rate: 6, pos: lo, url: "u" }) === null);
t("note: no accusation words", !/\b(overcharg|unfair|illegal|violat|discriminat|fraud|refund|demand)\w*/i.test(note));
console.log(`car loan: ${ok} of ${n} checks`); process.exit(ok === n ? 0 : 1);
