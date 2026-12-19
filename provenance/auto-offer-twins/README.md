# Rates among loans matched on term, loan-to-value and state: definition registered before the run

Registered 2026-12-19. The definition is the docstring of `scripts/auto_offer_twins.py` at the commit that adds this file.

Known when it was written: `data/auto-offer-distribution.json` (rates by new or used and credit score band).
Not known: any figure of a finer cell.

Same asset files as the offer distribution (each re-fetched and its checksum compared), same loan filter, cut two ways:
new or used | score band | term band | loan-to-value band, and new or used | score band | state. A cell is written only with
at least 300 loans. No figure for a shelf, a trust or a lender.

Expectation, reported either way: in at least 60 percent of the term and loan-to-value cells the middle half of rates
(25th to 75th percentile) is narrower than in the score band cell they belong to.

A file that cannot be read, or whose checksum differs, is left out and named. The first output stands; later changes are
dated addenda here.

## Result of the first run, 2026-12-19

All 47 files were read and every checksum matched. 799,490 loans; 103 term and loan-to-value cells and 278 state cells with at
least 300 loans. The expectation held: in 70 of the 103 term and loan-to-value cells the middle half of rates is narrower than
in the score band cell they belong to. Output: `data/auto-offer-twins.json`.

From 2026-12-19 the file is read again on the day the offer distribution is refreshed (see the workflow). A page uses a twin
cell only while this file names the same base file checksum as the offer distribution it is shown beside.
