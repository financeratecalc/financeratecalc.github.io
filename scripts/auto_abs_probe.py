#!/usr/bin/env python3
"""Probe: can the loan-level auto loan files on SEC EDGAR (form ABS-EE, exhibit EX-102) be read into rate distributions?

Exploratory, not a published figure. It reads the EDGAR form index for recent quarters, picks the latest ABS-EE filing of a
few auto loan trusts from different sponsors, streams each asset data file, and writes what it finds: the element names
present, how many loans, and raw percentiles of the original interest rate by credit score band and new/used.
Nothing is assumed about units: the rate is reported as found (some files give 0.0699, some 6.99).

    python3 scripts/auto_abs_probe.py provenance/auto-abs-probe/report.json [--max-sponsors 6]
    python3 scripts/auto_abs_probe.py --selftest
"""
import datetime as dt, io, json, math, os, re, sys, time, urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
UA = "FinanceRateCalc/1.0 (open research; press@financeratecalc.com)"
AUTO = re.compile(r"auto|carmax|carvana|drive|bridgecrest|exeter|americredit|world omni", re.I)
LEASE = re.compile(r"leas", re.I)
BANDS = [(0, 579, "under 580"), (580, 619, "580-619"), (620, 659, "620-659"), (660, 719, "660-719"), (720, 900, "720 and over")]
PCT = [5, 10, 25, 50, 75, 90, 95]


def get(url, binary=False, tries=3):
    for i in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"}), timeout=300)
            b = r.read(); time.sleep(0.4); return b if binary else b.decode("utf-8", "ignore")
        except Exception as e:
            err = e; time.sleep(3 * (i + 1))
    raise err


def sponsor(name):
    return re.sub(r"\s+(trust|llc|l\.l\.c\.)?\s*\d{4}-[a-z0-9]+.*$", "", name, flags=re.I).strip() or name


def parse_form_idx(text):
    out = []
    for l in text.splitlines():
        if not l.startswith("ABS-EE "): continue
        m = re.match(r"^(ABS-EE(?:/A)?)\s+(.*?)\s{2,}(\d+)\s+(\d{4}-\d{2}-\d{2})\s+(\S+)\s*$", l)
        if m: out.append({"form": m.group(1), "name": m.group(2).strip(), "cik": m.group(3), "date": m.group(4), "file": m.group(5)})
    return out


def band(score):
    for lo, hi, lab in BANDS:
        if lo <= score <= hi: return lab
    return "no usable score"


def pct(v):
    v = sorted(v); n = len(v)
    return {str(p): round(v[max(0, math.ceil(p / 100 * n) - 1)], 5) for p in PCT}


def read_assets(stream, cap=None):
    tags = Counter(); n = 0; cells = defaultdict(list); years = Counter(); sample = None; states = Counter()
    for ev, el in ET.iterparse(stream, events=("end",)):
        t = el.tag.rsplit("}", 1)[-1]
        if t != "assets": continue
        row = {c.tag.rsplit("}", 1)[-1]: (c.text or "").strip() for c in el}
        el.clear(); n += 1
        for k in row: tags[k] += 1
        if sample is None: sample = {k: v for k, v in list(row.items())[:80]}
        try: rate = float(row.get("originalInterestRatePercentage", ""))
        except ValueError: rate = None
        try: sc = int(float(row.get("obligorCreditScore", "")))
        except ValueError: sc = None
        nu = {"1": "new", "2": "used"}.get(row.get("vehicleNewUsedCode", ""), "new/used not stated")
        y = (row.get("originationDate", "") or "")[-4:]
        if y.isdigit(): years[y] += 1
        if row.get("obligorGeographicLocation"): states[row["obligorGeographicLocation"]] += 1
        if rate is not None: cells[(band(sc) if sc is not None else "no usable score", nu)].append(rate)
        if cap and n >= cap: break
    return {"loans": n, "elements": dict(tags.most_common()), "origination_years": dict(sorted(years.items())), "states_seen": len(states), "sample_first_loan": sample,
            "rate_raw_by_score_band_and_new_used": {f"{b} | {u}": {"n": len(v), "percentiles": pct(v)} for (b, u), v in sorted(cells.items()) if len(v) >= 30}}


def selftest():
    idx = "Form Type   Company Name                                                  CIK         Date Filed  File Name\n" + "-" * 120 + "\nABS-EE      Example Auto Receivables Trust 2026-3                         1999999     2026-11-15  edgar/data/1999999/0001999999-26-000123.txt\nABS-EE      Some Card Master Trust                                        1888888     2026-11-16  edgar/data/1888888/0001888888-26-000001.txt\n10-K        Example Auto Receivables Trust 2026-3                         1999999     2026-11-15  edgar/data/1999999/x.txt\n"
    f = parse_form_idx(idx)
    xml = '<assetData xmlns="http://www.sec.gov/edgar/document/absee/autoloan/assetdata">' + "".join(
        f"<assets><assetNumber>{i}</assetNumber><originationDate>03/2026</originationDate><originalInterestRatePercentage>{0.05 + i / 10000:.4f}</originalInterestRatePercentage><obligorCreditScore>{600 + i}</obligorCreditScore><vehicleNewUsedCode>{1 + i % 2}</vehicleNewUsedCode><obligorGeographicLocation>TX</obligorGeographicLocation></assets>" for i in range(200)) + "</assetData>"
    r = read_assets(io.BytesIO(xml.encode()))
    ch = [len(f) == 2 and f[0]["cik"] == "1999999" and f[0]["file"].endswith("000123.txt"), sponsor("Example Auto Receivables Trust 2026-3") == "Example Auto Receivables", bool(AUTO.search(f[0]["name"])) and not AUTO.search(f[1]["name"]),
          r["loans"] == 200, r["origination_years"] == {"2026": 200}, "660-719 | new" in r["rate_raw_by_score_band_and_new_used"], r["elements"]["obligorCreditScore"] == 200, band(579) == "under 580" and band(720) == "720 and over" and band(950) == "no usable score"]
    print("auto abs probe selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


def main(out, max_sponsors):
    today = dt.date.today(); log = []; filings = []
    q = (today.month - 1) // 3 + 1; quarters = [(today.year, q)] + [((today.year, q - 1) if q > 1 else (today.year - 1, 4))]
    for y, qq in quarters:
        try:
            got = parse_form_idx(get(f"https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{qq}/form.idx")); filings += got; log.append(f"{y} QTR{qq}: {len(got)} ABS-EE filings")
        except Exception as e:
            log.append(f"{y} QTR{qq}: {e}")
    auto = [f for f in filings if AUTO.search(f["name"]) and not LEASE.search(f["name"])]
    latest = {}
    for f in sorted(auto, key=lambda x: x["date"]):
        latest[sponsor(f["name"])] = f                                   # latest filing per sponsor (newest trust wins by date)
    log.append(f"auto loan ABS-EE filings: {len(auto)}; sponsors: {len(latest)}")
    report = {"id": "frc:probe:auto-abs", "run_on": today.isoformat(), "status": "exploratory probe, not a published figure", "sponsors_seen": sorted(latest), "read": [], "log": log}
    # spread the picks across the alphabet of sponsors, largest names are not known in advance
    picks = [latest[k] for k in sorted(latest)][:: max(1, len(latest) // max_sponsors)][:max_sponsors]
    for f in picks:
        acc = f["file"].split("/")[-1].replace(".txt", ""); base = f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{acc.replace('-', '')}"
        entry = {"trust": f["name"], "cik": f["cik"], "filed": f["date"], "accession": acc}
        try:
            items = json.loads(get(base + "/index.json"))["directory"]["item"]
            xmls = sorted([i for i in items if i["name"].lower().endswith(".xml")], key=lambda i: -int(i.get("size") or 0))
            if not xmls: raise RuntimeError("no xml in filing: " + ", ".join(i["name"] for i in items)[:200])
            x = xmls[0]; entry["file"] = x["name"]; entry["bytes"] = int(x.get("size") or 0)
            if entry["bytes"] > 700_000_000: raise RuntimeError("file larger than 700 MB, skipped")
            raw = get(base + "/" + x["name"], binary=True)
            entry.update(read_assets(io.BytesIO(raw)))
        except Exception as e:
            entry["error"] = str(e)[:300]
        report["read"].append(entry); log.append(f"{f['name']}: {entry.get('loans', entry.get('error'))}")
        json.dump(report, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("\n".join(log))


if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    if len(sys.argv) < 2: sys.exit(__doc__)
    a = sys.argv[2:]; main(sys.argv[1], int(a[a.index("--max-sponsors") + 1]) if "--max-sponsors" in a else 6)
