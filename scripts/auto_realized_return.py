#!/usr/bin/env python3
"""What the same loans actually paid and lost: interest collected and net loss per 100 dollars, by rate quarter among like loans.

Definition, fixed before this reading was run. Known when it was written: the two outcome readings of scripts/auto_outcomes.py
(failure shares and net loss by rate quarter, at 395 and 760 days). Not known: any figure for interest collected.

Why: the outcome page sets a gap in contract rate beside a gap in loss and says the two are not comparable, because a loan
that fails or is paid off early stops paying its rate. The monthly files carry the interest actually collected on every loan,
so the comparison can be made on amounts that were paid, not on rates that were promised.

  trusts, loans, groups, quarters   exactly those of scripts/auto_outcomes.py (same picks(), same first_file(), same ranking:
                                    inside a group by original rate, ties by asset number, four equal parts).
  files                             every monthly file from the first filing to 760 days after it.
  base                              the loan's balance at the start of the first file (reportingPeriodBeginningLoanBalanceAmount).
                                    A loan without a positive base is left out of this reading and counted.
  per loan, summed over the files   interest = actualInterestCollectedAmount
                                    charged off = chargedoffPrincipalAmount, recovered = recoveredAmount (as in the outcome reading)
  figures                           pooled and by score band, for each rate quarter, per 100 dollars of base:
                                    interest collected, net loss (charged off less recovered), and interest less net loss.
  order                             no figure for a shelf or a trust.

Expectation written before the run, reported either way: pooled, interest collected less net loss per 100 dollars is higher
in the highest-rate quarter than in the lowest-rate quarter, and the same holds in at least four of the five score bands.

What it cannot establish, and any page must say: a lender's profit. The cost of the money lent, of servicing and of collecting
is not in the files; interest paid before the loan entered the trust is not counted; about two years is not a loan's whole
life. It also cannot show that anyone was overcharged: it measures what was collected and lost, not what was fair.

    python3 scripts/auto_realized_return.py --shard K N out.json     --combine DIR data/auto-realized-return.json     --selftest
"""
import datetime as dt, glob, hashlib, io, json, os, sys, tempfile
import xml.etree.ElementTree as ET
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_offer_distribution as A
import auto_outcomes as O
DAYS = 760


def fetch_retry(url, to_file=None, tries=5):
    """A.fetch with waits between tries; added 2026-12-18 after two files of the first run were lost to gateway errors."""
    import time
    for i in range(tries):
        try: return A.fetch(url, to_file=to_file) if to_file else A.fetch(url)
        except Exception:
            if i == tries - 1: raise
            time.sleep(20 * (i + 1))


def read_amounts(stream, acc):
    """acc: asset number -> [base or None, interest, charged off, recovered]; only loans already in acc are updated."""
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        g = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear()
        s = acc.get(g.get("assetNumber", ""))
        if s is None: continue
        if s[0] is None: s[0] = O.num(g.get("reportingPeriodBeginningLoanBalanceAmount")) or 0.0      # set once, from the first file read
        s[1] += O.num(g.get("actualInterestCollectedAmount")) or 0.0
        s[2] += max(O.num(g.get("chargedoffPrincipalAmount")) or 0.0, 0.0); s[3] += max(O.num(g.get("recoveredAmount")) or 0.0, 0.0)


def quarter_recs(shelf, rows, acc):
    groups = defaultdict(list)
    for a, (nu, b, rate, P, lb, tb) in rows.items(): groups[(shelf, nu, b, lb, tb)].append((rate, a))
    out = []; no_base = 0
    for key, v in groups.items():
        if len(v) < O.MIN_CELL: continue
        v.sort(); n = len(v)
        for i, (rate, a) in enumerate(v):
            s = acc[a]
            if not s[0] or s[0] <= 0: no_base += 1; continue
            out.append((min(3, i * 4 // n), rows[a][1], rate, s[0], s[1], s[2] - s[3]))
    return out, no_base


def tabulate(recs):
    def table(sel):
        t = []
        for q in range(4):
            x = [r for r in sel if r[0] == q]
            if not x: t.append({"rate_quarter": O.QUARTERS[q], "loans": 0}); continue
            base = sum(r[3] for r in x); i = sum(r[4] for r in x) / base * 100; l = sum(r[5] for r in x) / base * 100
            t.append({"rate_quarter": O.QUARTERS[q], "loans": len(x), "mean_original_rate": round(sum(r[2] for r in x) / len(x), 2),
                      "interest_collected_per_100": round(i, 2), "net_loss_per_100": round(l, 2), "interest_less_net_loss_per_100": round(i - l, 2)})
        return t
    bands = sorted({r[1] for r in recs}, key=lambda b: [x[2] for x in A.BANDS].index(b))
    by = {b: table([r for r in recs if r[1] == b]) for b in bands}
    return {"loans": len(recs), "pooled": table(recs), "by_score_band": by,
            "bands_where_highest_quarter_nets_more": sum(1 for t in by.values() if t[0].get("loans") and t[3].get("loans") and t[3]["interest_less_net_loss_per_100"] > t[0]["interest_less_net_loss_per_100"]), "bands": len(by)}


def selftest():
    import auto_state_excess as S
    lb, tb = S.ltv_band(100), S.term_band(66); rows = {}; acc = {}
    for i in range(400):                       # base 10,000; the top quarter pays 2,000 interest and loses 500; the bottom pays 800 and loses 0
        a = f"A{i:04d}"; rows[a] = ("used", "660-719", 5 + i / 100, 20000.0, lb, tb); q = i // 100
        acc[a] = [10000.0, [800.0, 1000.0, 1500.0, 2000.0][q], 500.0 if q == 3 else 0.0, 0.0]
    acc["A0000"][0] = 0.0                      # one loan without a base
    recs, nb = quarter_recs("Example Auto", rows, acc); t = tabulate(recs); p = t["pooled"]
    xml = ('<assetData xmlns="x">' + "".join(f"<assets><assetNumber>{a}</assetNumber><reportingPeriodBeginningLoanBalanceAmount>{b}</reportingPeriodBeginningLoanBalanceAmount><actualInterestCollectedAmount>{i}</actualInterestCollectedAmount><chargedoffPrincipalAmount>{c}</chargedoffPrincipalAmount><recoveredAmount>{r}</recoveredAmount></assets>"
           for a, b, i, c, r in [("X1", "5000", "40", "0", "0"), ("X2", "8000", "90.5", "300", "20"), ("NEW", "1", "1", "1", "1")]) + "</assetData>").encode()
    st = {"X1": [None, 0.0, 0.0, 0.0], "X2": [None, 0.0, 0.0, 0.0]}; read_amounts(io.BytesIO(xml), st); read_amounts(io.BytesIO(xml.replace(b"8000", b"7000")), st)
    ch = [nb == 1 and len(recs) == 399, [x["loans"] for x in p] == [99, 100, 100, 100], p[0]["interest_collected_per_100"] == 8.0 and p[3]["interest_collected_per_100"] == 20.0,
          p[3]["net_loss_per_100"] == 5.0 and p[3]["interest_less_net_loss_per_100"] == 15.0 and p[0]["interest_less_net_loss_per_100"] == 8.0,
          t["bands"] == 1 and t["bands_where_highest_quarter_nets_more"] == 1, st["X1"] == [5000.0, 80.0, 0.0, 0.0], st["X2"] == [8000.0, 181.0, 600.0, 40.0], "NEW" not in st]
    print("auto realized return selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


def shard(k, n, out):
    mine = [t for i, t in enumerate(O.picks()) if i % n == k]; log = []; recs = []; idx = {}; tmp = os.path.join(tempfile.mkdtemp(), "a.xml"); no_base = 0
    for t in mine:
        d0 = dt.date.fromisoformat(t["date"]); fl = []
        for j in range(DAYS // 90 + 3):
            y, q = d0.year + ((d0.month - 1) // 3 + j) // 4, ((d0.month - 1) // 3 + j) % 4 + 1
            if (y, q) not in idx:
                try: idx[(y, q)] = A.parse_form_idx(fetch_retry(f"https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{q}/form.idx"))
                except Exception as e: idx[(y, q)] = []; log.append(f"{y} QTR{q}: {str(e)[:120]}")
            fl += [f for f in idx[(y, q)] if f["cik"] == t["cik"]]
        byday = {}
        for f in sorted(fl, key=lambda f: (f["date"], f["file"])):
            if 0 <= (dt.date.fromisoformat(f["date"]) - d0).days <= DAYS: byday[f["date"]] = f
        fl = [byday[d] for d in sorted(byday)]; rows = None; acc = None; bureau = False
        for f in fl:
            a = f["file"].split("/")[-1].replace(".txt", ""); base = f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{a.replace('-', '')}"
            try:
                items = json.loads(fetch_retry(base + "/index.json"))["directory"]["item"]
                xs = sorted([i for i in items if i["name"].lower().endswith(".xml")], key=lambda i: -int(i.get("size") or 0))
                sha = fetch_retry(base + "/" + xs[0]["name"], to_file=tmp)
                if rows is None:
                    rows, c, types = O.first_file(open(tmp, "rb")); top = types.most_common(1)[0][0] if types else ""
                    bureau = bool(A.BUREAU.search(top) and not A.NOT_BUREAU.search(top)); acc = {x: [None, 0.0, 0.0, 0.0] for x in rows}
                    if not bureau: log.append(f"{t['name']}: score type '{top}' not a bureau score, left out"); break
                read_amounts(open(tmp, "rb"), acc); log.append(f"{t['name']} {f['date']} sha256 {sha}")
            except Exception as e:
                log.append(f"{t['name']} {f['date']}: error {str(e)[:150]}")
                if rows is None: log.append(f"{t['name']}: first file unreadable, trust left out of this run"); bureau = False; break
            print(log[-1], flush=True)
        if rows and bureau:
            r, nb = quarter_recs(t["shelf"], rows, acc); recs += r; no_base += nb; log.append(f"{t['name']}: {len(fl)} files, loans followed {len(rows)}, without a base {nb}")
    json.dump({"shard": [k, n], "recs": recs, "no_base": no_base, "log": log}, open(out, "w", encoding="utf-8")); print("shard", k, n, "records", len(recs))


def combine(d, out):
    recs = []; log = []; nb = 0
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        x = json.load(open(f, encoding="utf-8")); recs += [tuple(r) for r in x["recs"]]; log += x["log"]; nb += x["no_base"]
    r = {"id": "frc:data:auto-realized-return", "generated": dt.date.today().isoformat(), "cohort": "one trust per shelf, the earliest first filed in 2024", "window_days_after_first_filing": DAYS,
         "base": "balance at the start of the first file", "loans_without_a_base_left_out": nb, "definition": "docstring of scripts/auto_realized_return.py at the commit that registered it", "order": "no figure for a shelf or a trust"}
    r.update(tabulate(recs))
    r["does_not_establish"] = ["a lender's profit: the cost of the money lent, of servicing and of collecting is not in the files", "that anyone was overcharged", "interest paid before a loan entered its trust",
                               "the result over a loan's whole life: the window is about two years", "a figure for any named lender: none is written"]
    r["log"] = log; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, "loans", r["loans"])


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3])
    elif a[:1] == ["--combine"]: combine(a[1], a[2])
    else: sys.exit(__doc__)
