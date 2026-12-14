# Auto loans by vehicle model: definition registered before the first run

Registered 2026-12-14, before any file was read for this reading.

The definition is the docstring of `scripts/auto_vehicle_load.py` at the commit that adds this file. In short:

- Not measured: how often a model is bought with a loan. The files hold only loans sold into securities, and a maker's own
  finance arm files its own makes. No loan count is compared with sales.
- Measured, inside one shelf only: the share of a model's loans written above the median rate of like loans (same shelf,
  new or used, score band); the share above the shelf's median loan-to-value; the median term and the share of terms of
  73 months and over; the median amount financed.
- A model or make needs 1,000 loans. Names are as filed, upper-cased, letters and digits only. Name order, no ranking.
- Shelves, trusts, window, subvention rule and bureau-score rule: those of `scripts/auto_offer_distribution.py`.

Expectation written before the run, to be checked against it and reported either way: models with a median term of 73
months or more will also show a share above the shelf's median loan-to-value greater than one half.

The first output stands. Any later change to the definition is recorded here as a dated addendum, with the earlier file kept.
