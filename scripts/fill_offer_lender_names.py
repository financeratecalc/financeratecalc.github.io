#!/usr/bin/env python3
"""data/offer-lender-names.json: legal names for lenders that appear in the offer-distribution files without one.

Names are taken from GLEIF (the LEI register, api.gleif.org), the issuer of the identifier; the HMDA filer list of the CFPB
is tried for any LEI GLEIF does not return. A name is written as the register gives it. An LEI neither source names stays
without one. The sealed distribution files are not rewritten; pages and tools read this file beside them.

    python3 scripts/fill_offer_lender_names.py            python3 scripts/fill_offer_lender_names.py --selftest
"""
import datetime as dt, glob, hashlib, json, os, sys, time, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "data", "offer-lender-names.json")


def missing():
    need = set()
    for fn in glob.glob(os.path.join(ROOT, "data", "offer-distribution-2025*.json")):
        for L in json.load(open(fn, encoding="utf-8"))["lenders"]:
            if not L.get("name"): need.add(L["lei"])
    return sorted(need)


def parse_gleif(body):
    return {r["attributes"]["lei"]: r["attributes"]["entity"]["legalName"]["name"] for r in json.loads(body).get("data", []) if r.get("attributes", {}).get("entity", {}).get("legalName", {}).get("name")}


def parse_filers(body):
    return {i["lei"]: i["name"] for i in json.loads(body).get("institutions", []) if i.get("lei") and i.get("name")}


def get(url):
    rq = urllib.request.Request(url, headers={"Accept": "application/vnd.api+json, application/json", "User-Agent": "financeratecalc.com names reader"})
    return urllib.request.urlopen(rq, timeout=60).read().decode("utf-8")


def selftest():
    g = parse_gleif(json.dumps({"data": [{"attributes": {"lei": "A" * 20, "entity": {"legalName": {"name": "Example Bank, N.A."}}}}, {"attributes": {"lei": "B" * 20, "entity": {}}}]}))
    f = parse_filers(json.dumps({"institutions": [{"lei": "C" * 20, "name": "Other Mortgage LLC", "period": "2025"}, {"lei": "D" * 20}]}))
    ch = [g == {"A" * 20: "Example Bank, N.A."}, f == {"C" * 20: "Other Mortgage LLC"}]
    print("lender names selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    need = missing(); names = {}; src = {}; log = [f"{len(need)} LEIs without a name"]
    for i in range(0, len(need), 100):
        chunk = need[i:i + 100]
        try:
            got = parse_gleif(get("https://api.gleif.org/api/v1/lei-records?page[size]=200&filter[lei]=" + ",".join(chunk)))
            names.update(got); src.update({k: "GLEIF" for k in got}); time.sleep(1.2)
        except Exception as e:
            log.append(f"GLEIF chunk {i}: {e}")
    left = [x for x in need if x not in names]
    if left:
        try:
            f = parse_filers(get("https://ffiec.cfpb.gov/v2/reporting/filers/2025"))
            for k in left:
                if k in f: names[k] = f[k]; src[k] = "CFPB HMDA filer list 2025"
        except Exception as e:
            log.append(f"filer list: {e}")
    d = {"id": "frc:data:offer-lender-names", "read_on": dt.date.today().isoformat(), "sources": {"GLEIF": "https://api.gleif.org/api/v1/lei-records", "CFPB HMDA filer list 2025": "https://ffiec.cfpb.gov/v2/reporting/filers/2025"},
         "asked": len(need), "named": len(names), "names": {k: names[k] for k in sorted(names)}, "source_of": {k: src[k] for k in sorted(src)}}
    d["sha256"] = hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    json.dump(d, open(OUT, "w", encoding="utf-8"), indent=0, ensure_ascii=False); log.append(f"named {len(names)} of {len(need)}"); print("\n".join(log))
