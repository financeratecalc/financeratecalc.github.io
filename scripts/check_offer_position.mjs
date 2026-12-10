// Offline check of the position function printed in where-does-my-offer-sit.html against the data file.
import fs from "node:fs";
const html = fs.readFileSync(new URL("../where-does-my-offer-sit.html", import.meta.url), "utf8");
const js = html.slice(html.indexOf("// offer-position:begin"), html.indexOf("// offer-position:end"));
const { offerPosition, positionSentence, aporLookup } = new Function(js + "; return {offerPosition, positionSentence, aporLookup};")();
const d = JSON.parse(fs.readFileSync(new URL("../data/offer-distribution-2025.json", import.meta.url), "utf8"));
const c = { n: 200, percentiles: Object.fromEntries(Array.from({ length: 19 }, (_, i) => [String((i + 1) * 5), (i + 1) * 5])) }; // p5=5 ... p95=95
let ok = 0, n = 0; const t = (name, cond) => { n++; if (cond) ok++; else console.log("FAIL", name); };
let p = offerPosition(c, 52); t("bracket 50-55", p.below_at_least === 50 && p.at_or_below_at_most === 55);
p = offerPosition(c, 50); t("on a percentile", p.below_at_least === 45 && p.at_or_below_at_most === 50);
p = offerPosition(c, 1); t("below p5", p.below_at_least === 0 && p.at_or_below_at_most === 5);
p = offerPosition(c, 99); t("above p95", p.below_at_least === 95 && p.at_or_below_at_most === 100);
t("null cell", offerPosition(undefined, 3) === null && offerPosition(c, NaN) === null);
t("sentence high", positionSentence(offerPosition(c, 99), "x", "y", "usd").includes("At least 95% of y carried a lower figure, and fewer than 5%"));
t("sentence low", positionSentence(offerPosition(c, 1), "x", "y", "usd").includes("Fewer than 5% of y carried a lower figure, and at least 95%"));
t("sentence mid", positionSentence(offerPosition(c, 52), "x", "y", "pp").includes("At least 50% of y carried a lower figure, and at least 45% carried the same or a higher one"));
t("no judgement words", !/\b(good|bad|fair|unfair|overcharg|cheap|expensive|should)\b/i.test(positionSentence(offerPosition(c, 52), "x", "y", "usd")));
const nat = d.national.purchase.origination_charges_usd; p = offerPosition(nat, nat.percentiles["50"]); t("national median sits at 50", p.at_or_below_at_most === 50 || nat.percentiles["45"] === nat.percentiles["50"]);
t("ties: zero charge", (() => { const q = offerPosition(nat, 0); return q.below_at_least === 0; })());
t("every lender cell has 19 percentiles", d.lenders.every(L => Object.values(L.cells).every(cl => Object.values(cl).every(f => Object.keys(f.percentiles).length === 19))));
const T = { last_week: "2024-01-08", weeks: { "2024-01-01": { "30": 7.2 }, "2024-01-08": { "30": 7.3, "15": 6.6 } } };
t("apor: week on or before", aporLookup(T, "2024-01-07", 30).rate_pct === 7.2 && aporLookup(T, "2024-01-08", 30).week === "2024-01-08");
t("apor: nothing before the table, nothing long after it, nothing for a missing term", aporLookup(T, "2023-12-31", 30) === null && aporLookup(T, "2024-01-22", 30) === null && aporLookup(T, "2024-01-02", 15) === null && aporLookup(null, "2024-01-02", 30) === null);
console.log(`offer position: ${ok} of ${n} checks`); process.exit(ok === n ? 0 : 1);
