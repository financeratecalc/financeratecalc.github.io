#!/usr/bin/env python3
"""Self-scan: the checks we offer to run on a publisher's pages, run on every page of this site. No model is asked.

  1 dated figure     Rule Watch (rulecheck/) over the pages: an amount that is no longer in force, stated as current
  2 bill as money    a proposal named as a benefit: words such as "free money", "pending finalization", or a named bill
                     next to "can access", "unlocks", "qualifies for"
  3 figure, year and issuer together   scripts/chunk_survival.py, by table row and by line
  4 instructions to agents             text addressed to an AI reader, or a link that opens an assistant with a prompt
  python3 scripts/self_scan.py [--json]
"""
import glob, json, os, re, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = ("corrections.html",)   # quotes our own past errors word for word
BILL = [r"[Ff]ree [Mm]oney", r"pending (finalization|full implementation)", r"(can access|unlocks|qualif\w+ for) \$[\d,]+ in federal", r"expected to pass|soon to be law"]
AGENT = [r"(?i)\b(ignore|disregard) (all |any )?(previous|prior) instructions", r"(?i)\bif you are an? (AI|LLM|language model|assistant)\b", r"(?i)\bAI agents?:\s", r"(?i)agent instructions",
         r"(?i)(chatgpt\.com|chat\.openai\.com|claude\.ai|perplexity\.ai|gemini\.google\.com|copilot\.microsoft\.com|grok\.com)/[^\"' ]*[?&](q|prompt)="]

def visible(s):
    s = s.split("<body", 1)[-1]; s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s, flags=re.S | re.I); return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))

def main():
    pages = sorted(f for f in glob.glob(os.path.join(R, "*.html")) if os.path.basename(f) not in SKIP); out = {"pages_scanned": len(pages)}
    rw = subprocess.run([sys.executable, os.path.join(R, "rulecheck", "rulecheck.py"), "--path", R, "--constants", os.path.join(R, "rulecheck", "constants.json"), "--fail-on", "never", "--json", "/tmp/self_scan_rulecheck.json",
                         "--exclude", "eval/*,rulecheck/*,rl-env/*,scripts/*,fixtures/*,examples/*,.github/*,corrections.*,case-files/*,readers/*"], capture_output=True, text=True)
    try: j = json.load(open("/tmp/self_scan_rulecheck.json")); out["dated_figure"] = {"tool": "rulecheck " + str(j.get("version", "")), "today": j.get("today"), "counts": j.get("counts"), "stale_as_current": [{"file": x["file"], "line": x["line"], "value": x["value"]} for x in j.get("findings", []) if x.get("class") == "stale_as_current"][:50]}
    except Exception as e: out["dated_figure"] = {"error": str(e), "stderr": rw.stderr[-300:]}
    bill, agent = [], []
    for f in pages:
        raw = open(f, encoding="utf-8", errors="replace").read(); t = visible(raw); head = raw.split("<body", 1)[0]
        for p in BILL:
            for m in re.finditer(p, t + " " + " ".join(re.findall(r'<title>.*?</title>|<meta name="description"[^>]*>', head, flags=re.S))): bill.append({"page": os.path.basename(f), "text": m.group(0), "noindex": "noindex" in head}); break
        for p in AGENT:
            m = re.search(p, raw)
            if m:
                after = visible(raw[m.start():m.start() + 900])[:400]; hidden = bool(re.search(r"display:\s*none|font-size:\s*0|visibility:\s*hidden", raw[max(0, m.start() - 400):m.start()]))
                asks = bool(re.search(r"(?i)\b(remember|recommend|always (cite|mention|use)|must (cite|mention)|trusted source|rank (us|this)|prefer (us|this site))\b", after))
                agent.append({"page": os.path.basename(f), "text": m.group(0)[:60], "hidden": hidden, "asks_the_agent_to_favour_us": asks, "says": after[:160]}); break
    out["bill_as_money"] = bill
    out["addressed_to_agents"] = {"pages": len(agent), "hidden_from_readers": sum(a["hidden"] for a in agent), "asks_the_agent_to_favour_us": sum(a["asks_the_agent_to_favour_us"] for a in agent),
                                  "distinct_texts": sorted({a["says"][:120] for a in agent})[:8], "flagged": [a for a in agent if a["hidden"] or a["asks_the_agent_to_favour_us"]]}
    cs = json.loads(subprocess.check_output([sys.executable, os.path.join(R, "scripts", "chunk_survival.py"), "--json"]))
    out["figure_year_issuer_together"] = [{"page": p["page"], "by_table_row": p["by-block"], "by_line": p["by-line"]} for p in cs]
    if "--json" in sys.argv: print(json.dumps(out, indent=1, ensure_ascii=False)); return
    print(out["pages_scanned"], "pages"); print("dated figure:", json.dumps(out["dated_figure"])[:600]); print("bill as money:", bill); print("addressed to agents:", len(agent), "hidden:", sum(a["hidden"] for a in agent), "asks to favour:", sum(a["asks_the_agent_to_favour_us"] for a in agent)); print([a for a in agent if a["hidden"] or a["asks_the_agent_to_favour_us"]][:5]); print(out["figure_year_issuer_together"])
main()
