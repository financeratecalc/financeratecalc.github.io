#!/usr/bin/env python3
"""Probe: hospital price transparency files (45 CFR 180.50), 2026 allowed-amount percentiles.

Exploratory, not a published figure. For each domain in DOMAINS it reads /cms-hpt.txt (the file CMS requires at the root of
a hospital's website, naming its machine-readable files), downloads up to MAX_FILES files no larger than MAX_BYTES, and
reports for each file: format and version, the columns or keys that carry the median, 10th and 90th percentile allowed
amounts and their count, how many rows carry them, and internal consistency of those figures:
  p10 > median, median > p90, a percentile below 0, a count of zero beside dollar figures.
It also keeps, for a handful of common service codes, the percentiles by payer, to see whether a patient-facing position is
possible. No hospital is named in anything published from this probe.

    python3 scripts/hospital_probe.py provenance/hospital-probe/report.json        --selftest
"""
import csv, io, json, os, re, sys, tempfile, time, urllib.request, zipfile
from collections import Counter, defaultdict
UA = "Mozilla/5.0 (compatible; FinanceRateCalc research; +https://financeratecalc.com)"
MAX_FILES = 2; MAX_BYTES = 450_000_000; MAX_ROWS = 6_000_000
CODES = {"70553", "73721", "45378", "99213", "99285", "59400", "59510", "470", "80053", "36415", "71046", "29881"}
DOMAINS = ["mayoclinic.org", "clevelandclinic.org", "hopkinsmedicine.org", "mountsinai.org", "nyulangone.org", "massgeneralbrigham.org", "uclahealth.org", "ucsfhealth.org",
           "stanfordhealthcare.org", "northwell.edu", "adventhealth.com", "atriumhealth.org", "ohsu.edu", "uchealth.org", "intermountainhealthcare.org", "bannerhealth.com",
           "bswhealth.com", "houstonmethodist.org", "mdanderson.org", "upmc.com", "pennmedicine.org", "nm.org", "rush.edu", "uofmhealth.org", "vumc.org", "emoryhealthcare.org",
           "dukehealth.org", "unchealthcare.org", "sutterhealth.org", "cedars-sinai.org", "nebraskamed.com", "ochsner.org", "sanfordhealth.org", "corewellhealth.org",
           "advocatehealth.com", "christushealth.org", "uihc.org", "utswmed.org", "childrensnational.org", "osfhealthcare.org"]


def num(x):
    if x is None: return None
    s = str(x).strip().replace(",", "").replace("$", "")
    try: return float(s)
    except ValueError: return None


def parse_hpt(text):
    out, cur = [], {}
    for line in text.splitlines():
        if not line.strip():
            if cur: out.append(cur); cur = {}
            continue
        if ":" in line:
            k, v = line.split(":", 1); cur[k.strip().lower()] = v.strip()
    if cur: out.append(cur)
    return [b for b in out if b.get("mrf-url")]


class Tally:
    def __init__(self):
        self.rows = 0; self.with_median = 0; self.issues = Counter(); self.examples = defaultdict(list); self.sample = []; self.count_values = Counter()

    def add(self, code, desc, payer, p10, med, p90, cnt):
        self.rows += 1
        if med is None and p10 is None and p90 is None: return
        self.with_median += 1
        c = num(cnt); self.count_values["text" if c is None and cnt not in (None, "") else ("blank" if c is None else ("0" if c == 0 else "number"))] += 1
        def flag(k):
            self.issues[k] += 1
            if len(self.examples[k]) < 5: self.examples[k].append({"code": code, "payer": payer, "p10": p10, "median": med, "p90": p90, "count": cnt})
        if p10 is not None and med is not None and p10 > med + 0.005: flag("p10_above_median")
        if med is not None and p90 is not None and med > p90 + 0.005: flag("median_above_p90")
        if any(v is not None and v < 0 for v in (p10, med, p90)): flag("negative")
        if c == 0: flag("count_zero_with_amounts")
        if str(code) in CODES and len(self.sample) < 400: self.sample.append({"code": code, "description": (desc or "")[:60], "payer": payer, "p10": p10, "median": med, "p90": p90, "count": cnt})

    def report(self):
        return {"rows_read": self.rows, "rows_with_percentiles": self.with_median, "issues": dict(self.issues), "issue_examples": dict(self.examples), "count_field": dict(self.count_values), "sample_codes": self.sample}


def read_csv(fh, t):
    rd = csv.reader(fh); head = None; meta = []
    for r in rd:
        low = [c.strip().lower() for c in r]
        if "description" in low: head = low; break
        meta.append(r)
        if len(meta) > 5: break
    if not head: return {"format": "csv", "error": "no header row with 'description'", "first_rows": meta[:3]}
    def find(*keys):
        return next((i for i, h in enumerate(head) if any(h == k for k in keys)), None)
    ci = next((i for i, h in enumerate(head) if h in ("code|1", "code")), None); di = find("description")
    pct_cols = [i for i, h in enumerate(head) if re.search(r"median|10th|90th|percentile|count", h)]
    tall_p = find("payer_name")
    groups = defaultdict(dict)
    for i in pct_cols:
        h = head[i]; parts = h.split("|")
        kind = "median" if "median" in h else "p10" if "10th" in h else "p90" if "90th" in h else "count" if "count" in h else None
        if not kind: continue
        key = "|".join(p for p in parts if not re.search(r"median|10th|90th|percentile|count|allowed|amount", p)) if tall_p is None else ""
        groups[key][kind] = i
    out = {"format": "csv " + ("tall" if tall_p is not None else "wide"), "metadata_rows": [r[:12] for r in meta[:2]], "header_first_60": head[:60], "percentile_columns": [head[i] for i in pct_cols][:40], "payer_groups": len(groups)}
    for n, r in enumerate(rd):
        if n >= MAX_ROWS: out["truncated"] = True; break
        g = lambda i: num(r[i]) if i is not None and i < len(r) else None
        code = r[ci] if ci is not None and ci < len(r) else None; desc = r[di] if di is not None and di < len(r) else None
        for key, ix in groups.items():
            payer = (r[tall_p] if tall_p is not None and tall_p < len(r) else key)
            t.add(code, desc, payer, g(ix.get("p10")), g(ix.get("median")), g(ix.get("p90")), r[ix["count"]] if "count" in ix and ix["count"] < len(r) else None)
    return out


def read_json(fh, t):
    import ijson
    out = {"format": "json", "keys_seen": Counter()}
    for n, item in enumerate(ijson.items(fh, "standard_charge_information.item")):
        if n >= MAX_ROWS: out["truncated"] = True; break
        ci = item.get("code_information") or [{}]; code = ci[0].get("code"); desc = item.get("description")
        for sc in item.get("standard_charges") or []:
            for p in sc.get("payers_information") or []:
                for k in p: out["keys_seen"][k] += 1
                gk = lambda pat: next((p[k] for k in p if re.search(pat, k, re.I)), None)
                t.add(code, desc, f"{p.get('payer_name')}|{p.get('plan_name')}", num(gk(r"10th")), num(gk(r"median")), num(gk(r"90th")), gk(r"count"))
    out["keys_seen"] = dict(out["keys_seen"].most_common(40)); return out


def read_file(path, t):
    with open(path, "rb") as f: head = f.read(4)
    if head[:2] == b"PK":
        z = zipfile.ZipFile(path); name = max(z.namelist(), key=lambda n: z.getinfo(n).file_size)
        with z.open(name) as raw:
            return read_json(raw, t) if name.lower().endswith(".json") else read_csv(io.TextIOWrapper(raw, encoding="utf-8-sig", errors="ignore", newline=""), t)
    with open(path, "rb") as f: first = f.read(2048).lstrip(b"\xef\xbb\xbf").lstrip()
    if first[:1] in (b"{", b"["):
        with open(path, "rb") as f: return read_json(f, t)
    with open(path, encoding="utf-8-sig", errors="ignore", newline="") as f: return read_csv(f, t)


def get(url, to=None, limit=None):
    r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=300)
    if to is None: return r.read(200_000).decode("utf-8", "ignore")
    n = 0
    with open(to, "wb") as f:
        while True:
            c = r.read(1 << 20)
            if not c: break
            n += len(c)
            if limit and n > limit: raise RuntimeError(f"larger than {limit} bytes, skipped")
            f.write(c)
    return n


def selftest():
    hpt = "location-name: Example Hospital\nsource-page-url: https://ex/price\nmrf-url: https://ex/a.csv\ncontact-name: A\n\nlocation-name: B\nmrf-url: https://ex/b.json\n"
    tall = "hospital_name,last_updated_on,version\nExample,2026-01-01,3.0.0\ndescription,code|1,code|1|type,setting,payer_name,plan_name,standard_charge|negotiated_dollar,median_amount,10th_percentile,90th_percentile,count\n" \
           "MRI brain,70553,CPT,outpatient,Aetna,PPO,,1200,800,2000,57\nMRI brain,70553,CPT,outpatient,Cigna,OAP,,1500,1600,1400,0\nVisit,99213,CPT,outpatient,Aetna,PPO,150,,,,\n"
    wide = "hospital_name,version\nEx,3.0.0\ndescription,code|1,standard_charge|Aetna|PPO|negotiated_dollar,median_amount|Aetna|PPO,10th_percentile|Aetna|PPO,90th_percentile|Aetna|PPO,count|Aetna|PPO\nMRI,70553,,900,1000,800,1 through 10\n"
    js = json.dumps({"hospital_name": "Ex", "standard_charge_information": [{"description": "MRI", "code_information": [{"code": "70553", "type": "CPT"}], "standard_charges": [{"setting": "outpatient", "payers_information": [{"payer_name": "Aetna", "plan_name": "PPO", "median_amount": 1000, "10th_percentile": 700, "90th_percentile": 1500, "count": "25"}]}]}]})
    d = tempfile.mkdtemp(); ok = []
    for name, body in (("t.csv", tall), ("w.csv", wide), ("j.json", js)):
        p = os.path.join(d, name); open(p, "w").write(body); t = Tally(); info = read_file(p, t); ok.append((info, t.report()))
    (ti, tr), (wi, wr), (ji, jr) = ok
    ch = [len(parse_hpt(hpt)) == 2, ti["format"] == "csv tall" and tr["rows_with_percentiles"] == 2 and tr["issues"] == {"p10_above_median": 1, "median_above_p90": 1, "count_zero_with_amounts": 1},
          wi["format"] == "csv wide" and wr["issues"] == {"p10_above_median": 1, "median_above_p90": 1} and wr["count_field"] == {"text": 1}, jr["rows_with_percentiles"] == 1 and not jr["issues"] and jr["sample_codes"][0]["median"] == 1000.0,
          tr["sample_codes"][0]["payer"] == "Aetna"]
    print("hospital probe selftest:", sum(ch), "of", len(ch)); sys.exit(0 if all(ch) else 1)


def main(out):
    rep = {"id": "frc:probe:hospital-price-files", "status": "exploratory probe; hospitals are not named in anything published from it", "run_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "hospitals": []}
    tmp = os.path.join(tempfile.mkdtemp(), "mrf")
    for dom in DOMAINS:
        h = {"domain": dom}
        for base in (f"https://www.{dom}", f"https://{dom}"):
            try:
                txt = get(base + "/cms-hpt.txt"); blocks = parse_hpt(txt)
                if blocks: h["cms_hpt"] = base + "/cms-hpt.txt"; h["locations_listed"] = len(blocks); h["blocks"] = blocks[:MAX_FILES]; break
                h.setdefault("notes", []).append(f"{base}/cms-hpt.txt: no mrf-url ({len(txt)} chars)")
            except Exception as e:
                h.setdefault("notes", []).append(f"{base}/cms-hpt.txt: {str(e)[:120]}")
        h["files"] = []
        for b in h.get("blocks", []):
            f = {"location": b.get("location-name"), "url": b.get("mrf-url")}
            try:
                f["bytes"] = get(b["mrf-url"], to=tmp, limit=MAX_BYTES); t = Tally(); f.update(read_file(tmp, t)); f.update(t.report())
            except Exception as e:
                f["error"] = str(e)[:200]
            h["files"].append(f); print(dom, f.get("location"), f.get("bytes"), f.get("format"), f.get("rows_with_percentiles"), f.get("issues"), f.get("error"), flush=True)
        rep["hospitals"].append(h); json.dump(rep, open(out, "w"), indent=1, default=str)
    # what is committed to the public repository carries no hospital name, address or file location
    from collections import Counter as C
    files = [f for h in rep["hospitals"] for f in h["files"]]; read = [f for f in files if "rows_read" in f]
    pub = {"id": rep["id"], "status": "exploratory probe; hospitals are not named here", "run_at": rep["run_at"], "websites_tried": len(rep["hospitals"]), "files_read": len(read),
           "rows_read": sum(f["rows_read"] for f in read), "rows_with_percentiles": sum(f["rows_with_percentiles"] for f in read),
           "files_with_an_internal_inconsistency": sum(1 for f in read if f["issues"]), "inconsistencies": dict(sum((C(f["issues"]) for f in read), C()))}
    json.dump(pub, open(out.replace(".json", "-summary.json"), "w"), indent=1)


if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    main(sys.argv[1])
