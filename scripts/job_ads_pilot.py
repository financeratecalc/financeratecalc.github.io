#!/usr/bin/env python3
"""Job ads pilot: is a job-ads source usable for counting ads that state pay below a state's minimum wage?

A data-quality check only, inside the provider's trial terms: at most MAX_CALLS requests, nothing is stored, and the
output holds no advert text, no employer name and no link; only counts and pay figures. Nothing from this pilot is
published as a finding. Dispatched by hand.

  ADZUNA_APP_ID=... ADZUNA_APP_KEY=... python3 scripts/job_ads_pilot.py Washington
"""
import collections, json, os, re, sys, urllib.parse, urllib.request, urllib.error
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_CALLS = 3; calls = 0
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

def below(tag, d, floor, fy):
    if not d: return
    rs = d.get("results", []); print(f"\n== {tag}: count={d.get('count')}, results on page={len(rs)}")
    print("  state in location.area:", dict(collections.Counter((r.get("location", {}).get("area") or [None, None])[1] if len(r.get("location", {}).get("area") or []) > 1 else None for r in rs)))
    stated = sorted(r["salary_min"] for r in rs if str(r.get("salary_is_predicted")) == "0" and isinstance(r.get("salary_min"), (int, float)))
    print(f"  pay stated in the ad (not estimated): {len(stated)} of {len(rs)}")
    print("  implied hourly rate of those, salary_min / 2080:", [round(x / 2080, 2) for x in stated])
    print(f"  of those, below ${floor:.2f} by more than a cent and above $5: {sum(1 for x in stated if 5 < x / 2080 < floor - 0.01)}; exactly at the 2025 rate: {sum(1 for x in stated if abs(x / 2080 - 16.66) < 0.006)}; zero or under $5: {sum(1 for x in stated if x / 2080 <= 5)}")
    print("  contract_time of those:", dict(collections.Counter(str(r.get("contract_time")) for r in rs if str(r.get("salary_is_predicted")) == "0")))

def main():
    st = sys.argv[1]; floor = [p["amount"] for p in H[st]["periods"] if p["effective_from"] == "2026-01-01"][0]; fy = floor * 2080
    print(f"{st}: 2026 general rate ${floor:.2f}; x 2080 = ${fy:,.0f}")
    # second pilot, 3 calls: the first showed that where=Washington returns the Washington, D.C. area, that pay is annualised (hourly x 2080),
    # that salary_max works as a filter and sort_dir is refused
    city = sys.argv[2] if len(sys.argv) > 2 else "Spokane"
    d = get(where=city, results_per_page=1); print(f"\n== all ads, where={city}: count={d.get('count') if d else None}")
    below(f"where={city}, salary_max={int(fy)}", get(where=city, results_per_page=50, salary_max=int(fy)), floor, fy)
    below(f"location0=US, location1={st}, salary_max={int(fy)} (location0/1 not in the page we read)", get(location0="US", location1=st, results_per_page=50, salary_max=int(fy)), floor, fy)
    print(f"\ncalls used in this run: {calls} of {MAX_CALLS}")
main()
