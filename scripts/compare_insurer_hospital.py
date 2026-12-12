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


def insurer_cells2(doc, via):
    """Second read (Addendum 2): cells keyed by location; via is 'npi' or 'ein'."""
    cells = {}
    for code, loc, v, typ, rate, bclass, sc, mods, exp, npis, tin, bn, ng in doc["rows"]:
        if v != via or bclass != "institutional" or mods or typ not in ("negotiated", "fee schedule") or not isinstance(rate, (int, float)): continue
        cells.setdefault((loc, code, setting_of_insurer(code, sc)), set()).add(round(float(rate), 2))
    return cells


def valid_npis():
    """Addendum 3: an NPI counts for a location only through a shared word that is not part of the location's city."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("ir", os.path.join(ROOT, "scripts", "insurer_rates.py")); ir = importlib.util.module_from_spec(spec); spec.loader.exec_module(ir)
    nd = json.load(open(os.path.join(ROOT, "provenance", "insurer-rates", "hospital-npis.json"))); ok = set()
    for l in nd["locations"]:
        words = ir.distinctive(l["location"]) - set(re.findall(r"[a-z]+", l.get("city", "").lower()))
        for r in l.get("kept", []):
            if any(words & ir.distinctive(n) for n in [r["name"]] + r.get("other_names", [])): ok.add((l["location"], r["npi"]))
    return ok


def compare2(ins_doc, locations):
    ok = valid_npis(); dropped = sorted({(r[1], r[9]) for r in ins_doc["rows"] if r[2] == "npi" and (r[1], r[9]) not in ok})
    ins_doc = dict(ins_doc, rows=[r for r in ins_doc["rows"] if r[2] != "npi" or (r[1], r[9]) in ok])
    print("addendum 3: NPI matches dropped:", dropped[:20])
    by = {v: insurer_cells2(ins_doc, v) for v in ("npi", "ein")}; cells = []
    for loc in locations:
        hc = hospital_cells(loc["doc"]); name = loc["location"]
        keys = {(c, s) for (l, c, s) in by["npi"] if l == name} | {(c, s) for (l, c, s) in by["ein"] if l == name} | set(hc)
        for c, s in sorted(keys):
            i = sorted(by["npi"].get((name, c, s), set())); e = sorted(by["ein"].get((name, c, s), set())); h = hc.get((c, s), {})
            cells.append({"location": name, "code": c, "setting": s, "insurer_rates_by_npi": i, "insurer_rates_by_ein_only": e, "hospital_rates": sorted(h),
                          "hospital_plans": sorted({p for v in h.values() for p in v}), "outcome": outcome(i, list(h)), "outcome_ein": outcome(e, list(h))})
    return cells


def main2(private_out, ins_name="uhc-choice-plus-npi.json", anon_name="comparison-npi-anonymous.json"):
    ins = json.load(open(os.path.join(ROOT, "data", "insurer-rates", ins_name)))
    idx = json.load(open(os.path.join(ROOT, "data", "hospital-rates", "index.json")))
    locs = [{"location": l["location"], "doc": json.load(open(os.path.join(ROOT, l["path"])))} for l in idx["locations"]]
    cells = compare2(ins, locs)
    json.dump({"insurer_file": ins["file"], "institutional_npis": ins.get("institutional_npis"), "cells": cells}, open(private_out, "w"), indent=1)
    def cnt(key):
        out = {}
        for c in cells: out[c[key]] = out.get(c[key], 0) + 1
        return out
    both = [c for c in cells if c["outcome"] in ("same_rate_on_both_sides", "both_post_none_equal")]
    anon = {"id": "frc:insurer-rates:comparison-npi", "definition": "provenance/insurer-rates/DEFINITION.md + ADDENDUM-1 + ADDENDUM-2 + ADDENDUM-3", "insurer_file": ins["file"],
            "hospital_rates_run": idx["run_at"], "cells": len(cells), "outcomes_by_npi": cnt("outcome"), "outcomes_by_ein_only": cnt("outcome_ein"),
            "locations_with_a_cell_posted_on_both_sides_by_npi": len({c["location"] for c in both}),
            "note": "Cell = hospital location x code x setting. No hospital names here."}
    json.dump(anon, open(os.path.join(ROOT, "provenance", "insurer-rates", anon_name), "w"), indent=1)
    print(json.dumps(anon, indent=1))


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
    if "--selftest" in sys.argv: selftest()
    elif "--npi" in sys.argv: main2(*sys.argv[2:5])
    else: main(sys.argv[1])
