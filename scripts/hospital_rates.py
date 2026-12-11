#!/usr/bin/env python3
"""Posted hospital rates (45 CFR 180.50) for a fixed list of common services. Definition: provenance/hospital-rates/DEFINITION.md

For each health-system website in hospital_probe.DOMAINS: read /cms-hpt.txt, take the first two locations, download each file
(at most 450 MB), and keep every payer-specific negotiated charge for the codes in CODES, as posted. One compact JSON per location
under data/hospital-rates/, plus index.json. Nothing is computed from the rates.

    python3 scripts/hospital_rates.py data/hospital-rates           build
    The build also re-reads every CSV file with separate code (verify_file) for percentile consistency; those results are written
    without hospital names or file locations, in shuffled order, to provenance/hospital-rates/consistency-anonymous.json.
    python3 scripts/hospital_rates.py --selftest
"""
import csv, hashlib, io, json, os, re, sys, tempfile, time, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hospital_probe as P
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# code -> plain label (FRC wording, not the code set's descriptor)
CODES = {
    "CPT": {
        "99202": "Office visit, new patient, short", "99203": "Office visit, new patient, low complexity", "99204": "Office visit, new patient, moderate complexity",
        "99205": "Office visit, new patient, high complexity", "99212": "Office visit, returning patient, short", "99213": "Office visit, returning patient, low complexity",
        "99214": "Office visit, returning patient, moderate complexity", "99215": "Office visit, returning patient, high complexity",
        "99281": "Emergency room visit, level 1", "99282": "Emergency room visit, level 2", "99283": "Emergency room visit, level 3",
        "99284": "Emergency room visit, level 4", "99285": "Emergency room visit, level 5",
        "99385": "Preventive checkup, new patient, 18-39", "99386": "Preventive checkup, new patient, 40-64", "99395": "Preventive checkup, returning patient, 18-39",
        "99396": "Preventive checkup, returning patient, 40-64",
        "90791": "Psychiatric diagnostic evaluation", "90832": "Psychotherapy, 30 minutes", "90834": "Psychotherapy, 45 minutes", "90837": "Psychotherapy, 60 minutes",
        "97110": "Physical therapy, therapeutic exercise", "97140": "Physical therapy, manual therapy", "97161": "Physical therapy evaluation, low complexity",
        "97162": "Physical therapy evaluation, moderate complexity",
        "36415": "Blood draw", "80048": "Basic metabolic panel", "80053": "Comprehensive metabolic panel", "80061": "Lipid panel", "81001": "Urinalysis",
        "83036": "Hemoglobin A1c", "84443": "Thyroid stimulating hormone (TSH)", "85025": "Complete blood count (CBC) with differential", "87086": "Urine culture",
        "84153": "Prostate specific antigen (PSA)", "82306": "Vitamin D",
        "70450": "CT head without contrast", "70551": "MRI brain without contrast", "70553": "MRI brain with and without contrast",
        "71045": "Chest X-ray, one view", "71046": "Chest X-ray, two views", "71250": "CT chest without contrast", "72141": "MRI neck spine without contrast",
        "72148": "MRI lower back without contrast", "72110": "X-ray lower back", "73721": "MRI knee or other leg joint without contrast",
        "74176": "CT abdomen and pelvis without contrast", "74177": "CT abdomen and pelvis with contrast", "76700": "Ultrasound, abdomen",
        "76805": "Ultrasound, pregnancy", "76830": "Ultrasound, transvaginal", "77067": "Screening mammogram, both breasts", "93000": "Electrocardiogram (ECG)",
        "93306": "Echocardiogram",
        "45378": "Colonoscopy, diagnostic", "45380": "Colonoscopy with biopsy", "45385": "Colonoscopy with polyp removal", "43239": "Upper endoscopy with biopsy",
        "29881": "Knee arthroscopy with meniscus surgery", "47562": "Gallbladder removal, laparoscopic", "49505": "Inguinal hernia repair",
        "66984": "Cataract surgery with lens implant", "64483": "Spinal nerve block injection, lower back", "62323": "Epidural injection, lower back",
        "19083": "Breast biopsy, ultrasound guided", "58558": "Hysteroscopy with biopsy", "55700": "Prostate biopsy", "20610": "Joint injection or drainage, large joint",
        "59400": "Vaginal delivery with routine care", "59409": "Vaginal delivery only", "59510": "Cesarean delivery with routine care", "59514": "Cesarean delivery only",
    },
    "MS-DRG": {
        "470": "Hip or knee replacement without major complications", "469": "Hip or knee replacement with major complications", "871": "Sepsis with major complications",
        "291": "Heart failure with major complications", "392": "Digestive disorders without major complications", "194": "Pneumonia with complications",
        "177": "Respiratory infections with major complications", "190": "COPD with major complications", "247": "Coronary stent without major complications",
        "807": "Vaginal delivery without complications", "788": "Cesarean delivery without complications", "743": "Uterine procedures without major complications",
        "460": "Spinal fusion without major complications", "853": "Infection with procedure and major complications", "690": "Kidney or urinary infection without major complications",
    },
}
HCPCS_AS_CPT = True  # some files label CPT codes as HCPCS (Level I is part of HCPCS); both are matched against the CPT list


def code_key(code, ctype):
    c = (code or "").strip().upper(); t = (ctype or "").strip().upper().replace("_", "-")
    if t in ("CPT", "HCPCS") and c in CODES["CPT"]: return "CPT " + c
    if t in ("MS-DRG", "MSDRG", "DRG"):
        c = c.lstrip("0") or "0"
        if c in CODES["MS-DRG"]: return "MS-DRG " + c
    return None


def setting_of(s):
    s = (s or "").strip().lower()
    return "inpatient" if s.startswith("in") else "outpatient" if s.startswith("out") else "both" if s else ""


class Out:
    """Interns payer, plan, description and methodology strings; rows are short lists."""
    def __init__(self):
        self.strings, self.ix, self.rows, self.charges = [], {}, [], {}

    def s(self, v):
        v = (v or "").strip()
        if v not in self.ix: self.ix[v] = len(self.strings); self.strings.append(v)
        return self.ix[v]

    def add(self, key, desc, setting, mods, payer, plan, dollar, pct, algo, meth, gross, cash):
        st = setting_of(setting)
        self.charges.setdefault(f"{key}|{st}|{(mods or '').strip()}", [self.s(desc), P.num(gross), P.num(cash)])
        if not (payer or plan): return
        d = P.num(dollar); p = P.num(pct); a = 1 if (algo or "").strip() else 0
        if d is None and p is None and not a: return
        self.rows.append([key, st, (mods or "").strip(), self.s(payer), self.s(plan), d, p, a, self.s(meth), self.s(desc)])


def csv_rows(fh, o):
    rd = csv.reader(fh); meta = []; head = None
    for r in rd:
        low = [c.strip().lower() for c in r]
        if "description" in low: head = low; raw = [c.strip() for c in r]; break
        meta.append(r)
        if len(meta) > 5: break
    if not head: raise ValueError("no header row with 'description'")
    info = {}
    if len(meta) >= 2:
        m = dict(zip([c.strip().lower() for c in meta[0]], meta[1])); info = {"last_updated_on": m.get("last_updated_on"), "version": m.get("version")}
    col = {h: i for i, h in enumerate(head)}
    codes = [(i, col.get(h + "|type")) for i, h in enumerate(head) if re.fullmatch(r"code\|\d+", h)]
    g = lambda r, name: r[col[name]] if name in col and col[name] < len(r) else ""
    tall = "payer_name" in col
    # wide layout: one column group per payer and plan; names keep the header's own capitalisation for display, lookups use the lowered header
    groups = [(tuple(h.split("|")[1:3]), tuple(raw[i].split("|")[1:3])) for i, h in enumerate(head)
              if not tall and h.startswith("standard_charge|") and h.endswith("|negotiated_dollar") and h.count("|") == 3]
    info["layout"] = "csv tall" if tall else "csv wide"; info["payer_plan_columns"] = len(groups)
    for r in rd:
        keys = [code_key(r[i], r[t] if t is not None and t < len(r) else "") for i, t in codes if i < len(r)]
        keys = [k for k in keys if k]
        if not keys: continue
        base = dict(desc=g(r, "description"), setting=g(r, "setting"), mods=g(r, "modifiers"), gross=g(r, "standard_charge|gross"), cash=g(r, "standard_charge|discounted_cash"))
        for k in dict.fromkeys(keys):
            if tall:
                o.add(k, base["desc"], base["setting"], base["mods"], g(r, "payer_name"), g(r, "plan_name"), g(r, "standard_charge|negotiated_dollar"),
                      g(r, "standard_charge|negotiated_percentage"), g(r, "standard_charge|negotiated_algorithm"), g(r, "standard_charge|methodology"), base["gross"], base["cash"])
            else:
                o.add(k, base["desc"], base["setting"], base["mods"], None, None, None, None, None, None, base["gross"], base["cash"])
                for (pay, plan), (pay_shown, plan_shown) in groups:
                    pre = f"standard_charge|{pay}|{plan}|"
                    o.add(k, base["desc"], base["setting"], base["mods"], pay_shown, plan_shown, g(r, pre + "negotiated_dollar"), g(r, pre + "negotiated_percentage"),
                          g(r, pre + "negotiated_algorithm"), g(r, pre + "methodology"), base["gross"], base["cash"])
    return info


def json_rows(path, opener, o):
    import ijson
    with opener() as f: head = f.read(20000).decode("utf-8", "ignore") if hasattr(f, "read") else ""
    m = lambda k: (re.search(r'"%s"\s*:\s*"([^"]*)"' % k, head) or [None, None])[1]
    info = {"layout": "json", "last_updated_on": m("last_updated_on"), "version": m("version")}
    with opener() as f:
        for item in ijson.items(f, "standard_charge_information.item"):
            keys = [code_key(c.get("code"), c.get("type")) for c in item.get("code_information") or []]
            keys = [k for k in dict.fromkeys(keys) if k]
            if not keys: continue
            for sc in item.get("standard_charges") or []:
                mods = sc.get("modifier_code") or sc.get("modifiers") or ""
                mods = "|".join(mods) if isinstance(mods, list) else str(mods)
                for k in keys:
                    o.add(k, item.get("description"), sc.get("setting"), mods, None, None, None, None, None, None, sc.get("gross_charge"), sc.get("discounted_cash"))
                    for p in sc.get("payers_information") or []:
                        o.add(k, item.get("description"), sc.get("setting"), mods, p.get("payer_name"), p.get("plan_name"), p.get("standard_charge_dollar"),
                              p.get("standard_charge_percentage"), p.get("standard_charge_algorithm"), p.get("methodology"), sc.get("gross_charge"), sc.get("discounted_cash"))
    return info


def read(path, o):
    with open(path, "rb") as f: head = f.read(4)
    if head[:2] == b"PK":
        z = zipfile.ZipFile(path); name = max(z.namelist(), key=lambda n: z.getinfo(n).file_size)
        if name.lower().endswith(".json"): return json_rows(path, lambda: z.open(name), o)
        with z.open(name) as raw: return csv_rows(io.TextIOWrapper(raw, encoding="utf-8-sig", errors="ignore", newline=""), o)
    with open(path, "rb") as f: first = f.read(2048).lstrip(b"\xef\xbb\xbf").lstrip()
    if first[:1] in (b"{", b"["): return json_rows(path, lambda: open(path, "rb"), o)
    with open(path, encoding="utf-8-sig", errors="ignore", newline="") as f: return csv_rows(f, o)


def slug(s): return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:70]


def pack(o, meta):
    rows = sorted(o.rows, key=lambda r: (r[0], r[1], o.strings[r[3]].lower(), o.strings[r[4]].lower()))
    return dict(meta, strings=o.strings, charges=o.charges,
                row_fields=["code", "setting", "modifiers", "payer", "plan", "negotiated_dollar", "negotiated_percentage", "algorithm_posted", "methodology", "description"], rows=rows)


def build(outdir):
    os.makedirs(outdir, exist_ok=True)
    tmp = os.path.join(tempfile.mkdtemp(), "mrf"); index = {"id": "frc:hospital-rates:common-services", "definition": "provenance/hospital-rates/DEFINITION.md",
        "run_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "codes": CODES, "locations": [], "not_read": []}
    seen = {}; anon = []
    for dom in P.DOMAINS:
        blocks, hpt, errs = [], None, []
        for base in (f"https://www.{dom}", f"https://{dom}"):
            try:
                b = P.parse_hpt(P.get(base + "/cms-hpt.txt"))
                if b: blocks, hpt = b[:P.MAX_FILES], base + "/cms-hpt.txt"; break
            except Exception as e: errs.append(str(e)[:120])
        if not blocks: index["not_read"].append({"website": dom, "reason": "no cms-hpt.txt with a file listed: " + "; ".join(errs)}); continue
        for b in blocks:
            url = b["mrf-url"]; loc = b.get("location-name") or dom
            if url in seen: seen[url]["also_listed_as"].append(loc); continue
            try:
                size = P.get(url, to=tmp, limit=P.MAX_BYTES); o = Out(); info = read(tmp, o)
            except Exception as e:
                index["not_read"].append({"website": dom, "location": loc, "file": url, "reason": str(e)[:160]}); print(dom, loc, "not read:", str(e)[:100], flush=True); continue
            name = slug(loc) + ".json"
            doc = pack(o, {"location": loc, "website": dom, "cms_hpt": hpt, "source_page": b.get("source-page-url"), "file": url, "file_bytes": size,
                           "file_sha256": hashlib.sha256(open(tmp, "rb").read()).hexdigest(), **info, "read_at": index["run_at"]})
            json.dump(doc, open(os.path.join(outdir, name), "w"), separators=(",", ":"), ensure_ascii=False)
            entry = {"location": loc, "website": dom, "path": "data/hospital-rates/" + name, "file": url, "last_updated_on": info.get("last_updated_on"),
                     "rows": len(doc["rows"]), "dollar_rows": sum(1 for r in doc["rows"] if r[5] is not None), "codes_found": len({r[0] for r in doc["rows"]}), "also_listed_as": []}
            try:
                v = verify_file(tmp)
                if v is not None: anon.append(v)
            except Exception as e: anon.append({"error": str(e)[:100]})
            seen[url] = entry; index["locations"].append(entry); print(dom, loc, entry["rows"], entry["codes_found"], flush=True)
    json.dump(index, open(os.path.join(outdir, "index.json"), "w"), indent=1, ensure_ascii=False)
    import random; random.shuffle(anon)
    json.dump({"id": "frc:hospital-rates:percentile-consistency", "note": "one entry per CSV file read, shuffled; no hospital name, file location or hash",
               "run_at": index["run_at"], "files": anon}, open(os.path.join(ROOT, "provenance", "hospital-rates", "consistency-anonymous.json"), "w"), indent=1)


def verify_file(path):
    """Separate read of percentile consistency: raw header names and raw cells for median/10th/90th columns. CSV files only."""
    z = zipfile.ZipFile(path) if open(path, "rb").read(2) == b"PK" else None
    if z:
        name = max(z.namelist(), key=lambda n: z.getinfo(n).file_size)
        if name.lower().endswith(".json"): return None
        fh = io.TextIOWrapper(z.open(name), encoding="utf-8-sig", errors="ignore", newline="")
    else:
        if open(path, "rb").read(2048).lstrip(b"\xef\xbb\xbf").lstrip()[:1] in (b"{", b"["): return None
        fh = open(path, encoding="utf-8-sig", errors="ignore", newline="")
    rd = csv.reader(fh); raw_head = None
    for r in rd:
        if "description" in [c.strip().lower() for c in r]: raw_head = r; break
    if raw_head is None: return None
    low = [c.strip().lower() for c in raw_head]
    trip = []
    for i, h in enumerate(low):
        if h.startswith("median_amount"):
            suf = h[len("median_amount"):]
            j = low.index("90th_percentile" + suf) if "90th_percentile" + suf in low else None
            k = low.index("10th_percentile" + suf) if "10th_percentile" + suf in low else None
            if j is not None: trip.append((i, k, j))
    rows = cells = bad = 0; ex = []; codecols = [i for i, h in enumerate(low) if re.fullmatch(r"code\|\d+(\|type)?", h)]
    for r in rd:
        rows += 1
        for i, k, j in trip:
            m, p90 = P.num(r[i]) if i < len(r) else None, P.num(r[j]) if j < len(r) else None
            if m is None or p90 is None: continue
            cells += 1
            if m > p90 + 0.005:
                bad += 1
                if len(ex) < 3: ex.append({"line_after_header": rows, "description": r[low.index("description")][:80], "codes": {raw_head[c]: r[c] for c in codecols if c < len(r) and r[c]},
                                           "columns": {raw_head[x]: r[x] for x in (k, i, j) if x is not None}})
    return {"rows": rows, "median_and_p90_pairs": cells, "median_above_p90": bad, "examples": ex}


def selftest():
    tall = ("hospital_name,last_updated_on,version\nEx,2026-03-31,3.0.0\n"
            "description,code|1,code|1|type,code|2,code|2|type,modifiers,setting,standard_charge|gross,standard_charge|discounted_cash,payer_name,plan_name,standard_charge|negotiated_dollar,standard_charge|negotiated_percentage,standard_charge|negotiated_algorithm,standard_charge|methodology\n"
            "MRI brain w/wo,1234,CDM,70553,CPT,,outpatient,5000,2500,Aetna,PPO,1200,,,fee schedule\n"
            "MRI brain w/wo,1234,CDM,70553,CPT,,outpatient,5000,2500,Cigna,OAP,,60,,percent of total billed charges\n"
            "Something else,9,CDM,12345,CPT,,outpatient,10,5,Aetna,PPO,7,,,fee schedule\n"
            "Knee replacement,0470,MS-DRG,,,,inpatient,90000,,Aetna,PPO,31000.50,,,case rate\n")
    wide = ("hospital_name,last_updated_on,version\nEx,2026-01-01,3.0.0\n"
            "description,code|1,code|1|type,setting,modifiers,standard_charge|gross,standard_charge|discounted_cash,standard_charge|Aetna|PPO|negotiated_dollar,standard_charge|Aetna|PPO|negotiated_percentage,standard_charge|Aetna|PPO|negotiated_algorithm,standard_charge|Aetna|PPO|methodology,median_amount|Aetna|PPO,90th_percentile|Aetna|PPO\n"
            "Visit,99213,HCPCS,outpatient,,300,150,110.25,,,fee schedule,500,400\n")
    js = json.dumps({"hospital_name": "Ex", "last_updated_on": "2026-02-01", "version": "3.0.0", "standard_charge_information": [
        {"description": "Colonoscopy", "code_information": [{"code": "45378", "type": "CPT"}], "standard_charges": [{"setting": "outpatient", "gross_charge": 4000, "discounted_cash": 2000,
         "payers_information": [{"payer_name": "UHC", "plan_name": "Choice", "standard_charge_dollar": 950, "methodology": "fee schedule"},
                                {"payer_name": "BCBS", "plan_name": "HMO", "standard_charge_algorithm": "120% of Medicare", "methodology": "other"}]}]}]})
    d = tempfile.mkdtemp(); res = {}
    for name, body in (("t.csv", tall), ("w.csv", wide), ("j.json", js)):
        p = os.path.join(d, name); open(p, "w").write(body); o = Out(); info = read(p, o); res[name] = (info, pack(o, {}))
    (ti, t), (wi, w), (ji, j) = res["t.csv"], res["w.csv"], res["j.json"]
    S = lambda doc, i: doc["strings"][i]
    ch = [ti["layout"] == "csv tall" and ti["last_updated_on"] == "2026-03-31",
          len(t["rows"]) == 3 and {r[0] for r in t["rows"]} == {"CPT 70553", "MS-DRG 470"},
          [r for r in t["rows"] if S(t, r[3]) == "Cigna"][0][5:8] == [None, 60.0, 0],
          [r for r in t["rows"] if r[0] == "MS-DRG 470"][0][5] == 31000.5 and [r for r in t["rows"] if r[0] == "MS-DRG 470"][0][1] == "inpatient",
          t["charges"]["CPT 70553|outpatient|"][1:] == [5000.0, 2500.0],
          wi["layout"] == "csv wide" and len(w["rows"]) == 1 and w["rows"][0][0] == "CPT 99213" and w["rows"][0][5] == 110.25 and S(w, w["rows"][0][3]) == "Aetna",
          ji["last_updated_on"] == "2026-02-01" and len(j["rows"]) == 2 and [r for r in j["rows"] if S(j, r[3]) == "BCBS"][0][7] == 1,
          code_key("0470", "MS-DRG") == "MS-DRG 470" and code_key("470", "APR-DRG") is None and code_key("99213", "hcpcs") == "CPT 99213"]
    # the separate verify reader on the wide sample: one median above the 90th
    v = verify_file(os.path.join(d, "w.csv")); ch.append(verify_file(os.path.join(d, "j.json")) is None and (v["median_above_p90"] == 1 and v["examples"][0]["columns"]["median_amount|Aetna|PPO"] == "500"))
    print("hospital rates selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    else: build(sys.argv[1])
