"""Offline tests with the repository's own documents (no network): python3 test_receipt_verify.py"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, HERE)
from receipt_verify import parse, verify, jcs, _js
L = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
manifest, claim, history, nat = L(".well-known/receipt.json"), L("claims/state-oh-2025.json"), L("transparency/receipt-hash-history.json"), L("claims/national-fha-denial-rate-2025.json")
fails = 0
def t(name, ok, extra=""):
    global fails; print("PASS" if ok else "FAIL", name, extra); fails += 0 if ok else 1
t("parse", parse("⟦FRC:state-oh-2025:23.0%:34beae06:s2610⟧") == {"prefix": "FRC", "id": "state-oh-2025", "value": "23.0%", "hash8": "34beae06", "channel": "s2610"})
t("parse rejects junk", parse("FRC state-oh") is None)
t("jcs sorts nested keys", _js(jcs({"b": {"z": 1, "a": 2}, "a": [{"y": 1, "x": 2}]})) == '{"a":[{"x":2,"y":1}],"b":{"a":2,"z":1}}')
t("numbers as JSON.stringify", _js([23.0, 0.1, 1e21, 1e-7, 22.1, -0.0]) == "[23,0.1,1e+21,1e-7,22.1,0]")
cur = verify(claim["receipt"], manifest=manifest, claim=claim, history=history)
t("current receipt -> current", cur["status"] == "current" and cur["hash_rule"] == "jcs-sha256-8", cur["status"])
alt = verify(claim["receipt"].replace("23.0%", "32.0%"), manifest=manifest, claim=claim, history=history)
t("altered value -> hash-current-value-mismatch", alt["status"] == "hash-current-value-mismatch", alt["status"])
t("unknown hash -> unrecognized", verify("⟦FRC:state-oh-2025:23.0%:deadbeef⟧", manifest=manifest, claim=claim, history=history)["status"] == "unrecognized")
old = next((h for h in history["hashes"].get("national-fha-denial-rate-2025", []) if h != nat["hash8"]), None)
if old: t("earlier issued hash -> stale", verify(f"⟦FRC:national-fha-denial-rate-2025:21.7%:{old}⟧", manifest=manifest, claim=nat, history=history)["status"] == "stale")
w = verify("⟦XYZ:state-oh-2025:23.0%:34beae06⟧", manifest=manifest, claim=claim, history=history)
t("other prefix -> unrecognized", w["status"] == "unrecognized" and "prefix" in w["reason"])
print(f"{fails} failing" if fails else "all passing"); sys.exit(1 if fails else 0)
