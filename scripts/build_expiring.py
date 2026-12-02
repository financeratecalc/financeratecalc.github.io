#!/usr/bin/env python3
"""rules/expiring.json: the amounts in this site's tables that stop being the current ones on a known date, and what
replaces each. Built only from pairs of rule files (<family>-2026.json and <family>-2027.json); nothing is typed here.
Also rules/world-change-calendar.json is checked for shape (it holds dates and official sources, no amounts).

  python3 scripts/build_expiring.py [--check]
"""
import json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAMS = ["irs-retirement-plan-limits", "irs-inflation-adjustments", "ssa-cola-and-wage-base", "cms-medicare-premiums-deductibles", "fhfa-conforming-loan-limits"]
def val(c):
    for k, unit in (("limit_usd", "USD"), ("value_pct", "percent")):
        if k in c: return c[k], unit
    raise SystemExit("cell without a value: " + json.dumps(c)[:120])
def key(c): return c.get("role") or f"{c['area']} / {c['units']} unit"
def build():
    rows = []
    for fam in FAMS:
        a = json.load(open(os.path.join(R, "rules", fam + "-2026.json"))); b = json.load(open(os.path.join(R, "rules", fam + "-2027.json")))
        if a["effective_to"] != "2026-12-31" or b["effective_from"] != "2027-01-01": raise SystemExit(fam + ": dates are not 2026-12-31 / 2027-01-01")
        A = {key(c): c for c in a["cells"]}; B = {key(c): c for c in b["cells"]}
        if set(A) != set(B): raise SystemExit(fam + ": the two years do not hold the same items")
        for k in A:
            (va, u), (vb, _) = val(A[k]), val(B[k])
            rows.append({"family": fam, "item": A[k].get("item") or k, "key": k, "unit": u,
                         "current_until": a["effective_to"], "value_until_then": va, "from": b["effective_from"], "value_from_then": vb,
                         "changes": va != vb, "issuer": b.get("issuer_short") or b["issuer_of_rule"],
                         "rule_until": {"id": a["rule_id"], "url": f"https://financeratecalc.com/rules/{fam}-2026.json", "sha256": a["sha256"]},
                         "rule_from": {"id": b["rule_id"], "url": f"https://financeratecalc.com/rules/{fam}-2027.json", "sha256": b["sha256"], "source_document": b.get("source_document") or b["issuer_of_rule"], "source_url": b.get("source_url")}})
    ch = [r for r in rows if r["changes"]]
    return {"format": "frc-expiring/1",
            "what": "Amounts in this site's rule tables that stop being the current ones at the end of 2026-12-31, with the amount that is in force from 2027-01-01. A system that stored the first amount as 'the current one' is wrong from that day. Items whose amount does not change are listed with changes:false, since their year label still does.",
            "on": "2027-01-01", "items": len(rows), "amounts_that_change": len(ch), "amounts_that_stay": len(rows) - len(ch),
            "how_to_use": "Before stating one of these amounts, compare the date you are answering for with current_until and from. To check a sentence: check_claim_contract on the MCP server with as_of. To ask what is in force on a date: get_rule with on.",
            "not_covered": "Only the five families named in the rows; United States federal figures; nothing here says how any one person is affected.",
            "licence": "CC BY 4.0", "rows": rows}
def main():
    out = json.dumps(build(), indent=1, ensure_ascii=False) + "\n"; p = os.path.join(R, "rules", "expiring.json")
    w = json.load(open(os.path.join(R, "rules", "world-change-calendar.json")))
    for e in w["entries"]:
        for k in ("country", "what", "changes_on", "official_source", "official_url", "read_on", "status"):
            if not e.get(k): raise SystemExit("world calendar entry lacks " + k)
        if any(k.startswith("value") for k in e): raise SystemExit("the world calendar holds dates and sources, not amounts")
    if "--check" in sys.argv:
        if not os.path.exists(p) or open(p).read() != out: raise SystemExit("rules/expiring.json is not current; run scripts/build_expiring.py")
        d = json.loads(out); print(f"expiring.json is current: {d['items']} items, {d['amounts_that_change']} change on {d['on']}; world calendar: {len(w['entries'])} entries"); return
    open(p, "w").write(out); d = json.loads(out); print(d["items"], d["amounts_that_change"], d["amounts_that_stay"])
main()
