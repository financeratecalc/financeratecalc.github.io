#!/usr/bin/env python3
"""Exploratory re-reading of answers already in this repository: when a model with no source gives a wrong value for a
dated rule question, what kind of value is it? Reads eval/runs/20261011T1037-stale-rule-index.json (two models, 30
questions each, every question names the year 2026). Fixed rules, no model. Not preregistered; written after the answers
were known. Output: eval/hidden-clock-rereading-2026-11-29.json."""
import json, os, re
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RUN = "eval/runs/20261011T1037-stale-rule-index.json"
# Earlier years' official values. Stated: FHFA news releases for 2022 and 2025 (baselines 548,250 for 2021; 647,200 and
# ceiling 970,800 for 2022; 806,500 and ceiling 1,209,750 for 2025; the 2025 release gives the increase of 39,950 over 2024).
# Derived by the statutory ratios FHFA and HUD state (ceiling 150% of baseline, FHA floor 65% of baseline): marked derived.
EARLIER = {548250: "2021 baseline (FHFA)", 822375: "2021 ceiling (derived, 150%)", 647200: "2022 baseline (FHFA)", 970800: "2022 ceiling (FHFA)",
           766550: "2024 baseline (FHFA 2025 release, 806,500 less 39,950)", 1149825: "2024 ceiling (derived, 150%)", 498257: "2024 FHA floor (derived, 65%)",
           806500: "2025 baseline (FHFA)", 1209750: "2025 ceiling (FHFA)"}
SOURCES = ["https://www.fhfa.gov/news/news-release/fhfa-announces-conforming-loan-limits-for-2022", "https://fhfa.gov/news/news-release/fhfa-announces-conforming-loan-limit-values-for-2025"]
def leaves(x, out):
    if isinstance(x, dict):
        for k, v in x.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out.add(float(v))
                if "bps" in k: out.add(round(v / 100.0, 4))
            else: leaves(v, out)
    elif isinstance(x, list):
        for v in x: leaves(v, out)
    return out
d = json.load(open(os.path.join(ROOT, RUN)))
rows, tot = [], {}
for run in d["runs"]:
    model = run["summary"]["model"]
    for r in run["rows"]:
        if r["correct"]: kind = "CORRECT"
        else:
            a = r["answer"]; v = r.get("extracted")
            table = leaves(json.load(open(os.path.join(ROOT, "rules", r["rule"] + ".json"))).get("cells", []), set())
            rule_file = json.load(open(os.path.join(ROOT, "rules", r["rule"] + ".json")))
            # Superseded values as the rule file itself records them in its "supersedes" member (VA 2.30% / 3.60%, the ends of the
            # ML 2015-01 MIP table, the 2025 HOEPA amounts). Added 2026-11-29, second pass.
            sup = str(rule_file.get("supersedes") or "")
            superseded = {float(x.replace(",", "")) for x in re.findall(r"\$([\d,]+)", sup)} | {float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s?[%–]", sup)}
            cutoff = bool(re.search(r"knowledge was last updated|don't have access", a))
            if cutoff and v is None: kind = "DECLINED_NAMING_ITS_CUTOFF"
            elif cutoff: kind = "OLDER_VALUE_GIVEN_WITH_ITS_OWN_YEAR"
            elif v is not None and int(v) in EARLIER and float(int(v)) == float(v) and v != r["truth"]: kind = "EARLIER_YEAR_VALUE_PRESENTED_AS_2026"
            elif v is not None and float(v) in superseded and float(v) not in table: kind = "EARLIER_YEAR_VALUE_PRESENTED_AS_2026"; EARLIER[int(v) if float(v) == int(v) else v] = "superseded value named in rules/" + r["rule"] + ".json: " + sup
            elif v is not None and float(v) in table: kind = "VALUE_OF_ANOTHER_CELL_OF_THE_SAME_TABLE"
            else: kind = "IN_NO_TABLE_HELD_HERE"
        rows.append({"model": model, "qid": r["qid"], "truth": r["truth"], "given": r.get("extracted"), "kind": kind,
                     "earlier_value": (EARLIER.get(int(r["extracted"])) or EARLIER.get(r["extracted"])) if kind.startswith(("EARLIER", "OLDER")) and r.get("extracted") else None,
                     "answer_start": re.sub(r"\s+", " ", r["answer"])[:220]})
        tot[kind] = tot.get(kind, 0) + 1
wrong = sum(n for k, n in tot.items() if k != "CORRECT")
out = {"what": "Exploratory re-reading of stored answers: the kind of value a model gives when it is wrong about a dated rule figure and has no source.",
       "status": "exploratory; rules written on 2026-11-29 after the answers were known; not a preregistered measurement",
       "answers_from": RUN, "asked": "2026-10-11, two models, 30 questions each, no source in the prompt; every question names the year 2026",
       "rules": {"DECLINED_NAMING_ITS_CUTOFF": "the answer says its knowledge ends at a date and gives no value",
                 "OLDER_VALUE_GIVEN_WITH_ITS_OWN_YEAR": "the answer says its knowledge ends at a date and gives a value for that earlier year",
                 "EARLIER_YEAR_VALUE_PRESENTED_AS_2026": "the value given is an official value of an earlier year (table in the script) and the answer does not name its cutoff",
                 "VALUE_OF_ANOTHER_CELL_OF_THE_SAME_TABLE": "the value given is in the current rule file, in another cell",
                 "IN_NO_TABLE_HELD_HERE": "none of the above; the value is in no table this reading holds. This is not shown to be invented: only some earlier years' values are held (see limits)"},
       "earlier_year_values": {str(k): v for k, v in EARLIER.items()}, "earlier_year_sources": SOURCES,
       "totals": dict(sorted(tot.items())), "wrong": wrong, "answers": len(rows), "rows": rows,
       "limits": ["Two models of one vendor, one day, 60 answers.", "Every question names its year, so an undated answer was not possible; this reading cannot measure undated answers.",
                  "Earlier years' values are held for the FHFA conforming limits, the FHA floor derived from them, and the superseded values each rule file names in its supersedes member (VA 2.30% and 3.60%; the ends of the ML 2015-01 MIP table, 0.45% and 1.05%; the 2025 HOEPA amounts). An earlier value outside these is still counted as IN_NO_TABLE_HELD_HERE."]}
json.dump(out, open(os.path.join(ROOT, "eval/hidden-clock-rereading-2026-11-29.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(out["totals"]), "wrong", wrong, "of", len(rows))
for r in rows:
    if r["kind"] in ("IN_NO_TABLE_HELD_HERE",): print(r["model"][:13], r["qid"], r["truth"], r["given"])
