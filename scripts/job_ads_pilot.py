#!/usr/bin/env python3
"""Job ads pilot: is a job-ads source usable for counting ads that state pay below a state's minimum wage?

A data-quality check only, inside the provider's trial terms: at most MAX_CALLS requests, nothing is stored, and the
output holds no advert text, no employer name and no link; only counts and pay figures. Nothing from this pilot is
published as a finding. Dispatched by hand.

  ADZUNA_APP_ID=... ADZUNA_APP_KEY=... python3 scripts/job_ads_pilot.py Washington
"""
import collections, json, os, re, sys, urllib.parse, urllib.request, urllib.error
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_CALLS = 6; calls = 0
H = {s["state"]: s for s in json.load(open(os.path.join(R, "rules", "us-states", "min-wage-history.json"), encoding="utf-8"))["states"]}

def get(**p):
    global calls
    if calls >= MAX_CALLS: sys.exit("call cap reached")
    calls += 1
    q = {"app_id": os.environ["ADZUNA_APP_ID"], "app_key": os.environ["ADZUNA_APP_KEY"], "content-type": "application/json", **p}
    url = "https://api.adzuna.com/v1/api/jobs/us/search/1?" + urllib.parse.urlencode(q)
    try: return json.load(urllib.request.urlopen(url, timeout=60))
    except urllib.error.HTTPError as x:
        body = x.read().decode("utf-8", "replace"); t = re.search(r"<title>(.*?)</title>", body, re.S)
        print(f"\n== call {calls} refused: HTTP {x.code} ({(t.group(1) if t else body[:120]).strip()}) | parameters sent: {sorted(p)}"); return None

def describe(tag, d, floor_year):
    rs = d.get("results", []); print(f"\n== {tag}: top-level keys {sorted(k for k in d if not k.startswith('__'))}, count={d.get('count')}, results on page={len(rs)}")
    if not rs: return
    print("  fields present:", dict(collections.Counter(k for r in rs for k in r if not k.startswith("__")).most_common()))
    print("  salary_is_predicted:", dict(collections.Counter(str(r.get("salary_is_predicted")) for r in rs)))
    print("  contract_time:", dict(collections.Counter(str(r.get("contract_time")) for r in rs)), "| contract_type:", dict(collections.Counter(str(r.get("contract_type")) for r in rs)))
    print("  state in location.area:", dict(collections.Counter((r.get("location", {}).get("area") or [None, None])[1] if len(r.get("location", {}).get("area") or []) > 1 else None for r in rs)))
    lo = sorted(r["salary_min"] for r in rs if isinstance(r.get("salary_min"), (int, float)))
    print("  salary_min, sorted:", [round(x, 2) for x in lo])
    print("  salary_max equals salary_min in", sum(1 for r in rs if r.get("salary_min") == r.get("salary_max")), "of", len(rs))
    print("  description snippet mentions an hourly rate in", sum(1 for r in rs if re.search(r"\$\s?\d{1,2}(?:\.\d\d)?\s?(?:-|to|–)?\s?(?:\$?\d{1,2}(?:\.\d\d)?)?\s?(?:/|per|an)\s?h(?:ou)?r", r.get("description", ""), re.I)), "of", len(rs))
    print(f"  salary_min below {floor_year:.0f} (the floor x 2080 hours; the 2080 is our assumption):", sum(1 for x in lo if 1000 < x < floor_year), "| salary_min under 1000 (possibly hourly figures):", sum(1 for x in lo if x <= 1000))

def main():
    st = sys.argv[1]; floor = [p["amount"] for p in H[st]["periods"] if p["effective_from"] == "2026-01-01"][0]; fy = floor * 2080
    print(f"{st}: 2026 general rate ${floor:.2f}; x 2080 = ${fy:,.0f}")
    # only parameters shown in the provider's own examples first; each unverified parameter gets its own call so a refusal names it
    d = get(where=st, results_per_page=50)
    if d is None: print("the plainest request was refused; nothing else is asked"); return
    describe("50 ads, default order", d, fy)
    d = get(where=st, results_per_page=50, sort_by="salary")
    if d: describe("50 ads, sort_by=salary (documented; highest first is expected)", d, fy)
    d = get(where=st, results_per_page=50, sort_by="salary", sort_dir="up")
    if d: describe("50 ads, lowest pay first (sort_dir is not in the page we read)", d, fy)
    d = get(where=st, results_per_page=1, salary_max=int(fy))
    if d: print(f"\n== count with salary_max={int(fy)} (not in the page we read): {d.get('count')}")
    d = get(where=st, results_per_page=1, salary_max=int(fy), salary_include_unknown=0)
    if d: print(f"\n== same, salary_include_unknown=0: {d.get('count')}")
    print(f"\ncalls used: {calls} of {MAX_CALLS}")
main()
