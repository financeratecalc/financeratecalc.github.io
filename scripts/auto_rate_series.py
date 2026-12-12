#!/usr/bin/env python3
"""Car loan rates by credit score, month by month since 2016, from the loan-level files issuers of auto loan securities file
with the SEC (form ABS-EE, exhibit EX-102).

Definition, registered before the first run (2026-12-12). Changes after the first run go in provenance/auto-rate-series/
ADDENDUM files; this text is not edited.

  trusts    every ABS-EE filer in the EDGAR quarterly form indexes from 2016 Q4 to the run quarter whose name reads as an
            auto loan trust with a series (the AUTO, LEASE and series rules of scripts/auto_offer_distribution.py). A trust is
            read once, from its EARLIEST ABS-EE filing: the pool as it was sold, before any loan was paid off. (Later filings
            lose the loans that paid off early, which would bias the rates.) In that filing the largest XML file is read.
  loans     a loan counts once. Kept: an origination date (MM/YYYY), a reported original interest rate from 0 to 60
            percent, a new/used code, and no subvention (the file's own flag is 0). Subvented loans are counted and left out.
  months    the loan's origination month. A month fills up as later trusts are sold, often a year or more after the loans
            were made, so months within 18 months of the run month are marked provisional and are not used in any headline.
  cells     origination month x new/used x score band (under 580, 580-619, 620-659, 660-719, 720 and over), plus "all
            scores". A score band is used only for a numeric score from 300 to 850 and only for trusts whose own score
            description (obligorCreditScoreType, most common value in the trust) reads as a credit bureau score.
  figure    original interest rate in percent; the 10th, 25th, 50th, 75th and 90th percentiles, nearest rank, computed from
            the rates rounded to 0.01 point; a cell needs MIN_CELL loans. Each cell also carries its loan count, the number
            of trusts and shelves it draws on, and the median credit score of its loans, so a reader can see when the mix moved.
  order     no ranking of issuers. Shelves are named only in the per-trust list of filings read.

What it does not establish: anything about loans that were not securitized; that the mix of issuers is the same from year to
year (it is not, and the counts per cell show it); what anyone will be offered; why a loan was written at its rate.

    python3 scripts/auto_rate_series.py --list provenance/auto-rate-series/trusts.json
    python3 scripts/auto_rate_series.py --shard trusts.json K N partial.json
    python3 scripts/auto_rate_series.py --combine DIR data/auto-rate-series.json
    python3 scripts/auto_rate_series.py --selftest
"""
import datetime as dt, glob, hashlib, io, json, math, os, re, sys, tempfile, time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_offer_distribution as A

PCT = [10, 25, 50, 75, 90]; MIN_CELL = 300; PROVISIONAL_MONTHS = 18; FIRST_QUARTER = (2016, 4); FIRST_MONTH = "2016-01"
BANDS = [b[2] for b in A.BANDS]


def quarters(until):
    y, q = FIRST_QUARTER
    while (y, q) <= until:
        yield y, q
        y, q = (y, q + 1) if q < 4 else (y + 1, 1)


def list_trusts(out):
    today = dt.date.today(); log = []; earliest = {}
    for y, q in quarters((today.year, (today.month - 1) // 3 + 1)):
        try:
            got = A.parse_form_idx(A.fetch(f"https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{q}/form.idx")); log.append(f"{y} QTR{q}: {len(got)} ABS-EE filings")
        except Exception as e:
            log.append(f"{y} QTR{q}: {e}"); continue
        for f in got:
            if not A.AUTO.search(f["name"]) or A.LEASE.search(f["name"]): continue
            s = A.shelf_of(f["name"])
            if not s: continue
            if s not in earliest or (f["date"], f["file"]) < (earliest[s]["date"], earliest[s]["file"]): earliest[s] = dict(f, shelf=s[0], year=s[1], series=s[2])
        print(log[-1], flush=True)
    trusts = sorted(earliest.values(), key=lambda f: (f["date"], f["name"]))
    json.dump({"id": "frc:auto-rate-series:trusts", "read_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "rule": "earliest ABS-EE filing per auto loan trust, 2016 Q4 on",
               "trusts": trusts, "log": log}, open(out, "w"), indent=1)
    print(len(trusts), "trusts;", len({t["shelf"] for t in trusts}), "shelves")


class Agg:
    def __init__(self):
        self.rate = defaultdict(Counter); self.score = defaultdict(Counter); self.trusts = defaultdict(set); self.shelves = defaultdict(set)

    def add(self, key, rate_bp, sc, trust, shelf):
        self.rate[key][rate_bp] += 1
        if sc is not None: self.score[key][sc] += 1
        self.trusts[key].add(trust); self.shelves[key].add(shelf)

    def dump(self):
        return {k: {"rate": dict(self.rate[k]), "score": dict(self.score[k]), "trusts": sorted(self.trusts[k]), "shelves": sorted(self.shelves[k])} for k in self.rate}


def read_pool(stream, agg, trust, shelf):
    """One trust's pool. Returns counts and the score-type tally; adds loans to agg under keys month|new_used|band."""
    c = Counter(); types = Counter(); kept = []
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        row = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear(); c["loans_read"] += 1
        m = re.match(r"^(\d{2})/(\d{4})$", row.get("originationDate", ""))
        if not m: c["no_origination_date"] += 1; continue
        month = f"{m.group(2)}-{m.group(1)}"
        if month < FIRST_MONTH: c["before_2016"] += 1; continue
        if row.get("subvented", "0") != "0": c["subvented"] += 1; continue
        try: rate = float(row.get("originalInterestRatePercentage", "")) * 100
        except ValueError: c["no_rate"] += 1; continue
        if not 0 <= rate <= 60: c["rate_out_of_range"] += 1; continue
        nu = {"1": "new", "2": "used"}.get(row.get("vehicleNewUsedCode", ""))
        if not nu: c["new_used_not_stated"] += 1; continue
        types[row.get("obligorCreditScoreType", "") or "(not stated)"] += 1
        try: sc = int(float(row.get("obligorCreditScore", ""))); sc = sc if 300 <= sc <= 850 else None
        except ValueError: sc = None
        kept.append((month, nu, sc, int(round(rate * 100)))); c["kept"] += 1
    top = types.most_common(1)[0][0] if types else "(not stated)"
    bureau = bool(A.BUREAU.search(top)) and not A.NOT_BUREAU.search(top)
    for month, nu, sc, bp in kept:
        agg.add(f"{month}|{nu}|all scores", bp, sc if bureau else None, trust, shelf)
        if bureau and sc is not None: agg.add(f"{month}|{nu}|{A.band(sc)}", bp, sc, trust, shelf)
    return c, top, bureau


def shard(trusts_file, k, n, out):
    trusts = json.load(open(trusts_file))["trusts"]; agg = Agg(); log = []; tmp = os.path.join(tempfile.mkdtemp(), "a.xml")
    for i, f in enumerate(trusts):
        if i % n != k: continue
        acc = f["file"].split("/")[-1].replace(".txt", ""); base = f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{acc.replace('-', '')}"
        e = {"trust": f["name"], "shelf": f["shelf"], "filed": f["date"], "accession": acc}
        try:
            items = json.loads(A.fetch(base + "/index.json"))["directory"]["item"]
            xs = sorted([x for x in items if x["name"].lower().endswith(".xml")], key=lambda x: -int(x.get("size") or 0))
            if not xs: raise RuntimeError("no xml in the filing")
            e["file"] = base + "/" + xs[0]["name"]; e["sha256"] = A.fetch(e["file"], to_file=tmp)
            c, top, bureau = read_pool(open(tmp, "rb"), agg, f["name"], f["shelf"]); e.update(counts=dict(c), score_described_as=top, score_reads_as_bureau=bureau)
        except Exception as ex:
            e["error"] = str(ex)[:200]
        finally:
            if os.path.exists(tmp): os.remove(tmp)
        log.append(e); print(f["name"], e.get("counts", {}).get("kept", e.get("error")), flush=True)
    json.dump({"shard": k, "of": n, "filings": log, "cells": agg.dump()}, open(out, "w"))


def pct_from_hist(h):
    n = sum(h.values()); out = {}; items = sorted((int(k), v) for k, v in h.items())
    for p in PCT:
        rank = max(1, math.ceil(p / 100 * n)); run = 0
        for val, cnt in items:
            run += cnt
            if run >= rank: out[str(p)] = val / 100; break
    return n, out


def median_score(h):
    if not h: return None
    n = sum(h.values()); rank = math.ceil(n / 2); run = 0
    for val, cnt in sorted((int(k), v) for k, v in h.items()):
        run += cnt
        if run >= rank: return val


def combine(d, out):
    rate = defaultdict(Counter); score = defaultdict(Counter); trusts = defaultdict(set); shelves = defaultdict(set); filings = []
    for p in sorted(glob.glob(os.path.join(d, "**", "*.json"), recursive=True)):
        part = json.load(open(p)); filings += part["filings"]
        for k, v in part["cells"].items():
            rate[k].update({int(a): b for a, b in v["rate"].items()}); score[k].update({int(a): b for a, b in v["score"].items()})
            trusts[k] |= set(v["trusts"]); shelves[k] |= set(v["shelves"])
    today = dt.date.today(); mo = today.year * 12 + today.month - 1 - PROVISIONAL_MONTHS; prov_from = f"{mo // 12}-{mo % 12 + 1:02d}"
    series = defaultdict(dict)
    for k in sorted(rate):
        month, nu, b = k.split("|")
        n, p = pct_from_hist(rate[k])
        if n < MIN_CELL: continue
        series[f"{nu}|{b}"][month] = {"n": n, "percentiles": p, "trusts": len(trusts[k]), "shelves": len(shelves[k]), "median_score": median_score(score[k]), "provisional": month >= prov_from}
    filings.sort(key=lambda e: (e["filed"], e["trust"]))
    doc = {"id": "frc:data:auto-rate-series", "generated": today.isoformat(), "definition": "docstring of scripts/auto_rate_series.py at the commit that registered it (2026-12-12)",
           "figure": "original interest rate, percent, as reported to investors in the SEC asset file", "percentile_method": "nearest rank on rates rounded to 0.01 point",
           "min_loans_per_cell": MIN_CELL, "provisional_from": prov_from, "order": "no ranking; issuers are named only in the filings list",
           "trusts_read": sum(1 for e in filings if "counts" in e), "trusts_failed": sum(1 for e in filings if "error" in e),
           "loans_kept": sum(e.get("counts", {}).get("kept", 0) for e in filings),
           "does_not_establish": ["anything about loans that were not securitized", "that the mix of issuers is the same from month to month (counts and median scores per cell show how it moves)",
                                  "what anyone will be offered", "why a loan was written at its rate"],
           "series": {k: dict(sorted(v.items())) for k, v in sorted(series.items())}, "filings": filings}
    doc["sha256"] = hashlib.sha256(json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(doc, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("trusts read", doc["trusts_read"], "failed", doc["trusts_failed"], "loans kept", doc["loans_kept"], "series", len(series))


def selftest():
    def pool(month_rate_score, stype="FICO 8"):
        return ('<assetData xmlns="x">' + "".join(
            f"<assets><originationDate>{m}</originationDate><originalInterestRatePercentage>{r:.4f}</originalInterestRatePercentage><obligorCreditScoreType>{stype}</obligorCreditScoreType>"
            f"<obligorCreditScore>{s}</obligorCreditScore><vehicleNewUsedCode>{nu}</vehicleNewUsedCode><subvented>{sv}</subvented></assets>" for m, r, s, nu, sv in month_rate_score) + "</assetData>").encode()
    rows = [("03/2019", 0.05 + (i % 10) / 1000, 740, "2", "0") for i in range(400)] + [("03/2019", 0.15, 600, "2", "0")] * 350 + [("03/2019", 0.01, 760, "1", "1")] * 50 \
         + [("12/2015", 0.07, 700, "2", "0")] * 10 + [("03/2019", 0.99, 700, "2", "0")] * 5 + [("03/2019", 0.08, 0, "2", "0")] * 20
    agg = Agg(); c, top, bur = read_pool(io.BytesIO(pool(rows)), agg, "T1", "S1")
    agg2 = Agg(); c2, top2, bur2 = read_pool(io.BytesIO(pool([("04/2019", 0.09, 700, "2", "0")] * 400, "Proprietary custom score")), agg2, "T2", "S2")
    d = tempfile.mkdtemp()
    for i, a in enumerate((agg, agg2)): json.dump({"filings": [{"trust": f"T{i+1}", "filed": "2019-05-01", "counts": {"kept": 1}}], "cells": a.dump()}, open(os.path.join(d, f"p{i}.json"), "w"))
    out = os.path.join(d, "s.json"); combine(d, out); s = json.load(open(out))["series"]
    ch = [c["kept"] == 770 and c["subvented"] == 50 and c["before_2016"] == 10 and c["rate_out_of_range"] == 5, bur and not bur2,
          s["used|720 and over"]["2019-03"]["n"] == 400 and s["used|720 and over"]["2019-03"]["percentiles"]["50"] == 5.4,
          s["used|580-619"]["2019-03"]["percentiles"]["50"] == 15.0 and s["used|580-619"]["2019-03"]["median_score"] == 600,
          s["used|all scores"]["2019-03"]["n"] == 770 and "new|all scores" not in s,
          "used|660-719" not in s or "2019-04" not in s.get("used|660-719", {}), s["used|all scores"]["2019-04"]["median_score"] is None and s["used|all scores"]["2019-04"]["n"] == 400,
          pct_from_hist({500: 1, 600: 1, 700: 1, 800: 1})[1] == {"10": 5.0, "25": 5.0, "50": 6.0, "75": 7.0, "90": 8.0}, list(quarters((2017, 2))) == [(2016, 4), (2017, 1), (2017, 2)]]
    print("auto rate series selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


if __name__ == "__main__":
    a = sys.argv
    if "--selftest" in a: selftest()
    elif "--list" in a: list_trusts(a[2])
    elif "--shard" in a: shard(a[2], int(a[3]), int(a[4]), a[5])
    elif "--combine" in a: combine(a[2], a[3])
    else: print(__doc__)
