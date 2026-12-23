# Rehearse a rate cap

Registered 2026-12-23, before any run. The definition is the docstring of `scripts/auto_cap_rehearsal.py` at the commit that added this file:

```
Rehearse a rate cap: how many filed car loans in each state are above any ceiling a bill might write.

Definition, fixed before this reading was run. The files are the trusts and first filings of scripts/auto_new_years.py. Loans
originated from 2025-01, new and used, not subvented, score 300 to 850, term 12 to 96 months, positive amount and vehicle value:
the same rules as part A of scripts/auto_ny_cap.py, for every state and the District of Columbia. Each loan is counted in one
cell (state, new or used, score band) and twice inside it:
  apr     its rate in steps of 0.5 points, so that the count above any ceiling at a half point is exact.
  add_on  the dollars per $100 of the original amount per year of the term that give the same payment, in steps of $0.50, taken
          from the rate less 0.005. This is how Texas, Florida and Georgia statutes count.
Known when this was written: New York (data/auto-ny-cap.json: 37.9% above 16%, 1.7% above $16 add-on), and used-car rates by
state without scores or terms (data/auto-state-ceilings.json).

Expectations written before the run, each reported either way:
  C1  New York comes out as in data/auto-ny-cap.json: same number of loans, both shares equal to one decimal.
  C2  at most 0.5% of all the loans are above 36% a year, the level of the federal and Illinois style limits.
  C3  among states with 5,000 loans or more, the share above 16% differs by at least 20 points between highest and lowest.
  C4  in at least 40 of the 51, the share above $16 add-on is less than a fifth of the share above 16% a year.
What it cannot establish: what would happen after a cap. Lenders may refuse, lend less, or lend at the ceiling, and dealers may
put the cost into the price of the car. Loans never sold into these securities are not seen, nor which loans a bill would reach.
Shares in states that already have a ceiling reflect it.
No figure for a shelf, a trust or a lender.

    python3 scripts/auto_cap_rehearsal.py --list L | --shard K N L OUT | --combine DIR L OUT | --selftest
```

## Result of the first run (2026-12-23), written after it

368 of 368 trusts, 1,548,908 loans. **Three of four expectations held.** C1 held: New York 30,236 loans, 37.9% and 1.7%. C2 held: no more than a trace above 36%. C3 held: Connecticut 22.7%, Mississippi 64.7%, among 38 states with 5,000 loans or more. C4 did not hold: 22 of 51, not 40. Where rates run past about 26%, the add-on reading catches many loans as well.

Seen in the counts and not registered: in New York 3,056 loans lie above 24.5% and up to 25%, and 33 in the next half point.
