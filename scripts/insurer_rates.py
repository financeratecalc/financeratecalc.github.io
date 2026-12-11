#!/usr/bin/env python3
"""Insurer-posted rates beside hospital-posted rates. Definition: provenance/insurer-rates/DEFINITION.md

Stage A:  python3 scripts/insurer_rates.py --list provenance/insurer-rates/uhc-files.json
          lists UnitedHealthcare in-network rate files (name, date, size) from its public directory.
Stage B:  python3 scripts/insurer_rates.py --extract FILE_NAME OUTDIR
          streams one in-network file and keeps rows for the 86 codes and the hospitals' TINs.
"""
import gzip, json, os, re, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://transparency-in-coverage.uhc.com/api/v1/uhc/blobs/"
UA = {"User-Agent": "FinanceRateCalc research (financeratecalc.com)"}

STATES = {"Tennessee", "Texas", "California", "Oregon", "Colorado", "Utah", "Arizona", "Pennsylvania", "Michigan", "Georgia", "New-York",
          "Illinois", "Minnesota", "Louisiana", "South-Dakota", "Iowa"}


def get(url, timeout=300):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout)


def list_files(out):
    raw = get(API).read()
    try: d = json.loads(raw)
    except ValueError: raise SystemExit("directory did not return JSON: " + raw[:300].decode("utf-8", "ignore"))
    items = d if isinstance(d, list) else d.get("blobs") or d.get("items") or d.get("value") or []
    keys = sorted({k for it in items[:50] if isinstance(it, dict) for k in it})
    rows = []
    for it in items:
        name = it.get("name") or it.get("fileName") or ""
        if "in-network" not in name.lower(): continue
        rows.append({"name": name, "size": it.get("size") or it.get("contentLength") or it.get("length"), "url": it.get("downloadUrl") or it.get("url")})
    ins = [r for r in rows if "_Insurer_" in r["name"]]
    st = [r for r in ins if any(s.lower() in r["name"].lower() for s in STATES)]
    doc = {"id": "frc:insurer-rates:uhc-directory", "read_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "directory": API,
           "item_fields_seen": keys, "items": len(items), "in_network_files": len(rows), "insured_in_network_files": len(ins),
           "insured_files_naming_a_target_state": sorted(st, key=lambda r: (r["size"] or 0)),
           "insured_files_all": sorted(ins, key=lambda r: r["name"])[:3000]}
    json.dump(doc, open(out, "w"), indent=1)
    print(len(items), "items;", len(rows), "in-network;", len(ins), "insured;", len(st), "naming a target state")


def hospital_tins():
    idx = json.load(open(os.path.join(ROOT, "data", "hospital-rates", "index.json")))
    tins = {}
    for l in idx["locations"]:
        m = re.search(r"/(\d{9})[-_]", l["file"])
        if m: tins.setdefault(m.group(1), []).append(l["location"])
    return tins


REF_TIN = re.compile(rb'"value"\s*:\s*"(\d{9})"')
REF_ID = re.compile(rb'"provider_group_id"\s*:\s*(\d+)')
ITEM = b'{"negotiation_arrangement"'
HEAD_CODE = re.compile(rb'"billing_code_type"\s*:\s*"([^"]*)".{0,200}?"billing_code"\s*:\s*"([^"]*)"', re.S)


def scan(stream, tins, code_key, chunk=1 << 24):
    """One pass over a decompressed in-network file (bytes). Provider references come first in these files: every reference
    whose provider groups list one of the TINs is noted with its id. Then each in_network item is cut out at the next item's
    start; only items whose billing code is in the list are parsed."""
    want = {t.encode() for t in tins}; ref_tins = {}; buf = b""; in_net = False; items = []; seen = 0; dec = json.JSONDecoder()
    while True:
        data = stream.read(chunk); eof = not data; buf += data
        if not in_net:
            k = buf.find(b'"in_network"')
            part = buf if k < 0 else buf[:k]
            # a reference object: provider_groups (with TINs) then provider_group_id; scan up to the last complete id
            last = 0
            for m in REF_TIN.finditer(part):
                if m.group(1) in want:
                    idm = REF_ID.search(part, m.end())
                    if idm is None: break
                    ref_tins.setdefault(int(idm.group(1)), set()).add(m.group(1).decode())
            ids = list(REF_ID.finditer(part))
            if k >= 0: in_net = True; buf = buf[k:]
            elif ids: last = ids[-1].end(); buf = buf[last:]
            if not in_net:
                if eof: break
                continue
        pos = 0
        while True:
            i = buf.find(ITEM, pos)
            if i < 0: pos = max(len(buf) - len(ITEM), pos); break
            j = buf.find(ITEM, i + 1)
            if j < 0 and not eof: pos = i; break
            end = j if j >= 0 else len(buf)
            seen += 1
            h = HEAD_CODE.search(buf, i, min(i + 600, end))
            if h:
                key = code_key(h.group(2).decode(), h.group(1).decode())
                if key:
                    obj, _ = dec.raw_decode(buf[i:end].decode("utf-8"))
                    items.append((key, obj))
            pos = end
            if j < 0: break
        buf = buf[pos:] if not eof else b""
        if eof: break
    return ref_tins, items, seen


def rows_from(items, ref_tins, tins):
    out = []
    for key, it in items:
        for nr in it.get("negotiated_rates") or []:
            hit = set()
            for rid in nr.get("provider_references") or []: hit |= ref_tins.get(int(rid), set())
            for g in nr.get("provider_groups") or []:
                v = str((g.get("tin") or {}).get("value", ""))
                if v in tins: hit.add(v)
            if not hit: continue
            for pr in nr.get("negotiated_prices") or []:
                for t in sorted(hit):
                    out.append([key, t, pr.get("negotiated_type"), pr.get("negotiated_rate"), pr.get("billing_class"), ",".join(pr.get("service_code") or []),
                                ",".join(pr.get("billing_code_modifier") or []), pr.get("expiration_date"), it.get("negotiation_arrangement")])
    return out


def extract(name, outdir):
    import hospital_rates as H
    tins = hospital_tins(); os.makedirs(outdir, exist_ok=True); t0 = time.time()
    with get(file_url(name), timeout=900) as resp:
        f = gzip.GzipFile(fileobj=resp) if name.endswith(".gz") else resp
        ref_tins, items, seen = scan(f, tins, H.code_key)
    rows = rows_from(items, ref_tins, set(tins))
    doc = {"id": "frc:insurer-rates:uhc-choice-plus", "definition": "provenance/insurer-rates/DEFINITION.md (+ ADDENDUM-1)", "file": name, "file_url": file_url(name),
           "read_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seconds": round(time.time() - t0), "in_network_items_seen": seen,
           "items_for_listed_codes": len(items), "hospital_tins": tins, "references_naming_a_hospital_tin": len(ref_tins),
           "row_fields": ["code", "tin", "negotiated_type", "negotiated_rate", "billing_class", "service_codes", "modifiers", "expiration_date", "arrangement"], "rows": rows}
    json.dump(doc, open(os.path.join(outdir, "uhc-choice-plus.json"), "w"), separators=(",", ":"))
    print(seen, "items;", len(items), "for listed codes;", len(ref_tins), "references;", len(rows), "rows;", doc["seconds"], "s")


def selftest():
    import hospital_rates as H, io
    body = ('{"reporting_entity_name":"X","version":"2.0.0","provider_references":['
            '{"provider_groups": [{"npi": ["1"], "tin": {"type": "ein", "value": "352528741", "business_name": "A"}}], "provider_group_id": 7, "network_name": ["Choice-Plus"]},'
            '{"provider_groups": [{"npi": ["2"], "tin": {"type": "ein", "value": "111111111", "business_name": "B"}}], "provider_group_id": 8, "network_name": ["Choice-Plus"]}],'
            '"in_network":[{"negotiation_arrangement": "ffs", "name": "MRI", "billing_code_type": "CPT", "billing_code_type_version": "2026", "billing_code": "70553", "description": "x",'
            ' "negotiated_rates": [{"provider_references": [7, 8], "negotiated_prices": [{"negotiated_type": "negotiated", "negotiated_rate": 812.5, "expiration_date": "9999-12-31", "service_code": ["22"], "billing_class": "institutional"}]}]},'
            '{"negotiation_arrangement": "ffs", "name": "other", "billing_code_type": "CPT", "billing_code_type_version": "2026", "billing_code": "12345", "description": "y", "negotiated_rates": [{"provider_references": [7], "negotiated_prices": [{"negotiated_type": "negotiated", "negotiated_rate": 1, "billing_class": "institutional"}]}]},'
            '{"negotiation_arrangement": "ffs", "name": "DRG", "billing_code_type": "MS-DRG", "billing_code_type_version": "42", "billing_code": "470", "description": "z", "negotiated_rates": [{"provider_groups": [{"npi": ["3"], "tin": {"type": "ein", "value": "352528741"}}], "negotiated_prices": [{"negotiated_type": "negotiated", "negotiated_rate": 30000, "billing_class": "institutional"}]}]}]}')
    tins = {"352528741": ["Example"]}
    for chunk in (37, 1 << 20):
        ref, items, seen = scan(io.BytesIO(body.encode()), tins, H.code_key, chunk=chunk)
        rows = rows_from(items, ref, set(tins))
        ok = [ref == {7: {"352528741"}}, seen == 3, len(items) == 2, sorted((r[0], r[3]) for r in rows) == [("CPT 70553", 812.5), ("MS-DRG 470", 30000)]]
        print("insurer rates selftest chunk", chunk, ":", sum(ok), "of", len(ok))
        if not all(ok): sys.exit(1)


def list_or_report(out):
    """Run stage A; on failure write what the directory answered, so the reason is in the repository and not only in the run log."""
    try: list_files(out)
    except BaseException as e:
        info = {"read_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "error": repr(e)[:500]}
        if hasattr(e, "code"): info["http_status"] = e.code
        if hasattr(e, "read"):
            try: info["body_start"] = e.read()[:400].decode("utf-8", "ignore")
            except Exception: pass
        for alt in (API.rstrip("/"), "https://transparency-in-coverage.uhc.com/"):
            try:
                r = get(alt, timeout=60); info.setdefault("tried", []).append({"url": alt, "status": r.status, "type": r.headers.get("content-type"), "start": r.read(600).decode("utf-8", "ignore")})
            except Exception as x: info.setdefault("tried", []).append({"url": alt, "error": repr(x)[:200]})
        json.dump(info, open(out.replace(".json", ".error.json"), "w"), indent=1); print(info)


def file_url(name):
    """The download address the directory itself gives for this file (stage A list)."""
    d = json.load(open(os.path.join(ROOT, "provenance", "insurer-rates", "uhc-files.json")))
    for r in d["insured_files_all"]:
        if r["name"] == name and r.get("url"): return r["url"]
    return API + "download/" + name[:10] + "/" + name


def sample(name, out, nbytes=400000):
    """Stage B0: the first bytes of one in-network file, decompressed, to see its layout before writing the reader."""
    url = file_url(name)
    with get(url, timeout=600) as resp:
        f = gzip.GzipFile(fileobj=resp) if name.endswith(".gz") else resp
        head = f.read(nbytes).decode("utf-8", "ignore")
        more = f.read(20_000_000).decode("utf-8", "ignore")
    keys = {k: (head + more).find('"%s"' % k) for k in ("provider_references", "in_network", "negotiated_rates", "provider_groups", "billing_code", "negotiation_arrangement")}
    open(out, "w").write(json.dumps({"file": name, "first_20mb_key_offsets": keys}, indent=1) + "\n\n" + head[:60000])
    print(keys)


if __name__ == "__main__":
    if "--sample" in sys.argv:
        try: sample(sys.argv[2], sys.argv[3])
        except BaseException as e:
            info = {"stage": "sample", "error": repr(e)[:500], "http_status": getattr(e, "code", None)}
            try: info["body_start"] = e.read()[:400].decode("utf-8", "ignore")
            except Exception: pass
            json.dump(info, open(os.path.join(ROOT, "provenance", "insurer-rates", "last-error.json"), "w"), indent=1); print(info)
        sys.exit()
    if "--list" in sys.argv: list_or_report(sys.argv[sys.argv.index("--list") + 1])
    elif "--extract" in sys.argv: extract(sys.argv[2], sys.argv[3])
    elif "--selftest" in sys.argv: selftest()
    else: print(__doc__)
