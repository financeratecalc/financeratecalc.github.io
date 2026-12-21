#!/usr/bin/env python3
"""Monthly unemployment rate by state, 2019 onward, from the public CSV download of FRED (series <state>UR, source BLS LAUS).

Writes data/external/state-unemployment.json: {state: {"YYYY-MM": rate}} with the URL and sha256 of each download. One request
per state, a pause between requests, the site's User-Agent with a contact address. No key is used. A state that cannot be
fetched is listed in "left_out" with the error; nothing is filled in.

    python3 scripts/fetch_state_unemployment.py data/external/state-unemployment.json
"""
import csv, datetime as dt, hashlib, io, json, sys, time, urllib.request
UA = "FinanceRateCalc/1.0 (open research; press@financeratecalc.com)"
STATES = "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()


def main(out):
    r = {"id": "frc:data:state-unemployment", "generated": dt.date.today().isoformat(), "source": "FRED public CSV download, series <state>UR (U.S. Bureau of Labor Statistics, Local Area Unemployment Statistics), seasonally adjusted, percent", "states": {}, "downloads": [], "left_out": []}
    for st in STATES:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={st}UR&cosd=2019-01-01"
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60).read(); rows = list(csv.reader(io.StringIO(b.decode("utf-8"))))
            v = {x[0][:7]: float(x[1]) for x in rows[1:] if len(x) == 2 and x[1] not in ("", ".")}
            if len(v) < 12: raise RuntimeError(f"only {len(v)} months")
            r["states"][st] = v; r["downloads"].append({"state": st, "url": url, "sha256": hashlib.sha256(b).hexdigest(), "months": len(v), "last": max(v)})
        except Exception as e:
            r["left_out"].append({"state": st, "error": str(e)[:160]})
        time.sleep(1.5)
    import os; os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1); print("states", len(r["states"]), "left out", len(r["left_out"]), r["left_out"][:3])
    if not r["states"]: sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1])
