"""Run: python3 rulecheck/tests/test_rulecheck.py — standard library only."""
import datetime, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); RC = os.path.join(HERE, "..", "rulecheck.py")
CASES = [  # (file content, today, expected class for the value, value)
  ("const CONFORMING_LIMIT = 806500;  // conforming loan limit", "2026-10-18", "presented_as_current", "806500"),
  ("The 2025 conforming loan limit was $806,500.", "2026-10-18", "dated_correct", "806,500"),
  ("FHA floor: $498,257 (2025)", "2026-10-18", "presented_as_current", "498,257"),
  ("The FHA loan limit is $726,200 in most counties.", "2026-10-18", "role_misuse", "726,200"),
  ("Loans at or below $726,200 pay 0.55% annual MIP.", "2026-10-18", None, "726,200"),
  ("2026 conforming loan limit: $832,750", "2026-10-18", "expiring", "832,750"),
  ("Current conforming loan limit: $832,750", "2027-01-02", "presented_as_current", "832,750"),
  ("The 2026 conforming loan limit was $832,750.", "2027-01-02", "dated_correct", "832,750"),
  ("Was $806,500 in 2025, now $832,750 (conforming loan limit).", "2026-10-18", "changelog", "806,500"),
  ("VA funding fee: 2.3% for first use", "2026-10-18", "presented_as_current", "2.3%"),
  ("// 2025 contribution limits\nconst LIMITS_2025 = {\n  traditional401k: 23500,\n};", "2026-12-05", "dated_correct", "23500"),
  ("export const TAX_YEAR = 2025;\n\n\n\nexport const CONTRIBUTION_LIMITS = {\n  '401k': { under50: 23_500, over50: 31_000 },\n};", "2026-12-05", "presented_as_current", "23_500"),
  ("Social Security wage base: $176,100", "2026-12-05", "presented_as_current", "176,100"),
  ("FEIE_MAX = 130000  # foreign earned income exclusion", "2026-12-05", "presented_as_current", "130000"),
  ("Foreign earned income exclusion for 2026: $132,900", "2026-12-05", "expiring", "132,900"),
  ('{\n "item": "foreign earned income exclusion",\n "limit_usd": 132900,\n "match": "foreign earned income exclusion",\n "added": "2026-12-05",\n "was_usd": 130000\n}', "2026-12-05", "changelog", "130000"),
  ("previous_feie = 130000  # foreign earned income exclusion", "2026-12-05", "changelog", "130000"),
  ("ROTH_PHASEOUT_SINGLE_START = 150000  # Roth IRA income limit", "2026-12-06", "presented_as_current", "150000"),
  # 0.4.0: state minimum wages (a wage keyword and the state name are both required)
  ("Michigan minimum wage: $13.73 per hour", "2026-12-06", "expiring", "13.73"),
  ("Michigan minimum wage: $13.73 per hour", "2027-01-02", "presented_as_current", "13.73"),
  ("In 2026 the Michigan minimum wage was $13.73.", "2027-01-02", "dated_correct", "13.73"),
  ("Michigan minimum wage rose from $13.73 to $15.00.", "2027-01-02", "changelog", "13.73"),
  ("Our Michigan store sells the mug for $13.73.", "2027-01-02", None, "13.73"),
  ("The minimum wage here is $13.73 per hour.", "2027-01-02", None, "13.73"),
  ("minimum_wage = {\n  'michigan': 13.73,\n  'ohio': 11.00,\n}", "2027-01-02", "presented_as_current", "13.73"),
  ("Nebraska minimum wage: $15.00", "2027-01-02", "presented_as_current", "15.00"),
  ("Illinois minimum wage: $15.00", "2027-01-02", None, "15.00"),
  ("Nebraska and Illinois\nIllinois minimum wage: $15.00", "2027-01-02", None, "15.00"),
  ("Nebraska minimum wage: $15.26", "2027-01-02", None, "15.26"),
  ("Washington minimum wage is $17.13 an hour; 15 employees work here.", "2027-01-02", "presented_as_current", "17.13"),
]
fails = 0
for i, (text, today, want, val) in enumerate(CASES):
    d = tempfile.mkdtemp(); open(os.path.join(d, "f.md"), "w").write(text + "\n")
    out = os.path.join(d, "o.json")
    subprocess.run([sys.executable, RC, "--path", d, "--today", today, "--fail-on", "never", "--json", out, "--warn-days", "120"], capture_output=True)
    got = [f["class"] for f in json.load(open(out))["findings"] if val.replace(",", "").replace("%", "") in f["value"].replace(",", "").replace("%", "").replace("$", "")]
    ok = (want is None and not any(g in ("presented_as_current", "role_misuse") for g in got)) or (want in got)
    fails += not ok
    print("PASS" if ok else "FAIL", i, want, got, "|", text)
print(len(CASES) - fails, "/", len(CASES)); sys.exit(1 if fails else 0)
