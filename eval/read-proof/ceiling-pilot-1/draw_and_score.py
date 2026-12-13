#!/usr/bin/env python3
"""Reading-ceiling pilot 1: draw the six labels per assistant and copy, and score a reply.

  draw_and_score.py draw  <dir with manifest-S/M/L.json>            -> challenges.json
  draw_and_score.py score <dir> <assistant> <S|M|L> <reply.txt>      -> verdict per sixth

Uses scripts/read_proof.py (Reading Proof 0.2) unchanged. The statement that seeds each draw is the fixed string
"reading-ceiling-pilot-1|<assistant>|<copy>" and the date is 2026-12-14 (see PROTOCOL.md, deviation 1).
"""
import sys, json, re, importlib.util, os
RP = os.environ.get("READ_PROOF", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts", "read_proof.py"))
spec = importlib.util.spec_from_file_location("read_proof", RP); rp = importlib.util.module_from_spec(spec); spec.loader.exec_module(rp)
ASSISTANTS = ["ChatGPT", "Claude", "Gemini", "Copilot", "DeepSeek"]
DATE = "2026-12-14"
def stmt(a, k): return f"reading-ceiling-pilot-1|{a}|{k}"
def man(d, k): return json.load(open(f"{d}/manifest-{k}.json", encoding="utf-8"))

cmd, d = sys.argv[1], sys.argv[2]
if cmd == "draw":
    out = {}
    for a in ASSISTANTS:
        for k in "SML":
            h8, ls = rp.cells(man(d, k), stmt(a, k), DATE)
            out[f"{a}|{k}"] = {"h8": h8, "labels": ["L" + str(n).zfill(5) for n in ls]}
    json.dump(out, open(f"{d}/challenges.json", "w"), indent=1); print(len(out), "draws")
else:
    a, k, reply = sys.argv[3], sys.argv[4], open(sys.argv[5], encoding="utf-8").read()
    m = man(d, k); h8, ls = rp.cells(m, stmt(a, k), DATE)
    ans = []
    for n in ls:
        lab = "L" + str(n).zfill(5)
        hit = [l for l in reply.splitlines() if lab.lower() in l.lower()]
        line = hit[0] if hit else ""
        line = line[line.lower().index(lab.lower()):] if hit else "MISSING"
        ans.append("MISSING" if re.search(r"\bMISSING\b", line) else line.replace(";", " ").replace("⟧", " "))
    proof = f"⟦READ:{m['doc']}:{DATE}:{h8}:" + ";".join(ans) + "⟧"
    v = rp.verify(m, stmt(a, k), proof)
    print(json.dumps({"assistant": a, "copy": k, "labels": ["L" + str(n).zfill(5) for n in ls],
                      "said_missing": [i + 1 for i, x in enumerate(ans) if x == "MISSING"], "verify": v}, indent=1, ensure_ascii=False))
