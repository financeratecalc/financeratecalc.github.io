#!/usr/bin/env python3
"""Reading-ceiling pilot 1: build the three labelled copies of Regulation Z.

Source: github.com/cfpb/regulations-xml, commit f00f32f40fed9ad7848ff63da483af876a70095e,
regulation/1026/2018-09243.xml (12 CFR 1026 with official interpretations, effective 2018-06-01).
Usage: build_fixture.py <path to 2018-09243.xml> <out dir>
Every figure in numbers.json comes from this script.
"""
import sys, re, json, hashlib, textwrap, unicodedata, xml.etree.ElementTree as ET

SRC, OUT = sys.argv[1], sys.argv[2]
WIDTH = 96
TARGET_WORDS = {"S": 20000, "M": 150000}     # L = the whole text

root = ET.parse(SRC).getroot()
ns = re.match(r"\{.*\}", root.tag).group(0)
paras = []
def walk(e, marker=""):
    tag = e.tag.replace(ns, "")
    if tag in ("preamble", "fdsys", "tableOfContents", "graphic"):
        return
    if tag in ("title", "content", "subject", "sectionSubject", "appendixTitle", "cell", "line"):
        s = re.sub(r"\s+", " ", "".join(e.itertext())).strip()
        if s:
            paras.append((marker + " " + s).strip() if tag == "content" and marker else s)
        return
    m = e.attrib.get("marker", "") if tag in ("paragraph", "interpParagraph") else ""
    for c in e:
        walk(c, m if c.tag.replace(ns, "") == "content" else "")
for c in root:
    walk(c)

def words(line):
    return re.findall(r"[^\W_]+(?:\.[^\W_]+)*|\.", unicodedata.normalize("NFKC", line).lower())
def nwords(line):
    return len(re.findall(r"[0-9a-z.]+|[^\W\d_]+", unicodedata.normalize("NFKC", line).lower()))

lines = []
for p in paras:
    for l in textwrap.wrap(p, WIDTH, break_long_words=False, break_on_hyphens=False):
        if nwords(l) >= 4:
            lines.append(l)

def cut(target):
    n = tot = 0
    for l in lines:
        tot += len(l.split()); n += 1
        if tot >= target: break
    return n
sizes = {"S": cut(TARGET_WORDS["S"]), "M": cut(TARGET_WORDS["M"]), "L": len(lines)}
numbers = {"source_commit": "f00f32f40fed9ad7848ff63da483af876a70095e", "source_file": "regulation/1026/2018-09243.xml",
           "source_sha256": hashlib.sha256(open(SRC, "rb").read()).hexdigest(), "wrap_width": WIDTH, "copies": {}}
for k, n in sizes.items():
    w = len(str(n))
    body = "\n".join(f"L{str(i+1).zfill(5)} | {l}" for i, l in enumerate(lines[:n])) + "\n"
    name = f"regz-{k}.txt"
    open(f"{OUT}/{name}", "w", encoding="utf-8").write(body)
    numbers["copies"][k] = {"file": name, "lines": n, "words": sum(len(l.split()) for l in lines[:n]),
                            "characters": len(body), "sha256": hashlib.sha256(body.encode()).hexdigest()}
json.dump(numbers, open(f"{OUT}/numbers.json", "w"), indent=1)
print(json.dumps(numbers["copies"], indent=1))
