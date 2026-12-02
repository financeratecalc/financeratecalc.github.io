#!/usr/bin/env python3
"""Capture the pages named in data/intl/pages.json exactly as served: bytes to data/intl/pages/<id>.html, SHA-256,
time and address to data/intl/pages-manifest.json, and a check that each required string is in the text.
Nothing is computed from the page. Run by .github/workflows/capture-pages.yml (manual)."""
import datetime, hashlib, json, os, sys, urllib.request
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(R, "data", "intl")
P = json.load(open(os.path.join(D, "pages.json")))["pages"]; os.makedirs(os.path.join(D, "pages"), exist_ok=True)
mp = os.path.join(D, "pages-manifest.json"); man = json.load(open(mp)) if os.path.exists(mp) else {"captures": []}
bad = 0
for p in P:
    req = urllib.request.Request(p["url"], headers={"User-Agent": "FinanceRateCalc/1.0 (open research; press@financeratecalc.com)"})
    try:
        with urllib.request.urlopen(req, timeout=45) as r: blob = r.read(); ctype = r.headers.get("Content-Type")
    except Exception as e:
        man["captures"].append({"id": p["id"], "url": p["url"], "retrieved": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "not_captured": type(e).__name__ + ": " + str(e)[:120]}); print(p["id"], "not captured:", type(e).__name__); continue
    text = blob.decode("utf-8", "replace") if b"charset=iso-8859-1" not in blob.lower()[:2000] else blob.decode("iso-8859-1")
    text = text.replace("&nbsp;", " ").replace("\xa0", " ")
    found = {s: (s in text) for s in p["must_contain"]}; bad += not all(found.values())
    open(os.path.join(D, "pages", p["id"] + ".html"), "wb").write(blob)
    man["captures"].append({"id": p["id"], "url": p["url"], "retrieved": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "bytes": len(blob), "sha256": hashlib.sha256(blob).hexdigest(), "content_type": ctype, "strings_found": found})
    print(p["id"], len(blob), found)
json.dump(man, open(mp, "w"), indent=1, ensure_ascii=False)
sys.exit(0)   # a page that could not be fetched or lacks a string is recorded, not hidden; the manifest says which
