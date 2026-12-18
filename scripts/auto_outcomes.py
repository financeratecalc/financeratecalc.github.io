#!/usr/bin/env python3
"""Loan outcomes in the SEC auto loan files: among like loans of one issuer, do the loans written at higher rates fail more
often in their first year, and is the difference in loss as large as the difference in rate?

Definition, fixed before any outcome was tabulated. It rests on the structure probe of 2026-12-16
(provenance/auto-performance-probe/report.json), which read no outcome by rate, score, vehicle or state and showed that some
shelves keep a finished loan in every later file while others drop it the month after, that charged-off amounts are
reported per period, and that some trusts add loans after the first file.

  trusts    for each shelf of scripts/auto_offer_distribution.py whose score reads as a credit bureau score, ONE trust: the
            earliest trust first filed in calendar 2024 (provenance/auto-rate-series/trusts.json, sorted by date).
  files     every ABS-EE filing of that trust dated from its first filing to 395 days after it; in each, the largest XML.
            Two filings on the same date count once (the later accession).
  loans     the loans in the trust's FIRST file that are not subvented and have a rate, a new/used code, a score in a band,
            a term and a usable loan-to-value. Loans added later are not followed.
  group     like loans, as in scripts/auto_state_excess.py: shelf x new/used x score band x loan-to-value band x term band,
            at least MIN_CELL loans. Inside a group, loans are ranked by original rate and cut into quarters by rank
            (ties broken by asset number, so the quarters are equal in size and the cut cannot follow the outcome).
  outcome   over the files read, for each loan:
              failed    = in any file, chargedoffPrincipalAmount > 0 or repossessedIndicator is true
              late60    = in any file, currentDelinquencyStatus of 60 days or more
              net_loss  = sum of chargedoffPrincipalAmount minus sum of recoveredAmount, per 100 dollars of original loan
            Nothing is read from zeroBalanceCode: its code table was not confirmed from the SEC's own specification.
  figures   pooled over all groups, and separately by score band and by new/used: for each rate quarter the loans, the
            share failed, the share late60, the net loss per 100 dollars, and the mean original rate. Also the number of
            groups in which the top rate quarter failed more often than the bottom one, out of the groups where they differ.
  order     no figure is written for a shelf or a trust; they are named only in the list of files read.

Expectation written before the run, reported either way: pooled, the top rate quarter fails more often than the bottom one,
and does so in more than half of the groups.

What it cannot establish, and the page must say: that the higher rate caused the failure. Lenders see income, payment
history and the dealer, which the files do not carry, and price on them; a higher failure share among higher-rate loans is
what pricing for risk predicts. The informative comparison is the size of the loss gap against the size of the rate gap,
and twelve months is only the first part of a loan's life, so the loss gap is a floor, not the whole.

    python3 scripts/auto_outcomes.py --shard K N out.json      --combine DIR data/auto-outcomes.json      --selftest
"""
import datetime as dt, glob, hashlib, json, os, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_offer_distribution as A
import auto_state_excess as S
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIN_CELL = 100; DAYS = 395; QUARTERS = ["lowest rates", "second", "third", "highest rates"]


def num(v):
    try: return float(v)
    except (TypeError, ValueError): return None


def first_file(stream):
    """asset number -> (new/used, band, rate, amount, ltv band, term band); plus counts and the score types seen."""
    rows = {}; c = Counter(); types = Counter()
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        g = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear(); c["loans_read"] += 1
        types[g.get("obligorCreditScoreType", "") or "(not stated)"] += 1
        if g.get("subvented", "0") != "0": c["subvented"] += 1; continue
        rate = num(g.get("originalInterestRatePercentage")); nu = {"1": "new", "2": "used"}.get(g.get("vehicleNewUsedCode", ""))
        sc = num(g.get("obligorCreditScore")); P = num(g.get("originalLoanAmount")); n = num(g.get("originalLoanTerm")); v = num(g.get("vehicleValueAmount"))
        b = A.band(int(sc)) if sc is not None else None
        if rate is None or not nu or not b or not P or not n or not v or v <= 0 or not g.get("assetNumber"): c["missing_a_field"] += 1; continue
        lb, tb = S.ltv_band(P / v * 100), S.term_band(int(n))
        if not lb or not tb: c["outside_bands"] += 1; continue
        rows[g["assetNumber"]] = (nu, b, rate * 100, P, lb, tb); c["kept"] += 1
    return rows, c, types


def later_file(stream, state):
    """state: asset number -> [failed, late60, charged_off, recovered]; only loans already in state are updated."""
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        g = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear()
        s = state.get(g.get("assetNumber", ""))
        if s is None: continue
        co = num(g.get("chargedoffPrincipalAmount")) or 0.0; rec = num(g.get("recoveredAmount")) or 0.0; dq = num(g.get("currentDelinquencyStatus"))
        if co > 0 or g.get("repossessedIndicator", "").lower() == "true": s[0] = True
        if dq is not None and dq >= 60: s[1] = True
        s[2] += max(co, 0.0); s[3] += max(rec, 0.0)


def quarter_rows(shelf, rows, state):
    """One record per loan in a group of at least MIN_CELL: (group key, quarter 0..3, band, nu, rate, amount, failed, late60, net loss)."""
    groups = defaultdict(list)
    for a, (nu, b, rate, P, lb, tb) in rows.items(): groups[(shelf, nu, b, lb, tb)].append((rate, a))
    out = []
    for key, v in groups.items():
        if len(v) < MIN_CELL: continue
        v.sort(); n = len(v)
        for i, (rate, a) in enumerate(v):
            nu, b, _, P, _, _ = rows[a]; s = state[a]
            out.append(("|".join(key), min(3, i * 4 // n), b, nu, rate, P, s[0], s[1], s[2] - s[3]))
    return out


def tabulate(recs):
    def table(sel):
        t = []
        for q in range(4):
            x = [r for r in sel if r[1] == q]
            if not x: t.append({"rate_quarter": QUARTERS[q], "loans": 0}); continue
            amt = sum(r[5] for r in x)
            t.append({"rate_quarter": QUARTERS[q], "loans": len(x), "mean_original_rate": round(sum(r[4] for r in x) / len(x), 2), "share_failed": round(sum(r[6] for r in x) / len(x), 4),
                      "share_late_60_days": round(sum(r[7] for r in x) / len(x), 4), "net_loss_per_100_dollars": round(sum(r[8] for r in x) / amt * 100, 3)})
        return t
    by = defaultdict(lambda: [[0, 0], [0, 0]])                              # group -> [bottom [failed, n], top [failed, n]]
    for r in recs:
        if r[1] in (0, 3): e = by[r[0]][0 if r[1] == 0 else 1]; e[0] += r[6]; e[1] += 1
    more = sum(1 for b, t in by.values() if t[0] / t[1] > b[0] / b[1]); fewer = sum(1 for b, t in by.values() if t[0] / t[1] < b[0] / b[1])
    bands = sorted({r[2] for r in recs}, key=lambda b: [x[2] for x in A.BANDS].index(b))
    return {"groups": len(by), "loans": len(recs), "pooled": table(recs), "by_score_band": {b: table([r for r in recs if r[2] == b]) for b in bands},
            "by_new_used": {u: table([r for r in recs if r[3] == u]) for u in ("new", "used") if any(r[3] == u for r in recs)},
            "groups_top_quarter_failed_more": more, "groups_top_quarter_failed_less": fewer, "groups_equal": len(by) - more - fewer}


def selftest():
    rows = {}; state = {}
    for i in range(400):                                                    # one group; rates 5.00..8.99; the 100 highest rates fail, loss 10 per 100
        a = f"A{i:04d}"; rows[a] = ("used", "660-719", 5 + i / 100, 20000.0, "90 to 110", "61 to 72 months"); state[a] = [i >= 300, i >= 200, 2000.0 if i >= 300 else 0.0, 0.0]
    for i in range(50): rows[f"B{i}"] = ("new", "720 and over", 3.0, 30000.0, "90 to 110", "61 to 72 months"); state[f"B{i}"] = [True, True, 0.0, 0.0]      # under MIN_CELL: left out
    lb, tb = S.ltv_band(100), S.term_band(66); rows = {a: (r[0], r[1], r[2], r[3], lb, tb) for a, r in rows.items()}
    recs = quarter_rows("Example Auto", rows, state); t = tabulate(recs); p = t["pooled"]
    xml = ('<assetData xmlns="x">' + "".join(f"<assets><assetNumber>{a}</assetNumber><chargedoffPrincipalAmount>{c}</chargedoffPrincipalAmount><recoveredAmount>{r}</recoveredAmount><repossessedIndicator>{rp}</repossessedIndicator><currentDelinquencyStatus>{d}</currentDelinquencyStatus></assets>"
           for a, c, r, rp, d in [("X1", "0", "0", "false", "0"), ("X2", "500.5", "100", "false", "45"), ("X3", "0", "0", "true", "75"), ("NEW", "900", "0", "true", "120")]) + "</assetData>").encode()
    import io
    st = {"X1": [False, False, 0.0, 0.0], "X2": [False, False, 0.0, 0.0], "X3": [False, False, 0.0, 0.0]}; later_file(io.BytesIO(xml), st); later_file(io.BytesIO(xml), st)
    ch = [len(recs) == 400, [x["loans"] for x in p] == [100, 100, 100, 100], [x["share_failed"] for x in p] == [0, 0, 0, 1], [x["share_late_60_days"] for x in p] == [0, 0, 1, 1],
          p[3]["net_loss_per_100_dollars"] == 10.0 and p[0]["net_loss_per_100_dollars"] == 0.0, abs(p[0]["mean_original_rate"] - 5.5) < 0.011 and abs(p[3]["mean_original_rate"] - 8.5) < 0.011,
          t["groups"] == 1 and t["groups_top_quarter_failed_more"] == 1 and t["groups_top_quarter_failed_less"] == 0, list(t["by_new_used"]) == ["used"], list(t["by_score_band"]) == ["660-719"],
          st["X1"] == [False, False, 0.0, 0.0], st["X2"] == [True, False, 1001.0, 200.0], st["X3"] == [True, True, 0.0, 0.0], "NEW" not in st, num("x") is None and num("1.5") == 1.5]
    print("auto outcomes selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


def picks():
    trusts = json.load(open(os.path.join(ROOT, "provenance/auto-rate-series/trusts.json"), encoding="utf-8"))["trusts"]; first = {}
    for t in sorted(trusts, key=lambda t: (t["date"], t["name"])):
        if t["date"].startswith("2024") and t["shelf"] not in first: first[t["shelf"]] = t
    return [first[k] for k in sorted(first)]


def shard(k, n, out):
    mine = [t for i, t in enumerate(picks()) if i % n == k]; log = []; recs = []; idx = {}; tmp = os.path.join(tempfile.mkdtemp(), "a.xml")
    for t in mine:
        d0 = dt.date.fromisoformat(t["date"]); fl = []
        for j in range(DAYS // 90 + 3):
            y, q = d0.year + ((d0.month - 1) // 3 + j) // 4, ((d0.month - 1) // 3 + j) % 4 + 1
            if (y, q) not in idx:
                try: idx[(y, q)] = A.parse_form_idx(A.fetch(f"https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{q}/form.idx"))
                except Exception as e: idx[(y, q)] = []; log.append(f"{y} QTR{q}: {str(e)[:120]}")
            fl += [f for f in idx[(y, q)] if f["cik"] == t["cik"]]
        byday = {}
        for f in sorted(fl, key=lambda f: (f["date"], f["file"])):
            if 0 <= (dt.date.fromisoformat(f["date"]) - d0).days <= DAYS: byday[f["date"]] = f
        fl = [byday[d] for d in sorted(byday)]; rows = None; state = None; bureau = False
        for f in fl:
            acc = f["file"].split("/")[-1].replace(".txt", ""); base = f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{acc.replace('-', '')}"
            try:
                items = json.loads(A.fetch(base + "/index.json"))["directory"]["item"]
                xs = sorted([i for i in items if i["name"].lower().endswith(".xml")], key=lambda i: -int(i.get("size") or 0))
                sha = A.fetch(base + "/" + xs[0]["name"], to_file=tmp)
                if rows is None:
                    rows, c, types = first_file(open(tmp, "rb")); top = types.most_common(1)[0][0] if types else ""
                    bureau = bool(A.BUREAU.search(top) and not A.NOT_BUREAU.search(top)); state = {a: [False, False, 0.0, 0.0] for a in rows}
                    log.append(f"{t['name']} {f['date']} first file: {dict(c)} score type '{top}' bureau {bureau} sha256 {sha}")
                    if not bureau: break
                later_file(open(tmp, "rb"), state)                       # the first file is read for outcomes too
                if rows is not None and f is not fl[0]: log.append(f"{t['name']} {f['date']} sha256 {sha}")
            except Exception as e:
                log.append(f"{t['name']} {f['date']}: error {str(e)[:150]}")
            print(log[-1], flush=True)
        if rows and bureau: recs += quarter_rows(t["shelf"], rows, state); log.append(f"{t['name']}: {len(fl)} files, loans followed {len(rows)}")
    json.dump({"shard": [k, n], "recs": recs, "log": log}, open(out, "w", encoding="utf-8"))
    print("shard", k, n, "records", len(recs))


def combine(d, out):
    recs = []; log = []
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        x = json.load(open(f, encoding="utf-8")); recs += [tuple(r) for r in x["recs"]]; log += x["log"]
    r = {"id": "frc:data:auto-outcomes", "generated": dt.date.today().isoformat(), "cohort": "one trust per shelf, the earliest first filed in 2024", "window_days_after_first_filing": DAYS,
         "min_loans_per_group": MIN_CELL, "definition": "docstring of scripts/auto_outcomes.py at the commit that registered it", "order": "no figure for a shelf or a trust"}
    r.update(tabulate(recs))
    r["does_not_establish"] = ["that a higher rate caused a failure: lenders price on things the files do not carry", "anything about loans not sold into these securities",
                               "the loss over the whole life of a loan: the window is about twelve months", "a figure for any named lender: none is written", "what will happen to any one loan"]
    r["log"] = log; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, "groups", r["groups"], "loans", r["loans"])


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--days" in a:                                                      # addendum readings only; the registered reading uses the default
        i = a.index("--days"); DAYS = int(a[i + 1]); del a[i:i + 2]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3])
    elif a[:1] == ["--combine"]: combine(a[1], a[2])
    else: sys.exit(__doc__)
