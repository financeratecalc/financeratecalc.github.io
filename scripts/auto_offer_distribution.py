#!/usr/bin/env python3
"""What car loans were actually written at: rates on securitized auto loans, by issuing shelf, credit score band and new/used.

Source: the loan-level asset files (form ABS-EE, exhibit EX-102) that issuers of auto loan securities file with the SEC.
Definition, fixed before the first full run (an exploratory probe on 2026-12-11 showed only that the files can be read):

  filings   EDGAR form index for the current quarter and the three before it; form ABS-EE; company names that carry a series
            ("... Trust 2026-1") and read as auto loans, not leases. A shelf is the trust name without its series, letter case
            ignored. For each shelf the TRUSTS_PER_SHELF most recently issued series are read, each from its latest filing.
  loans     a loan counts once per trust. Kept: originated in the WINDOW_MONTHS months before the run month, a reported
            original interest rate, and no subvention (the file's own flag is 0). Subvented loans, the manufacturer-paid
            low rates, are counted and left out of every cell.
  cells     shelf x new/used x score band (under 580, 580-619, 620-659, 660-719, 720 and over), plus "all scores".
            A score band is used only for a numeric score from 300 to 850. Each shelf's own description of its score
            (obligorCreditScoreType) is published; a shelf whose description does not read as a credit bureau score gets
            "all scores" cells only, because its bands would not mean what a reader's own score means.
  figure    original interest rate in percent; percentiles 5 to 95 in steps of 5, nearest rank; a cell needs MIN_CELL loans.

Addendum, registered 2026-12-11 after the first full run and before the second: the first run recognised a series only at the
end of a trust's name and so missed trusts named "... 2026-A Owner Trust". Those names are now read as well. Nothing else in
the definition changed. The first run's output is kept as data/auto-offer-distribution-run1.json.

These are loans that were sold into securities, not every loan a lender wrote, and a shelf is not a lender's whole business.
The rate is the contract rate reported to investors, not an APR disclosure. No ranking is written; shelves are in name order.

    python3 scripts/auto_offer_distribution.py data/auto-offer-distribution.json        --selftest
"""
import datetime as dt, hashlib, io, json, math, os, re, sys, tempfile, time, urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
UA = "FinanceRateCalc/1.0 (open research; press@financeratecalc.com)"
AUTO = re.compile(r"auto|carmax|carvana|drive|bridgecrest|exeter|americredit|world omni", re.I); LEASE = re.compile(r"leas", re.I)
SERIES = re.compile(r"^(.*?)(?:\s+trust)?\s+(20\d{2})\s*-\s*([A-Za-z0-9]+)\s*$", re.I)
SERIES_MID = re.compile(r"^(.*?)\s+(20\d{2})\s*-\s*([A-Za-z0-9]+)\s+owner\s+trust\s*$", re.I)      # addendum of 2026-12-11, see the docstring
BANDS = [(300, 579, "under 580"), (580, 619, "580-619"), (620, 659, "620-659"), (660, 719, "660-719"), (720, 850, "720 and over")]
PCTS = list(range(5, 100, 5)); MIN_CELL = 100; TRUSTS_PER_SHELF = 3; WINDOW_MONTHS = 18
BUREAU = re.compile(r"fico|bureau|vantage|equifax|experian|transunion|beacon", re.I); NOT_BUREAU = re.compile(r"propriet|custom|internal|in-house|scorecard", re.I)


def fetch(url, to_file=None, tries=3):
    for i in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"}), timeout=600)
            if to_file is None:
                b = r.read(); time.sleep(0.4); return b.decode("utf-8", "ignore")
            h = hashlib.sha256()
            with open(to_file, "wb") as f:
                while True:
                    c = r.read(1 << 20)
                    if not c: break
                    f.write(c); h.update(c)
            time.sleep(0.4); return h.hexdigest()
        except Exception as e:
            err = e; time.sleep(4 * (i + 1))
    raise err


def parse_form_idx(text):
    out = []
    for l in text.splitlines():
        m = re.match(r"^(ABS-EE)\s+(.*?)\s{2,}(\d+)\s+(\d{4}-\d{2}-\d{2})\s+(\S+)\s*$", l)
        if m: out.append({"name": m.group(2).strip(), "cik": m.group(3), "date": m.group(4), "file": m.group(5)})
    return out


def shelf_of(name):
    nm = re.sub(r"\s+", " ", name).strip(); m = SERIES.match(nm) or SERIES_MID.match(nm)
    if not m: return None
    return re.sub(r"\s+", " ", m.group(1)).strip().title(), int(m.group(2)), m.group(3).upper()


def band(sc):
    for lo, hi, lab in BANDS:
        if lo <= sc <= hi: return lab
    return None


def pctiles(v):
    v = sorted(v); n = len(v)
    return {str(p): round(v[max(0, math.ceil(p / 100 * n) - 1)], 3) for p in PCTS}


def read_trust(stream, since):
    """since: 'YYYY-MM'. Returns rows (new/used, band or None, rate_pct) and counts."""
    rows = []; c = Counter(); types = Counter()
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        row = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear(); c["loans_read"] += 1
        od = row.get("originationDate", ""); m = re.match(r"^(\d{2})/(\d{4})$", od)
        if not m: c["no_origination_date"] += 1; continue
        if f"{m.group(2)}-{m.group(1)}" < since: c["outside_window"] += 1; continue
        if row.get("subvented", "0") != "0": c["subvented"] += 1; continue
        try: rate = float(row.get("originalInterestRatePercentage", "")) * 100
        except ValueError: c["no_rate"] += 1; continue
        nu = {"1": "new", "2": "used"}.get(row.get("vehicleNewUsedCode", ""))
        if not nu: c["new_used_not_stated"] += 1; continue
        types[row.get("obligorCreditScoreType", "") or "(not stated)"] += 1
        try: sc = int(float(row.get("obligorCreditScore", "")))
        except ValueError: sc = None
        rows.append((nu, band(sc) if sc is not None else None, rate)); c["kept"] += 1
    return rows, c, types


def cells_of(rows, with_bands):
    g = defaultdict(list)
    for nu, b, rate in rows:
        g[f"{nu}|all scores"].append(rate)
        if with_bands and b: g[f"{nu}|{b}"].append(rate)
    return {k: {"n": len(v), "percentiles": pctiles(v)} for k, v in sorted(g.items()) if len(v) >= MIN_CELL}


def build(shelf_rows, meta, since, log):
    shelves = []; pooled = []
    for shelf in sorted(shelf_rows):
        rows, types = shelf_rows[shelf]["rows"], shelf_rows[shelf]["types"]
        top = types.most_common(1)[0][0] if types else "(not stated)"
        bureau = bool(BUREAU.search(top)) and not NOT_BUREAU.search(top)
        cells = cells_of(rows, bureau)
        if not cells: continue
        shelves.append({"shelf": shelf, "score_described_as": top, "score_reads_as_bureau": bureau, "trusts": meta[shelf], "loans_kept": len(rows), "cells": cells})
        if bureau: pooled += rows
    d = {"id": "frc:data:auto-offer-distribution", "generated": dt.date.today().isoformat(), "window": f"loans originated from {since} on", "trusts_per_shelf": TRUSTS_PER_SHELF, "min_loans_per_cell": MIN_CELL,
         "definition": "docstring of scripts/auto_offer_distribution.py at the commit that registered it", "percentile_method": "nearest rank, percentiles 5 to 95 in steps of 5", "order": "shelf name; no ranking field",
         "figure": "original interest rate, percent, as reported to investors in the SEC asset file", "source": "SEC EDGAR, form ABS-EE, exhibit EX-102; each trust entry names its filing and the sha256 of the file read",
         "does_not_establish": ["anything about loans that were not sold into these securities, or a lender's whole business", "why a loan was written at its rate: income, the amount financed against the car's value, the dealer and the term all move it",
                                "what anyone will be offered", "that a rate above a shelf's middle is unfair or below it a good one", "a comparison of one shelf with another on like borrowers"],
         "all_bureau_score_shelves": cells_of(pooled, True), "shelves": shelves, "log": log}
    d["sha256"] = hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    return d


def selftest():
    xml = '<assetData xmlns="x">' + "".join(
        f"<assets><originationDate>{'03/2026' if i % 10 else '01/2020'}</originationDate><originalInterestRatePercentage>{0.05 + (i % 100) / 1000:.4f}</originalInterestRatePercentage><obligorCreditScoreType>FICO Score 8</obligorCreditScoreType>"
        f"<obligorCreditScore>{730 if i % 2 else 600}</obligorCreditScore><vehicleNewUsedCode>2</vehicleNewUsedCode><subvented>{'1' if i % 50 == 1 else '0'}</subvented></assets>" for i in range(1000)) + "</assetData>"
    rows, c, types = read_trust(io.BytesIO(xml.encode()), "2025-06")
    d = build({"Example Auto Receivables": {"rows": rows, "types": types}, "Own Score Auto": {"rows": rows, "types": Counter({"Proprietary custom score": 5})}}, {"Example Auto Receivables": [], "Own Score Auto": []}, "2025-06", [])
    ex = d["shelves"][0]; own = d["shelves"][1]
    ch = [c["loans_read"] == 1000, c["outside_window"] == 100, c["subvented"] == 20, c["kept"] == 880, shelf_of("Santander Drive Auto Receivables Trust 2026-1") == ("Santander Drive Auto Receivables", 2026, "1"),
          shelf_of("CARMAX AUTO OWNER TRUST 2025-3")[0] == "Carmax Auto Owner", shelf_of("Ford Credit Auto Receivables Two LLC") is None, shelf_of("Toyota Auto Receivables 2026-A Owner Trust") == ("Toyota Auto Receivables", 2026, "A"), shelf_of("Honda Auto Receivables 2025-4 Owner Trust")[1:] == (2025, "4"), ex["score_reads_as_bureau"] and "used|720 and over" in ex["cells"] and "used|580-619" in ex["cells"],
          not own["score_reads_as_bureau"] and list(own["cells"]) == ["used|all scores"], d["all_bureau_score_shelves"]["used|all scores"]["n"] == 880, band(299) is None and band(851) is None and band(720) == "720 and over",
          len(parse_form_idx("ABS-EE      Example Auto Receivables Trust 2026-3                         1999999     2026-11-15  edgar/data/1999999/0001999999-26-000123.txt\n")) == 1]
    print("auto offer distribution selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


def main(out):
    today = dt.date.today(); log = []; filings = []
    y, q = today.year, (today.month - 1) // 3 + 1
    for _ in range(4):
        try:
            got = parse_form_idx(fetch(f"https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{q}/form.idx")); filings += got; log.append(f"{y} QTR{q}: {len(got)} ABS-EE filings")
        except Exception as e:
            log.append(f"{y} QTR{q}: {e}")
        y, q = (y, q - 1) if q > 1 else (y - 1, 4)
    mo = today.year * 12 + today.month - 1 - WINDOW_MONTHS; since = f"{mo // 12}-{mo % 12 + 1:02d}"
    latest = {}                                                         # (shelf, year, series) -> latest filing
    for f in sorted(filings, key=lambda x: x["date"]):
        if not AUTO.search(f["name"]) or LEASE.search(f["name"]): continue
        s = shelf_of(f["name"])
        if s: latest[s] = f
    by_shelf = defaultdict(list)
    for (shelf, yr, ser), f in latest.items(): by_shelf[shelf].append((yr, ser, f))
    log.append(f"shelves: {len(by_shelf)}; window from {since}")
    shelf_rows = {}; meta = defaultdict(list); tmp = os.path.join(tempfile.mkdtemp(), "a.xml")
    for shelf in sorted(by_shelf):
        rows = []; types = Counter()
        for yr, ser, f in sorted(by_shelf[shelf], key=lambda t: (t[0], t[2]["date"], t[1]), reverse=True)[:TRUSTS_PER_SHELF]:
            acc = f["file"].split("/")[-1].replace(".txt", ""); base = f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{acc.replace('-', '')}"
            e = {"trust": f["name"], "filed": f["date"], "accession": acc}
            try:
                items = json.loads(fetch(base + "/index.json"))["directory"]["item"]
                xs = sorted([i for i in items if i["name"].lower().endswith(".xml")], key=lambda i: -int(i.get("size") or 0))
                if not xs: raise RuntimeError("no xml in the filing")
                e["file"] = base + "/" + xs[0]["name"]; e["sha256"] = fetch(e["file"], to_file=tmp)
                r, c, t = read_trust(open(tmp, "rb"), since); e["counts"] = dict(c); rows += r; types += t
            except Exception as ex:
                e["error"] = str(ex)[:200]
            meta[shelf].append(e); log.append(f"{f['name']}: {e.get('counts', e.get('error'))}")
            print(log[-1], flush=True)
        shelf_rows[shelf] = {"rows": rows, "types": types}
    d = build(shelf_rows, meta, since, log)
    json.dump(d, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("wrote", out, "shelves", len(d["shelves"]), "loans kept", sum(s["loans_kept"] for s in d["shelves"]))


if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1])
