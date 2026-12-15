#!/usr/bin/env python3
"""Structure probe, not a finding: how do the monthly ABS-EE files of one auto loan trust record a loan that stops paying?

Before a reading of loan outcomes can be defined, three facts about the files have to be known, and this probe reads only
those. It tabulates NO outcome by interest rate, credit score, vehicle or state, so that the later definition is written
without having seen the answer.

  1. Does a loan that was charged off or paid off stay in later monthly files, or does it drop out?
  2. Which values do zeroBalanceCode, repossessedIndicator and currentDelinquencyStatus take, and how often are they filled?
  3. Is assetNumber stable from month to month inside one trust?

For each of a few trusts first filed in 2024 (one per shelf, names in alphabetical order, spread across the list) it reads the
earliest ABS-EE filing and the filings nearest to 6 and 12 months after it, and writes per file: assets, value counts of the
status fields, and how many asset numbers of the first file are still present. Shelf names appear only as the name of the
file read; nothing is compared between shelves.

    python3 scripts/auto_performance_probe.py provenance/auto-performance-probe/report.json [--trusts 4]
    python3 scripts/auto_performance_probe.py --selftest
"""
import datetime as dt, io, json, os, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_offer_distribution as A
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def bucket(v):
    try: d = int(float(v))
    except (TypeError, ValueError): return "not a number" if v else "empty"
    return "0" if d <= 0 else "1-29" if d < 30 else "30-59" if d < 60 else "60-89" if d < 90 else "90-119" if d < 120 else "120+"


def read_file(stream):
    ids = set(); c = Counter(); zb = Counter(); rep = Counter(); dq = Counter(); added = Counter()
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        g = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear(); c["assets"] += 1
        ids.add(g.get("assetNumber", "")); zb[g.get("zeroBalanceCode", "") or "empty"] += 1; rep[g.get("repossessedIndicator", "") or "empty"] += 1
        dq[bucket(g.get("currentDelinquencyStatus", ""))] += 1; added[g.get("assetAddedIndicator", "") or "empty"] += 1
        try:
            if float(g.get("chargedoffPrincipalAmount", "") or 0) > 0: c["chargedoff_amount_positive"] += 1
        except ValueError: c["chargedoff_amount_not_a_number"] += 1
        try:
            if float(g.get("reportingPeriodActualEndBalanceAmount", "") or 0) <= 0: c["end_balance_zero"] += 1
        except ValueError: c["end_balance_not_a_number"] += 1
        if g.get("zeroBalanceEffectiveDate"): c["zero_balance_date_filled"] += 1
    return ids, {"counts": dict(c), "zeroBalanceCode": dict(zb.most_common()), "repossessedIndicator": dict(rep.most_common()),
                 "currentDelinquencyStatus_days": dict(dq.most_common()), "assetAddedIndicator": dict(added.most_common())}


def pick_later(filings, first_date, months):
    """The filing of the same trust whose date is nearest to first_date + months (30.44 days each)."""
    t = dt.date.fromisoformat(first_date) + dt.timedelta(days=round(months * 30.44))
    return min(filings, key=lambda f: abs((dt.date.fromisoformat(f["date"]) - t).days)) if filings else None


def selftest():
    def xml(rows): return ('<assetData xmlns="x">' + "".join("<assets>" + "".join(f"<{k}>{v}</{k}>" for k, v in r.items()) + "</assets>" for r in rows) + "</assetData>").encode()
    a = [{"assetNumber": i, "zeroBalanceCode": "", "repossessedIndicator": "false", "currentDelinquencyStatus": str(i * 20), "chargedoffPrincipalAmount": "0", "reportingPeriodActualEndBalanceAmount": "100"} for i in range(8)]
    b = [dict(a[0]), dict(a[1], zeroBalanceCode="2", chargedoffPrincipalAmount="50.5", reportingPeriodActualEndBalanceAmount="0", zeroBalanceEffectiveDate="05/2025"), dict(a[2], repossessedIndicator="true")]
    i1, r1 = read_file(io.BytesIO(xml(a))); i2, r2 = read_file(io.BytesIO(xml(b)))
    fl = [{"date": "2024-07-15"}, {"date": "2024-08-15"}, {"date": "2025-01-16"}]
    ch = [r1["counts"]["assets"] == 8 and len(i1) == 8, r1["currentDelinquencyStatus_days"] == {"0": 1, "1-29": 1, "30-59": 1, "60-89": 2, "90-119": 1, "120+": 2},
          r2["zeroBalanceCode"] == {"empty": 2, "2": 1}, r2["counts"]["chargedoff_amount_positive"] == 1 and r2["counts"]["end_balance_zero"] == 1 and r2["counts"]["zero_balance_date_filled"] == 1,
          r2["repossessedIndicator"] == {"false": 2, "true": 1}, len(i1 & i2) == 3, pick_later(fl, "2024-07-15", 6)["date"] == "2025-01-16", pick_later(fl, "2024-07-15", 1)["date"] == "2024-08-15",
          bucket("") == "empty" and bucket("x") == "not a number" and bucket("-3") == "0"]
    print("auto performance probe selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


def main(out, n_trusts):
    trusts = json.load(open(os.path.join(ROOT, "provenance/auto-rate-series/trusts.json"), encoding="utf-8"))["trusts"]
    first = {}                                                            # one trust per shelf: its earliest 2024 trust
    for t in sorted(trusts, key=lambda t: t["date"]):
        if t["date"].startswith("2024") and t["shelf"] not in first: first[t["shelf"]] = t
    names = sorted(first); picks = [first[k] for k in names][:: max(1, len(names) // n_trusts)][:n_trusts]
    report = {"id": "frc:probe:auto-performance", "run_on": dt.date.today().isoformat(), "status": "structure probe; tabulates no outcome by rate, score, vehicle or state", "read": [], "log": []}
    idx = {}; tmp = os.path.join(tempfile.mkdtemp(), "a.xml")
    for t in picks:
        y0 = int(t["date"][:4]); q0 = (int(t["date"][5:7]) - 1) // 3 + 1; fl = []
        for k in range(6):                                                # the first quarter and the five after it
            y, q = y0 + (q0 - 1 + k) // 4, (q0 - 1 + k) % 4 + 1
            if (y, q) not in idx:
                try: idx[(y, q)] = A.parse_form_idx(A.fetch(f"https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{q}/form.idx"))
                except Exception as e: idx[(y, q)] = []; report["log"].append(f"{y} QTR{q}: {str(e)[:120]}")
            fl += [f for f in idx[(y, q)] if f["cik"] == t["cik"] and f.get("form", "ABS-EE") == "ABS-EE"]
        fl = sorted({f["file"]: f for f in fl}.values(), key=lambda f: f["date"])
        entry = {"trust": t["name"], "abs_ee_filings_found": len(fl), "dates": [f["date"] for f in fl], "files": []}; base_ids = None
        chosen = []
        for f in [fl[0] if fl else None, pick_later(fl, t["date"], 6), pick_later(fl, t["date"], 12)]:
            if f and f["file"] not in [c["file"] for c in chosen]: chosen.append(f)
        for f in chosen:
            acc = f["file"].split("/")[-1].replace(".txt", ""); base = f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{acc.replace('-', '')}"
            try:
                items = json.loads(A.fetch(base + "/index.json"))["directory"]["item"]
                xs = sorted([i for i in items if i["name"].lower().endswith(".xml")], key=lambda i: -int(i.get("size") or 0))
                sha = A.fetch(base + "/" + xs[0]["name"], to_file=tmp); ids, r = read_file(open(tmp, "rb"))
                if base_ids is None: base_ids = ids
                r.update({"filed": f["date"], "sha256": sha, "first_file_asset_numbers_still_present": len(base_ids & ids), "asset_numbers_not_in_first_file": len(ids - base_ids)})
                entry["files"].append(r)
            except Exception as e:
                entry["files"].append({"filed": f["date"], "error": str(e)[:200]})
            print(t["name"], f["date"], entry["files"][-1].get("counts", entry["files"][-1].get("error")), flush=True)
        report["read"].append(entry); json.dump(report, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    if len(sys.argv) < 2: sys.exit(__doc__)
    a = sys.argv[2:]; main(sys.argv[1], int(a[a.index("--trusts") + 1]) if "--trusts" in a else 4)
