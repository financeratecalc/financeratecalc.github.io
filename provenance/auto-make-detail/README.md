# Behind the scores by make: car age, amount financed, models

Registered 2026-12-20, before any run. The definition below is the docstring of `scripts/auto_make_detail.py` at the commit that added this file. The first output stands; any later change goes in a dated addendum here.

```
Behind the scores by make: how old the cars are, how much of their value is financed, and which models.

Definition, fixed before this reading was run. Known when it was written: data/auto-make-scores.json (used cars on mixed
shelves: median score by make, e.g. MERCEDESBENZ 645 below HONDA 663, TOYOTA 680, MAZDA 686). Not known: any figure here.

  files, loans   those of scripts/auto_make_scores.py (same files, checksums, filter, the same rule for make names and the
                 same definition of mixed shelves), further needing a model year and a model name. Used cars on mixed
                 shelves only.
  age            the year the loan was written less the model year, in years; bands 0-2, 3-5, 6-8, 9 and over.
  model          the model name as filed, upper-cased, letters and digits only. No names are merged.
  figures        for every make with at least 1,000 loans: loans; median score; median age of the car; share of cars aged
                 6 or over; median value of the car as filed; median rate; share of loans financing more than 110% of the
                 car's value; share with a term over 72 months; share with a second signer; and the median score inside each
                 age band that has at least 200 loans of that make.
                 For every make and model with at least 1,000 loans: loans, shelves contributing, median score, median age,
                 median value, median rate.
                 Makes and models in name order. No ranking.
  order          no figure for a shelf, a trust or a lender.

Expectation written before the run, reported either way: for MERCEDESBENZ and for BMW the median score in the age band
"9 and over" is below the median score in the age band "0-2".

What it cannot establish: how easy it is to be approved for a loan on any car. Refused applications are not in the files, nor
are loans that banks and credit unions kept. A model name is whatever the issuer typed; one model can appear under several
spellings and is then split over several rows.

    python3 scripts/auto_make_detail.py --shard K N out.json   --combine DIR data/auto-make-detail.json   --selftest
```

## Result of the first run (2026-12-20), written after it

`data/auto-make-detail.json`: 47 of 47 files handled, none left out, 11 mixed shelves of 18, 624,320 used-car loans; 34 make names and 127 make-and-model names reach the minimum.

**The expectation held.** MERCEDESBENZ: median score 691 on cars aged 0-2 and 636 on cars aged 9 and over. BMW: 712 and 648.

The make's median age of car is 5 years for both, and about half of the loans on each are on cars aged 6 or over. By model the spread inside one make is wide: HONDA ACCORD 628 against HONDA RIDGELINE 754; TOYOTA CAMRY 639 against TOYOTA 4RUNNER 752. MERCEDESBENZ CCLASS: median score 604, median age 7, median rate 22.06%.

Share of loans financing more than 110% of the car's value: CHEVROLET 65%, NISSAN 65%, KIA 64%, against LEXUS 23%, TESLA 24%, VOLVO 28%.

Rows resting on few shelves (for example CHEVROLET SILVERADO, SILVERADO15 and SILVERADO1500 as three names, GMC SIERRA, MERCEDESBENZ GLC300) reflect how particular issuers type a name. The page marks every row that rests on fewer than 6 of the 11 mixed shelves and leaves it out of its sentences.

Page: `car-loan-credit-scores-by-make-and-model.html`, built by `scripts/build_car_loan_make_page.py`.
