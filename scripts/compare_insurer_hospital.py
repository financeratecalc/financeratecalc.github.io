#!/usr/bin/env python3
"""Compare UnitedHealthcare Choice Plus rates (insurer file) with UnitedHealthcare commercial rates posted by each hospital.
Definition: provenance/insurer-rates/DEFINITION.md and ADDENDUM-1.md.

    python3 scripts/compare_insurer_hospital.py PRIVATE_OUT.json     writes cell-level results (names hospitals) to PRIVATE_OUT,
                                                                     and the anonymous counts to provenance/insurer-rates/comparison-anonymous.json
    python3 scripts/compare_insurer_hospital.py --selftest
"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCLUDE = re.compile(r"medicare|medicaid|community|snp|special needs|chip|coverkids|exchange|marketplace|hix|compass|dual|advantage|\bma\b|mapd|kidscare", re.I)
TOL = 1.0


def setting_of_insurer(code, service_codes):
    if code.startswith("MS-DRG"): return "inpatient"
    sc = set(filter(None, (service_codes or "").split(",")))
    return "inpatient" if sc == {"21"} else "outpatient"


def insurer_cells(doc):
    cells = {}
    for code, tin, typ, rate, bclass, sc, mods, exp, arr in doc["rows"]:
        if bclass != "institutional" or mods or typ not in ("negotiated", "fee schedule") or not isinstance(rate, (int, float)): continue
        cells.setdefault((tin, code, setting_of_insurer(code, sc)), set()).add(round(float(rate), 2))
    return cells


def hospital_cells(h):
    S = h["strings"]; cells = {}
    for r in h["rows"]:
        code, st, mods, payer, plan, dollar = r[0], r[1], r[2], S[r[3]], S[r[4]], r[5]
        if dollar is None or mods: continue
        if not re.search(r"united|uhc", payer, re.I) or EXCLUDE.search(payer + " " + plan): continue
        for s in (["inpatient", "outpatient"] if st in ("both", "") else [st]):
            cells.setdefault((code, s), {}).setdefault(round(float(dollar), 2), set()).add(plan)
    return cells


def outcome(ins, hos):
    if ins and hos:
        return "same_rate_on_both_sides" if any(abs(a - b) <= TOL for a in ins for b in hos) else "both_post_none_equal"
    return "insurer_only" if ins else "hospital_only"


def compare(ins_doc, locations):
    ic = insurer_cells(ins_doc); cells = []
    for loc in locations:
        tin = loc["tin"]; hc = hospital_cells(loc["doc"])
        keys = {(c, s) for (t, c, s) in ic if t == tin} | set(hc)
        for c, s in sorted(keys):
            i = sorted(ic.get((tin, c, s), set())); h = hc.get((c, s), {})
            cells.append({"location": loc["location"], "tin": tin, "code": c, "setting": s, "insurer_rates": i, "hospital_rates": sorted(h),
                          "hospital_plans": sorted({p for v in h.values() for p in v}), "outcome": outcome(i, list(h))})
    return cells


def counts(cells):
    out = {}
    for c in cells: out[c["outcome"]] = out.get(c["outcome"], 0) + 1
    both = [c for c in cells if c["outcome"] == "both_post_none_equal"]
    gaps = sorted(min(abs(a - b) / b for a in c["insurer_rates"] for b in c["hospital_rates"] if b) for c in both) if both else []
    return {"cells": len(cells), "outcomes": out,
            "both_sides_post": out.get("same_rate_on_both_sides", 0) + out.get("both_post_none_equal", 0),
            "nearest_relative_gap_when_none_equal": {"median": gaps[len(gaps) // 2] if gaps else None, "share_over_10pct": round(sum(g > .10 for g in gaps) / len(gaps), 3) if gaps else None}}


def main(private_out):
    ins = json.load(open(os.path.join(ROOT, "data", "insurer-rates", "uhc-choice-plus.json")))
    idx = json.load(open(os.path.join(ROOT, "data", "hospital-rates", "index.json")))
    locs, left_out = [], []
    for l in idx["locations"]:
        m = re.search(r"/(\d{9})[-_]", l["file"])
        if not m: left_out.append("a location whose file name has no EIN"); continue
        locs.append({"location": l["location"], "tin": m.group(1), "doc": json.load(open(os.path.join(ROOT, l["path"])))})
    cells = compare(ins, locs)
    json.dump({"insurer_file": ins["file"], "cells": cells}, open(private_out, "w"), indent=1)
    by_loc = {}
    for c in cells: by_loc.setdefault(c["location"], []).append(c)
    per = sorted((counts(v) for v in by_loc.values()), key=lambda x: -x["cells"])
    anon = {"id": "frc:insurer-rates:comparison", "definition": "provenance/insurer-rates/DEFINITION.md + ADDENDUM-1.md", "insurer_file": ins["file"],
            "hospital_rates_run": idx["run_at"], "locations_compared": len(locs), "left_out": left_out, "all": counts(cells),
            "per_location_without_names": [{k: v for k, v in p.items()} for p in per],
            "note": "Cell = hospital location x code x setting. Locations sharing one EIN are compared with the same insurer rows. No hospital names here."}
    json.dump(anon, open(os.path.join(ROOT, "provenance", "insurer-rates", "comparison-anonymous.json"), "w"), indent=1)
    print(json.dumps(anon["all"], indent=1))


def selftest():
    ins = {"rows": [["CPT 70553", "1", "negotiated", 800, "institutional", "22", "", "", "ffs"], ["CPT 70553", "1", "negotiated", 900, "professional", "", "", "", "ffs"],
                    ["MS-DRG 470", "1", "negotiated", 30000, "institutional", "21", "", "", "ffs"], ["CPT 99213", "1", "percentage", 60, "institutional", "", "", "", "ffs"],
                    ["CPT 80053", "1", "negotiated", 40, "institutional", "", "", "", "ffs"]]}
    h = {"strings": ["", "UnitedHealthcare", "Choice Plus", "UHC Medicare Advantage", "Aetna", "PPO"],
         "rows": [["CPT 70553", "outpatient", "", 1, 2, 800.4], ["MS-DRG 470", "inpatient", "", 1, 2, 28000], ["MS-DRG 470", "inpatient", "", 1, 3, 30000],
                  ["CPT 85025", "both", "", 1, 2, 20], ["CPT 80053", "outpatient", "", 4, 5, 40]]}
    cells = {(c["code"], c["setting"]): c["outcome"] for c in compare(ins, [{"location": "X", "tin": "1", "doc": h}])}
    ok = [cells[("CPT 70553", "outpatient")] == "same_rate_on_both_sides", cells[("MS-DRG 470", "inpatient")] == "both_post_none_equal",
          cells[("CPT 85025", "outpatient")] == "hospital_only" and cells[("CPT 85025", "inpatient")] == "hospital_only",
          cells[("CPT 80053", "outpatient")] == "insurer_only", ("CPT 99213", "outpatient") not in cells]
    print("insurer vs hospital selftest:", sum(ok), "of", len(ok)); sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main(sys.argv[1])
