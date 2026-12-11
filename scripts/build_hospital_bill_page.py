#!/usr/bin/env python3
"""check-a-hospital-bill.html: an EOB's allowed amount beside the rate the hospital posted for the same plan and service.

Reads data/hospital-rates/index.json (built by scripts/hospital_rates.py; definition in provenance/hospital-rates/DEFINITION.md)
for the list of hospitals; the page loads one hospital's file when it is picked. The matching and comparison are the JS between
the hospital-bill markers, tested by scripts/check_hospital_bill.mjs.   --check compares the page.
"""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "check-a-hospital-bill.html")
IDX = os.path.join(ROOT, "data", "hospital-rates", "index.json")

JS = r'''// hospital-bill:begin
function hbRows(doc, q) {
  // q: code ("CPT 70553"), payer, plan, setting ("inpatient" | "outpatient" | ""). Returns posted rows as objects, as posted.
  var S = doc.strings, out = [];
  doc.rows.forEach(function (r) {
    if (r[0] !== q.code) return;
    if (q.payer && S[r[3]] !== q.payer) return;
    if (q.plan && S[r[4]] !== q.plan) return;
    if (q.setting && r[1] && r[1] !== "both" && r[1] !== q.setting) return;
    out.push({ setting: r[1], modifiers: r[2], payer: S[r[3]], plan: S[r[4]], dollar: r[5], percentage: r[6], algorithm: r[7] === 1, methodology: S[r[8]], description: r.length > 9 ? S[r[9]] : "" });
  });
  return out;
}
function hbCompare(allowed, units, rows) {
  // allowed: the EOB's allowed amount for the line; units: units on the line (default 1). Compares with each posted dollar rate.
  units = units > 0 ? units : 1;
  var dollars = rows.filter(function (r) { return typeof r.dollar === "number"; });
  if (!rows.length) return { verdict: "no_posted_row" };
  if (!dollars.length) return { verdict: "no_dollar_rate", rows: rows.length };
  if (!(allowed >= 0)) return { verdict: "needs_allowed", rows: rows.length };
  var res = dollars.map(function (r) { var posted = r.dollar * units; return { row: r, posted: posted, difference: allowed - posted }; });
  var exact = res.filter(function (x) { return Math.abs(x.difference) < 0.5; });
  var lo = Math.min.apply(null, res.map(function (x) { return x.posted; })), hi = Math.max.apply(null, res.map(function (x) { return x.posted; }));
  return { verdict: exact.length ? "matches_a_posted_rate" : allowed > hi + 0.5 ? "above_every_posted_rate" : allowed < lo - 0.5 ? "below_every_posted_rate" : "between_posted_rates",
           compared: res, lowest: lo, highest: hi, units: units };
}
function hbLetter(v) {
  // v: hospital, file_date, code_label, code, payer, plan, setting, allowed, posted, service_date
  return "Subject: Question about the allowed amount on a claim\n\n" +
    "My explanation of benefits for services at " + v.hospital + (v.service_date ? " on " + v.service_date : "") + " shows an allowed amount of $" + v.allowed.toFixed(2) +
    " for " + v.code + " (" + v.code_label + ").\n\n" +
    "The hospital's standard charges file, posted under 45 CFR 180.50" + (v.file_date ? " and dated " + v.file_date : "") + ", lists a negotiated rate of $" + v.posted.toFixed(2) +
    " for " + v.payer + ", " + v.plan + (v.setting ? ", " + v.setting : "") + ".\n\n" +
    "Please tell me which rate and contract terms were applied to this line and why the allowed amount differs from the posted rate. " +
    "If the posted rate applies, please reprocess the claim and recalculate my share.\n";
}
// hospital-bill:end'''


def page():
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}table{border-collapse:collapse;width:100%;margin:12px 0}td,th{border-bottom:1px solid rgba(255,255,255,.12);padding:7px 8px;text-align:left;font-size:14px;vertical-align:top}label{display:block;margin:10px 0 4px;font-size:14px}input,select{width:100%;max-width:520px;padding:9px;border-radius:6px;border:1px solid rgba(255,255,255,.25);background:rgba(255,255,255,.06);color:inherit;font-size:15px}select option{color:#111}input::placeholder{color:#b9b4a6;opacity:1}textarea{width:100%;min-height:210px;padding:10px;border-radius:6px;background:rgba(255,255,255,.06);color:inherit;border:1px solid rgba(255,255,255,.25);font:14px/1.5 inherit}#o b{font-size:20px}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    idx = json.load(open(IDX, encoding="utf-8"))
    locs = sorted([l for l in idx["locations"] if l["dollar_rows"] > 0], key=lambda l: l["location"].lower())
    opts = "".join(f'<option value="{html.escape(l["path"])}">{html.escape(l["location"])}</option>' for l in locs)
    n_rows = sum(l["dollar_rows"] for l in locs)
    labels = {f"{t} {c}": lab for t, d in idx["codes"].items() for c, lab in d.items()}
    title = "Check a hospital bill: your EOB's allowed amount beside the hospital's posted rate"
    desc = f"Pick the hospital, the service and your plan. The page shows the negotiated rate the hospital posted for that plan under federal price transparency rules, beside the allowed amount on your explanation of benefits. {len(locs)} hospitals, {n_rows:,} posted dollar rates."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | FinanceRateCalc</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="https://financeratecalc.com/check-a-hospital-bill.html">
{style}</head><body>{nav}
<main style="max-width:920px;margin:0 auto;padding:24px 18px">
<h1>Does your insurer's allowed amount match the rate the hospital posted?</h1>
<p>Hospitals must post the rate they negotiated with each insurance plan, for each service. Your explanation of benefits (EOB) shows the "allowed amount" the plan used. The two should usually agree. Pick the hospital, the service code and the plan from your EOB, and type the allowed amount. What you type stays in your browser.</p>
<label for="h">Hospital</label><select id="h"><option value="">Choose a hospital</option>{opts}</select>
<label for="c">Service (the code on your EOB or itemised bill)</label><select id="c" disabled><option value="">Choose a hospital first</option></select>
<label for="p">Insurance company, as the hospital names it</label><select id="p" disabled></select>
<label for="pl">Plan</label><select id="pl" disabled></select>
<label for="s">Setting</label><select id="s"><option value="">Either</option><option value="outpatient">Outpatient (no overnight admission)</option><option value="inpatient">Inpatient (admitted)</option></select>
<label for="a">Allowed amount on your EOB for this line, USD</label><input id="a" inputmode="decimal" placeholder="e.g. 1250.00">
<label for="u">Units on the line (usually 1)</label><input id="u" inputmode="numeric" placeholder="1">
<label for="d">Date of service (optional, for the letter)</label><input id="d" placeholder="e.g. March 4, 2026">
<div id="o" style="margin-top:18px"></div>
<h2>Why a correct claim can still differ</h2>
<ul><li>A hospital can post several lines for one code (a contrast agent, a different room or department, a facility and a professional part). Each is shown with the hospital's own description; match it to the line on your itemised bill.</li>
<li>A modifier on the line (a bilateral procedure, an assistant surgeon, a reduced service) changes the rate. Rows with modifiers are shown separately.</li>
<li>More than one unit, or a service paid as part of a package (a surgery day, an inpatient stay paid by DRG) rather than line by line.</li>
<li>The plan on your card may be a different product from the one you picked; hospitals and insurers name plans differently.</li>
<li>The contract may have changed after the file date shown with the results; stop-loss and outlier terms can raise an inpatient payment.</li>
<li>Rates posted as a percentage or a formula are listed but not compared: the dollar figure depends on the claim.</li></ul>
<p>So a difference is a reason to ask, not proof of an error. The letter this page drafts asks the plan which rate it applied; it does not claim the bill is wrong.</p>
<h2>Where the rates come from</h2>
<p>Each hospital's own machine-readable file, found through the cms-hpt.txt file it must publish (45 CFR 180.50). The rates are copied as posted, for {len(idx["codes"]["CPT"]) + len(idx["codes"]["MS-DRG"])} common services; nothing is averaged or estimated. The file name, its date and its location are shown with every result. Read on {idx["run_at"][:10]}. Definition, registered before the first read: <a href="https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/hospital-rates/DEFINITION.md">DEFINITION.md</a>. Files: <a href="/data/hospital-rates/index.json">index.json</a>.</p>
<p class="small">This page does not rank hospitals or insurers and does not say that any of them broke a rule. FinanceRateCalc takes no money from hospitals, insurers or billing advocates.</p>
</main><script>{JS}
var LABELS = {json.dumps(labels, ensure_ascii=False)}, DOC = null, META = null;
function $(i) {{ return document.getElementById(i); }}
function esc(s) {{ return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) {{ return {{ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }}[c]; }}); }}
function usd(x) {{ return "$" + x.toLocaleString("en-US", {{ minimumFractionDigits: 2, maximumFractionDigits: 2 }}); }}
function fill(sel, items, first) {{ sel.innerHTML = '<option value="">' + first + '</option>' + items.map(function (x) {{ return '<option value="' + esc(x[0]) + '">' + esc(x[1]) + '</option>'; }}).join(""); sel.disabled = !items.length; }}
function uniq(a) {{ return a.filter(function (x, i) {{ return a.indexOf(x) === i; }}).sort(function (x, y) {{ return x.toLowerCase() < y.toLowerCase() ? -1 : 1; }}); }}
$("h").addEventListener("change", function () {{
  DOC = null; $("o").innerHTML = ""; if (!this.value) return;
  $("o").innerHTML = "<p class=small>Loading this hospital's posted rates.</p>";
  fetch("/" + this.value).then(function (r) {{ if (!r.ok) throw new Error(r.status); return r.json(); }}).then(function (d) {{
    DOC = d; var codes = uniq(d.rows.map(function (r) {{ return r[0]; }}));
    fill($("c"), codes.map(function (c) {{ return [c, c.replace("CPT ", "").replace("MS-DRG ", "DRG ") + ": " + (LABELS[c] || "")]; }}), "Choose a service (" + codes.length + " posted)");
    fill($("p"), [], ""); fill($("pl"), [], ""); show();
  }}).catch(function (e) {{ $("o").innerHTML = "<p class=small>This hospital's file could not be loaded (" + esc(e.message) + ").</p>"; }});
}});
$("c").addEventListener("change", function () {{
  if (!DOC) return; var c = this.value, S = DOC.strings;
  fill($("p"), uniq(DOC.rows.filter(function (r) {{ return r[0] === c; }}).map(function (r) {{ return S[r[3]]; }})).map(function (x) {{ return [x, x]; }}), "Choose the insurance company");
  fill($("pl"), [], ""); show();
}});
$("p").addEventListener("change", function () {{
  var c = $("c").value, p = this.value, S = DOC.strings;
  fill($("pl"), uniq(DOC.rows.filter(function (r) {{ return r[0] === c && S[r[3]] === p; }}).map(function (r) {{ return S[r[4]]; }})).map(function (x) {{ return [x, x]; }}), "Any plan of this insurer");
  show();
}});
["pl", "s", "a", "u", "d"].forEach(function (k) {{ $(k).addEventListener("input", show); $(k).addEventListener("change", show); }});
function show() {{
  var o = $("o"); if (!DOC || !$("c").value || !$("p").value) {{ if (DOC) o.innerHTML = "<p class=small>Choose the service and the insurance company.</p>"; return; }}
  var q = {{ code: $("c").value, payer: $("p").value, plan: $("pl").value, setting: $("s").value }}, rows = hbRows(DOC, q);
  var allowed = parseFloat(String($("a").value).replace(/[,$\\s]/g, "")), units = parseFloat($("u").value) || 1, r = hbCompare(allowed, units, rows);
  var ch = DOC.charges, gross = [], cash = [];
  Object.keys(ch).forEach(function (k) {{ if (k.indexOf(q.code + "|") === 0) {{ if (ch[k][1] != null) gross.push(ch[k][1]); if (ch[k][2] != null) cash.push(ch[k][2]); }} }});
  var src = '<p class=small>Source: ' + esc(DOC.location) + ' standard charges file' + (DOC.last_updated_on ? ', dated ' + esc(DOC.last_updated_on) : '') + ', read ' + esc(DOC.read_at.slice(0, 10)) + '. <a href="' + esc(DOC.file) + '">File</a> (' + Math.round(DOC.file_bytes / 1e6) + ' MB).</p>';
  var table = "<table><thead><tr><th>Plan</th><th>Hospital\'s line</th><th>Setting</th><th>Modifiers</th><th>Posted rate</th><th>Method</th></tr></thead><tbody>" + rows.slice(0, 60).map(function (x) {{
    var rate = typeof x.dollar === "number" ? usd(x.dollar) : x.percentage != null ? x.percentage + "% (a percentage)" : x.algorithm ? "a formula (not a dollar figure)" : "";
    return "<tr><td>" + esc(x.plan) + "</td><td>" + esc(x.description) + "</td><td>" + esc(x.setting) + "</td><td>" + esc(x.modifiers) + "</td><td>" + rate + "</td><td>" + esc(x.methodology) + "</td></tr>"; }}).join("") + "</tbody></table>" + (rows.length > 60 ? "<p class=small>" + rows.length + " rows; pick a plan to narrow them.</p>" : "");
  var ctx = (gross.length ? "<p class=small>For comparison: the hospital's list price (gross charge) for this service is " + usd(Math.min.apply(null, gross)) + (gross.length > 1 ? " to " + usd(Math.max.apply(null, gross)) : "") + (cash.length ? "; its cash price is " + usd(Math.min.apply(null, cash)) + (cash.length > 1 ? " to " + usd(Math.max.apply(null, cash)) : "") : "") + ".</p>" : "");
  var head = "";
  if (r.verdict === "no_posted_row") head = "<p>The hospital posted no rate for this service with this insurer" + (q.plan ? " and plan" : "") + (q.setting ? " in this setting" : "") + ".</p>";
  else if (r.verdict === "no_dollar_rate") head = "<p>The hospital posted this rate as a percentage or a formula, not a dollar amount, so there is nothing to compare your EOB with. The rows are below.</p>";
  else if (r.verdict === "needs_allowed") head = "<p>Posted dollar rates: " + usd(Math.min.apply(null, rows.filter(function (x) {{ return typeof x.dollar === "number"; }}).map(function (x) {{ return x.dollar; }}))) + " and up. Type the allowed amount from your EOB to compare.</p>";
  else {{
    var say = {{ matches_a_posted_rate: "Your allowed amount matches a posted rate.", above_every_posted_rate: "Your allowed amount is higher than every posted rate shown.", below_every_posted_rate: "Your allowed amount is lower than every posted rate shown.", between_posted_rates: "Your allowed amount falls between the posted rates shown." }}[r.verdict];
    head = "<p><b>" + say + "</b></p><p>Posted rate" + (units > 1 ? " times " + units + " units" : "") + ": " + (r.lowest === r.highest ? usd(r.lowest) : usd(r.lowest) + " to " + usd(r.highest)) + ". Your EOB: " + usd(allowed) + ".</p>";
    if (r.verdict !== "matches_a_posted_rate") {{
      var nearest = r.compared.slice().sort(function (x, y) {{ return Math.abs(x.difference) - Math.abs(y.difference); }})[0];
      var letter = hbLetter({{ hospital: DOC.location, file_date: DOC.last_updated_on, code_label: LABELS[q.code] || "", code: q.code, payer: nearest.row.payer, plan: nearest.row.plan, setting: nearest.row.setting, allowed: allowed, posted: nearest.row.dollar, service_date: $("d").value.trim() }});
      head += "<p>A question you can send to your plan (member portal message or the address on the EOB), using the posted rate nearest your EOB:</p><textarea readonly>" + esc(letter) + "</textarea>";
    }}
  }}
  o.innerHTML = head + table + ctx + src;
}}
</script></body></html>
'''


def main():
    out = page()
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == out
        print("hospital bill page:", "matches" if ok else "differs from the builder"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(out); print("wrote", OUT)


if __name__ == "__main__":
    main()
