#!/usr/bin/env python3
"""Reads the cti_collision vector as data. Standard library only: own CBOR decoder, Sig_structure, Ed25519 (RFC 8032)."""
import base64, hashlib, json, sys
# --- Ed25519 verify (RFC 8032, section 6 reference shape) ---
p = 2**255 - 19; L = 2**252 + 27742317777372353535851937790883648493; d = -121665 * pow(121666, p - 2, p) % p
def inv(x): return pow(x, p - 2, p)
def add(P, Q):
    A = (P[1]-P[0])*(Q[1]-Q[0]) % p; B = (P[1]+P[0])*(Q[1]+Q[0]) % p; C = 2*P[3]*Q[3]*d % p; D = 2*P[2]*Q[2] % p
    E, F, G, H = B-A, D-C, D+C, B+A; return (E*F % p, G*H % p, F*G % p, E*H % p)
def mul(s, P):
    Q = (0, 1, 1, 0)
    while s:
        if s & 1: Q = add(Q, P)
        P = add(P, P); s >>= 1
    return Q
def eq(P, Q): return (P[0]*Q[2] - Q[0]*P[2]) % p == 0 and (P[1]*Q[2] - Q[1]*P[2]) % p == 0
I = pow(2, (p-1)//4, p)
def recover_x(y, sign):
    if y >= p: return None
    x2 = (y*y-1) * inv(d*y*y+1) % p
    if x2 == 0: return None if sign else 0
    x = pow(x2, (p+3)//8, p)
    if (x*x - x2) % p: x = x * I % p
    if (x*x - x2) % p: return None
    return p - x if (x & 1) != sign else x
def dec(b):
    if len(b) != 32: return None
    y = int.from_bytes(b, "little"); sign = y >> 255; y &= (1 << 255) - 1; x = recover_x(y, sign)
    return None if x is None else (x, y, 1, x*y % p)
gy = 4 * inv(5) % p; G = (recover_x(gy, 0), gy, 1, recover_x(gy, 0) * gy % p)
def verify(pub, msg, sig):
    A = dec(pub); R = dec(sig[:32]) if len(sig) == 64 else None
    if A is None or R is None: return False
    s = int.from_bytes(sig[32:], "little")
    if s >= L: return False
    h = int.from_bytes(hashlib.sha512(sig[:32] + pub + msg).digest(), "little") % L
    return eq(mul(s, G), add(R, mul(h, A)))
# --- CBOR (the subset these files use) ---
def cbor(b, i=0):
    ib = b[i]; mt, ai = ib >> 5, ib & 31; i += 1
    if ai < 24: n = ai
    elif ai in (24, 25, 26, 27): k = 1 << (ai - 24); n = int.from_bytes(b[i:i+k], "big"); i += k
    elif mt == 7 and ai in (20, 21, 22): return {20: False, 21: True, 22: None}[ai], i
    else: raise ValueError("unsupported additional info %d" % ai)
    if mt == 0: return n, i
    if mt == 1: return -1 - n, i
    if mt == 2: return b[i:i+n], i + n
    if mt == 3: return b[i:i+n].decode(), i + n
    if mt == 4:
        out = []
        for _ in range(n): v, i = cbor(b, i); out.append(v)
        return out, i
    if mt == 5:
        out = {}
        for _ in range(n): k, i = cbor(b, i); v, i = cbor(b, i); out[k if not isinstance(k, bytes) else k.hex()] = v
        return out, i
    if mt == 6: v, i = cbor(b, i); return ("tag", n, v), i
    if mt == 7 and ai in (20, 21, 22): return {20: False, 21: True, 22: None}[ai], i
    raise ValueError("unsupported major type %d" % mt)
def head(mt, n):
    if n < 24: return bytes([mt << 5 | n])
    for ai, k in ((24, 1), (25, 2), (26, 4), (27, 8)):
        if n < 1 << (8*k): return bytes([mt << 5 | ai]) + n.to_bytes(k, "big")
def bstr(x): return head(2, len(x)) + x
def tbs(protected, payload): return head(4, 4) + head(3, 10) + b"Signature1" + bstr(protected) + bstr(b"") + bstr(payload)
def main(path):
    # self-test: RFC 8032 section 7.1, test 1
    pk = bytes.fromhex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
    sg = bytes.fromhex("e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")
    checks = [("Ed25519 self-test, RFC 8032 test 1 verifies", verify(pk, b"", sg)), ("Ed25519 self-test, altered message refused", not verify(pk, b"x", sg))]
    raw = open(path, "rb").read(); d = json.loads(raw); T = d["tmif_detached_and_cti"]; c = T["cti_collision"]
    der = base64.b64decode("".join(l for l in T["tmif_pub_pem"].splitlines() if "-----" not in l)); pub = der[-32:]
    checks.append(("public key is a 44-byte Ed25519 SubjectPublicKeyInfo", len(der) == 44 and der[:12].hex() == "302a300506032b6570032100"))
    S = {}
    for k in ("s1", "s2"):
        b = bytes.fromhex(c[k + "_hex"]); v, end = cbor(b)
        ok_shape = end == len(b) and isinstance(v, tuple) and v[1] == 18 and len(v[2]) == 4
        prot, unprot, payload, sig = v[2]; ph, _ = cbor(prot); cwt = ph.get(15, {})
        S[k] = dict(b=b, prot=prot, unprot=unprot, payload=payload, sig=sig, ph=ph, cwt=cwt, tbs=tbs(prot, payload))
        checks += [(k + " decodes whole as COSE_Sign1 (tag 18, four items)", ok_shape), (k + " signature verifies under the published key", verify(pub, S[k]["tbs"], sig)),
                   (k + " unprotected header is empty", unprot == {}), (k + " SHA-256 of the envelope equals the published value", hashlib.sha256(b).hexdigest() == c[k + "_sha256_0xa0"])]
    a, b2 = S["s1"], S["s2"]
    checks += [("same iss", a["cwt"].get(1) == b2["cwt"].get(1) and a["cwt"].get(1) is not None), ("same sub", a["cwt"].get(2) == b2["cwt"].get(2) and a["cwt"].get(2) is not None),
               ("same cti, equal to the published shared cti", a["cwt"].get(7) == b2["cwt"].get(7) == bytes.fromhex(c["shared_cti_hex"])),
               ("protected header bytes identical", a["prot"] == b2["prot"]), ("payloads differ", a["payload"] != b2["payload"]),
               ("ToBeSigned digests differ", hashlib.sha256(a["tbs"]).digest() != hashlib.sha256(b2["tbs"]).digest()), ("signatures differ", a["sig"] != b2["sig"]),
               ("s1 signature does not verify over s2's ToBeSigned", not verify(pub, b2["tbs"], a["sig"]))]
    for n, ok in checks: print("ok  " if ok else "FAIL", n)
    print(f"{sum(ok for _, ok in checks)} of {len(checks)}")
    print("file", len(raw), "bytes", hashlib.sha256(raw).hexdigest())
    for k in ("s1", "s2"):
        pl, _ = cbor(S[k]["payload"]) if S[k]["payload"] else (None, 0)
        print(k, "tbs sha256", hashlib.sha256(S[k]["tbs"]).hexdigest(), "| iss", S[k]["cwt"].get(1), "| sub", S[k]["cwt"].get(2), "| payload", {kk: (vv if not isinstance(vv, bytes) else vv.hex()[:16]) for kk, vv in pl.items()} if isinstance(pl, dict) else pl)
main(sys.argv[1])
