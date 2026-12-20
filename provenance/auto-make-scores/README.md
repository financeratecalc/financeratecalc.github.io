# Which credit scores stand behind the car loans written on each make

Registered 2026-12-20, before any run. The definition below is the docstring of `scripts/auto_make_scores.py` at the commit that added this file. The first output stands; any later change goes in a dated addendum here.

```
Which credit scores stand behind the car loans written on each make?

Definition, fixed before this reading was run. Known when it was written: data/auto-rate-vehicle.json (issuers spell makes
differently; among very like loans the make goes with under 1% of the spread of rates). Not known: any figure here.

  files, loans   those of scripts/auto_rate_steps.py (same files, checksums, filter), further needing a make.
  make           the manufacturer name as filed, upper-cased, letters and digits only. Then, fixed beforehand:
                 VW is read as VOLKSWAGEN, CHEVY as CHEVROLET, MB as MERCEDESBENZ; and a name of five or more characters
                 that is the beginning of another name with more loans is counted under that longer name (CHEVROLE under
                 CHEVROLET). The merges made are listed in the output.
  mixed shelves  issuer shelves on which no single make has more than 60% of the loans read. A maker's own finance arm
                 lends on its own makes to its own kind of customer, so a make's figure over all shelves says as much about
                 who the lender is as about the make; the figure over mixed shelves compares makes inside the same lenders.
  figures        for used and for new cars separately, for every make with at least 3,000 loans, over all shelves and over
                 mixed shelves only (there with at least 1,000 loans): loans; shelves contributing; the credit score a
                 quarter, half and three quarters of the loans are at or below; the share of loans with a score under 620
                 and the share at 720 or over; the median rate; the median amount financed. The same for all makes together.
                 Makes in name order. No ranking.
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: for used cars on mixed shelves, the median score of each of AUDI, BMW,
LEXUS and MERCEDESBENZ is above the median score of all makes together.

What it cannot establish: how easy it is to be approved for a loan on any make. The files hold loans that were written and
then sold into securities; applications that were refused are not in them, and neither are loans that banks and credit unions
kept. It says who borrowed, not who could have.

    python3 scripts/auto_make_scores.py --shard K N out.json   --combine DIR data/auto-make-scores.json   --selftest
```
