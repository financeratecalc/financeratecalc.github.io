#!/usr/bin/env python3
"""The figure change feed: what each official amount in this site's rule tables is on any date, and when it changes.

Writes, from the rule files only (no amount is typed here):
  data/figures.json          every item with its dated values (valid_from, valid_to, amount, source, rule sha256)
  data/figure-changes.json   one event per change: date, item, old amount, new amount, source document
  figure-changes.xml         the same events as RSS 2.0, for feed readers and simple watchers
  figure-changes.html        the page that explains them

A 2025 amount appears only where a 2026 rule file records it as superseded (was_usd), or where Rule Watch's constants
carry it with the agency's own 2025 page as source (from_prior_year); otherwise the item starts in 2026.

    python3 scripts/build_figure_feed.py [--check]
"""
import html, json, os, re, sys
from email.utils import format_datetime
from datetime import datetime, timezone
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); E = html.escape; BASE = "https://financeratecalc.com"
OUT = {"figures": os.path.join(R, "data", "figures.json"), "changes": os.path.join(R, "data", "figure-changes.json"),
       "rss": os.path.join(R, "figure-changes.xml"), "html": os.path.join(R, "figure-changes.html")}


def slug(fam, key): return fam + "/" + re.sub(r"[^a-z0-9]+", "-", key.lower()).strip("-")
def money(v, unit): return (f"{v}%" if unit == "percent" else "$" + (f"{v:,.2f}" if float(v) != int(v) else f"{int(v):,}"))


def build():
    exp = json.load(open(os.path.join(R, "rules", "expiring.json"), encoding="utf-8"))
    con = json.load(open(os.path.join(R, "rulecheck", "constants.json"), encoding="utf-8"))
    prior = {c["meaning"][5:]: c for c in con["constants"] if c.get("from_prior_year")}
    items, events = [], []
    for r in exp["rows"]:
        a = json.load(open(os.path.join(R, "rules", r["rule_until"]["url"].rsplit("/", 1)[1]), encoding="utf-8"))
        cell = next(c for c in a["cells"] if (c.get("role") or f"{c.get('area')} / {c.get('units')} unit") == r["key"])
        vals = []
        if cell.get("was_usd") is not None:
            vals.append({"amount": cell["was_usd"], "valid_from": "2025-01-01", "valid_to": "2025-12-31",
                         "source_document": "printed as the previous amount in " + (a.get("source_document") or a["issuer_of_rule"]), "source_url": a.get("source_url"),
                         "rule": a["rule_id"], "rule_sha256": a["sha256"]})
        elif r["item"] in prior:
            p = prior[r["item"]]
            vals.append({"amount": p["value"], "valid_from": "2025-01-01", "valid_to": "2025-12-31", "source_document": p["source_2025"],
                         "source_url": p["source"], "rule": p["rule"], "rule_sha256": a["sha256"]})
        vals.append({"amount": r["value_until_then"], "valid_from": a["effective_from"], "valid_to": r["current_until"],
                     "source_document": a.get("source_document") or a["issuer_of_rule"], "source_url": a.get("source_url"), "rule": a["rule_id"], "rule_sha256": a["sha256"]})
        vals.append({"amount": r["value_from_then"], "valid_from": r["from"], "valid_to": r["from"][:4] + "-12-31",
                     "source_document": r["rule_from"]["source_document"], "source_url": r["rule_from"]["source_url"], "rule": r["rule_from"]["id"], "rule_sha256": r["rule_from"]["sha256"]})
        iid = slug(r["family"], r["key"])
        b = json.load(open(os.path.join(R, "rules", r["rule_from"]["url"].rsplit("/", 1)[1]), encoding="utf-8"))
        name = ("conforming loan limit, " + r["key"].replace(" / 1 unit", ", one unit")) if r["family"].startswith("fhfa") else r["item"]
        items.append({"id": iid, "item": name, "family": r["family"], "unit": r["unit"], "issuer": r["issuer"],
                      "tax_year": r["key"] in ("std_mfj", "std_hoh", "std_single", "feie") or r["key"].startswith(("ira_ded_", "roth_")), "values": vals})
        for x, y in zip(vals, vals[1:]):
            if x["amount"] == y["amount"]: continue
            events.append({"id": iid + "@" + y["valid_from"], "item_id": iid, "item": name, "unit": r["unit"], "effective": y["valid_from"],
                           "announced_by_us": (b if y["rule"] == b["rule_id"] else a).get("frc_published"),
                           "old": x["amount"], "new": y["amount"], "source_document": y["source_document"], "source_url": y["source_url"],
                           "rule": y["rule"], "rule_sha256": y["rule_sha256"]})
    events.sort(key=lambda e: (e["effective"], e["item"]), reverse=True)
    fams = sorted({r["family"] for r in exp["rows"]})
    pubs = [json.load(open(os.path.join(R, "rules", f"{fam}-{y}.json"), encoding="utf-8")).get("frc_published") for fam in fams for y in ("2026", "2027")]
    generated = max([p for p in pubs if p] + [con["generated"]])
    how = ("To get the amount in force on a date D for an item: take the entry of its values whose valid_from <= D <= valid_to. "
           "Tax-year items (tax_year: true) are used on that year's return, which is filed in the following year.")
    figures = {"format": "frc-figures/1", "generated": generated, "how_to_use": how, "items": len(items), "licence": "CC BY 4.0",
               "not_covered": exp["not_covered"], "changes_feed": BASE + "/data/figure-changes.json", "rss": BASE + "/figure-changes.xml", "list": items}
    changes = {"format": "frc-figure-changes/1", "generated": generated, "events": len(events), "licence": "CC BY 4.0",
               "what": "One event per change of an official amount in this site's rule tables: the date it takes effect, the old and the new amount, and the agency document. Newest first.",
               "figures": BASE + "/data/figures.json", "list": events}
    return figures, changes


def rss(changes):
    items = []
    for e in changes["list"]:
        pub = format_datetime(datetime.fromisoformat(e["announced_by_us"] or e["effective"]).replace(tzinfo=timezone.utc))
        t = f"{e['item']}: {money(e['old'], e['unit'])} to {money(e['new'], e['unit'])} from {e['effective']}"
        d = f"From {e['effective']} the {e['item']} is {money(e['new'], e['unit'])} (was {money(e['old'], e['unit'])}). Source: {e['source_document']}."
        items.append(f"<item><title>{E(t)}</title><link>{E(e['source_url'] or BASE + '/figure-changes.html')}</link><guid isPermaLink=\"false\">frc:{E(e['id'])}</guid><pubDate>{pub}</pubDate><description>{E(d)}</description></item>")
    last = format_datetime(datetime.fromisoformat(changes["generated"]).replace(tzinfo=timezone.utc))
    return ("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<rss version=\"2.0\"><channel><title>FinanceRateCalc: official US amount changes</title>"
            f"<link>{BASE}/figure-changes.html</link><description>When an official US tax, retirement, Social Security, Medicare or loan-limit amount changes, with the agency document. Built from the site's rule files.</description>"
            f"<lastBuildDate>{last}</lastBuildDate>" + "".join(items) + "</channel></rss>\n")


def page(figures, changes):
    src = open(os.path.join(R, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}td,th{vertical-align:top;text-align:left;padding:6px 8px}td.n{font-variant-numeric:tabular-nums;white-space:nowrap}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    nxt = sorted({e["effective"] for e in changes["list"] if e["effective"] > changes["generated"]})
    # Once the last announced day has passed, the page shows that day's changes as the latest ones rather than an empty table.
    past = sorted({e["effective"] for e in changes["list"] if e["effective"] <= changes["generated"]})
    day = nxt[0] if nxt else (past[-1] if past else "")
    up = [e for e in changes["list"] if e["effective"] == day]
    rows = "".join(f"<tr><td>{E(e['item'])}</td><td class='n'>{money(e['old'], e['unit'])}</td><td class='n'>{money(e['new'], e['unit'])} <span class='small'>from {E(e['effective'])}</span></td><td><a href=\"{E(e['source_url'] or '')}\">{E(e['source_document'])}</a></td></tr>" for e in sorted(up, key=lambda e: e["item"]))
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Official US amount changes: a dated feed | FinanceRateCalc</title>
<meta name="description" content="When a US tax, retirement, Social Security, Medicare or loan-limit amount changes, with the old and new amount and the agency document. JSON and RSS, CC BY 4.0.">
<link rel="canonical" href="{BASE}/figure-changes.html">
<link rel="alternate" type="application/rss+xml" title="Official US amount changes" href="/figure-changes.xml">
{style}</head><body>{nav}
<div class="wrap">
<h1>Official US amount changes</h1>
<p>A program that keeps the 401(k) limit or the Social Security wage base as a constant is right until the day the amount changes, and wrong from then on unless someone updates it. This feed lists each change in this site&rsquo;s tables before it takes effect: the item, the old and the new amount, the date, and the agency document. It is built from the same rule files as everything else on this site, and no amount on this page is typed.</p>
<h2>{"Next" if nxt else "Latest"} change: {E(day)}</h2>
<p>{len(up)} amounts in our tables {"change on that day." if nxt else "changed on that day. No later change is in our tables yet."}</p>
<div style="overflow-x:auto"><table><tr><th>Item</th><th>{"Until then" if nxt else "Before"}</th><th>{"From then" if nxt else "Now"}</th><th>Agency document</th></tr>{rows}</table></div>
<h2>Use it</h2>
<p><b>Watch for changes:</b> <a href="/figure-changes.xml">figure-changes.xml</a> (RSS) or <a href="/data/figure-changes.json">data/figure-changes.json</a>, one event per change, newest first.<br>
<b>Look up the amount on a date:</b> <a href="/data/figures.json">data/figures.json</a> gives every item&rsquo;s values with <code>valid_from</code> and <code>valid_to</code>; take the entry whose dates contain your date. Agents can ask the same with <code>get_rule</code> on the <a href="/mcp-server.html">MCP server</a>.<br>
<b>Check your own code:</b> <a href="https://github.com/marketplace/actions/frc-rule-watch">Rule Watch</a> finds these amounts in a repository and says which are out of date.</p>
<p class="small">The standard deduction and the foreign earned income exclusion belong to a tax year: the earlier amount is still used on that year&rsquo;s return, filed in the next year. {E(figures['not_covered'])}</p>
<h2>An alert on the night of the change</h2>
<p>If you want an e-mail or a webhook call when one of these amounts changes, for the items you name, write to <a href="mailto:press@financeratecalc.com?subject=Figure%20change%20alerts">press@financeratecalc.com</a>. It will be a paid service, priced when the first request arrives; the feed above stays free.</p>
<p class="small">Data: CC BY 4.0. Errors are logged on the <a href="/corrections.html">corrections page</a>. Built by <code>scripts/build_figure_feed.py</code> from <a href="/rules/">the rule files</a>; generated {E(changes['generated'])}.</p>
</div></body></html>
"""


def outputs():
    f, c = build()
    return {"figures": json.dumps(f, indent=1, ensure_ascii=False) + "\n", "changes": json.dumps(c, indent=1, ensure_ascii=False) + "\n", "rss": rss(c), "html": page(f, c)}


if __name__ == "__main__":
    o = outputs()
    if "--check" in sys.argv:
        bad = [k for k, s in o.items() if not os.path.exists(OUT[k]) or open(OUT[k], encoding="utf-8").read() != s]
        if bad: raise SystemExit("figure feed not current: " + ", ".join(os.path.relpath(OUT[k], R) for k in bad))
        print("figure feed current")
    else:
        for k, s in o.items(): open(OUT[k], "w", encoding="utf-8").write(s)
        f = json.loads(o["figures"]); c = json.loads(o["changes"]); print(f["items"], "items,", c["events"], "events")
