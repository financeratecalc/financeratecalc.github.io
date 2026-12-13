#!/usr/bin/env python3
"""Reading ceiling pilot 1, scoring rule 2 (ADDENDUM-2026-12-13b). Needs the copy itself, not only the manifest.

  score_v2.py <copy.txt> <labels: L00012,L00345,...> <reply.txt>

A label is held when at least four consecutive words of the reply's line for that label occur, in that order and
adjacent, in the text of the asked line and the two lines before and after it.
"""
import sys, re, json, unicodedata
def norm(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", s).lower()).strip()
copy = open(sys.argv[1], encoding="utf-8").read().splitlines()
text = [norm(l.split(" | ", 1)[1]) for l in copy]
reply = open(sys.argv[3], encoding="utf-8").read().splitlines()
out = []
for lab in sys.argv[2].split(","):
    n = int(lab[1:]); hit = [l for l in reply if lab.lower() in l.lower()]
    if not hit: out.append({"label": lab, "result": "no answer"}); continue
    ans = hit[0][hit[0].lower().index(lab.lower()) + len(lab):]
    if re.search(r"\bMISSING\b", ans): out.append({"label": lab, "result": "MISSING"}); continue
    w = norm(ans.replace("|", " ")).split()
    window = " " + " ".join(text[max(0, n - 3): n + 2]) + " "
    held = any((" " + " ".join(w[i:i + 4]) + " ") in window for i in range(len(w) - 3))
    out.append({"label": lab, "result": "held" if held else "other words", "words_in_answer": len(w)})
print(json.dumps({"held": sum(o["result"] == "held" for o in out), "of": len(out), "lines": out}, indent=1))
