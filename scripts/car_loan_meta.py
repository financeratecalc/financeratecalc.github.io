#!/usr/bin/env python3
"""Machine-readable head for the car loan pages: sharing tags and schema.org JSON-LD, added by each page's own builder.

inject(html) reads the page's own <title>, description and canonical address and the data files it links to, and writes,
right after the canonical link: Open Graph and Twitter tags, and one JSON-LD graph holding the page (WebPage), the publisher
and one Dataset per linked /data/*.json file with its download address, licence and the SEC as the source. It adds no figure
and no sentence that is not already on the page. Idempotent. Used by the builders so that --check still compares like with like.
"""
import html, json, re
ORG = {"@type": "Organization", "@id": "https://financeratecalc.com/#org", "name": "FinanceRateCalc", "url": "https://financeratecalc.com/"}
MARK = "<!-- frc-meta -->"


def inject(h):
    if MARK in h: return h
    t = re.search(r"<title>(.*?)</title>", h, re.S); d = re.search(r'<meta name="description" content="([^"]*)"', h); c = re.search(r'<link rel="canonical" href="([^"]+)">', h)
    if not (t and d and c): return h
    title = html.unescape(t.group(1)).replace(" | FinanceRateCalc", "").strip(); desc = html.unescape(d.group(1)); url = c.group(1)
    files = []
    for f in re.findall(r'href="(/data/[A-Za-z0-9_./-]+\.json)"', h):
        if f not in files: files.append(f)
    graph = [ORG, {"@type": "WebSite", "@id": "https://financeratecalc.com/#site", "url": "https://financeratecalc.com/", "name": "FinanceRateCalc", "publisher": {"@id": ORG["@id"]}},
             {"@type": "WebPage", "@id": url, "url": url, "name": title, "description": desc, "inLanguage": "en", "isPartOf": {"@id": "https://financeratecalc.com/#site"}, "publisher": {"@id": ORG["@id"]}}]
    for f in files:
        name = f.rsplit("/", 1)[-1]
        graph.append({"@type": "Dataset", "@id": "https://financeratecalc.com" + f, "name": title + ": " + name, "description": desc, "url": url, "isAccessibleForFree": True,
                      "license": "https://creativecommons.org/licenses/by/4.0/", "creator": {"@id": ORG["@id"]},
                      "isBasedOn": "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&type=ABS-EE",
                      "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": "https://financeratecalc.com" + f}]})
    e = html.escape
    tags = (MARK + f'<meta property="og:type" content="article"><meta property="og:site_name" content="FinanceRateCalc"><meta property="og:title" content="{e(title)}">'
            f'<meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(url)}"><meta name="twitter:card" content="summary"><meta name="twitter:title" content="{e(title)}">'
            f'<meta name="twitter:description" content="{e(desc)}">\n<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>")
    return h[:c.end()] + "\n" + tags + h[c.end():]
