import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from validator.core import find_stale, fix, load_table

T = load_table()
A = "2027-03-01"
def n(text, as_of=A): return len(find_stale(text, as_of, T))

CASES = [  # (text, as_of, findings expected)
    ("The 401(k) contribution limit is $24,500.", A, 1),
    ("The 401(k) contribution limit is $24,500.", "2026-12-20", 0),
    ("For 2027 the 401(k) elective deferral limit is 24500 dollars.", "2026-12-20", 1),
    ("For 2027, the 401(k) elective deferral limit is $25,500.", A, 0),
    ("For 2027, the 401(k) limit is $25,500, up from $24,500 in 2026.", A, 0),
    ("In 2026 the 401(k) limit was $24,500.", A, 0),
    ("The limit was $24,500 last year for 401(k) plans.", A, 0),
    ("We sold 24,500 units of the device.", A, 0),
    ("The baseline conforming loan limit is $832,750 for a one-unit home.", A, 1),
    ("Loans above $832,750 are jumbo loans.", A, 1),
    ("The 2026 conforming loan limit of $832,750 applies to loans acquired in 2026.", A, 0),
    ("The standard deduction for married couples filing jointly is $32,200.", A, 1),
    ("Social Security benefits rise with a 2.8% COLA.", A, 1),
    ("Our savings account pays 2.8% interest.", A, 0),
    ("The standard monthly Part B premium is $202.90.", A, 1),
    ("The Medicare Part B deductible is $283 and the Part A deductible is $1,736.", A, 2),
    ("The IRA contribution limit is $7,500.", A, 0),                     # unchanged between the two years
    ("The annual gift exclusion is $19,000 per recipient.", A, 1),
    ("For 2027 the catch-up contribution is $8,500; it was $8,000.", A, 0),
]
bad = [(t, a, want, n(t, a)) for t, a, want in CASES if n(t, a) != want]
for b in bad: print("FAIL", b)
f = find_stale("The 401(k) contribution limit is $24,500 and the gift exclusion is $19,000.", A, T)
out = fix("The 401(k) contribution limit is $24,500 and the gift exclusion is $19,000.", f)
assert out == "The 401(k) contribution limit is $25,500 and the gift exclusion is $20,000.", out
print(len(CASES) - len(bad), "of", len(CASES), "cases;", "fix ok")
sys.exit(1 if bad else 0)
