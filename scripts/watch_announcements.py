#!/usr/bin/env python3
"""Announcement watch: tell a person the day an expected official figure appears.

Two figures in the rule calendar are still to come: HUD's 2027 FHA loan limits (expected about 10 December 2026) and the
CFPB's 2027 HOEPA / qualified-mortgage thresholds (about 15 December 2026). This script reads the pages and feeds where
each would first appear, looks for a line that names the figure and the year, and on the first new such line writes an
event to rules/announcements.json (which Figure Radar turns into a phone notification) and prints it for the workflow
to open an issue. It does not transcribe any value: the rule file is written and checked by a person the same day.

The first run records what is already there and announces nothing. A source that cannot be read is recorded as
unreachable, so that silence is not mistaken for "nothing published".

    python3 scripts/watch_announcements.py [--dry]
"""
import datetime, html, json, os, re, sys, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "rules", "announcement-watch.json"); OUT = os.path.join(ROOT, "rules", "announcements.json")
UA = {"User-Agent": "frc-announcement-watch/0.1 (+https://financeratecalc.com/rule-calendar.html; press@financeratecalc.com)"}
FR = "https://www.federalregister.gov/api/v1/documents.json?per_page=20&order=newest&conditions[term]="
TARGETS = [
    {"id": "hud-fha-loan-limits-2027", "what": "HUD's 2027 FHA forward loan limits", "expected": "2026-12-10", "rule_to_write": "rules/fha-forward-loan-limits-2027.json",
     "pattern": r"(?i)(loan limits?[^\n]{0,160}\b2027\b|\b2027\b[^\n]{0,160}loan limits?|mortgagee letter 2026-\d+[^\n]{0,120}limits?)",
     "sources": ["https://www.hud.gov/news", "https://www.hud.gov/program_offices/administration/hudclips/letters/mortgagee",
                 "https://www.hud.gov/program_offices/housing/sfh/lender/origination/mortgage_limits", FR + urllib.parse.quote('"loan limits" 2027 Federal Housing Administration')]},
    {"id": "cfpb-hoepa-qm-thresholds-2027", "what": "the CFPB's 2027 HOEPA and qualified-mortgage thresholds", "expected": "2026-12-15", "rule_to_write": "rules/cfpb-hoepa-qm-thresholds-2027.json",
     "pattern": r"(?i)((annual )?threshold adjustments?[^\n]{0,200}(truth in lending|regulation z|hoepa|qualified mortgage)|(truth in lending|regulation z|hoepa)[^\n]{0,200}threshold adjustments?)",
     "must_also": r"\b2027\b|\b2026-12-\d\d\b|December \d{1,2}, 2026",
     "sources": ["https://www.consumerfinance.gov/about-us/newsroom/", "https://www.consumerfinance.gov/rules-policy/final-rules/",
                 FR + urllib.parse.quote('"Truth in Lending" "threshold adjustments"') + "&conditions[agencies][]=consumer-financial-protection-bureau"]},
]


def fetch(url):
    raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40).read().decode("utf-8", "ignore")
    if url.startswith("https://www.federalregister.gov/api/"):
        j = json.loads(raw)
        return "\n".join(f"{d.get('publication_date')} {d.get('title')} {d.get('html_url')} {d.get('abstract') or ''}".replace("\n", " ") for d in j.get("results", []))
    raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"<br\s*/?>|</p>|</li>|</h\d>|</tr>|</div>|</a>", "\n", raw, flags=re.I)
    return "\n".join(l for l in (re.sub(r"\s+", " ", x).strip() for x in html.unescape(re.sub(r"<[^>]+>", " ", raw)).split("\n")) if l)


def main():
    dry = "--dry" in sys.argv; now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    state = json.load(open(STATE)) if os.path.exists(STATE) else {"targets": {}}
    out = json.load(open(OUT)) if os.path.exists(OUT) else {"what": "Expected official figures seen for the first time on an issuer's page or feed. An entry says where a line naming the figure appeared; it is not the figure. The rule file follows after a person has read the source.", "events": []}
    fresh = []
    for t in TARGETS:
        st = state["targets"].setdefault(t["id"], {"seen_lines": [], "sources": {}, "announced": None})
        if os.path.exists(os.path.join(ROOT, t["rule_to_write"])):
            st["done"] = "rule file exists"; continue
        first_run = not st["sources"]
        for url in t["sources"]:
            rec = st["sources"].setdefault(url, {})
            try:
                text = fetch(url); rec.update({"last_ok": now, "chars": len(text), "error": None})
            except Exception as e:
                rec.update({"last_failed": now, "error": str(e)[:120]}); continue
            if len(text) < 2000: rec["warning"] = "page text under 2,000 characters: probably a block or a script-only page, treated as unread"
            else: rec.pop("warning", None)
            for line in text.split("\n"):
                if not re.search(t["pattern"], line) or (t.get("must_also") and not re.search(t["must_also"], line)): continue
                key = re.sub(r"\s+", " ", line)[:300]
                if key in st["seen_lines"]: continue
                st["seen_lines"].append(key)
                if first_run or st["announced"]: continue
                st["announced"] = now
                fresh.append({"id": "announcement:" + t["id"], "target": t["id"], "seen": now, "where": url.split("?")[0], "line": key,
                              "title": f"Seen: {t['what']}", "body": f"A line naming {t['what']} appeared at {url.split('?')[0]}. The rule file is written after a person has read the source.", "url": "https://financeratecalc.com/rule-calendar.html"})
        st["seen_lines"] = st["seen_lines"][-200:]
        ok = [u for u, r in st["sources"].items() if r.get("last_ok") == now and not r.get("warning")]
        st["readable_sources_this_run"] = len(ok); st["checked"] = now
    out["events"] = (out["events"] + fresh)[-40:]
    if not dry:
        json.dump(state, open(STATE, "w"), indent=1); json.dump(out, open(OUT, "w"), indent=1)
    for t in TARGETS:
        s = state["targets"][t["id"]]
        print(f"{t['id']}: {s.get('done') or ('ANNOUNCED ' + s['announced'] if s.get('announced') else 'not seen')}; readable sources this run: {s.get('readable_sources_this_run')}/{len(t['sources'])}; lines on file: {len(s['seen_lines'])}")
    if fresh:
        open(os.path.join(ROOT, "announcement-new.md"), "w").write("\n\n".join(f"**{e['title']}**\n\nWhere: {e['where']}\n\nLine: {e['line']}\n\nNext: read the source, write `{next(t['rule_to_write'] for t in TARGETS if t['id'] == e['target'])}`, run the rule checks, publish the same day." for e in fresh))
        print("NEW:", len(fresh))


if __name__ == "__main__":
    main()
