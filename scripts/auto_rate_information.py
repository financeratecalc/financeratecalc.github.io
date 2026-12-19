#!/usr/bin/env python3
"""How much does the rate a lender wrote tell about whether the loan fails, beyond what the public fields already tell?

Definition, fixed before this reading was run. Known when it was written: the outcome and interest readings by rate quarter
(scripts/auto_outcomes.py, scripts/auto_realized_return.py). Not known: any model fit or any figure of this reading.

This is a measurement of information, not a scoring tool. No model, coefficient set or per-loan prediction is published or
offered, and nothing here predicts what will happen to any one loan.

  trusts, loans   those of scripts/auto_outcomes.py: one trust per shelf (the earliest first filed in 2024), loans of the first
                  file that are not subvented and have a rate, new/used code, score in a band, term and usable loan-to-value.
  outcome         failed = in any monthly file up to 760 days after the first filing, chargedoffPrincipalAmount > 0 or
                  repossessedIndicator true (the outcome reading's definition).
  public fields   credit score, loan-to-value, original term, log of original amount, payment-to-income, vehicle age in
                  years at origination (origination year less model year), new or used, co-obligor, income verification
                  level, and the shelf. A missing number is set to the training median and flagged.
  split           by sha256 of shelf and asset number: last hex digit 0-9 trains, a-f tests (about 37 percent tests).
  models          logistic regression, standardised numbers, one column per category, L2 penalty at scikit-learn's default.
                    A  the public fields
                    B  the public fields and the original rate
                    R  the original rate and the shelf only
                    S  the credit score and the shelf only
  figures         on the test loans: the area under the ROC curve (AUC) of A, B, R and S, pooled and by score band; and the
                  share failed among the tenth of test loans each model ranks riskiest. AUC is the chance that a failed loan
                  is ranked above one that did not fail: 0.5 is no information, 1 is perfect.
  order           no figure for a shelf or a trust.

Expectation written before the run, reported either way: pooled test AUC of B exceeds that of A by at least 0.010, and B
exceeds A in every score band.

What it cannot establish: why the rate carries the information. It may be what the lender knew (income documents, payment
history, the dealer), or the rate itself making the loan harder to pay; the files cannot separate the two.

    python3 scripts/auto_rate_information.py --shard K N out.json   --combine DIR data/auto-rate-information.json   --selftest
"""
import datetime as dt, glob, hashlib, json, math, os, re, sys, tempfile
import xml.etree.ElementTree as ET
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_offer_distribution as A
import auto_outcomes as O
import auto_state_excess as S
from auto_realized_return import fetch_retry
DAYS = 760
NUM = ["score", "ltv", "term", "log_amount", "pti", "vehicle_age"]; CAT = ["nu", "co", "inc", "shelf"]


def first_rows(stream):
    rows = {}; c = Counter(); types = Counter()
    for ev, el in ET.iterparse(stream, events=("end",)):
        if el.tag.rsplit("}", 1)[-1] != "assets": continue
        g = {x.tag.rsplit("}", 1)[-1]: (x.text or "").strip() for x in el}; el.clear(); c["loans_read"] += 1
        types[g.get("obligorCreditScoreType", "") or "(not stated)"] += 1
        if g.get("subvented", "0") != "0": c["subvented"] += 1; continue
        rate = O.num(g.get("originalInterestRatePercentage")); nu = {"1": "new", "2": "used"}.get(g.get("vehicleNewUsedCode", ""))
        sc = O.num(g.get("obligorCreditScore")); P = O.num(g.get("originalLoanAmount")); n = O.num(g.get("originalLoanTerm")); v = O.num(g.get("vehicleValueAmount"))
        b = A.band(int(sc)) if sc is not None else None
        if rate is None or not nu or not b or not P or not n or not v or v <= 0 or not g.get("assetNumber"): c["missing_a_field"] += 1; continue
        ltv = P / v * 100
        if not S.ltv_band(ltv) or not S.term_band(int(n)): c["outside_bands"] += 1; continue
        m = re.match(r"^(\d{2})/(\d{4})$", g.get("originationDate", "")); my = O.num(g.get("vehicleModelYear"))
        age = (int(m.group(2)) - my) if m and my and 1980 <= my <= 2030 else None
        pti = O.num(g.get("paymentToIncomePercentage"))
        rows[g["assetNumber"]] = {"band": b, "rate": rate * 100, "score": sc, "ltv": ltv, "term": n, "log_amount": math.log(P), "pti": pti if pti is not None and 0 < pti < 1 else None,
                                   "vehicle_age": age if age is not None and -1 <= age <= 30 else None, "nu": nu, "co": g.get("coObligorIndicator", "").lower() or "na",
                                   "inc": g.get("obligorIncomeVerificationLevelCode", "") or "na"}
        c["kept"] += 1
    return rows, c, types


def is_test(shelf, asset):
    return hashlib.sha256(f"{shelf}|{asset}".encode()).hexdigest()[-1] in "abcdef"


def fit_and_score(recs):
    """recs: dicts with the fields above plus shelf, failed, test. Returns the figures; fits nothing that is kept."""
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    tr = [r for r in recs if not r["test"]]; te = [r for r in recs if r["test"]]
    med = {k: float(np.median([r[k] for r in tr if r[k] is not None])) for k in NUM + ["rate"]}
    cats = {k: sorted({r[k] for r in tr}) for k in CAT}

    def X(rs, nums, cs):
        cols = []
        for k in nums:
            v = np.array([r[k] if r[k] is not None else med[k] for r in rs], float); mu = np.mean([r[k] if r[k] is not None else med[k] for r in tr]); sd = np.std([r[k] if r[k] is not None else med[k] for r in tr]) or 1.0
            cols.append((v - mu) / sd)
            if any(r[k] is None for r in tr): cols.append(np.array([1.0 if r[k] is None else 0.0 for r in rs]))
        for k in cs:
            for lv in cats[k][1:]: cols.append(np.array([1.0 if r[k] == lv else 0.0 for r in rs]))
        return np.column_stack(cols)
    y_tr = np.array([r["failed"] for r in tr], int); y_te = np.array([r["failed"] for r in te], int)
    specs = {"A": (NUM, CAT), "B": (NUM + ["rate"], CAT), "R": (["rate"], ["shelf"]), "S": (["score"], ["shelf"])}
    out = {"train_loans": len(tr), "test_loans": len(te), "test_share_failed": round(float(y_te.mean()), 4), "models": {}, "by_score_band": {}}
    scores = {}
    for name, (nums, cs) in specs.items():
        m = LogisticRegression(max_iter=1000).fit(X(tr, nums, cs), y_tr); p = m.predict_proba(X(te, nums, cs))[:, 1]; scores[name] = p
        k = max(1, len(te) // 10); top = np.argsort(-p, kind="stable")[:k]
        out["models"][name] = {"test_auc": round(float(roc_auc_score(y_te, p)), 4), "share_failed_in_riskiest_tenth": round(float(y_te[top].mean()), 4)}
    bands = sorted({r["band"] for r in te}, key=lambda b: [x[2] for x in A.BANDS].index(b))
    for b in bands:
        idx = np.array([i for i, r in enumerate(te) if r["band"] == b])
        if len(idx) < 1000 or y_te[idx].min() == y_te[idx].max(): continue
        out["by_score_band"][b] = {"test_loans": int(len(idx)), "test_share_failed": round(float(y_te[idx].mean()), 4), **{f"auc_{n}": round(float(roc_auc_score(y_te[idx], scores[n][idx])), 4) for n in specs}}
    out["auc_B_less_A"] = round(out["models"]["B"]["test_auc"] - out["models"]["A"]["test_auc"], 4)
    out["bands_where_B_exceeds_A"] = sum(1 for v in out["by_score_band"].values() if v["auc_B"] > v["auc_A"]); out["bands"] = len(out["by_score_band"])
    return out


def selftest():
    import random
    rnd = random.Random(7); recs = []
    for i in range(24000):           # failure depends on score (public) and on a hidden factor that the rate also carries
        score = rnd.uniform(500, 800); hidden = rnd.gauss(0, 1); rate = 25 - score / 40 + 2 * hidden + rnd.gauss(0, .5)
        pr = 1 / (1 + math.exp(-(-2 - (score - 650) / 60 + 1.2 * hidden))); sh = "S1" if i % 2 else "S2"
        recs.append({"band": A.band(int(score)), "rate": rate, "score": score, "ltv": rnd.uniform(60, 140), "term": rnd.choice([60, 72, 75]), "log_amount": math.log(rnd.uniform(1e4, 4e4)), "pti": None if i % 9 == 0 else rnd.uniform(.02, .2),
                     "vehicle_age": rnd.choice([0, 1, 3, 5, None]), "nu": rnd.choice(["new", "used"]), "co": rnd.choice(["true", "false"]), "inc": rnd.choice(["1", "2", "3"]), "shelf": sh, "failed": rnd.random() < pr, "test": is_test(sh, f"A{i}")})
    t = fit_and_score(recs); a, b = t["models"]["A"]["test_auc"], t["models"]["B"]["test_auc"]
    ch = [t["train_loans"] + t["test_loans"] == 24000, 0.30 < t["test_loans"] / 24000 < 0.45, b > a + 0.02, t["auc_B_less_A"] == round(b - a, 4), a > 0.6,
          t["models"]["B"]["share_failed_in_riskiest_tenth"] > t["test_share_failed"], is_test("x", "1") == is_test("x", "1"), t["bands"] >= 1]
    print("auto rate information selftest:", sum(ch), "of", len(ch), "| A", a, "B", b); sys.exit(0 if all(ch) else 1)


def patient(url):
    """Addendum 2026-12-19: the quarterly index is asked for up to six times, waiting one to five minutes between tries."""
    import time
    for i in range(6):
        try: return fetch_retry(url)
        except Exception:
            if i == 5: raise
            time.sleep(60 * (i + 1))


def shard(k, n, out):
    import time; time.sleep(45 * k)          # addendum 2026-12-19: the five readers no longer start in the same second
    mine = [t for i, t in enumerate(O.picks()) if i % n == k]; log = []; recs = []; idx = {}; tmp = os.path.join(tempfile.mkdtemp(), "a.xml")
    for t in mine:
        d0 = dt.date.fromisoformat(t["date"]); fl = []
        for j in range(DAYS // 90 + 3):
            y, q = d0.year + ((d0.month - 1) // 3 + j) // 4, ((d0.month - 1) // 3 + j) % 4 + 1
            if (y, q) not in idx:
                if dt.date(y, 3 * q - 2, 1) > dt.date.today(): idx[(y, q)] = []; log.append(f"{y} QTR{q}: quarter not begun, no index")   # addendum 2, 2026-12-19
                else: idx[(y, q)] = A.parse_form_idx(patient(f"https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{q}/form.idx"))
            fl += [f for f in idx[(y, q)] if f["cik"] == t["cik"]]
        byday = {}
        for f in sorted(fl, key=lambda f: (f["date"], f["file"])):
            if 0 <= (dt.date.fromisoformat(f["date"]) - d0).days <= DAYS: byday[f["date"]] = f
        fl = [byday[d] for d in sorted(byday)]; rows = None; state = None; ok = True
        for f in fl:
            a = f["file"].split("/")[-1].replace(".txt", ""); base = f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{a.replace('-', '')}"
            try:
                items = json.loads(fetch_retry(base + "/index.json"))["directory"]["item"]
                xs = sorted([i for i in items if i["name"].lower().endswith(".xml")], key=lambda i: -int(i.get("size") or 0))
                sha = fetch_retry(base + "/" + xs[0]["name"], to_file=tmp)
                if rows is None:
                    rows, c, types = first_rows(open(tmp, "rb")); top = types.most_common(1)[0][0] if types else ""
                    if not (A.BUREAU.search(top) and not A.NOT_BUREAU.search(top)): log.append(f"{t['name']}: score type '{top}' not a bureau score, left out"); ok = False; break
                    state = {x: [False, False, 0.0, 0.0] for x in rows}
                O.later_file(open(tmp, "rb"), state); log.append(f"{t['name']} {f['date']} sha256 {sha}")
            except Exception as e:
                log.append(f"{t['name']} {f['date']}: error {str(e)[:150]}"); ok = False; break      # a trust with any unread file is left out whole
            print(log[-1], flush=True)
        if rows and ok:
            for x, r in rows.items(): recs.append(dict(r, shelf=t["shelf"], failed=bool(state[x][0]), test=is_test(t["shelf"], x)))
            log.append(f"{t['name']}: {len(fl)} files, loans followed {len(rows)}")
        elif rows is not None or not ok: log.append(f"{t['name']}: left out of this run")
    json.dump({"shard": [k, n], "recs": recs, "log": log}, open(out, "w", encoding="utf-8")); print("shard", k, n, "records", len(recs))


def combine(d, out):
    recs = []; log = []
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        x = json.load(open(f, encoding="utf-8")); recs += x["recs"]; log += x["log"]
    r = {"id": "frc:data:auto-rate-information", "generated": dt.date.today().isoformat(), "cohort": "one trust per shelf, the earliest first filed in 2024", "window_days_after_first_filing": DAYS,
         "definition": "docstring of scripts/auto_rate_information.py at the commit that registered it", "published": "figures only; no model, coefficient or per-loan prediction", "loans": len(recs),
         "shelves": len({x["shelf"] for x in recs}), "trusts_in_definition": len(O.picks()), "trusts_read": len([l for l in log if "files, loans followed" in l])}
    r.update(fit_and_score(recs))
    r["does_not_establish"] = ["why the rate carries information: what the lender knew, or the rate itself making the loan harder to pay", "what will happen to any one loan; no prediction is offered",
                               "that a model with these fields is how any lender decides", "anything about loans not sold into these securities", "a figure for any named lender: none is written"]
    r["log"] = log; r["sha256"] = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("wrote", out, "loans", r["loans"], "AUC A", r["models"]["A"]["test_auc"], "B", r["models"]["B"]["test_auc"])


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a: selftest()
    elif a[:1] == ["--shard"]: shard(int(a[1]), int(a[2]), a[3])
    elif a[:1] == ["--combine"]: combine(a[1], a[2])
    else: sys.exit(__doc__)
