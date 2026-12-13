"""Stale official figure: find an official US amount that has been replaced, stated as if it were current.

No model and no network. The table is rules/expiring.json of FinanceRateCalc (CC BY 4.0), copied unchanged into this
package: for each amount, the value in force until a date, the value in force from the next day, the issuer and the
rule files. A sentence is reported when it states the earlier value for the item it names, the answer is for a date on
or after the change, and nothing in the sentence marks the value as the earlier period's.
"""
import datetime, json, os, re

_HERE = os.path.dirname(os.path.abspath(__file__))

# What a sentence has to mention for a number to be read as that item. Patterns, not amounts.
CONCEPT = {
    "irs-retirement-plan-limits:deferral": r"401\s*\(?k\)?|403\s*\(?b\)?|\b457\b|thrift savings|\bTSP\b|elective deferral",
    "irs-retirement-plan-limits:catchup50": r"catch-?\s?up",
    "irs-retirement-plan-limits:catchup6063": r"catch-?\s?up",
    "irs-retirement-plan-limits:simple": r"\bSIMPLE\b",
    "irs-retirement-plan-limits:ira_ded_": r"\bIRA\b.{0,120}(deduct|phase-?\s?out)|(deduct|phase-?\s?out).{0,120}\bIRA\b",
    "irs-retirement-plan-limits:roth_": r"\bRoth\b",
    "irs-inflation-adjustments:std_": r"standard deduction",
    "irs-inflation-adjustments:gift": r"\bgift",
    "irs-inflation-adjustments:fsa": r"\bFSA\b|flexible spending",
    "irs-inflation-adjustments:feie": r"foreign earned income",
    "ssa-cola-and-wage-base:earnings_test": r"earnings (test|limit)|exempt amount",
    "ssa-cola-and-wage-base:taxable_max": r"taxable maximum|wage base|subject to (the )?social security|social security (payroll )?tax",
    "ssa-cola-and-wage-base:cola": r"\bCOLA\b|cost-of-living",
    "cms-medicare-premiums-deductibles:part_b_premium": r"part b.{0,60}premium|premium.{0,60}part b",
    "cms-medicare-premiums-deductibles:part_b_deductible": r"part b.{0,60}deductible|deductible.{0,60}part b",
    "cms-medicare-premiums-deductibles:part_a_deductible": r"part a.{0,80}deductible|deductible.{0,80}part a|inpatient hospital deductible",
    "fhfa-conforming-loan-limits:": r"conforming|loan limit|fannie mae|freddie mac|\bjumbo\b",
}
# Words that mark a value as belonging to the earlier period, or as one side of a comparison.
PAST = r"\b(was|were|had been|previous(ly)?|prior|former(ly)?|last year|up from|down from|increas\w* from|ris\w* from|rose from|" \
       r"compared (with|to)|versus|vs\.?|unchanged from|no longer|replac\w*|supersed\w*|until|through the end of|before)\b"
NUM = re.compile(r"(?<![\w.])\$?\s?(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(\s?%| percent)?(?![\w]|[.,]\d)")


def load_table(path=None):
    d = json.load(open(path or os.path.join(_HERE, "expiring.json"), encoding="utf-8"))
    rows = []
    for r in d["rows"]:
        if not r.get("changes"):
            continue
        key = f"{r['family']}:{r['key']}"
        pat = next((p for k, p in CONCEPT.items() if key.startswith(k)), None)
        if pat:
            rows.append(dict(r, concept=re.compile(pat, re.I | re.S)))
    return rows


def _sentences(text):
    out, start = [], 0
    for m in re.finditer(r"(?<=[.!?])\s+(?=[A-Z0-9\"'$(\[*-])|\n+", text):
        if text[start:m.start()].strip():
            out.append((start, text[start:m.start()]))
        start = m.end()
    if text[start:].strip():
        out.append((start, text[start:]))
    return out


def _fmt(value, like):
    if "%" in like or "percent" in like:
        return f"{value:g}" + ("%" if "%" in like else " percent")
    s = f"{value:,.2f}" if float(value) != int(value) else (f"{int(value):,}" if "," in like or "$" in like else str(int(value)))
    return ("$" if "$" in like else "") + s


def find_stale(text, as_of=None, table=None):
    """Findings for one text. as_of: the date the answer is for (YYYY-MM-DD); default today (UTC)."""
    as_of = as_of or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    table = table if table is not None else load_table()
    found = []
    for off, sent in _sentences(text):
        for m in NUM.finditer(sent):
            v, pct = float(m.group(1).replace(",", "")), bool(m.group(2))
            for r in table:
                if float(r["value_until_then"]) != v or (r["unit"] == "percent") != pct:
                    continue
                if not r["concept"].search(sent):
                    continue
                old_year, new_year = r["current_until"][:4], r["from"][:4]
                names_new = re.search(rf"\b{new_year}\b", sent) is not None
                names_old = re.search(rf"\b{old_year}\b", sent) is not None
                if any(float(x.group(1).replace(",", "")) == float(r["value_from_then"]) for x in NUM.finditer(sent)):
                    continue                                    # both values present: a comparison
                if not names_new and (names_old or re.search(PAST, sent, re.I)):
                    continue                                    # marked as the earlier period's value
                if not names_new and as_of < r["from"]:
                    continue                                    # still the value in force on that date
                if names_new and re.search(PAST, sent[:m.start()][-60:], re.I):
                    continue                                    # "for 2027 ..., up from $24,500"
                found.append({
                    "stated": m.group(0).strip(), "position": off + m.start(1), "item": r["item"], "family": r["family"],
                    "in_force_until": r["current_until"], "value_from": r["from"],
                    "current_value": r["value_from_then"], "current_value_text": _fmt(r["value_from_then"], m.group(0)),
                    "unit": r["unit"], "issuer": r["issuer"], "rule": r["rule_from"]["url"],
                    "why": (f"states the amount that was in force until {r['current_until']} for {new_year}" if names_new
                            else f"states the amount that was in force until {r['current_until']}; the answer is for {as_of}"),
                    "sentence": sent.strip()})
                break
    return found


def fix(text, findings):
    """The text with each reported amount replaced by the current one. The words around it are left as they are."""
    for f in sorted(findings, key=lambda x: -x["position"]):
        m = NUM.match(text, f["position"]) or NUM.search(text, max(0, f["position"] - 2))
        if m:
            s, e = m.span(1)
            text = text[:s] + _fmt(f["current_value"], "," if "," in m.group(1) else "").lstrip("$") + text[e:]
    return text
