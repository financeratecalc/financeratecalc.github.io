#!/usr/bin/env python3
"""data/ffiec-apor-fixed.json: the FFIEC table of average prime offer rates for fixed-rate loans, as published.

The table (https://files.ffiec.cfpb.gov/apor/YieldTableFixed.txt, pipe-delimited: a header "Term of Loan in Years|1|...|50"
and one row per week, dated MM/DD/YYYY, the Monday the rates take effect) is the figure a lender compares a loan's APR with
to report its rate spread. Weeks from 2024-01-01 on are kept, with every term the file gives. Nothing is filled in: a week
or term the file does not state is absent, and the lookup returns nothing for a date before the first kept week or more
than 13 days after the last one.

    python3 scripts/build_apor_table.py <YieldTableFixed.txt> [--url U]      python3 scripts/build_apor_table.py --selftest
"""
import datetime as dt, hashlib, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "ffiec-apor-fixed.json"); KEEP_FROM = "2024-01-01"


def parse(text):
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    head = lines[0].split("|")
    if not head[0].lower().startswith("term of loan") or head[1:4] != ["1", "2", "3"]:
        raise SystemExit("unexpected header: " + lines[0][:80])
    terms = head[1:]; weeks = {}
    for l in lines[1:]:
        c = l.split("|")
        try:
            d = dt.datetime.strptime(c[0], "%m/%d/%Y").date().isoformat()
        except ValueError:
            raise SystemExit("unexpected date: " + c[0])
        if len(c) != len(head):
            raise SystemExit(f"row {c[0]} has {len(c)} fields, header has {len(head)}")
        if d >= KEEP_FROM:
            weeks[d] = {t: float(v) for t, v in zip(terms, c[1:]) if v != ""}
    return weeks


def lookup(weeks, date, term):
    ks = sorted(k for k in weeks if k <= date)
    if not ks or (dt.date.fromisoformat(date) - dt.date.fromisoformat(max(weeks))).days > 13:
        return None
    return {"week": ks[-1], "rate_pct": weeks[ks[-1]].get(str(term))}


def build(text, url, sha):
    weeks = parse(text)
    d = {"id": "frc:official:ffiec-apor-fixed", "issuer": "Federal Financial Institutions Examination Council (FFIEC), table maintained by the CFPB", "what": "Average prime offer rates, fixed-rate loans, percent, by week and loan term in years",
         "source_url": url, "source_sha256": sha, "read_on": dt.date.today().isoformat(), "kept_from": KEEP_FROM, "first_week": min(weeks), "last_week": max(weeks), "weeks_kept": len(weeks),
         "lookup_rule": "the latest week dated on or before the date the rate was set; nothing is returned for a date more than 13 days after the last week in the file", "weeks": weeks}
    d["sha256"] = hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    return d


def selftest():
    t = "Term of Loan in Years|1|2|3\n12/25/2023|7.1|7.0|6.9\n01/01/2024|7.2|7.1|7.0\n01/08/2024|7.3|7.2|7.15\n"
    w = parse(t)
    ch = [list(w) == ["2024-01-01", "2024-01-08"], w["2024-01-08"]["3"] == 7.15, lookup(w, "2024-01-07", 2) == {"week": "2024-01-01", "rate_pct": 7.1}, lookup(w, "2024-01-08", 1)["rate_pct"] == 7.3,
          lookup(w, "2023-12-31", 1) is None, lookup(w, "2024-01-21", 1)["week"] == "2024-01-08", lookup(w, "2024-01-22", 1) is None, lookup(w, "2024-01-09", 30)["rate_pct"] is None]
    print("apor table selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    if len(sys.argv) < 2: sys.exit(__doc__)
    raw = open(sys.argv[1], "rb").read(); a = sys.argv[2:]
    d = build(raw.decode("utf-8", "ignore"), a[a.index("--url") + 1] if "--url" in a else None, hashlib.sha256(raw).hexdigest())
    json.dump(d, open(OUT, "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False)
    print("wrote", OUT, d["first_week"], "to", d["last_week"], d["weeks_kept"], "weeks")
