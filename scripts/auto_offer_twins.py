#!/usr/bin/env python3
"""Rates among loans that match on more than the score band: the same files as the offer distribution, cut finer.

Definition, fixed before this reading was run. Known when it was written: data/auto-offer-distribution.json (rates by new or
used and credit score band). Not known: any figure of a finer cell.

  files     exactly the asset files named in data/auto-offer-distribution.json for shelves whose score reads as a bureau
            score and that kept at least one loan. Each is fetched again and its sha256 compared with the one recorded there;
            a file whose checksum differs, or that cannot be read after the retries, is left out and named.
  loans     the offer distribution's own filter (scripts/auto_offer_distribution.py, read_trust: originated in the window,
            not subvented, a rate, new or used stated), and a credit score in a band.
  cuts      term_ltv   new or used | score band | term band (up to 60, 61-72, 73 and over months) | amount financed against
                       the car's value (up to 90, 90-110, 110-130, over 130 percent). A loan without a usable term or value
                       is not in these cells and is counted.
            state      new or used | score band | the borrower's state as filed (two letters).
  figures   per cell with at least 300 loans: the count and the nearest-rank percentiles 5 to 95 in steps of 5 of the
            original rate, the same method as the offer distribution. No figure for a shelf, a trust or a lender.
  order     cell key.

Expectation written before the run, reported either way: in at least 60 percent of the term_ltv cells the distance between
the 25th and 75th percentile is smaller than in the score band cell they belong to (matching on term and loan-to-value
narrows the spread).

What it cannot establish: that two loans in one cell are alike in income, down payment source, vehicle or dealer; what anyone
will be offered; anything about loans not sold into these securities.

    python3 scripts/auto_offer_twins.py --shard K N out.json   --combine DIR data/auto-offer-twins.json   --selftest
"""
import datetime as dt, glob, hashlib, io, json, os, re, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_offer_distribution as A
import auto_state_excess as S
from auto_realized_return import fetch_retry
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BASE = os.path.join(ROOT, "data", "auto-offer-distribution.json"); MIN_CELL = 300


def files():
    d = json.load(open(BASE, encoding="utf-8")); out = []
    for s in d["shelves"]:
        if not s["score_reads_as_bureau"]: continue
        for t in s["trusts"]:
            if t.get("counts", {}).get("kept", 0) > 0: out.append({"shelf": s["shelf"], "trust": t["trust"], "file": t["file"], "sha256": t["sha256"]})
    return sorted(out, key=lambda f: f["file"]), re.search(r"\d{4}-\d{2}", d["window"]).group(0), d["sha256"]


def read(stream, since):
    """Rows (nu, band, rate, term band or None, ltv band or None, state or None), with the offer distribution's own filter."""
    rows = []; c = Counter()
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        g = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear(); c["loans_read"] += 1
        m = re.match(r"^(\d{2})/(\d{4})$", g.get("originationDate", ""))
        if not m: c["no_origination_date"] += 1; continue
        if f"{m.group(2)}-{m.group(1)}" < since: c["outside_window"] += 1; continue
        if g.get("subvented", "0") != "0": c["subvented"] += 1; continue
        try: rate = float(g.get("originalInterestRatePercentage", "")) * 100
        except ValueError: c["no_rate"] += 1; continue
        nu = {"1": "new", "2": "used"}.get(g.get("vehicleNewUsedCode", ""))
        if not nu: c["new_used_not_stated"] += 1; continue
        try: b = A.band(int(float(g.get("obligorCreditScore", ""))))
        except ValueError: b = None
        if not b: c["no_score_in_a_band"] += 1; continue
        num = lambda k: (lambda v: v if v and v > 0 else None)(_f(g.get(k)))
        P, n, v = num("originalLoanAmount"), num("originalLoanTerm"), num("vehicleValueAmount")
        tb = S.term_band(int(n)) if n else None; lb = S.ltv_band(P / v * 100) if P and v else None
        st = g.get("obligorGeographicLocation", "").upper(); st = st if re.fullmatch(r"[A-Z]{2}", st) else None
        if not (tb and lb): c["no_term_or_value"] += 1
        rows.append((nu, b, round(rate, 3), tb, lb, st)); c["kept"] += 1
    return rows, c


def _f(x):
    try: return float(x)
    except (TypeError, ValueError): return None


def cells(groups):
    return {k: {"n": len(v), "percentiles": A.pctiles(v)} for k, v in sorted(groups.items()) if len(v) >= MIN_CELL}


def tabulate(rows):
    tl = defaultdict(list); stt = defaultdict(list); band = defaultdict(list); c = Counter()
    for nu, b, rate, tb, lb, st in rows:
        band[f"{nu}|{b}"].append(rate)
        if tb and lb: tl[f"{nu}|{b}|{tb}|{lb}"].append(rate)
        else: c["not_in_term_ltv_cells"] += 1
        if st: stt[f"{nu}|{b}|{st}"].append(rate)
        else: c["no_state"] += 1
    T, ST, B = cells(tl), cells(stt), cells(band); iqr = lambda x: x["percentiles"]["75"] - x["percentiles"]["25"]
    narrower = sum(1 for k, v in T.items() if "|".join(k.split("|")[:2]) in B and iqr(v) < iqr(B["|".join(k.split("|")[:2])]))
    return {"loans": len(rows), "counts": dict(c), "band_cells": B, "term_ltv": T, "state": ST, "term_ltv_cells": len(T), "term_ltv_cells_with_narrower_middle_half": narrower, "state_cells": len(ST)}


def selftest():
    import random
    rnd = random.Random(3); rows = []
    for i in range(6000):
        tb = rnd.choice(["up to 60", "61-72", "73 and over"]); lb = rnd.choice(["up to 90", "90-110"]); base = {"up to 60": 8, "61-72": 11, "73 and over": 14}[tb] + (2 if lb == "90-110" else 0)
        rows.append(("used", "660-719", round(base + rnd.gauss(0, 1), 3), tb if i % 50 else None, lb, rnd.choice(["TX", "CA", None])))
    t = tabulate(rows)
    x = b'<r><assets><originationDate>07/2025</originationDate><subvented>0</subvented><originalInterestRatePercentage>0.0999</originalInterestRatePercentage><vehicleNewUsedCode>2</vehicleNewUsedCode><obligorCreditScore>690</obligorCreditScore><originalLoanAmount>20000</originalLoanAmount><originalLoanTerm>72</originalLoanTerm><vehicleValueAmount>18000</vehicleValueAmount><obligorGeographicLocation>tx</obligorGeographicLocation></assets><assets><originationDate>01/2025</originationDate></assets><assets><originationDate>08/2025</originationDate><subvented>1</subvented></assets></r>'
    r, c = read(io.BytesIO(x), "2025-06")
    ch = [t["loans"] == 6000, t["term_ltv_cells"] == 6, t["term_ltv_cells_with_narrower_middle_half"] == 6, t["counts"]["not_in_term_ltv_cells"] == 120, t["state_cells"] == 2,
          r == [("used", "660-719", 9.99, "61-72", "110-130", "TX")], c["outside_window"] == 1 and c["subvented"] == 1, len(files()[0]) > 20, all(v["n"] >= MIN_CELL for v in t["term_ltv"].values())]
    print("auto offer twins selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


def shard(k, n, out):
    import time; time.sleep(30 * k)
    fl, since, _ = files(); mine = [f for i, f in enumerate(fl) if i % n == k]; rows = []; log = []; tmp = os.path.join(tempfile.mkdtemp(), "a.xml")
    for f in mine:
        try:
            sha = fetch_retry(f["file"], to_file=tmp)
            if sha != f["sha256"]: log.append(f"{f['trust']}: checksum differs from the one recorded, left out"); print(log[-1], flush=True); continue
            r, c = read(open(tmp, "rb"), since); rows += r; log.append(f"{f['trust']} sha256 {sha} kept {c['kept']} of {c['loans_read']}")
        except Exception as e:
            log.append(f"{f['trust']}: error {str(e)[:150]}, left out")
        print(log[-1], flush=True)
    json.dump({"shard": [k, n], "files": len(mine), "rows": rows, "log": log}, open(out, "w", encoding="utf-8")); print("shard", k, n, "rows", len(rows))


def combine(d, out):
    rows = []; log = []; nf = 0
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        x = json.load(open(f, encoding="utf-8")); rows += [tuple(r) for r in x["rows"]]; log += x["log"]; nf += x["files"]
    fl, since, base_sha = files()
    r = {"id": "frc:data:auto-offer-twins", "generated": dt.date.today().isoformat(), "window": f"loans originated from {since} on", "base_file": "data/auto-offer-distribution.json", "base_file_sha256": base_sha,
         "files_in_definition": len(fl), "files_handled": nf, "files_left_out": [l for l in log if "left out" in l], "min_loans_per_cell": MIN_CELL, "percentile_method": "nearest rank, percentiles 5 to 95 in steps of 5",
         "definition": "docstring of scripts/auto_offer_twins.py at the commit that registered it", "order": "cell key; no shelf, trust or lender figure"}
    r.update(tabulate(rows)); del r["band_cells"]
    r["does_not_establish"] = ["that two loans in one cell are alike in income, the source of the down payment, the vehicle or the dealer", "what anyone will be offered",
                               "anything about loans that were not sold into these securities", "that a rate above a cell's middle is unfair or below it a good one"]
    r["log"] = log; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, "loans", r["loans"], "term_ltv cells", r["term_ltv_cells"], "narrower", r["term_ltv_cells_with_narrower_middle_half"], "state cells", r["state_cells"])


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3])
    elif a[:1] == ["--combine"]: combine(a[1], a[2])
    else: sys.exit(__doc__)
