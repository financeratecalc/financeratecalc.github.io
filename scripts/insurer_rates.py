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


def extract(name, outdir):
    """Stream one in-network file. Keeps negotiated rates for CODES whose provider group TIN is one of the hospitals' TINs."""
    import ijson
    import hospital_rates as H
    codes = {("CPT", c) for c in H.CODES["CPT"]} | {("HCPCS", c) for c in H.CODES["CPT"]} | {("MS-DRG", c) for c in H.CODES["MS-DRG"]}
    tins = hospital_tins()
    url = API + "download?" + urllib.parse.urlencode({"fd": name[:10], "fn": name})
    t0 = time.time(); refs_wanted = {}; kept = []; inline = 0; seen_items = 0
    with get(url, timeout=600) as resp:
        f = gzip.GzipFile(fileobj=resp) if name.endswith(".gz") else resp
        for prefix, event, value in ijson.parse(f):
            pass  # placeholder replaced below
    raise SystemExit("stage B is written after stage A shows the file layout")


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
    else: print(__doc__)
