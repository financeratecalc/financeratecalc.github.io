#!/usr/bin/env python3
"""Two readings of the SEC auto loan files: rates by state, and how far rates run apart once score, loan-to-value and term are held.

Definition, fixed before the first run. Filings, shelves, trusts read, the origination window, the subvention rule, the score
bands and the bureau-score rule are those of scripts/auto_offer_distribution.py (imported, not copied). Loans from shelves
whose score does not read as a bureau score are left out of both readings.

A. By state. Used and new vehicles separately; cells state x score band, plus state x all scores, pooled over shelves.
   A cell needs MIN_CELL loans. Figure: original interest rate, percentiles 5 to 95, nearest rank.

B. Like loans, different rates. A like-loan cell is shelf x new/used x score band x loan-to-value band x term band:
     loan-to-value = original loan amount / vehicle value x 100, bands: up to 90, 90-110, 110-130, over 130 (a loan with no
     usable value is left out of B); term bands: up to 60 months, 61-72, 73 and over.
   A cell needs MIN_CELL loans. Within each cell, m = median rate and q = 75th percentile (nearest rank). For a loan with
   amount P, term n and rate r, payment(r) is the level monthly payment. Then
     above_median_usd = sum over loans with r > m of n x (payment(r) - payment(m))
     above_p75_usd    = sum over loans with r > q of n x (payment(r) - payment(q))
   i.e. the interest the contract carries over its full term beyond the like-loan middle (or three-quarter) rate, if paid
   to term. Totals are published for all scores and for scores of 720 and over, with the like-loan spread (75th minus 25th
   percentile, loan-weighted median over cells). No shelf-level figure is written.

   This is how far rates differ between loans that look alike on score, loan-to-value and term inside one shelf. It is not
   an overcharge: income, the dealer, the car, the down payment beyond the loan-to-value band and early payoff are not held.

    python3 scripts/auto_state_excess.py data/auto-state-excess.json        --selftest
"""
import datetime as dt, hashlib, json, math, os, re, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_offer_distribution as A
MIN_CELL = 100


def ltv_band(x):
    return None if x is None else "up to 90" if x <= 90 else "90-110" if x <= 110 else "110-130" if x <= 130 else "over 130"


def term_band(n):
    return "up to 60" if n <= 60 else "61-72" if n <= 72 else "73 and over"


def payment(P, rate_pct, n):
    r = rate_pct / 1200
    return P / n if r == 0 else P * r / (1 - (1 + r) ** -n)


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
        types[g.get("obligorCreditScoreType", "") or "(not stated)"] += 1
        try: b = A.band(int(float(g.get("obligorCreditScore", ""))))
        except ValueError: b = None
        try: P = float(g.get("originalLoanAmount", "")); n = int(float(g.get("originalLoanTerm", "")))
        except ValueError: P, n = None, None
        try: v = float(g.get("vehicleValueAmount", "")); ltv = P / v * 100 if P and v > 0 else None
        except (ValueError, TypeError): ltv = None
        st = g.get("obligorGeographicLocation", "").upper()
        rows.append((nu, b, rate, P, n, ltv_band(ltv), st if re.fullmatch(r"[A-Z]{2}", st) else None)); c["kept"] += 1
    return rows, c, types


def build(shelf_rows, log, since):
    state = defaultdict(list); like = defaultdict(list); used_shelves = 0
    for shelf, sr in shelf_rows.items():
        top = sr["types"].most_common(1)[0][0] if sr["types"] else ""
        if not (A.BUREAU.search(top) and not A.NOT_BUREAU.search(top)): continue
        used_shelves += 1
        for nu, b, rate, P, n, lb, st in sr["rows"]:
            if st:
                state[(nu, st, "all scores")].append(rate)
                if b: state[(nu, st, b)].append(rate)
            if b and lb and P and n and n > 0:
                like[(shelf, nu, b, lb, term_band(n))].append((rate, P, n))
    states = {}
    for (nu, st, b), v in sorted(state.items()):
        if len(v) >= MIN_CELL: states.setdefault(nu, {}).setdefault(st, {})[b] = {"n": len(v), "percentiles": A.pctiles(v)}
    tot = {k: dict(cells=0, loans=0, loans_above_median=0, above_median_usd=0.0, loans_above_p75=0, above_p75_usd=0.0, iqr=[]) for k in ("all scores", "720 and over")}
    for (shelf, nu, b, lb, tb), v in like.items():
        if len(v) < MIN_CELL: continue
        rs = sorted(x[0] for x in v); k = len(rs); m = rs[math.ceil(.5 * k) - 1]; q = rs[math.ceil(.75 * k) - 1]; q1 = rs[math.ceil(.25 * k) - 1]
        for key in ("all scores",) + (("720 and over",) if b == "720 and over" else ()):
            t = tot[key]; t["cells"] += 1; t["loans"] += k; t["iqr"].append((q - q1, k))
            for r, P, n in v:
                if r > m: t["loans_above_median"] += 1; t["above_median_usd"] += n * (payment(P, r, n) - payment(P, m, n))
                if r > q: t["loans_above_p75"] += 1; t["above_p75_usd"] += n * (payment(P, r, n) - payment(P, q, n))
    for t in tot.values():
        w = sorted(t.pop("iqr")); half = sum(x[1] for x in w) / 2; acc = 0; med = None
        for g, k in w:
            acc += k
            if acc >= half: med = g; break
        t["like_loan_spread_p75_minus_p25_pp_weighted_median"] = round(med, 3) if med is not None else None
        t["above_median_usd"] = round(t["above_median_usd"]); t["above_p75_usd"] = round(t["above_p75_usd"])
    d = {"id": "frc:data:auto-state-excess", "generated": dt.date.today().isoformat(), "window": f"loans originated from {since} on", "shelves_used": used_shelves, "min_loans_per_cell": MIN_CELL,
         "definition": "docstring of scripts/auto_state_excess.py at the commit that registered it", "by_state": states, "like_loans": tot,
         "does_not_establish": ["an overcharge: income, the dealer, the car and early payoff are not held fixed", "anything about loans not sold into these securities", "a figure for any named lender: none is written",
                                "what any borrower could have paid instead", "that a state's rates are caused by its laws or its lenders"], "log": log}
    d["sha256"] = hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    return d


def selftest():
    rows = []
    for i in range(400):                                    # one like-loan cell: 720+, used, LTV 90-110, 61-72 months; rates 5.00..8.99
        rows.append(("used", "720 and over", 5 + i / 100, 20000.0, 72, "90-110", "TX"))
    for i in range(50): rows.append(("used", "660-719", 10.0, 20000.0, 72, "90-110", "TX"))      # too few for a like-loan cell
    for i in range(120): rows.append(("used", "660-719", 12.0, 20000.0, 48, None, "OH"))        # no LTV: state only
    d = build({"Example Auto": {"rows": rows, "types": Counter({"FICO": 1})}, "Own Score Auto": {"rows": rows, "types": Counter({"Custom score": 1})}}, [], "2025-06")
    t = d["like_loans"]["720 and over"]; m = 5 + 199 / 100; q = 5 + 299 / 100
    want = sum(72 * (payment(20000, 5 + i / 100, 72) - payment(20000, m, 72)) for i in range(400) if 5 + i / 100 > m)
    ch = [d["shelves_used"] == 1, t["cells"] == 1 and t["loans"] == 400, t["loans_above_median"] == 200, abs(t["above_median_usd"] - round(want)) <= 1, t["loans_above_p75"] == 100,
          d["like_loans"]["all scores"]["loans"] == 400, abs(t["like_loan_spread_p75_minus_p25_pp_weighted_median"] - 2.0) < 1e-9, d["by_state"]["used"]["TX"]["720 and over"]["n"] == 400,
          "660-719" not in d["by_state"]["used"]["TX"], d["by_state"]["used"]["OH"]["660-719"]["n"] == 120, ltv_band(90) == "up to 90" and ltv_band(131) == "over 130" and term_band(72) == "61-72",
          abs(payment(10000, 12, 12) - 888.4878867834166) < 1e-6 and payment(1200, 0, 12) == 100]
    print("auto state/excess selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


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
    print("wrote", out, json.dumps(d["like_loans"]))


if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1])
