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


# location name -> (city, state) as each hospital publishes its address
LOCATION_CITY = {
    "Mount Sinai Brooklyn": ("Brooklyn", "NY"), "Mount Sinai Hospital": ("New York", "NY"), "Stanford Health Care": ("Palo Alto", "CA"),
    "Stanford Health Care Tri-Valley": ("Pleasanton", "CA"), "Oregon Health and Science University": ("Portland", "OR"),
    "UCHealth Yampa Valley Medical Center": ("Steamboat Springs", "CO"), "Intermountain Health Alta View Hospital": ("Sandy", "UT"),
    "Intermountain Health American Fork Hospital": ("American Fork", "UT"), "Banner University Medical Center Phoenix": ("Phoenix", "AZ"),
    "Banner University Medical Center Tucson": ("Tucson", "AZ"), "BAYLOR SCOTT & WHITE MEDICAL CENTER - AUSTIN": ("Austin", "TX"),
    "University of Texas MD Anderson Cancer Center": ("Houston", "TX"), "UPMC Altoona": ("Altoona", "PA"), "UPMC Bedford": ("Everett", "PA"),
    "UNIVERSITY OF MICHIGAN HEALTH": ("Ann Arbor", "MI"), "Vanderbilt University Medical Center": ("Nashville", "TN"),
    "Vanderbilt Wilson County Hospital": ("Lebanon", "TN"), "Emory Decatur Hospital": ("Decatur", "GA"), "Emory Hillandale Hospital": ("Lithonia", "GA"),
    "Cedars-Sinai Medical Center": ("Los Angeles", "CA"), "Cedars-Sinai Marina Hospital": ("Marina Del Rey", "CA"),
    "Sanford Clear Lake Medical Center": ("Clear Lake", "SD"), "Corewell Health Big Rapids": ("Big Rapids", "MI"), "Corewell Health Gerber": ("Fremont", "MI"),
    "Advocate Christ Medical Center": ("Oak Lawn", "IL"), "Advocate Childrens Hospital - Oak Lawn": ("Oak Lawn", "IL"),
    "CHRISTUS Coushatta Health Care Center": ("Coushatta", "LA"), "CHRISTUS Health - West Beaumont": ("Beaumont", "TX"),
    "OSF Sacred Heart Medical Center – Urbana": ("Urbana", "IL"), "OSF Holy Family Medical Center": ("Monmouth", "IL"),
}
STOP = {"hospital", "medical", "center", "centre", "health", "healthcare", "care", "university", "county", "valley", "memorial", "regional",
        "community", "system", "campus", "the", "and"}
NPPES = "https://npiregistry.cms.hhs.gov/api/?"


def nppes(**q):
    q = dict(version="2.1", limit=200, **q)
    return json.loads(get(NPPES + urllib.parse.urlencode(q), timeout=60).read()).get("results") or []


def distinctive(name):
    return {w for w in re.findall(r"[a-z]+", name.lower()) if len(w) >= 4 and w not in STOP}


def hospital_npis(out):
    """Stage N: organisation NPIs of each location from NPPES (Addendum 2)."""
    doc = {"id": "frc:insurer-rates:hospital-npis", "read_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "source": NPPES, "locations": []}
    for loc, (city, st) in LOCATION_CITY.items():
        words = distinctive(loc); kept, dropped = [], []
        try: res = nppes(enumeration_type="NPI-2", taxonomy_description="General Acute Care Hospital", city=city, state=st)
        except Exception as e: doc["locations"].append({"location": loc, "error": repr(e)[:200]}); continue
        for r in res:
            names = [r.get("basic", {}).get("organization_name", "")] + [o.get("organization_name", "") for o in r.get("other_names") or []]
            rec = {"npi": str(r["number"]), "name": names[0], "other_names": names[1:], "taxonomies": [t.get("code") for t in r.get("taxonomies") or []]}
            (kept if any(words & distinctive(n) for n in names) else dropped).append(rec)
        doc["locations"].append({"location": loc, "city": city, "state": st, "distinctive_words": sorted(words), "kept": kept, "dropped": dropped})
        time.sleep(0.3)
    json.dump(doc, open(out, "w"), indent=1)
    print(sum(len(l.get("kept", [])) for l in doc["locations"]), "NPIs kept for", sum(1 for l in doc["locations"] if l.get("kept")), "locations")


GROUP = re.compile(rb'\{"provider_groups"\s*:\s*\[.*?\]\s*,\s*"provider_group_id"\s*:\s*(\d+)', re.S)


def scan2(stream, tins, npis, code_key, chunk=1 << 24):
    """Like scan(), but each provider reference object is parsed when it names a hospital EIN or NPI, so the matching NPIs,
    TIN and business name are kept."""
    want = [t.encode() for t in tins] + [n.encode() for n in npis]
    refs = {}; buf = b""; in_net = False; items = []; seen = 0; dec = json.JSONDecoder()
    rx = re.compile(b"|".join(re.escape(w) for w in want)) if want else None
    while True:
        data = stream.read(chunk); eof = not data; buf += data
        if not in_net:
            k = buf.find(b'"in_network"')
            part = buf if k < 0 else buf[:k]
            pos = 0
            while True:
                i = part.find(b'{"provider_groups"', pos)
                if i < 0: break
                m = REF_ID.search(part, i)
                if m is None: break
                # end of this reference object: the closing brace after its network_name list
                if part.find(b'"network_name"', m.end(), m.end() + 40) >= 0:
                    b = part.find(b"]", m.end())
                    if b < 0: break
                    j = part.find(b"}", b)
                else: j = part.find(b"}", m.end())
                if j < 0: break
                seg = part[i:j + 1]
                if rx.search(seg):
                    try:
                        obj = json.loads(seg)
                        refs[int(obj["provider_group_id"])] = obj["provider_groups"]
                    except ValueError: pass
                pos = j + 1
            if k >= 0: in_net = True; buf = buf[k:]
            else: buf = buf[pos:]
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
        if len(buf) > 1_500_000_000:
            raise RuntimeError("an in_network item longer than 1.5 GB or no item marker; seen=%d; head=%r" % (seen, buf[:1500]))
        if eof: break
    return refs, items, seen


def rows_from2(items, refs, tin_loc, npi_loc):
    """One row per negotiated price and matched location; 'via' says whether the match was by the location's NPI or its EIN."""
    out = []
    def matches(groups):
        hits = {}
        for g in groups:
            tin = str((g.get("tin") or {}).get("value", "")); bn = (g.get("tin") or {}).get("business_name", "")
            gn = [str(n) for n in g.get("npi") or []]
            for n in gn:
                for loc in npi_loc.get(n, []): hits.setdefault((loc, "npi"), set()).add((n, tin, bn))
            for loc in tin_loc.get(tin, []): hits.setdefault((loc, "ein"), set()).add((",".join(gn[:5]) + ("..." if len(gn) > 5 else ""), tin, bn))
        return hits
    for key, it in items:
        for nr in it.get("negotiated_rates") or []:
            groups = []
            for rid in nr.get("provider_references") or []: groups += refs.get(int(rid), [])
            groups += nr.get("provider_groups") or []
            hits = matches(groups)
            if not hits: continue
            for pr in nr.get("negotiated_prices") or []:
                for (loc, via), who in sorted(hits.items()):
                    w = sorted(who)[0]
                    out.append([key, loc, via, pr.get("negotiated_type"), pr.get("negotiated_rate"), pr.get("billing_class"), ",".join(pr.get("service_code") or []),
                                ",".join(pr.get("billing_code_modifier") or []), pr.get("expiration_date"), w[0], w[1], w[2], len(who)])
    return out


def extract2(name, outdir, out_name="uhc-choice-plus-npi.json", reuse_npis=False):
    import hospital_rates as H
    os.makedirs(outdir, exist_ok=True); t0 = time.time()
    npdoc = os.path.join(ROOT, "provenance", "insurer-rates", "hospital-npis.json")
    if not (reuse_npis and os.path.exists(npdoc)): hospital_npis(npdoc)
    nd = json.load(open(npdoc))
    npi_loc = {}
    for l in nd["locations"]:
        for r in l.get("kept", []): npi_loc.setdefault(r["npi"], []).append(l["location"])
    tin_loc = {t: locs for t, locs in hospital_tins().items()}
    with get(file_url(name), timeout=900) as resp:
        f = gzip.GzipFile(fileobj=resp) if name.endswith(".gz") else resp
        refs, items, seen = scan2(f, set(tin_loc), set(npi_loc), H.code_key)
    rows = rows_from2(items, refs, tin_loc, npi_loc)
    # who the institutional rows' NPIs are (Addendum 2): name, taxonomy, city from NPPES
    inst_npis = sorted({n for r in rows if r[5] == "institutional" for n in r[9].replace("...", "").split(",") if n})[:400]
    who = {}
    for n in inst_npis:
        try:
            res = nppes(number=n)
            if res:
                r = res[0]; a = [x for x in r.get("addresses") or [] if x.get("address_purpose") == "LOCATION"] or r.get("addresses") or [{}]
                who[n] = {"name": r.get("basic", {}).get("organization_name") or r.get("basic", {}).get("last_name"), "taxonomy": [t.get("desc") for t in r.get("taxonomies") or [] if t.get("primary")],
                          "city": a[0].get("city"), "state": a[0].get("state")}
        except Exception as e: who[n] = {"error": repr(e)[:100]}
        time.sleep(0.2)
    doc = {"id": "frc:insurer-rates:uhc-choice-plus-npi", "definition": "provenance/insurer-rates/DEFINITION.md + ADDENDUM-1 + ADDENDUM-2", "file": name,
           "read_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seconds": round(time.time() - t0), "in_network_items_seen": seen,
           "items_for_listed_codes": len(items), "references_kept": len(refs),
           "row_fields": ["code", "location", "via", "negotiated_type", "negotiated_rate", "billing_class", "service_codes", "modifiers", "expiration_date",
                          "npi_or_npis", "tin", "business_name", "groups_matched"], "rows": rows, "institutional_npis": who}
    json.dump(doc, open(os.path.join(outdir, out_name), "w"), separators=(",", ":"))
    print(seen, "items;", len(refs), "references;", len(rows), "rows;", sum(1 for r in rows if r[5] == "institutional"), "institutional;", doc["seconds"], "s")


def selftest2():
    import hospital_rates as H, io
    body = ('{"provider_references":[{"provider_groups": [{"npi": ["1999999999"], "tin": {"type": "ein", "value": "222222222", "business_name": "HOSP"}}], "provider_group_id": 3, "network_name": ["Choice-Plus"]},'
            '{"provider_groups": [{"npi": ["1888888888", "1777777777"], "tin": {"type": "ein", "value": "131624096", "business_name": "SINAI DOCS"}}], "provider_group_id": 4, "network_name": ["Choice-Plus"]},'
            '{"provider_groups": [{"npi": ["1000000000"], "tin": {"type": "ein", "value": "333333333", "business_name": "OTHER"}}], "provider_group_id": 5, "network_name": ["Choice-Plus"]}],'
            '"in_network":[{"negotiation_arrangement": "ffs", "name": "c", "billing_code_type": "CPT", "billing_code_type_version": "2026", "billing_code": "45378", "description": "x",'
            ' "negotiated_rates": [{"provider_references": [3, 4, 5], "negotiated_prices": [{"negotiated_type": "negotiated", "negotiated_rate": 1532, "billing_class": "institutional"}]}]}]}')
    for chunk in (29, 1 << 20):
        refs, items, seen = scan2(io.BytesIO(body.encode()), {"131624096"}, {"1999999999"}, H.code_key, chunk=chunk)
        rows = rows_from2(items, refs, {"131624096": ["Mount Sinai Hospital"]}, {"1999999999": ["Mount Sinai Hospital"]})
        ok = [set(refs) == {3, 4}, len(rows) == 2, {(r[2], r[10]) for r in rows} == {("npi", "222222222"), ("ein", "131624096")},
              [r for r in rows if r[2] == "ein"][0][9] == "1777777777,1888888888" or [r for r in rows if r[2] == "ein"][0][9] == "1888888888,1777777777"]
        print("insurer rates npi selftest chunk", chunk, ":", sum(ok), "of", len(ok))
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
    elif "--extract2" in sys.argv: extract2(sys.argv[2], sys.argv[3])
    elif "--extract2-file" in sys.argv:
        try: extract2(sys.argv[2], sys.argv[3], out_name=sys.argv[4], reuse_npis=True)
        except BaseException as e:
            import traceback
            info = {"stage": "extract2-file", "file": sys.argv[2], "error": repr(e)[:3000], "trace": traceback.format_exc()[-3000:]}
            json.dump(info, open(os.path.join(ROOT, "provenance", "insurer-rates", "last-error-" + sys.argv[4]), "w"), indent=1); print(info)
    elif "--npis" in sys.argv: hospital_npis(sys.argv[2])
    elif "--selftest" in sys.argv: selftest(); selftest2()
    else: print(__doc__)
