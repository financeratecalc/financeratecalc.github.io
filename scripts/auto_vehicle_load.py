#!/usr/bin/env python3
"""A third reading of the SEC auto loan files: how the loans written on one vehicle model compare with like loans in the same shelf.

Definition, fixed before the first run. Filings, shelves, trusts read, the origination window, the subvention rule, the score
bands and the bureau-score rule are those of scripts/auto_offer_distribution.py (imported, not copied). Loans from shelves
whose score does not read as a bureau score are left out.

What is NOT measured: how often a model is bought with a loan. The files hold only loans sold into securities, and a maker's
own finance arm files its own makes, so a count of loans per model describes who files, not who borrows. No such count is
compared with sales.

Vehicle: the manufacturer name and the model name as filed, upper-cased, with everything but letters and digits removed
(so "F-150" and "F150" are one model). No other mapping is applied; a model filed under two spellings stays two models.

Every comparison is made inside one shelf, because issuers do not report vehicle value on one basis and do not lend to the
same borrowers:
  rate baseline  = median original rate of the loan's cell shelf x new/used x score band (cells of at least MIN_CELL loans)
  value baseline = median loan-to-value of the loan's cell shelf x new/used (loan-to-value = original loan amount /
                   vehicle value x 100; a loan with no usable value has no value reading)
For a model (new and used separately) with at least MIN_MODEL loans, the file gives:
  loans, shelves                          loans read for the model and the number of shelves they come from
  share_rate_above_like_median            share of its loans (those with a rate baseline) written above their baseline
  share_ltv_above_shelf_median            share of its loans (those with a value baseline) above their baseline
  median_term_months, share_term_73_plus  term is reported on one basis by every issuer, so it is given directly
  median_amount_financed                  original loan amount, rounded to 100 dollars
A share of one half means the model's loans sit where like loans in the same shelf sit. Makes are given the same way.
Models and makes are listed in name order; no ranking is written and no shelf-level figure is written.

    python3 scripts/auto_vehicle_load.py data/auto-vehicle-load.json        --selftest
"""
import datetime as dt, hashlib, json, math, os, re, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_offer_distribution as A
MIN_CELL = 100
MIN_MODEL = 1000


def norm(s):
    return re.sub(r"[^A-Z0-9]", "", (s or "").upper())


def median(xs):
    xs = sorted(xs); return xs[math.ceil(.5 * len(xs)) - 1]          # nearest rank, as in the other readings


def read_trust(stream, since):
    rows = []; c = Counter(); types = Counter()
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        g = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear(); c["loans_read"] += 1
        m = re.match(r"^(\d{2})/(\d{4})$", g.get("originationDate", ""))
        if not m or f"{m.group(2)}-{m.group(1)}" < since: c["outside_window"] += 1; continue
        if g.get("subvented", "0") != "0": c["subvented"] += 1; continue
        try: rate = float(g.get("originalInterestRatePercentage", "")) * 100
        except ValueError: c["no_rate"] += 1; continue
        nu = {"1": "new", "2": "used"}.get(g.get("vehicleNewUsedCode", ""))
        if not nu: c["new_used_not_stated"] += 1; continue
        make, model = norm(g.get("vehicleManufacturerName")), norm(g.get("vehicleModelName"))
        if not make or not model: c["vehicle_not_named"] += 1; continue
        types[g.get("obligorCreditScoreType", "") or "(not stated)"] += 1
        try: b = A.band(int(float(g.get("obligorCreditScore", ""))))
        except ValueError: b = None
        try: P = float(g.get("originalLoanAmount", "")); n = int(float(g.get("originalLoanTerm", "")))
        except ValueError: P, n = None, None
        try: v = float(g.get("vehicleValueAmount", "")); ltv = P / v * 100 if P and v > 0 else None
        except (ValueError, TypeError): ltv = None
        rows.append((nu, b, rate, P, n, ltv, make, model)); c["kept"] += 1
    return rows, c, types


def build(shelf_rows, log, since):
    used_shelves = 0; per = {"model": defaultdict(list), "make": defaultdict(list)}
    for shelf, sr in shelf_rows.items():
        top = sr["types"].most_common(1)[0][0] if sr["types"] else ""
        if not (A.BUREAU.search(top) and not A.NOT_BUREAU.search(top)): continue
        used_shelves += 1
        rate_cell = defaultdict(list); ltv_cell = defaultdict(list)
        for nu, b, rate, P, n, ltv, make, model in sr["rows"]:
            if b: rate_cell[(nu, b)].append(rate)
            if ltv is not None: ltv_cell[nu].append(ltv)
        rate_base = {k: median(v) for k, v in rate_cell.items() if len(v) >= MIN_CELL}
        ltv_base = {k: median(v) for k, v in ltv_cell.items() if len(v) >= MIN_CELL}
        for nu, b, rate, P, n, ltv, make, model in sr["rows"]:
            rb = rate_base.get((nu, b)) if b else None; lb = ltv_base.get(nu) if ltv is not None else None
            rec = (shelf, None if rb is None else rate > rb, None if lb is None else ltv > lb, n, P)
            per["model"][(nu, make, model)].append(rec); per["make"][(nu, make)].append(rec)

    def summarise(v):
        ra = [x[1] for x in v if x[1] is not None]; la = [x[2] for x in v if x[2] is not None]
        tn = [x[3] for x in v if x[3]]; am = [x[4] for x in v if x[4]]
        return {"loans": len(v), "shelves": len({x[0] for x in v}),
                "share_rate_above_like_median": round(sum(ra) / len(ra), 3) if len(ra) >= MIN_MODEL else None, "loans_with_rate_baseline": len(ra),
                "share_ltv_above_shelf_median": round(sum(la) / len(la), 3) if len(la) >= MIN_MODEL else None, "loans_with_value_baseline": len(la),
                "median_term_months": median(tn) if tn else None, "share_term_73_plus": round(sum(1 for t in tn if t >= 73) / len(tn), 3) if tn else None,
                "median_amount_financed": int(round(median(am) / 100.0) * 100) if am else None}
    out = {"model": {}, "make": {}}
    for kind in ("model", "make"):
        for key, v in sorted(per[kind].items()):
            if len(v) < MIN_MODEL: continue
            out[kind].setdefault(key[0], []).append(dict({"make": key[1]}, **({"model": key[2]} if kind == "model" else {}), **summarise(v)))
    d = {"id": "frc:data:auto-vehicle-load", "generated": dt.date.today().isoformat(), "window": f"loans originated from {since} on", "shelves_used": used_shelves,
         "min_loans_per_cell": MIN_CELL, "min_loans_per_model": MIN_MODEL, "definition": "docstring of scripts/auto_vehicle_load.py at the commit that registered it",
         "order": "name order; no ranking", "by_model": out["model"], "by_make": out["make"],
         "does_not_establish": ["how often a model is bought with a loan, or any comparison with sales", "anything about loans not sold into these securities",
                                "that a model is a bad purchase, overpriced or unreliable", "why loans on a model sit where they do: the buyers, the dealers and the price all differ by model",
                                "a figure for any named lender: none is written", "that two spellings of one model have been merged: names are as filed"], "log": log}
    d["sha256"] = hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    return d


def selftest():
    global MIN_MODEL
    MIN_MODEL = 100
    rows = []
    for i in range(200): rows.append(("used", "720 and over", 5 + i / 100, 20000.0, 60, 80 + i / 10, "ALPHA", "ONE"))      # rates 5.00..6.99, ltv 80..99.9
    for i in range(200): rows.append(("used", "720 and over", 7 + i / 100, 30000.0, 75, 100 + i / 10, "ALPHA", "TWO"))     # rates 7.00..8.99, ltv 100..119.9
    for i in range(50): rows.append(("used", "720 and over", 6.0, 10000.0, 48, None, "BETA", "RARE"))                      # under the model minimum
    d = build({"Example Auto": {"rows": rows, "types": Counter({"FICO": 1})}, "Own Score Auto": {"rows": rows, "types": Counter({"Custom score": 1})}}, [], "2025-06")
    ms = {m["model"]: m for m in d["by_model"]["used"]}; mk = {m["make"]: m for m in d["by_make"]["used"]}
    # shelf median rate over 450 loans: sorted rates, index ceil(225)-1 = 224 -> the 6.0 block ends at index 100+50.. computed below
    allr = sorted(x[2] for x in rows); base = allr[math.ceil(.5 * len(allr)) - 1]
    ch = [d["shelves_used"] == 1, set(ms) == {"ONE", "TWO"}, "BETA" not in mk, ms["ONE"]["loans"] == 200 and ms["ONE"]["shelves"] == 1,
          ms["TWO"]["share_rate_above_like_median"] == 1.0, abs(ms["ONE"]["share_rate_above_like_median"] - sum(1 for i in range(200) if 5 + i / 100 > base) / 200) < 1e-9,
          ms["ONE"]["share_ltv_above_shelf_median"] == 0.0 and ms["TWO"]["share_ltv_above_shelf_median"] == 1.0, ms["ONE"]["median_term_months"] == 60 and ms["TWO"]["share_term_73_plus"] == 1.0,
          ms["TWO"]["median_amount_financed"] == 30000, mk["ALPHA"]["loans"] == 400 and mk["ALPHA"]["share_term_73_plus"] == 0.5,
          norm("F-150 ") == "F150" and norm(None) == "", median([3, 1, 2, 4]) == 2]
    print("auto vehicle load selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


def main(out):
    today = dt.date.today(); log = []; filings = []; y, q = today.year, (today.month - 1) // 3 + 1
    for _ in range(4):
        try: got = A.parse_form_idx(A.fetch(f"https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{q}/form.idx")); filings += got; log.append(f"{y} QTR{q}: {len(got)}")
        except Exception as e: log.append(f"{y} QTR{q}: {e}")
        y, q = (y, q - 1) if q > 1 else (y - 1, 4)
    mo = today.year * 12 + today.month - 1 - A.WINDOW_MONTHS; since = f"{mo // 12}-{mo % 12 + 1:02d}"
    latest = {}
    for f in sorted(filings, key=lambda x: x["date"]):
        if not A.AUTO.search(f["name"]) or A.LEASE.search(f["name"]): continue
        s = A.shelf_of(f["name"])
        if s: latest[s] = f
    by = defaultdict(list)
    for (shelf, yr, ser), f in latest.items(): by[shelf].append((yr, ser, f))
    tmp = os.path.join(tempfile.mkdtemp(), "a.xml"); shelf_rows = {}
    for shelf in sorted(by):
        rows = []; types = Counter()
        for yr, ser, f in sorted(by[shelf], key=lambda t: (t[0], t[2]["date"], t[1]), reverse=True)[:A.TRUSTS_PER_SHELF]:
            acc = f["file"].split("/")[-1].replace(".txt", ""); base = f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{acc.replace('-', '')}"
            try:
                items = json.loads(A.fetch(base + "/index.json"))["directory"]["item"]
                xs = sorted([i for i in items if i["name"].lower().endswith(".xml")], key=lambda i: -int(i.get("size") or 0))
                sha = A.fetch(base + "/" + xs[0]["name"], to_file=tmp); r, c, t = read_trust(open(tmp, "rb"), since); rows += r; types += t
                log.append(f"{f['name']}: {dict(c)} sha256 {sha}")
            except Exception as e:
                log.append(f"{f['name']}: error {str(e)[:150]}")
            print(log[-1], flush=True)
        shelf_rows[shelf] = {"rows": rows, "types": types}
    d = build(shelf_rows, log, since); json.dump(d, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("wrote", out, {k: len(v) for k, v in d["by_model"].items()}, {k: len(v) for k, v in d["by_make"].items()})


if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1])
