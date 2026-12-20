#!/usr/bin/env python3
"""Which credit scores stand behind the car loans written on each make?

Definition, fixed before this reading was run. Known when it was written: data/auto-rate-vehicle.json (issuers spell makes
differently; among very like loans the make goes with under 1% of the spread of rates). Not known: any figure here.

  files, loans   those of scripts/auto_rate_steps.py (same files, checksums, filter), further needing a make.
  make           the manufacturer name as filed, upper-cased, letters and digits only. Then, fixed beforehand:
                 VW is read as VOLKSWAGEN, CHEVY as CHEVROLET, MB as MERCEDESBENZ; and a name of five or more characters
                 that is the beginning of another name with more loans is counted under that longer name (CHEVROLE under
                 CHEVROLET). The merges made are listed in the output.
  mixed shelves  issuer shelves on which no single make has more than 60% of the loans read. A maker's own finance arm
                 lends on its own makes to its own kind of customer, so a make's figure over all shelves says as much about
                 who the lender is as about the make; the figure over mixed shelves compares makes inside the same lenders.
  figures        for used and for new cars separately, for every make with at least 3,000 loans, over all shelves and over
                 mixed shelves only (there with at least 1,000 loans): loans; shelves contributing; the credit score a
                 quarter, half and three quarters of the loans are at or below; the share of loans with a score under 620
                 and the share at 720 or over; the median rate; the median amount financed. The same for all makes together.
                 Makes in name order. No ranking.
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: for used cars on mixed shelves, the median score of each of AUDI, BMW,
LEXUS and MERCEDESBENZ is above the median score of all makes together.

What it cannot establish: how easy it is to be approved for a loan on any make. The files hold loans that were written and
then sold into securities; applications that were refused are not in them, and neither are loans that banks and credit unions
kept. It says who borrowed, not who could have.

    python3 scripts/auto_make_scores.py --shard K N out.json   --combine DIR data/auto-make-scores.json   --selftest
"""
import datetime as dt, glob, hashlib, json, os, re, statistics, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_state_excess as S
import auto_offer_twins as T
from auto_realized_return import fetch_retry
import math
MIN_ALL = 3000; MIN_MIXED = 1000; MIXED_MAX_SHARE = 0.60; ALIAS = {"VW": "VOLKSWAGEN", "CHEVY": "CHEVROLET", "MB": "MERCEDESBENZ"}
CHECKED = ["AUDI", "BMW", "LEXUS", "MERCEDESBENZ"]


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
        rows.append((nu, make, int(sc), round(rate * 100, 3), int(round(P)))); c["kept"] += 1
    return rows, c


def merge_map(counts):
    """counts: Counter of raw make names. Returns {raw: merged name} by the fixed rule."""
    names = sorted(counts); out = {}
    for x in names:
        y = ALIAS.get(x, x)
        if len(y) >= 5:
            longer = [z for z in names if z != y and z.startswith(y) and counts[z] > counts.get(y, 0)]
            if longer: y = max(longer, key=lambda z: counts[z])
        out[x] = y
    return out


def _q(v, p): return v[max(0, math.ceil(p * len(v)) - 1)]


def _fig(rows, shelves):
    sc = sorted(r[3] for r in rows); n = len(sc)
    return {"loans": n, "shelves": shelves, "score_quarter_at_or_below": _q(sc, 0.25), "score_half_at_or_below": _q(sc, 0.5), "score_three_quarters_at_or_below": _q(sc, 0.75),
            "share_under_620": round(sum(1 for x in sc if x < 620) / n, 3), "share_720_or_over": round(sum(1 for x in sc if x >= 720) / n, 3),
            "median_rate": round(statistics.median(r[4] for r in rows), 2), "median_amount_financed": int(statistics.median(r[5] for r in rows))}


def tabulate(rows):
    """rows: (shelf, nu, make, score, rate, amount)."""
    mm = merge_map(Counter(r[2] for r in rows)); rows = [(r[0], r[1], mm[r[2]], r[3], r[4], r[5]) for r in rows]
    by_shelf = defaultdict(Counter)
    for r in rows: by_shelf[r[0]][r[2]] += 1
    mixed = {s for s, c in by_shelf.items() if max(c.values()) / sum(c.values()) <= MIXED_MAX_SHARE}
    out = {"merges": {k: v for k, v in sorted(mm.items()) if k != v}, "shelves_read": len(by_shelf), "mixed_shelves": len(mixed), "by_new_used": {}}
    for nu in ("used", "new"):
        res = {}
        for label, sub, floor in (("all_shelves", [r for r in rows if r[1] == nu], MIN_ALL), ("mixed_shelves", [r for r in rows if r[1] == nu and r[0] in mixed], MIN_MIXED)):
            if not sub: continue
            g = defaultdict(list)
            for r in sub: g[r[2]].append(r)
            res[label] = {"all_makes": _fig(sub, len({r[0] for r in sub})), "makes": {k: _fig(v, len({r[0] for r in v})) for k, v in sorted(g.items()) if len(v) >= floor}}
        if res: out["by_new_used"][nu] = res
    u = out["by_new_used"].get("used", {}).get("mixed_shelves")
    if u:
        base = u["all_makes"]["score_half_at_or_below"]; chk = {m: u["makes"][m]["score_half_at_or_below"] for m in CHECKED if m in u["makes"]}
        out["expectation"] = {"all_makes_median_score": base, "checked": chk, "missing": [m for m in CHECKED if m not in chk], "held": bool(chk) and len(chk) == len(CHECKED) and all(v > base for v in chk.values())}
    return out


def selftest():
    import random
    rnd = random.Random(9); rows = []
    for i in range(30000):
        sh = rnd.choice(["MIX1", "MIX2", "CAPTIVE"])
        mk = "TOYOTA" if sh == "CAPTIVE" else rnd.choice(["BMW", "KIA", "CHEVROLET", "CHEVROLE", "VW", "VOLKSWAGEN", "VOLKSWAGEN"])
        lux = mk == "BMW"; rows.append((sh, "used", mk, int(min(850, max(300, rnd.gauss(700 if lux else 640, 40)))), 10.0, 20000))
    t = tabulate(rows); u = t["by_new_used"]["used"]
    ch = [t["merges"].get("CHEVROLE") == "CHEVROLET" or t["merges"].get("CHEVROLET") == "CHEVROLE", t["merges"].get("VW") == "VOLKSWAGEN", t["shelves_read"] == 3, t["mixed_shelves"] == 2,
          "TOYOTA" in u["all_shelves"]["makes"] and "TOYOTA" not in u["mixed_shelves"]["makes"], u["mixed_shelves"]["makes"]["BMW"]["score_half_at_or_below"] > u["mixed_shelves"]["all_makes"]["score_half_at_or_below"],
          t["expectation"]["held"] is False and "AUDI" in t["expectation"]["missing"], "new" not in t["by_new_used"], u["mixed_shelves"]["makes"]["VOLKSWAGEN"]["loans"] > u["mixed_shelves"]["makes"]["KIA"]["loans"] * 2]
    print("auto make scores selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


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
    r = {"id": "frc:data:auto-make-scores", "generated": dt.date.today().isoformat(), "window": f"loans originated from {since} on", "base_file_sha256": base_sha, "files_in_definition": len(fl), "files_handled": nf,
         "files_left_out": [l for l in log if "left out" in l], "loans_read_into_cells": len(rows), 
         "definition": "docstring of scripts/auto_make_scores.py at the commit that registered it", "order": "makes in name order; no ranking; no shelf, trust or lender figure"}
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
