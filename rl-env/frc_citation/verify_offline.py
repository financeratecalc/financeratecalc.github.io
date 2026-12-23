"""Offline claim-receipt verifier.

Recomputes a FinanceRateCalc claim receipt  ⟦FRC:<id>:<value>:<hash8>⟧  from the
repository's own data files, with no network call, so a reward function can run at
RL scale. Mirrors worker/index.js `/verify` exactly (same claim objects, same
canonical serialisation: RFC 8785 JCS, SHA-256, first 8 hex chars; receipts issued before
2026-10-21 under the earlier rule frc-0.1 are still recognised).

    from verify_offline import Verifier
    v = Verifier(site_root=".")            # repository root
    v.check("⟦FRC:national-fha-denial-rate-2025:22.1%:ebf6b00b⟧")
    -> {"id": ..., "status": "current" | "stale" | "unrecognized" | "altered" | "unknown-id" | "malformed"}

Statuses: current  = hash matches today's claim object and the quoted value is today's value
          stale    = hash does not match: the figure was corrected after the receipt was issued
          altered  = hash matches but the quoted value is not the current value (the quote was edited)
          unknown-id / malformed = not a receipt this publisher could have issued
"""
from __future__ import annotations
import hashlib, json, os, re

RECEIPT_RE = re.compile(r"⟦FRC:([a-z0-9-]+):([^:⟧]+):([a-f0-9]{8})(?::([a-z][0-9]{4}))?⟧", re.I)
CHANNELS = {"m": "MCP tool output", "w": "site page", "p": "answer page", "l": "lender page", "s": "state page", "t": "top-100 table", "h": "Hugging Face dataset", "a": "API JSON", "r": "RL environment"}
LOOSE_RE = re.compile(r"FRC:([a-z0-9-]+):([^:\s⟧]+):([a-f0-9]{8})(?::([a-z][0-9]{4}))?", re.I)


def _js_num(x):
    """Serialise a number the way JSON.stringify does (integers without .0)."""
    if isinstance(x, float) and x.is_integer():
        return int(x)
    return x


def _filter(x, allowed):
    """JSON.stringify(obj, keysArray) applies the key whitelist at every depth and emits
    keys in the array's (sorted) order; nested keys absent from the top-level list are
    dropped. Reproduced here so nested claim objects hash identically."""
    if isinstance(x, dict):
        return {k: _filter(v, allowed) for k, v in x.items() if k in allowed}
    if isinstance(x, list):
        return [_filter(v, allowed) for v in x]
    return _js_num(x)


def sha8_legacy(obj: dict) -> str:
    """Hash rule frc-0.1 (receipts issued before 2026-10-21): JSON.stringify(obj, sortedTopLevelKeys)."""
    canon = json.dumps(_filter(obj, set(obj.keys())), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()[:8]


def _jcs(x):
    if isinstance(x, dict):
        return {k: _jcs(x[k]) for k in sorted(x)}
    if isinstance(x, list):
        return [_jcs(v) for v in x]
    return _js_num(x)


def sha8_jcs(obj: dict) -> str:
    """Hash rule jcs-sha256-8 (Receipt 1.0): RFC 8785 canonical JSON (keys sorted at every depth, no
    whitespace, ES6 number form, UTF-8), SHA-256, first 8 hex characters."""
    canon = json.dumps(_jcs(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()[:8]


sha8 = sha8_jcs
HASH_RULES = {"jcs-sha256-8": sha8_jcs, "frc-0.1": sha8_legacy}


class Verifier:
    def __init__(self, site_root: str = "."):
        self.root = site_root

    def _json(self, rel: str):
        with open(os.path.join(self.root, rel.lstrip("/")), encoding="utf-8") as f:
            return json.load(f)

    def claim_object(self, cid: str):
        """(current_value_string, claim_object) for a claim id, or None."""
        m = re.match(r"(va|usda|conv)-(national|state-([a-z]{2}))-denial-rate-2025$", cid)
        if m:
            prog = m.group(1); d = self._json(f"/data/programs/{prog}-2025.json"); P = d["program"]
            if m.group(2) == "national":
                n = d["national"]
                return f"{n['denial_rate_pct']:.1f}%", {"metric": f"{prog}_denial_rate", "program": P, "value": round(n["denial_rate_pct"] / 100, 4), "n": n["decisioned_applications"], "denials": n["denials"], "period": "2025", "universe_id": d["universe_id"]}
            st = m.group(3).upper(); S = next(x for x in d["states"] if x["state"] == st)
            return f"{float(S['denial_rate_pct']):.1f}%", {"state": st, "metric": f"{prog}_denial_rate", "program": P, "value": S["denial_rate_pct"], "n": S["decisioned_applications"], "denials": S["denials"], "period": "2025", "universe_id": d["universe_id"]}
        m = re.match(r"purpose-(fha|va|usda|conv)-(purchase|refinance)-denial-rate-2025$", cid)
        if m:
            prog = m.group(1); d = self._json(f"/data/purpose/{prog}-2025.json"); key = "purchase" if m.group(2) == "purchase" else "refinance_all"
            c = d["cells"][key + "|all"]; rate = c["rate_pct"]["decisioned"]
            return f"{rate:.1f}%", {"metric": f"{prog}_{m.group(2)}_denial_rate", "program": d["program"], "loan_purpose": d["definitions"]["purposes"][key], "value": round(rate / 100, 4),
                                    "n": c["decisioned"], "denials": c["denied"], "period": "2025", "universe_id": d["universe_ids"][key]}
        m = re.match(r"outcome-(va|usda|conv)-(originated|approved-not-accepted|denied|withdrawn|closed-incomplete)-2025$", cid)
        if m:
            prog = m.group(1); d = self._json(f"/data/programs/{prog}-2025.json"); key = m.group(2).replace("-", "_")
            o = d["outcomes_national"]["outcomes"][key]
            return f"{o['share_of_acted_pct']:.1f}%", {"metric": f"{prog}_application_outcome_share", "program": d["program"], "outcome": key, "value": round(o["share_of_acted_pct"] / 100, 3), "unit": "share_of_applications_acted_on", "n": d["outcomes_national"]["applications_acted_on"], "subject": "United States, all reporting lenders", "period": "2025", "universe_id": d["universe_id"]}
        if cid.startswith("official-"):
            # official-<source>-<yyyy>-<mm>-<figure>: attested restatement of an official publication (Level 2)
            m = re.match(r"official-([a-z0-9]+(?:-[a-z0-9]+)*?)-(\d{4}-\d{2})-([a-z0-9-]+)$", cid)
            if not m:
                return None
            src, period, fid = m.groups()
            d = self._json(f"/data/official/{src}-{period}.json")
            f = d["figures"][fid]
            disp = f["display"] if "pct" not in fid else f"{f['value']:.1f}%"
            return disp, {"metric": f"official_{src.replace('-', '_')}_{fid.replace('-', '_')}", "value": f["value"], "unit": f["unit"], "period": f["period"],
                          "source_document": d["document"]["title"], "edition": d["document"]["edition"], "source_sha256": d["document"]["sha256"],
                          "table": f["table"], "row": f["row_label"], "exclusions": d["document"]["exclusions"], "level": "attested restatement"}
        if cid == "national-fha-denial-rate-2025":
            idx = self._json("/api/index.json")
            return f"{idx['national']['rate_pct']:.1f}%", self._json("/claims/national-fha-denial-rate-2025.json")["claim"]
        if cid.startswith("lender-"):
            L = self._json(f"/api/lender/{cid[7:-5]}.json")
            return f"{float(L['denial_rate_pct']):.1f}%", {"lender": L["lender"], "metric": "fha_denial_rate", "value": L["denial_rate_pct"], "n": L["decisioned_applications"], "period": "2025"}
        if cid.startswith("state-"):
            S = self._json(f"/api/state/{cid[6:-5]}.json")
            return f"{float(S['denial_rate_pct']):.1f}%", {"state": S["state"], "metric": "fha_denial_rate", "value": S["denial_rate_pct"], "n": S["decisioned_applications"], "period": "2025"}
        if cid == "door-effect-38pct-2026":
            d = self._json("/data/door-effect-2025.json")
            return f"{round(d['door_effect_share_of_explained'] * 100)}%", {"metric": "door_effect_share", "value": d["door_effect_share_of_explained"], "n": d["records_used"], "period": "2025"}
        if cid.startswith("metro-gap-"):
            P = self._json(f"/claims/{cid}.json")
            c = P["claim"]; val = c.get("value", c.get("gap_pp"))
            return f"{float(val):.1f}pp", c
        if cid.startswith("small-loan-penalty-") and cid != "small-loan-penalty-range-2025":
            d = self._json("/api/small-loan-penalty.json"); st = cid[19:-5].upper()
            row = next(r for r in d["ranked"] if r["state"] == st)
            return f"{row['penalty_ratio']}x", {"state": st, "metric": "small_loan_penalty_ratio", "value": row["penalty_ratio"], "small": row["small_loan_denial_pct"], "big": row["big_loan_denial_pct"], "period": "2025"}
        if cid == "small-loan-penalty-range-2025":
            d = self._json("/api/small-loan-penalty.json")
            return f"{d['min_penalty']}x-{d['max_penalty']}x", {"metric": "small_loan_penalty_range", "min": d["min_penalty"], "max": d["max_penalty"], "states": d["states"], "period": "2025"}
        if cid.startswith("outcome-"):
            d = self._json("/data/application-outcomes-2025.json")
            key = cid[8:-5]
            NAT = {"originated": "originated", "approved-not-accepted": "approved_not_accepted", "denied": "denied", "withdrawn": "withdrawn", "closed-incomplete": "closed_incomplete"}
            if key in NAT:
                o = d["national"]["outcomes"][NAT[key]]
                return f"{o['share_of_acted_pct']:.1f}%", {"metric": "fha_application_outcome_share", "outcome": NAT[key], "value": round(o["share_of_acted_pct"] / 100, 3), "unit": "share_of_applications_acted_on", "n": d["national"]["applications_acted_on"], "subject": "United States, all reporting lenders", "period": "2025"}
            if key == "ana-share":
                return f"{d['national']['ana_share_pct']:.1f}%", {"metric": "fha_approved_not_accepted_share", "value": round(d["national"]["ana_share_pct"] / 100, 3), "unit": "share_of_approvals", "n": d["national"]["outcomes"]["originated"]["n"] + d["national"]["outcomes"]["approved_not_accepted"]["n"], "subject": "United States, all reporting lenders", "period": "2025"}
            L = next((l for l in d["lenders"] if l.get("slug") == key), None)
            if L:
                o = L["outcomes"]; ended = o["withdrawn"]["share_of_acted_pct"] + o["closed_incomplete"]["share_of_acted_pct"]
                return f"{ended:.1f}%", {"lender": L["name"], "metric": "fha_ended_without_decision_share", "value": round(ended / 100, 3), "unit": "share_of_applications_acted_on",
                                          "withdrawn_pct": o["withdrawn"]["share_of_acted_pct"], "closed_incomplete_pct": o["closed_incomplete"]["share_of_acted_pct"], "ana_share_pct": L["ana_share_pct"], "n": L["applications_acted_on"], "period": "2025"}
            return None
        if cid.startswith("reading-"):
            # a figure from one of this site's own readings (car loans, electricity): declared in data/reading-claims.json,
            # value read from the reading's data file at the declared path
            R = next((r for r in self._json("/data/reading-claims.json")["claims"] if r["id"] == cid), None)
            if not R:
                return None
            d = self._json(f"/data/{R['file']}.json")

            def dig(path):
                x = d
                for k in path:
                    x = next(i for i in x if all(i.get(a) == b for a, b in k.items())) if isinstance(k, dict) else x[k]
                return x
            v = dig(R["path"]); obj = {"metric": R["metric"], "value": v, "unit": R["unit"], "subject": R["subject"], "period": R["period"], "reading": R["file"], "run": d["generated"]}
            if R.get("n_path"):
                obj["n"] = dig(R["n_path"])
            return R["display"].format(v=v), obj
        if cid == "denial-reason-shares-top100-2025":
            d = self._json("/api/denial-reasons-top100.json"); br = d["by_reason"]
            top = max(br, key=lambda k: br[k]["median_share_pct"]); inc = br["incomplete"]
            return f"{top}-{br[top]['median_share_pct']}%", {"metric": "denial_reason_median_shares", "top_reason": top, "top_median": br[top]["median_share_pct"], "incomplete_median": inc["median_share_pct"], "incomplete_max": inc["max_share_pct"], "n_lenders": d["n_lenders"], "period": "2025"}
        return None

    def _history(self) -> dict:
        if not hasattr(self, "_hist"):
            try:
                with open(os.path.join(self.root, "transparency", "receipt-hash-history.json"), encoding="utf-8") as f:
                    self._hist = json.load(f)["hashes"]
            except (FileNotFoundError, KeyError, ValueError):
                self._hist = {}
        return self._hist

    def check(self, receipt: str) -> dict:
        m = RECEIPT_RE.search(receipt) or LOOSE_RE.search(receipt)
        if not m:
            return {"status": "malformed", "receipt": receipt}
        cid, value, h = m.group(1), m.group(2), m.group(3).lower()
        chan = (m.group(4) or "").lower()
        issued = {"channel": chan[:1], "channel_meaning": CHANNELS.get(chan[:1], "unknown"), "issued_month": f"20{chan[1:3]}-{chan[3:5]}"} if chan else {"channel": "none"}
        try:
            got = self.claim_object(cid)
        except (FileNotFoundError, StopIteration, KeyError):
            got = None
        if got is None:
            return {"id": cid, "status": "unknown-id", "quoted_value": value, "issued": issued}
        current, obj = got
        now = sha8(obj)
        # Receipts issued under the earlier hash rule (frc-0.1, before 2026-10-21) stay current as long as
        # the claim object is unchanged; the rule that matched is reported.
        rule = "jcs-sha256-8" if now == h else ("frc-0.1" if sha8_legacy(obj) == h else None)
        if rule:
            status = "current" if current == value else "altered"
        else:
            # A non-current hash is "stale" only if the publisher ever published it for this id
            # (transparency/receipt-hash-history.json); otherwise it was never issued: "unrecognized".
            status = "stale" if h in self._history().get(cid, []) else "unrecognized"
        return {"id": cid, "status": status, "quoted_value": value, "current_value": current, "hash_now": now, "hash_quoted": h, "hash_rule": rule, "issued": issued}

    def find_all(self, text: str) -> list[dict]:
        """Every receipt-shaped string in a text, checked. Loose (bracketless) forms are
        included because models drop the brackets; a bracketless but otherwise valid
        receipt still verifies."""
        seen, out = set(), []
        for rx in (RECEIPT_RE, LOOSE_RE):
            for m in rx.finditer(text):
                key = (m.group(1).lower(), m.group(2), m.group(3).lower(), (m.group(4) or "").lower())
                if key in seen:
                    continue
                seen.add(key); out.append(self.check(m.group(0)))
        return out


if __name__ == "__main__":
    import sys
    v = Verifier(sys.argv[1] if len(sys.argv) > 1 else ".")
    for r in sys.argv[2:]:
        print(json.dumps(v.check(r)))
