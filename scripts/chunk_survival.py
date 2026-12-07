#!/usr/bin/env python3
"""Chunk survival: when a page is cut into pieces before a model sees it, does each 2027 figure stay with its year and issuer?

No model is asked. For every page of this site that prints at least three of the figures in data/january-2027.json, the
visible text is cut three ways and each occurrence of a figure is checked: is the year in the same piece, is the issuer?
  fixed-500   consecutive 500-character pieces (the default hard maximum of one widely used open-source chunker)
  fixed-200   consecutive 200-character pieces
  by-block    one piece per paragraph, list item, heading or table row
  by-line     as by-block, and also cut at every line break and div
  python3 scripts/chunk_survival.py [--json]
"""
import glob, html, json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROWS = json.load(open(os.path.join(R, "data", "january-2027.json"), encoding="utf-8"))["rows"]
ISS = {"Internal Revenue Service": r"IRS|Internal Revenue Service", "Social Security Administration": r"SSA|Social Security Administration", "Centers for Medicare": r"CMS|Centers for Medicare", "Federal Housing Finance Agency": r"FHFA|Federal Housing Finance Agency"}
FIG = []
for r in ROWS:
    m = re.search(r"\$[\d,]+(?:\.\d{2})?", r["sentence"])
    if m and len(m.group(0)) >= 6: FIG.append((m.group(0), next(v for k, v in ISS.items() if r["source"].startswith(k))))

HOW = ("fixed-500", "fixed-200", "by-block", "by-line")

def blocks(path, lines=False):
    s = open(path, encoding="utf-8", errors="replace").read().split("<body", 1)[-1]
    s = re.sub(r"<(script|style|nav|footer)[^>]*>.*?</\1>", " ", s, flags=re.S | re.I)
    s = re.sub(r"</?(%s)\b[^>]*>" % ("p|li|tr|h[1-6]|div|table|section|br" if lines else "p|li|tr|h[1-6]|table|section"), "\n", s, flags=re.I)
    return [b for b in (re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip() for x in s.split("\n")) if b]

def cut(bl, how):
    if how in ("by-block", "by-line"): return bl
    t = " ".join(bl); n = int(how.split("-")[1]); return [t[i:i + n] for i in range(0, len(t), n)]

def page(path):
    bl = blocks(path); text = " ".join(bl); present = [(a, iss) for a, iss in FIG if re.search(re.escape(a) + r"(?![\d,])", text)]
    if len(present) < 3: return None
    out = {"page": os.path.relpath(path, R), "figures_on_page": len(present)}
    for how in HOW:
        n = y = i = both = 0
        for c in cut(blocks(path, True) if how == "by-line" else bl, how):
            for a, iss in present:
                for _ in re.finditer(re.escape(a) + r"(?![\d,])", c):
                    hy = bool(re.search(r"\b2027\b", c)); hi = bool(re.search(iss, c)); n += 1; y += hy; i += hi; both += hy and hi
        out[how] = {"occurrences": n, "with_year": y, "with_issuer": i, "with_both": both}
    return out

if __name__ == "__main__":
    res = [p for p in (page(f) for f in sorted(glob.glob(os.path.join(R, "*.html")))) if p]
    if "--json" in sys.argv: print(json.dumps(res, indent=1)); sys.exit()
    for r in res:
        print(f"{r['page']}  ({r['figures_on_page']} figures)")
        for how in HOW:
            x = r[how]; print(f"   {how:10} {x['occurrences']:3} occurrences: year {x['with_year']:3}, issuer {x['with_issuer']:3}, both {x['with_both']:3}")
