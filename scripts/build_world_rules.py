#!/usr/bin/env python3
"""rules/world/: base amounts outside the United States that other amounts are set as multiples or percentages of,
and that change on a known date. Each cell carries its own currency; nothing here is mixed into the US rule gate.

Every amount below was read from the official document named in its file's source fields on 2026-12-06. An amount
for which only a news report was found is not written; it is named under not_yet_sourced instead.

  python3 scripts/build_world_rules.py           write the files and rules/world/index.json
  python3 scripts/build_world_rules.py --check   fail if a file differs from what this script writes
"""
import hashlib, json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W = os.path.join(R, "rules", "world")
MR = "FinanceRateCalc, from the public source named; not an official file of the issuer; CC BY 4.0; corrections: https://financeratecalc.com/corrections.html"

def cell(role, item, amount, currency, was=None, unit="per year"):
    c = {"role": role, "item": item, "amount": amount, "currency": currency, "unit": unit}
    if was is not None: c["was_amount"] = was
    return c

RULES = [
 {"file": "no-grunnbelop-2026-05-01", "country": "NO", "title": "Norway: the National Insurance basic amount (grunnbeløpet, G) from 1 May 2026, the average G for 2026, and multiples of G used by employers",
  "issuer_of_rule": "Government of Norway (Arbeids- og inkluderingsdepartementet), trygdeoppgjøret 2026; Meld. St. 10 (2025-2026); NAV; Skatteetaten for the multiples",
  "source_url": "https://www.regjeringen.no/no/aktuel/trygdeopgjoret-er-klart-okt-kjøpekraft-for-pensjonister-og-trygdede/id3160284/",
  "source_document": "Regjeringen, 'Trygdeoppgjøret er klart' (2026); NAV, https://www.nav.no/grunnbelop; Skatteetaten, 'Oppdatert grunnbeløp i folketrygden fra 1. mai 2026'",
  "effective_from": "2026-05-01", "effective_to": None,
  "changes": "Every 1 May, after the trygdeoppgjør; not on 1 January. The next G takes effect on 2027-05-01.",
  "cells": [cell("g", "grunnbeløpet (G), from 1 May 2026", 136549, "NOK", 130160),
            cell("g_average_2026", "average G for calendar year 2026 (lower than G because G changes on 1 May)", 134419, "NOK", 128116),
            cell("g_3_5", "3/5 G (a limit Skatteetaten names for employer loans)", 81929, "NOK"),
            cell("g_6", "6 G (a limit Skatteetaten names for the extra holiday-pay base)", 819294, "NOK"),
            cell("g_12", "12 G", 1638588, "NOK")],
  "notes": "Regjeringen: \"Grunnbeløpet i folketrygden øker fra 130 160 kroner til 136 549 kroner fra 1. mai 2026\" and \"Ny gjennomsnittlig G for 2026 er 134 419 kroner\"; Meld. St. 10 gives the 2025 average G as 128 116. Skatteetaten: \"Per 1. mai 2026 utgjør 3/5 G kroner 81 929\", \"6 G kroner 819 294\", \"12 G kroner 1 638 588\".",
  "does_not_establish": ["any person's benefit or pension", "amounts before 1 May 2026 (from January to April 2026 the G was 130 160)", "the G from 1 May 2027"]},
 {"file": "se-basbelopp-2026", "country": "SE", "title": "Sweden: prisbasbelopp, förhöjt prisbasbelopp and inkomstbasbelopp for 2026",
  "issuer_of_rule": "Government of Sweden (Socialdepartementet); SFS 2025:1002 for the inkomstbasbelopp",
  "source_url": "https://regeringen.se/artiklar/2025/09/prisbasbelopp-for-2026-faststallt/",
  "source_document": "Regeringen, 'Prisbasbelopp för 2026 fastställt'; SFS 2025:1002, Förordning om inkomstbasbelopp för år 2026",
  "effective_from": "2026-01-01", "effective_to": "2026-12-31", "changes": "Each 1 January.",
  "cells": [cell("pbb", "prisbasbelopp", 59200, "SEK", 58800), cell("pbb_hojt", "förhöjt prisbasbelopp", 60500, "SEK", 60000),
            cell("ibb", "inkomstbasbelopp", 83400, "SEK")],
  "notes": "Regeringen: \"Regeringen har fastställt prisbasbeloppet till 59 200 kronor för år 2026\", the förhöjt prisbasbelopp 60 500; \"Prisbasbeloppet för 2025 är 58 800 kronor. Det förhöjda prisbasbeloppet för 2025 är 60 000 kronor.\" SFS 2025:1002: \"Inkomstbasbeloppet ... ska vara 83 400 kronor för år 2026.\"",
  "does_not_establish": ["any person's benefit, pension or tax", "amounts for 2027"]},
 {"file": "se-basbelopp-2027", "country": "SE", "title": "Sweden: prisbasbelopp, förhöjt prisbasbelopp and inkomstbasbelopp for 2027",
  "issuer_of_rule": "Government of Sweden (Socialdepartementet)",
  "source_url": "https://regeringen.se/pressmeddelanden/2026/09/prisbasbeloppfor-2027-faststallt/",
  "source_document": "Regeringen, 'Prisbasbelopp för 2027 fastställt' (2026-09); 'Inkomstbasbelopp och inkomstindex för år 2027 fastställt' (2026-11-12)",
  "effective_from": "2027-01-01", "effective_to": "2027-12-31", "changes": "Each 1 January.",
  "cells": [cell("pbb", "prisbasbelopp", 59600, "SEK", 59200), cell("pbb_hojt", "förhöjt prisbasbelopp", 60900, "SEK", 60500),
            cell("ibb", "inkomstbasbelopp", 86600, "SEK", 83400)],
  "notes": "Regeringen: \"Regeringen har fastställt prisbasbeloppet till 59 600 kronor för år 2027\" and the förhöjt prisbasbelopp \"till 60 900 kronor för år 2027\"; \"Inkomstbasbeloppet för år 2027 har fastställts till 86 600 kronor.\"",
  "does_not_establish": ["any person's benefit, pension or tax", "amounts for 2026 or 2028"]},
 {"file": "ch-ahv-bvg-3a-2026", "country": "CH", "title": "Switzerland: AHV/IV minimum and maximum pension, BVG entry threshold and coordination deduction, pillar 3a maximum deductions for 2026",
  "issuer_of_rule": "Swiss Federal Council; Federal Social Insurance Office (BSV), press release of 2026-10-02 giving the 2026 and 2027 amounts",
  "source_url": "https://www.bsv.admin.ch/de/newnsb/BqB41FVYi5FB",
  "source_document": "BSV, 'AHV/IV-Minimalrente steigt um 20 Franken', 2026-10-02",
  "effective_from": "2026-01-01", "effective_to": "2026-12-31", "changes": "Usually every two years on 1 January; last on 2025-01-01, next on 2027-01-01. The 2025 and 2026 amounts are the same.",
  "cells": [cell("ahv_min", "AHV/IV minimum full pension", 1260, "CHF", unit="per month"), cell("ahv_max", "AHV/IV maximum full pension", 2520, "CHF", unit="per month"),
            cell("bvg_entry", "BVG entry threshold (minimum annual salary)", 22680, "CHF"), cell("bvg_coord", "BVG coordination deduction", 26460, "CHF"),
            cell("p3a_with", "pillar 3a maximum deduction, with a second-pillar pension fund", 7258, "CHF"),
            cell("p3a_without", "pillar 3a maximum deduction, without a second-pillar pension fund", 36288, "CHF"),
            cell("ahv_min_contrib", "minimum AHV/IV/EO contribution, self-employed and non-employed", 530, "CHF")],
  "notes": "From the 2026 column of the BSV release of 2026-10-02.",
  "does_not_establish": ["any person's pension or contribution", "amounts for 2027"]},
 {"file": "ch-ahv-bvg-3a-2027", "country": "CH", "title": "Switzerland: AHV/IV minimum and maximum pension, BVG entry threshold and coordination deduction, pillar 3a maximum deductions for 2027",
  "issuer_of_rule": "Swiss Federal Council; Federal Social Insurance Office (BSV), press release of 2026-10-02",
  "source_url": "https://www.bsv.admin.ch/de/newnsb/BqB41FVYi5FB",
  "source_document": "BSV, 'AHV/IV-Minimalrente steigt um 20 Franken', 2026-10-02",
  "effective_from": "2027-01-01", "effective_to": "2027-12-31", "changes": "Adjusted on 2027-01-01 by the mixed index (about 1.59 percent); the first change since 2025-01-01.",
  "cells": [cell("ahv_min", "AHV/IV minimum full pension", 1280, "CHF", 1260, unit="per month"), cell("ahv_max", "AHV/IV maximum full pension", 2560, "CHF", 2520, unit="per month"),
            cell("bvg_entry", "BVG entry threshold (minimum annual salary)", 23040, "CHF", 22680), cell("bvg_coord", "BVG coordination deduction", 26880, "CHF", 26460),
            cell("p3a_with", "pillar 3a maximum deduction, with a second-pillar pension fund", 7373, "CHF", 7258),
            cell("p3a_without", "pillar 3a maximum deduction, without a second-pillar pension fund", 36864, "CHF", 36288),
            cell("ahv_min_contrib", "minimum AHV/IV/EO contribution, self-employed and non-employed", 541, "CHF", 530)],
  "notes": "BSV: \"Damit steigt die Minimalrente der AHV/IV von 1260 auf 1280 Franken pro Monat\"; \"Der Koordinationsabzug wird von 26 460 auf 26 880 Franken erhöht\"; the release's table gives the other amounts for 2026 and 2027.",
  "does_not_establish": ["any person's pension or contribution", "amounts for 2026 or 2028"]},
 {"file": "dk-satsregulering-2026", "country": "DK", "title": "Denmark: satsreguleringsprocent, tilpasningsprocent and satstilpasningsprocent for the fiscal year 2026",
  "issuer_of_rule": "Danish Ministry of Finance, Bekendtgørelse nr. 1056 af 25. august 2025",
  "source_url": "https://www.retsinformation.dk/eli/lta/2025/1056/pdf",
  "source_document": "BEK nr 1056 af 25/08/2025, Bekendtgørelse om satsreguleringsprocenten, tilpasningsprocenten og satstilpasningsprocenten for finansåret 2026",
  "effective_from": "2026-01-01", "effective_to": "2026-12-31", "changes": "Each fiscal year; many transfer amounts are adjusted by these percentages on 1 January.",
  "cells": [{"role": "sats", "item": "satsreguleringsprocent", "value_pct": 4.5}, {"role": "tilpasning", "item": "tilpasningsprocent", "value_pct": 2.8},
            {"role": "satstilpasning", "item": "satstilpasningsprocent", "value_pct": 2.5}],
  "notes": "§ 1: \"Satsreguleringsprocenten for finansåret 2026 udgør 4,5\"; § 2: tilpasningsprocenten 2,8; § 3: satstilpasningsprocenten 2,5.",
  "not_yet_sourced": "The 2027 percentages: a news report gives a satsreguleringsprocent of 2.6 for 2027, but the 2027 bekendtgørelse was not read, so no 2027 file is written.",
  "does_not_establish": ["any adjusted amount (each law states its own rounding)", "the percentages for 2027"]},
]

def build(r):
    d = {"rule_id": "frc:world:" + r["file"], "country": r["country"], "title": r["title"], "issuer_of_rule": r["issuer_of_rule"],
         "source_url": r["source_url"], "source_document": r["source_document"], "read_on": "2026-12-06",
         "effective_from": r["effective_from"], "effective_to": r["effective_to"], "changes": r["changes"], "cells": r["cells"],
         "contract": {"required_qualifiers": ["the country", "the year or the date from which the amount applies", "the currency"],
                      "does_not_establish": r["does_not_establish"] + ["tax, legal or financial advice"]},
         "notes": r["notes"], "machine_readable_by": MR, "verify": "https://financeratecalc.com/verify.html"}
    if r.get("not_yet_sourced"): d["not_yet_sourced"] = r["not_yet_sourced"]
    d["sha256"] = hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    return d

def main():
    out = {}
    for r in RULES:
        d = build(r); out[r["file"] + ".json"] = json.dumps(d, indent=1, ensure_ascii=False) + "\n"
    idx = {"what": "Base amounts outside the United States, each with its currency, effective dates and the official document it was read from.",
           "rules": [{"rule_id": json.loads(t)["rule_id"], "country": json.loads(t)["country"], "title": json.loads(t)["title"],
                      "url": "https://financeratecalc.com/rules/world/" + f, "effective_from": json.loads(t)["effective_from"],
                      "effective_to": json.loads(t)["effective_to"], "sha256": json.loads(t)["sha256"]} for f, t in out.items()]}
    out["index.json"] = json.dumps(idx, indent=1, ensure_ascii=False) + "\n"
    if "--check" in sys.argv:
        bad = [f for f, t in out.items() if not os.path.exists(os.path.join(W, f)) or open(os.path.join(W, f), encoding="utf-8").read() != t]
        if bad: raise SystemExit("rules/world is not current: " + ", ".join(bad) + "; run scripts/build_world_rules.py")
        print(f"rules/world is current: {len(RULES)} rule files"); return
    os.makedirs(W, exist_ok=True)
    for f, t in out.items(): open(os.path.join(W, f), "w", encoding="utf-8").write(t)
    print(f"wrote {len(RULES)} rule files and rules/world/index.json")

main()
