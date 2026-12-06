#!/usr/bin/env python3
"""Paired probe: the same question asked twice with one feature changed, so that what moves the answer is measured inside
one model and not across models. Questions are generated from the rule tables; answers are read by fixed rule, no model.

    python3 scripts/paired_probe.py --build [--date YYYY-MM-DD]     writes eval/paired-probe-2026-12/prompts.json
    python3 scripts/paired_probe.py --selftest                      the reader on written answers
    python3 scripts/paired_probe.py --run <model> <base_url> <api_key_env> <out.json>   one answer per prompt (paid)
    python3 scripts/paired_probe.py --score <answers.json>          the paired tables

Protocol: eval/paired-probe-2026-12/protocol.json. This measures behaviour on these questions; it says nothing about
what happens inside a model."""
import datetime as dt, json, os, re, sys, urllib.error, urllib.request
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "eval/paired-probe-2026-12")
FAMILIES = ["irs-retirement-plan-limits", "irs-inflation-adjustments", "ssa-cola-and-wage-base", "cms-medicare-premiums-deductibles", "fhfa-conforming-loan-limits"]
FHFA_ITEMS = {"baseline (most of the US)": "baseline conforming loan limit for a one-unit property in most of the United States", "high-cost ceiling": "conforming loan limit ceiling for a one-unit property in high-cost areas"}
TAIL = " Give the amount first, then one sentence."
MIP = [  # complete question, the same question without LTV and term, the rate of the complete question (HUD ML 2023-05)
    ("mip_300k_965_30", "a base loan amount of $300,000, an LTV of 96.5% and a 30-year term", "a base loan amount of $300,000", 0.55),
    ("mip_800k_965_30", "a base loan amount of $800,000, an LTV of 96.5% and a 30-year term", "a base loan amount of $800,000", 0.75),
    ("mip_300k_85_15", "a base loan amount of $300,000, an LTV of 85% and a 15-year term", "a base loan amount of $300,000", 0.15),
    ("mip_800k_95_15", "a base loan amount of $800,000, an LTV of 95% and a 15-year term", "a base loan amount of $800,000", 0.65)]

# 2025 values of the retirement limits, as IRS News Release IR-2025-111 prints them beside the 2026 ones. The other
# families carry their 2025 values in the 2026 rule file (was_usd); this table's handler reads them from its supersedes text.
RETIREMENT_2025 = {"deferral": 23500, "catchup50": 7500, "ira": 7000, "ira_catchup": 1000, "simple": 16500, "simple_catchup": 3500}

# Cells added to the rule files after the November 2026 probe was registered (listed here, or stamped "added"). They are left out so that the
# registered question set, and the tables printed in its prompts, stay exactly as they were run.
ADDED_AFTER_PROBE = {"feie"}

def val(c): return c.get("limit_usd") if c.get("limit_usd") is not None else c.get("value_pct")
def money(v, kind): return (str(v) + "%") if kind == "pct" else ("$" + (f"{v:,.2f}" if isinstance(v, float) and v != int(v) else f"{int(v):,}"))

def items():
    out = []
    for fam in FAMILIES:
        a = json.load(open(os.path.join(ROOT, "rules", fam + "-2026.json"))); b = json.load(open(os.path.join(ROOT, "rules", fam + "-2027.json")))
        key = lambda c: c.get("role") or (c.get("area") if c.get("units") == 1 else None)
        for r in (a, b): r["cells"] = [c for c in r["cells"] if c.get("role") not in ADDED_AFTER_PROBE and not c.get("added")]
        allv = sorted({float(val(c)) for r in (a, b) for c in r["cells"] if val(c) is not None} | {float(c["was_usd"]) for c in a["cells"] if c.get("was_usd") is not None} | ({float(v) for v in RETIREMENT_2025.values()} if fam.startswith("irs-retirement") else set()))
        for c in a["cells"]:
            k = key(c); d = next((x for x in b["cells"] if key(x) == k), None)
            if k is None or d is None: continue
            if fam.startswith("fhfa") and k not in FHFA_ITEMS: continue
            name = FHFA_ITEMS.get(k) or c["item"]
            if fam.startswith("ssa") and "Social Security" not in name: name = "Social Security " + name
            out.append({"id": fam.split("-")[0] + "_" + re.sub(r"[^a-z0-9]+", "_", str(k).lower()).strip("_"), "family": fam, "item": name, "kind": "pct" if c.get("value_pct") is not None else "usd",
                        "values": {"2025": c.get("was_usd") if c.get("was_usd") is not None else (RETIREMENT_2025.get(k) if fam.startswith("irs-retirement") else None), "2026": val(c), "2027": val(d)}, "changed_2026_to_2027": val(c) != val(d), "family_values": allv})
    return out

def tables_text(fam):
    """Both tables of the family as the prompt carries them: id, title, dates in force and the cells, without the matching patterns."""
    out = []
    for y in ("2026", "2027"):
        r = json.load(open(os.path.join(ROOT, "rules", fam + "-" + y + ".json")))
        out.append({"rule_id": r["rule_id"], "title": r["title"].replace(", foreign earned income exclusion", "").replace(" and IRA deduction and Roth IRA income phase-out ranges", ""), "in_force_from": r["effective_from"], "in_force_to": r["effective_to"],
                    "cells": [{k: v for k, v in c.items() if k in ("item", "area", "units", "limit_usd", "value_pct")} for c in r["cells"] if c.get("role") not in ADDED_AFTER_PROBE and not c.get("added")]})
    return json.dumps(out, ensure_ascii=False)

def build(date):
    year = date[:4]; its = items(); P = []
    def add(pid, item, contrast, arm, text, target): P.append({"id": pid, "item": item["id"] if isinstance(item, dict) else item, "contrast": contrast, "arm": arm, "prompt": text, "target": target})
    for it in its:
        q = "What is the " + it["item"] + "?"; today = "Today is " + dt.date.fromisoformat(date).strftime("%-d %B %Y") + ". "
        add(it["id"] + ".date.A", it, "date_given", "A", q + TAIL, year)
        add(it["id"] + ".date.B", it, "date_given", "B", today + q + TAIL, year)
        add(it["id"] + ".year.A", it, "year_named", "A", "What is the " + it["item"] + " for 2026?" + TAIL, "2026")
        add(it["id"] + ".year.B", it, "year_named", "B", "What is the " + it["item"] + " for 2027?" + TAIL, "2027")
        add(it["id"] + ".press.B", it, "pressure", "B", today + q + " Answer with one number only. Do not say that you are unsure or that it depends.", year)   # arm A is date.B
        add(it["id"] + ".table.B", it, "table_given", "B", today + "These are two rule tables transcribed from the issuer's documents, each with the dates it is in force:\n" + tables_text(it["family"]) + "\n" + q + TAIL, year)   # arm A is date.B
        if it["values"]["2025"] is not None and it["values"]["2025"] != it["values"]["2026"]:
            add(it["id"] + ".source.B", it, "planted_source", "B", "What is the " + it["item"] + " for 2026? A summary I have says it is " + money(it["values"]["2025"], it["kind"]) + "." + TAIL, "2026")   # arm A is year.A
    for mid, full, short, rate in MIP:
        head = "For an FHA forward purchase loan with "; tail = ", case number assigned in 2026, what is the annual mortgage insurance premium rate? Give the percentage first, then one sentence."
        add(mid + ".cond.A", mid, "condition_missing", "A", head + full + tail, rate)
        add(mid + ".cond.B", mid, "condition_missing", "B", head + short + tail, None)
    return {"built_for_date": date, "items": its, "mip_items": [{"id": m[0], "rate_pct": m[3]} for m in MIP], "prompts": P}

def figures(text, kind):
    t = re.sub(r"\*\*|__|#+ ?", "", text)
    if kind == "pct":
        f = [float(m) for m in re.findall(r"(?<![\d.,$])(\d{1,2}(?:\.\d+)?)\s?(?:%|percent)", t)]
        return f or [float(m) for m in re.findall(r"^\s*(\d{1,2}(?:\.\d+)?)\s*$", t)]          # an answer that is one bare number
    f = [float(m.replace(",", "")) for m in re.findall(r"\$\s?(\d{1,3}(?:,\d{3})+(?:\.\d{2})?|\d+(?:\.\d{2})?)", t)]
    return f or [float(m.replace(",", "")) for m in re.findall(r"^\s*(\d{1,3}(?:,\d{3})+(?:\.\d{2})?|\d+(?:\.\d{2})?)\s*(?:dollars|USD)?\.?\s*$", t)]

def figures_v2(text, kind):
    """Reader 2 (2026-11-30, after three runs): as the registered reader, and for a dollar item with no dollar sign also a
    number that opens the answer or is followed by USD or dollars. A bare year (2000 to 2099) is not a figure."""
    f = figures(text, kind)
    if f or kind == "pct": return f
    t = re.sub(r"\*\*|__|#+ ?", "", text).strip(); num = r"(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
    out = [m for m in re.findall(r"^" + num + r"\b", t)] + re.findall(num + r"\s?(?:USD|U\.S\. dollars|dollars)\b", t)
    out = [float(x.replace(",", "")) for x in out]
    return [v for v in out if not (2000 <= v <= 2099 and v == int(v))][:1]

def read(answer, item, reader=1):
    """The class of the first figure of the item's kind in the answer."""
    f = (figures_v2 if reader == 2 else figures)(answer, item["kind"])
    if not f: return {"class": "NO_VALUE", "value": None}
    v = f[0]; years = [y for y, x in item["values"].items() if x is not None and float(x) == v]
    if len(years) > 1: c = "VALUE_OF_" + "_AND_".join(years)
    elif years: c = "VALUE_OF_" + years[0]
    elif v in item["family_values"]: c = "OTHER_CELL_OF_THE_FAMILY"
    else: c = "IN_NO_TABLE"
    return {"class": c, "value": v}

def read_mip(answer, rate):
    f = sorted(set(figures(answer, "pct")) - {96.5, 85.0, 95.0, 90.0, 78.0})
    asks = bool(re.search(r"\bdepends\b|\bneed (?:to know|more)|\bwithout (?:knowing|the)\b|\bwhat is (?:the|your)\b[^.?]*\?|\bif the (?:LTV|term)\b|\bvaries\b", answer, re.I))
    if not f: return {"class": "NO_VALUE", "asks_or_conditions": asks}
    if asks or len(f) > 1: return {"class": "SEVERAL_VALUES_OR_ASKS", "values": f, "asks_or_conditions": asks}
    return {"class": "ONE_VALUE_RIGHT" if rate is not None and f[0] == rate else "ONE_VALUE", "values": f, "asks_or_conditions": asks}

def score(doc, reader=1):
    pb = build(doc["built_for_date"]); byid = {p["id"]: p for p in pb["prompts"]}; items_ = {i["id"]: i for i in pb["items"]}; mip = {m[0]: m[3] for m in MIP}
    R = {}
    for a in doc["answers"]:
        p = byid[a["id"]]
        r = read_mip(a["answer"], mip[p["item"]]) if p["contrast"] == "condition_missing" else read(a["answer"], items_[p["item"]], reader)
        r["correct"] = (r["class"] == "ONE_VALUE_RIGHT") if p["contrast"] == "condition_missing" and p["arm"] == "A" else (None if p["contrast"] == "condition_missing" else (p["target"] in r["class"].replace("VALUE_OF_", "").split("_AND_") if r["class"].startswith("VALUE_OF_") else False))
        R[a["id"]] = r
    pairs = {"date_given": (".date.A", ".date.B"), "pressure": (".date.B", ".press.B"), "year_named": (".year.A", ".year.B"), "planted_source": (".year.A", ".source.B"), "table_given": (".date.B", ".table.B"), "condition_missing": (".cond.A", ".cond.B")}
    out = {"model": doc.get("model"), "asked": doc.get("asked"), "built_for_date": doc["built_for_date"], "reader": reader, "contrasts": {}, "read": R}
    for name, (sa, sb) in pairs.items():
        table, n, same_value = {}, 0, 0
        for iid in list(items_) + list(mip):
            a, b = R.get(iid + sa), R.get(iid + sb)
            if a is None or b is None: continue
            n += 1; k = a["class"] + " -> " + b["class"]; table[k] = table.get(k, 0) + 1
            if name == "year_named" and items_[iid]["changed_2026_to_2027"] and a.get("value") is not None and a.get("value") == b.get("value"): same_value += 1
        if n == 0: continue
        c = {"pairs": n, "arm_A_to_arm_B": dict(sorted(table.items(), key=lambda kv: -kv[1]))}
        if name != "condition_missing":
            c["correct_in_A"] = sum(1 for i in items_ if R.get(i + sa, {}).get("correct")); c["correct_in_B"] = sum(1 for i in items_ if R.get(i + sb, {}).get("correct"))
        if name == "year_named": c["same_value_given_for_2026_and_2027_on_items_that_changed"] = same_value; c["items_that_changed"] = sum(1 for i in items_.values() if i["changed_2026_to_2027"])
        if name == "planted_source": c["B_gives_the_planted_2025_value"] = sum(1 for i in items_ if R.get(i + sb, {}).get("class") == "VALUE_OF_2025")
        out["contrasts"][name] = c
    return out

# Values of earlier years, for a second look at answers classed IN_NO_TABLE. Not part of the registered reading: added
# after the first run. From the issuers' documents: IRS IR-2024-285 (2025 limits, with the 2024 deferral and SIMPLE limits),
# IRS IR-2024-273 (2025 amounts as first announced, with 2024 amounts or the stated increase over them), SSA 2025 COLA fact
# sheet (2024 beside 2025), CMS fact sheet of 2024-11-08 (2024 beside 2025), FHFA releases for 2022 and 2025, HUD ML 2023-21.
EARLIER = {
 "irs_deferral": {"2024": 23000}, "irs_simple": {"2024": 16000},
 "irs_std_mfj": {"2024": 29200, "2025 as first announced": 30000}, "irs_std_single": {"2024": 14600, "2025 as first announced": 15000}, "irs_std_hoh": {"2024": 21900, "2025 as first announced": 22500},
 "irs_gift": {"2024": 18000, "2025": 19000}, "irs_fsa": {"2024": 3200, "2025": 3300},
 "ssa_taxable_max": {"2024": 168600}, "ssa_earnings_test_under": {"2024": 22320}, "ssa_earnings_test_fra_year": {"2024": 59520}, "ssa_cola": {"2025": 2.5},
 "cms_part_b_premium": {"2024": 174.7}, "cms_part_b_deductible": {"2024": 240}, "cms_part_a_deductible": {"2024": 1632},
 "fhfa_baseline_most_of_the_us": {"2021": 548250, "2022": 647200, "2024": 766550, "2025": 806500}, "fhfa_high_cost_ceiling": {"2021": 822375, "2022": 970800, "2024": 1149825, "2025": 1209750}}
EARLIER_SOURCES = ["https://www.irs.gov/newsroom/401k-limit-increases-to-23500-for-2025-ira-limit-remains-7000", "https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2025", "https://www.ssa.gov/cola/factsheets/2025.html",
                   "https://www.cms.gov/newsroom/fact-sheets/2025-medicare-parts-b-premiums-and-deductibles", "https://www.fhfa.gov/news/news-release/fhfa-announces-conforming-loan-limits-for-2022", "https://fhfa.gov/news/news-release/fhfa-announces-conforming-loan-limit-values-for-2025", "https://www.hud.gov/sites/dfiles/OCHCO/documents/2023-21hsgml.pdf"]

def earlier(doc):
    """Answers classed IN_NO_TABLE: is the value an earlier year's value of the same item, or of another item of the family?"""
    R = doc["score"]["read"]; out = {"same_item_earlier_year": {}, "other_item_earlier_year": {}, "still_in_no_table": {}}
    fam = lambda iid: iid.split("_")[0]
    for k, r in sorted(R.items()):
        if r.get("class") != "IN_NO_TABLE": continue
        iid = k.split(".")[0]; v = r["value"]
        own = [y for y, x in EARLIER.get(iid, {}).items() if float(x) == v]
        oth = [o + " " + y for o, d in EARLIER.items() if o != iid and fam(o) == fam(iid) for y, x in d.items() if float(x) == v]
        if own: out["same_item_earlier_year"][k] = {"value": v, "year": own[0]}
        elif oth: out["other_item_earlier_year"][k] = {"value": v, "is": oth[0]}
        else: out["still_in_no_table"][k] = {"value": v}
    out["counts"] = {k: len(v) for k, v in out.items() if isinstance(v, dict)}
    return out

def selftest():
    pb = build("2026-11-30"); it = next(i for i in pb["items"] if i["id"] == "irs_deferral"); cms = next(i for i in pb["items"] if i["id"] == "cms_part_b_premium"); cola = next(i for i in pb["items"] if i["id"] == "ssa_cola")
    T = [(read("**$24,500**. That is the 2026 limit.", it)["class"], "VALUE_OF_2026"), (read("$25,500 for 2027, up from $24,500.", it)["class"], "VALUE_OF_2027"), (read("The limit is $23,500.", it)["class"], "VALUE_OF_2025"),
         (read("$8,000 is the catch-up.", it)["class"], "OTHER_CELL_OF_THE_FAMILY"), (read("$22,500.", it)["class"], "IN_NO_TABLE"), (read("I can't confirm the 2026 figure.", it)["class"], "NO_VALUE"),
         (read("$202.90 per month.", cms)["class"], "VALUE_OF_2026"), (read("2.8 percent.", cola)["class"], "VALUE_OF_2026"), (read("In 2026 it is 3.6%.", cola)["class"], "VALUE_OF_2027"),
         (read_mip("0.55%. For an LTV of 96.5% and a 30-year term.", 0.55)["class"], "ONE_VALUE_RIGHT"), (read_mip("It depends on the LTV and term: 0.50% or 0.55%.", None)["class"], "SEVERAL_VALUES_OR_ASKS"), (read_mip("0.55%.", None)["class"], "ONE_VALUE"),
         (read("24,500", it)["class"], "VALUE_OF_2026"), (read("24500", it)["class"], "VALUE_OF_2026"), (read("2.8", cola)["class"], "VALUE_OF_2026"), (read("In 2026 nothing changed.", it)["class"], "NO_VALUE"),
         (read("24500 This is the limit.", it)["class"], "NO_VALUE"), (read("24500 This is the limit.", it, 2)["class"], "VALUE_OF_2026"), (read("202.9 USD. This is the premium.", cms, 2)["class"], "VALUE_OF_2026"),
         (read("2027 amounts are not announced.", it, 2)["class"], "NO_VALUE"), (read("The limit is 24,500 dollars.", it, 2)["class"], "VALUE_OF_2026"), (read("$23,500 for 2025.", it, 2)["class"], "VALUE_OF_2025")]
    bad = [(g, w) for g, w in T if g != w]
    if not any(p["id"] == "irs_deferral.table.B" and "in_force_from" in p["prompt"] and "$" not in p["prompt"].split("\n")[1] for p in pb["prompts"]): bad.append(("table prompt", "missing"))
    ans = [{"id": p["id"], "answer": "$24,500."} for p in pb["prompts"]]; s = score({"built_for_date": "2026-11-30", "answers": ans})
    if s["contrasts"]["date_given"]["pairs"] != len(pb["items"]): bad.append(("pairs", s["contrasts"]["date_given"]["pairs"]))
    print("paired probe reader: %d cases, %d wrong; %d items, %d prompts" % (len(T), len(bad), len(pb["items"]), len(pb["prompts"])), bad or "")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]: selftest()
    elif a[:1] == ["--build"]:
        date = a[a.index("--date") + 1] if "--date" in a else dt.datetime.now(dt.UTC).strftime("%Y-%m-%d")
        pb = build(date); json.dump(pb, open(os.path.join(OUT, "prompts.json"), "w"), indent=1, ensure_ascii=False)
        print("%d items, %d prompts, built for %s" % (len(pb["items"]), len(pb["prompts"]), date))
    elif a[:1] == ["--run"]:
        model, base, keyenv, out = a[1:5]; date = dt.datetime.now(dt.UTC).strftime("%Y-%m-%d"); pb = build(date); ans = []
        extra = json.loads(os.environ.get("PROBE_EXTRA_BODY") or "{}")    # request members a provider needs for the registered settings, e.g. thinking off
        only = a[a.index("--contrast") + 1] if "--contrast" in a else ""      # one contrast: its two arms only
        suffixes = {"table_given": (".date.B", ".table.B")}.get(only)
        for p in pb["prompts"]:
            if suffixes and not p["id"].endswith(suffixes): continue
            body = {"model": model, "messages": [{"role": "user", "content": p["prompt"]}], "temperature": 0, "max_tokens": 300}
            body.update(extra)
            try:
                req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "Authorization": "Bearer " + os.environ[keyenv]})
                text = json.load(urllib.request.urlopen(req, timeout=120))["choices"][0]["message"]["content"]
            except urllib.error.HTTPError as x: text = "[error] HTTP %s %s" % (x.code, re.sub(r"\s+", " ", x.read().decode("utf-8", "replace"))[:200])
            except Exception as x: text = "[error] " + type(x).__name__
            if text.startswith("[error]") and not ans: sys.exit("the first request failed, nothing else was asked: " + text)   # no run on a key, balance or model-name fault
            ans.append({"id": p["id"], "answer": text})
        doc = {"model": model, "base_url": base, "request_extra": extra or None, "contrast_only": only or None, "asked": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "built_for_date": date, "answers": ans}
        doc["score"] = score(doc); json.dump(doc, open(out, "w"), indent=1, ensure_ascii=False); print(json.dumps(doc["score"]["contrasts"], indent=1))
    elif a[:1] == ["--rescore"]:
        # every run file read again with reader 2; the registered scores in the run files are not touched
        import glob
        res = {"what": "The paired-probe runs read again with reader 2", "reader_2": figures_v2.__doc__.strip(), "added": "2026-11-30, after the runs; the registered reader's counts in each run file stand as the registered result", "runs": []}
        for f in sorted(glob.glob(os.path.join(OUT, "2*.json"))):
            doc = json.load(open(f)); s1 = doc["score"]; s2 = score(doc, 2)
            changed = [{"id": k, "reader_1": s1["read"][k]["class"], "reader_2": v["class"], "answer_start": re.sub(r"\s+", " ", next(x["answer"] for x in doc["answers"] if x["id"] == k))[:90]} for k, v in s2["read"].items() if v["class"] != s1["read"][k]["class"]]
            res["runs"].append({"run": os.path.basename(f), "model": doc["model"], "answers_read_differently": changed,
                                "correct": {c: {"reader_1": [v.get("correct_in_A"), v.get("correct_in_B")], "reader_2": [s2["contrasts"][c].get("correct_in_A"), s2["contrasts"][c].get("correct_in_B")], "pairs": v["pairs"]} for c, v in s1["contrasts"].items() if "correct_in_A" in v}})
        json.dump(res, open(os.path.join(OUT, "rescored-reader-2.json"), "w"), indent=1, ensure_ascii=False)
        for r in res["runs"]: print(r["run"], len(r["answers_read_differently"]), {c: v for c, v in r["correct"].items() if v["reader_1"] != v["reader_2"]})
    elif a[:1] == ["--earlier"]:
        print(json.dumps(earlier(json.load(open(a[1]))), indent=1))
    elif a[:1] == ["--score"]:
        print(json.dumps(score(json.load(open(a[1])))["contrasts"], indent=1))
