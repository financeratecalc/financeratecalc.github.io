"""receipt_verify: check a Receipt 1.0 claim receipt against its publisher, without the publisher's server.

Python port of packages/receipt-verify (JavaScript). Standard library only, Python 3.8+.
Spec: https://financeratecalc.com/spec/receipt-1.0.md

    from receipt_verify import verify
    r = verify("⟦FRC:state-oh-2025:23.0%:34beae06⟧", manifest="https://financeratecalc.com/.well-known/receipt.json")
    r["status"]  # "current" | "stale" | "hash-current-value-mismatch" | "unrecognized"

Hashing reproduces the JavaScript verifier byte for byte (JSON.stringify number and string forms), so a receipt
checks the same in both. Offline: pass claim= (the claim document) and history= (the hash-history object).
"""
import hashlib, json, math, re, urllib.request

LB, RB = "⟦", "⟧"
RX = re.compile(r"^" + LB + r"?([A-Z0-9]{2,8}):([a-z0-9-]+):([^:" + RB + r"]+):([a-f0-9]{8})(?::([a-z][0-9]{4}))?" + RB + r"?$")
SPEC = "https://financeratecalc.com/spec/receipt-1.0.md"

def parse(receipt):
    m = RX.match(str(receipt or "").strip())
    return {"prefix": m[1], "id": m[2], "value": m[3], "hash8": m[4], "channel": m[5]} if m else None

def _num(x):
    # JSON.stringify number form: integral floats print without ".0"; JS switches to exponent at 1e21 and below 1e-6
    if isinstance(x, bool): return "true" if x else "false"
    if isinstance(x, int): return str(x)
    if math.isnan(x) or math.isinf(x): return "null"
    if x == int(x) and abs(x) < 1e21: return str(int(x))
    r = repr(x)
    if "e" in r:
        mant, exp = r.split("e"); e = int(exp)
        if -7 < e < 21:
            return format(x, "f").rstrip("0").rstrip(".") if "." in format(x, "f") else format(x, "f")
        return f"{mant}e{'+' if e > 0 else '-'}{abs(e)}"
    return r

def _str(s): return json.dumps(s, ensure_ascii=False)

def _js(x, keys=None):
    """JSON.stringify(x) with no whitespace; keys = the replacer array (applies at every depth, in its order)."""
    if x is None: return "null"
    if isinstance(x, (bool, int, float)): return _num(x)
    if isinstance(x, str): return _str(x)
    if isinstance(x, list): return "[" + ",".join(_js(v, keys) for v in x) + "]"
    if isinstance(x, dict):
        order = [k for k in keys if k in x] if keys is not None else list(x.keys())
        return "{" + ",".join(_str(k) + ":" + _js(x[k], keys) for k in order) + "}"
    raise TypeError(type(x))

def jcs(x):
    if isinstance(x, list): return [jcs(v) for v in x]
    if isinstance(x, dict): return {k: jcs(x[k]) for k in sorted(x)}
    return x

def _sha8(text): return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]

HASH_RULES = {
    "jcs-sha256-8": lambda claim: _sha8(_js(jcs(claim))),
    "frc-0.1": lambda claim: _sha8(_js(claim, sorted(claim.keys()))),
}

def _get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "receipt-verify-py/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r: return json.loads(r.read().decode("utf-8"))

def _norm(v): return str("" if v is None else v).strip()

def verify(receipt, manifest=None, claim=None, history=None, rules=None):
    p = parse(receipt)
    if not p: return {"status": "unrecognized", "reason": "not a receipt", "receipt": receipt}
    if isinstance(manifest, str): manifest = _get(manifest)
    if not manifest and not claim: return {"status": "unrecognized", "reason": "no manifest and no claim document", "receipt": receipt, "parsed": p}
    if manifest and manifest.get("prefix") and manifest["prefix"] != p["prefix"]:
        return {"status": "unrecognized", "reason": f"prefix {p['prefix']} is not this publisher's ({manifest['prefix']})", "receipt": receipt, "parsed": p}
    claim_url = manifest["claim_url_template"].replace("{id}", p["id"]) if manifest and manifest.get("claim_url_template") else None
    if claim is None:
        if not claim_url: return {"status": "unrecognized", "reason": "manifest has no claim_url_template", "receipt": receipt, "parsed": p}
        try: claim = _get(claim_url)
        except Exception as e: return {"status": "unrecognized", "reason": f"unknown claim id ({e})", "receipt": receipt, "parsed": p, "claim_url": claim_url}
    block = claim.get("claim")
    if not isinstance(block, dict): return {"status": "unrecognized", "reason": "claim document has no claim block", "receipt": receipt, "parsed": p, "claim_url": claim_url}
    allr = {**HASH_RULES, **(rules or {})}
    ids = [r["id"] for r in (manifest or {}).get("hash_rules", []) if r.get("id") in allr] or ["jcs-sha256-8"]
    hashes = {i: allr[i](block) for i in ids}
    matched = next((i for i in ids if hashes[i] == p["hash8"]), None)
    current = _norm(claim.get("display_value"))
    base = {"receipt": receipt, "parsed": p, "id": p["id"], "quoted_value": p["value"], "current_value": current, "claim_url": claim_url,
            "hash_rule": matched, "hashes": hashes, "document_hash8": claim.get("hash8"), "spec": (manifest or {}).get("spec", SPEC)}
    if matched:
        ok = _norm(p["value"]) == current
        return {**base, "status": "current" if ok else "hash-current-value-mismatch",
                "meaning": "Hash and value match the publisher's current claim document." if ok else "The hash is the publisher's but the quoted value is not; the quote was altered."}
    if history is None and manifest and manifest.get("hash_history"):
        try: history = _get(manifest["hash_history"])
        except Exception: history = None
    if p["hash8"] in ((history or {}).get("hashes") or {}).get(p["id"], []):
        return {**base, "status": "stale", "meaning": "This receipt was issued for an earlier value of the claim, since corrected. Quote the current value with its current receipt."}
    return {**base, "status": "unrecognized", "meaning": "The publisher never issued this receipt as written: its hash matches no value published for this claim, now or in the hash history. Forged, mistyped or truncated."}

def main(argv=None):
    import sys
    a = list(sys.argv[1:] if argv is None else argv)
    if not a: print("usage: python -m receipt_verify '<receipt>' [manifest-url]"); return 2
    r = verify(a[0], manifest=a[1] if len(a) > 1 else "https://financeratecalc.com/.well-known/receipt.json")
    print(json.dumps({k: r[k] for k in ("status", "id", "quoted_value", "current_value", "meaning", "reason") if k in r}, ensure_ascii=False, indent=1))
    return 0 if r["status"] == "current" else 1

if __name__ == "__main__":
    raise SystemExit(main())
