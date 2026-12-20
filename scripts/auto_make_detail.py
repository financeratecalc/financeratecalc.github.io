#!/usr/bin/env python3
"""Behind the scores by make: how old the cars are, how much of their value is financed, and which models.

Definition, fixed before this reading was run. Known when it was written: data/auto-make-detail.json (used cars on mixed
shelves: median score by make, e.g. MERCEDESBENZ 645 below HONDA 663, TOYOTA 680, MAZDA 686). Not known: any figure here.

  files, loans   those of scripts/auto_make_detail.py (same files, checksums, filter, the same rule for make names and the
                 same definition of mixed shelves), further needing a model year and a model name. Used cars on mixed
                 shelves only.
  age            the year the loan was written less the model year, in years; bands 0-2, 3-5, 6-8, 9 and over.
  model          the model name as filed, upper-cased, letters and digits only. No names are merged.
  figures        for every make with at least 1,000 loans: loans; median score; median age of the car; share of cars aged
                 6 or over; median value of the car as filed; median rate; share of loans financing more than 110% of the
                 car's value; share with a term over 72 months; share with a second signer; and the median score inside each
                 age band that has at least 200 loans of that make.
                 For every make and model with at least 1,000 loans: loans, shelves contributing, median score, median age,
                 median value, median rate.
                 Makes and models in name order. No ranking.
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: for MERCEDESBENZ and for BMW the median score in the age band
"9 and over" is below the median score in the age band "0-2".

What it cannot establish: how easy it is to be approved for a loan on any car. Refused applications are not in the files, nor
are loans that banks and credit unions kept. A model name is whatever the issuer typed; one model can appear under several
spellings and is then split over several rows.

    python3 scripts/auto_make_detail.py --shard K N out.json   --combine DIR data/auto-make-detail.json   --selftest
"""
import datetime as dt, glob, hashlib, json, os, re, statistics, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_state_excess as S
import auto_offer_twins as T
from auto_realized_return import fetch_retry
import math
from auto_make_scores import merge_map, MIXED_MAX_SHARE
MIN_MAKE = 1000; MIN_MODEL = 1000; MIN_BAND = 200; BANDS = ["0-2", "3-5", "6-8", "9 and over"]; CHECKED = ["MERCEDESBENZ", "BMW"]
band = lambda a: BANDS[0] if a <= 2 else BANDS[1] if a <= 5 else BANDS[2] if a <= 8 else BANDS[3]


def read(stream, since):
    rows = []; c = Counter()
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        g = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear(); c["loans_read"] += 1
        m = re.match(r"^(\d{2})/(\d{4})$", g.get("originationDate", ""))
        if not m: c["no_origination_date"] += 1; continue
        month = f"{m.group(2)}-{m.group(1)}"
        if month < since: c["outside_window"] += 1; continue
        if g.get("subvented", "0") != "0": c["subvented"] += 1; continue
        rate = T._f(g.get("originalInterestRatePercentage")); nu = {"1": "new", "2": "used"}.get(g.get("vehicleNewUsedCode", "")); sc = T._f(g.get("obligorCreditScore"))
        P, n, v = T._f(g.get("originalLoanAmount")), T._f(g.get("originalLoanTerm")), T._f(g.get("vehicleValueAmount"))
        if rate is None or not nu or sc is None or not (300 <= sc <= 850) or not P or not n or not v or P <= 0 or n <= 0 or v <= 0: c["missing_a_field"] += 1; continue
        make = re.sub(r"[^A-Z0-9]", "", g.get("vehicleManufacturerName", "").upper())
        if not make: c["no_make"] += 1; continue
        if nu == "new": rows.append(("new", make)); c["kept_new_for_shelf_mix"] += 1; continue      # new cars only decide which shelves are mixed
        my = g.get("vehicleModelYear", ""); model = re.sub(r"[^A-Z0-9]", "", g.get("vehicleModelName", "").upper())
        if not re.match(r"^(19|20)\d{2}$", my) or not model: c["no_model_year_or_model"] += 1; rows.append(("used", make)); continue
        rows.append(("used", make, model, max(0, int(m.group(2)) - int(my)), int(sc), round(rate * 100, 3), int(round(v)), 1 if P / v > 1.10 else 0, 1 if n > 72 else 0, 1 if g.get("coObligorIndicator", "").lower() == "true" else 0)); c["kept"] += 1
    return rows, c


def _med(v): return statistics.median(v)


def tabulate(rows):
    """rows: (shelf, nu, make[, model, age, score, rate, value, over110, over72, signer])."""
    mm = merge_map(Counter(r[2] for r in rows)); by_shelf = defaultdict(Counter)
    for r in rows: by_shelf[r[0]][mm[r[2]]] += 1
    mixed = {s for s, c in by_shelf.items() if max(c.values()) / sum(c.values()) <= MIXED_MAX_SHARE}
    use = [(r[0], mm[r[2]]) + tuple(r[3:]) for r in rows if len(r) > 3 and r[1] == "used" and r[0] in mixed]      # (shelf, make, model, age, score, rate, value, o110, o72, signer)
    out = {"shelves_read": len(by_shelf), "mixed_shelves": len(mixed), "loans": len(use), "makes": {}, "models": {}}
    g = defaultdict(list)
    for r in use: g[r[1]].append(r)
    for mk in sorted(g):
        v = g[mk]; n = len(v)
        if n < MIN_MAKE: continue
        bb = defaultdict(list)
        for r in v: bb[band(r[3])].append(r[4])
        out["makes"][mk] = {"loans": n, "median_score": int(_med([r[4] for r in v])), "median_age_years": _med([r[3] for r in v]), "share_aged_6_or_over": round(sum(1 for r in v if r[3] >= 6) / n, 3),
                            "median_value": int(_med([r[6] for r in v])), "median_rate": round(_med([r[5] for r in v]), 2), "share_over_110_of_value": round(sum(r[7] for r in v) / n, 3),
                            "share_term_over_72": round(sum(r[8] for r in v) / n, 3), "share_second_signer": round(sum(r[9] for r in v) / n, 3),
                            "median_score_by_age": {b: {"loans": len(bb[b]), "median_score": int(_med(bb[b]))} for b in BANDS if len(bb[b]) >= MIN_BAND}}
    gm = defaultdict(list)
    for r in use: gm[(r[1], r[2])].append(r)
    for (mk, md) in sorted(gm):
        v = gm[(mk, md)]
        if len(v) < MIN_MODEL: continue
        out["models"][mk + " | " + md] = {"loans": len(v), "shelves": len({r[0] for r in v}), "median_score": int(_med([r[4] for r in v])), "median_age_years": _med([r[3] for r in v]),
                                          "median_value": int(_med([r[6] for r in v])), "median_rate": round(_med([r[5] for r in v]), 2)}
    chk = {}
    for mk in CHECKED:
        b = out["makes"].get(mk, {}).get("median_score_by_age", {})
        chk[mk] = {"0-2": b.get("0-2", {}).get("median_score"), "9 and over": b.get("9 and over", {}).get("median_score")}
    out["expectation"] = {"checked": chk, "held": all(x["0-2"] is not None and x["9 and over"] is not None and x["9 and over"] < x["0-2"] for x in chk.values())}
    return out


def selftest():
    import random
    rnd = random.Random(4); rows = []
    for i in range(24000):
        sh = rnd.choice(["MIX1", "MIX2", "CAPTIVE"])
        if sh == "CAPTIVE": rows.append((sh, "new", "TOYOTA")); continue
        mk = rnd.choice(["BMW", "BMW", "MERCEDESBENZ", "MERCEDESBENZ", "MERCEDESB", "KIA", "KIA"]); age = rnd.choice([1, 4, 7, 11]); md = "X5" if mk == "BMW" else "CCLASS" if mk.startswith("MERC") else rnd.choice(["RIO", "SOUL"])
        rows.append((sh, "used", mk, md, age, int(720 - 8 * age + rnd.gauss(0, 20)), 10.0, 20000, 1 if age > 6 else 0, 0, 1))
    rows += [("MIX1", "used", "KIA")] * 5
    t = tabulate(rows); mk = t["makes"]
    ch = [t["shelves_read"] == 3, t["mixed_shelves"] == 2, set(mk) == {"BMW", "KIA", "MERCEDESBENZ"}, t["expectation"]["held"] is True, mk["BMW"]["median_score_by_age"]["0-2"]["median_score"] > mk["BMW"]["median_score_by_age"]["9 and over"]["median_score"] + 60,
          abs(mk["KIA"]["share_over_110_of_value"] - 0.5) < 0.05, "BMW | X5" in t["models"] and "KIA | RIO" in t["models"], mk["MERCEDESBENZ"]["loans"] > mk["BMW"]["loans"] * 1.3, t["loans"] == sum(1 for r in rows if len(r) > 3)]
    print("auto make detail selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


def shard(k, n, out):
    import time; time.sleep(30 * k)
    fl, since, _ = T.files(); mine = [f for i, f in enumerate(fl) if i % n == k]; rows = []; log = []; tmp = os.path.join(tempfile.mkdtemp(), "a.xml")
    for f in mine:
        try:
            sha = fetch_retry(f["file"], to_file=tmp)
            if sha != f["sha256"]: log.append(f"{f['trust']}: checksum differs from the one recorded, left out"); print(log[-1], flush=True); continue
            r, c = read(open(tmp, "rb"), since); rows += [(f["shelf"],) + x for x in r]; log.append(f"{f['trust']} sha256 {sha} kept {c['kept']} of {c['loans_read']}")
        except Exception as e:
            log.append(f"{f['trust']}: error {str(e)[:150]}, left out")
        print(log[-1], flush=True)
    json.dump({"shard": [k, n], "files": len(mine), "rows": rows, "log": log}, open(out, "w", encoding="utf-8")); print("shard", k, n, "rows", len(rows))


def combine(d, out):
    rows = []; log = []; nf = 0
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        x = json.load(open(f, encoding="utf-8")); rows += [tuple(r) for r in x["rows"]]; log += x["log"]; nf += x["files"]
    fl, since, base_sha = T.files()
    r = {"id": "frc:data:auto-make-detail", "generated": dt.date.today().isoformat(), "window": f"loans originated from {since} on", "base_file_sha256": base_sha, "files_in_definition": len(fl), "files_handled": nf,
         "files_left_out": [l for l in log if "left out" in l], "loans_read_into_cells": len(rows), 
         "definition": "docstring of scripts/auto_make_detail.py at the commit that registered it", "order": "makes in name order; no ranking; no shelf, trust or lender figure"}
    r.update(tabulate(rows))
    r["does_not_establish"] = ["how easy it is to be approved for a loan on any make: refused applications are not in the files", "anything about the people who buy a make without one of these loans", "anything about loans that were not sold into these securities", "what anyone will be offered"]
    r["log"] = log; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, r.get("expectation"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3])
    elif a[:1] == ["--combine"]: combine(a[1], a[2])
    else: sys.exit(__doc__)
