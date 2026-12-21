#!/usr/bin/env python3
"""Monthly unemployment rate by state, 2019 onward, from the Bureau of Labor Statistics' own flat file.

Source: https://download.bls.gov/pub/time.series/la/la.data.3.AllStatesS (Local Area Unemployment Statistics, all states,
seasonally adjusted); series LASST<fips>0000000000003 is the unemployment rate. Writes data/external/state-unemployment.json:
{state: {"YYYY-MM": rate}} with the URL and sha256 of the download. One request, the site's User-Agent with a contact address,
no key. If the file cannot be fetched the script says so and writes nothing; no other source is tried and nothing is filled in.
(A first attempt on 2026-12-21 used the public CSV download of FRED; it answered 403 to every request from the runner.)

    python3 scripts/fetch_state_unemployment.py data/external/state-unemployment.json
"""
import datetime as dt, hashlib, json, os, sys, urllib.request
UA = "FinanceRateCalc/1.0 (open research; press@financeratecalc.com)"; URL = "https://download.bls.gov/pub/time.series/la/la.data.3.AllStatesS"
FIPS = {"01": "AL", "02": "AK", "04": "AZ", "05": "AR", "06": "CA", "08": "CO", "09": "CT", "10": "DE", "11": "DC", "12": "FL", "13": "GA", "15": "HI", "16": "ID", "17": "IL", "18": "IN", "19": "IA", "20": "KS", "21": "KY", "22": "LA",
        "23": "ME", "24": "MD", "25": "MA", "26": "MI", "27": "MN", "28": "MS", "29": "MO", "30": "MT", "31": "NE", "32": "NV", "33": "NH", "34": "NJ", "35": "NM", "36": "NY", "37": "NC", "38": "ND", "39": "OH", "40": "OK", "41": "OR",
        "42": "PA", "44": "RI", "45": "SC", "46": "SD", "47": "TN", "48": "TX", "49": "UT", "50": "VT", "51": "VA", "53": "WA", "54": "WV", "55": "WI", "56": "WY"}


def parse(text):
    out = {}
    for l in text.splitlines()[1:]:
        p = [x.strip() for x in l.split("\t")]
        if len(p) < 4 or not p[0].startswith("LASST") or not p[0].endswith("03") or len(p[0]) != 20: continue
        st = FIPS.get(p[0][5:7])
        if not st or not p[2].startswith("M") or p[2] == "M13" or int(p[1]) < 2019: continue
        try: out.setdefault(st, {})[f"{p[1]}-{p[2][1:]}"] = float(p[3])
        except ValueError: pass
    return out


def main(out):
    if "--selftest" in sys.argv:
        t = parse("h\nLASST480000000000003\t2025\tM12\t4.1\nLASST480000000000004\t2025\tM12\t9\nLASST120000000000003\t2018\tM01\t3\nLASST120000000000003\t2026\tM13\t3\n"); ok = t == {"TX": {"2025-12": 4.1}}
        print("state unemployment selftest:", "ok" if ok else "FAILED"); sys.exit(0 if ok else 1)
    try:
        b = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": UA}), timeout=180).read()
    except Exception as e:
        print("not fetched:", str(e)[:200]); sys.exit(1)
    st = parse(b.decode("utf-8", "ignore"))
    if len(st) < 45: print("only", len(st), "states parsed; nothing written"); sys.exit(1)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    r = {"id": "frc:data:state-unemployment", "generated": dt.date.today().isoformat(), "source": "U.S. Bureau of Labor Statistics, Local Area Unemployment Statistics, flat file la.data.3.AllStatesS, unemployment rate, seasonally adjusted, percent",
         "url": URL, "sha256": hashlib.sha256(b).hexdigest(), "states": st}
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1); print("states", len(st), "last month", max(max(v) for v in st.values()))


if __name__ == "__main__":
    main(sys.argv[-1])
