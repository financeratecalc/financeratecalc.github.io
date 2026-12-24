# A seismograph for car loan law

Registered 2026-12-24, before any run. The definition is the docstring of `scripts/auto_law_seismograph.py` at the commit that added this file:

```
Can loan files show that a state changed its law, without reading the law or the news? An alarm for sudden moves of a ceiling.

Definition, fixed before this reading was run. The files are the trusts and first filings of scripts/auto_new_years.py. Used cars,
not subvented, score 300 to 659, loans originated from 2019-01, all states and the District of Columbia, counted by state, quarter
of origination, age of the car (year of the loan minus model year, 0 to 7) and rate in half-point steps.
For each state, age and line L (10% to 29.5%), and each quarter q with four quarters on both sides:
  share    of loans above L in the four quarters from q, and in the four before it; at least 100 loans on each side.
  jump     the change of that share minus the change of the same share in all other states together (at least 1,000 loans a side).
  sudden   the same difference between q and the quarter before it alone, at least 30 loans in each.
  wall     before q (a ceiling lifted) or from q (a ceiling set or lowered): the step ending at L holds at least 30 loans, no fewer
           than the step below it, and at least five times the step above it (an empty step counts as one).
  alarm    jump of 20 points or more, up with the wall before or down with the wall after, and sudden of 10 points or more in the
           same direction. A state's alarms are ranked by the size of the jump; the largest names its quarter.
Known when this was written: North Carolina changed its ceilings on 1 October 2023 and the loans show it (data/auto-law-moves.json).
No other change of a state's dealer car loan ceiling since 2019 is known to the writer.

Expectations written before the run, each reported either way:
  S1  North Carolina alarms, and its largest alarm names the fourth quarter of 2023 or the quarter next to it.
  S2  at most 8 of the 51 alarm.
  S3  of the alarmed states other than North Carolina, at least half turn out, when looked up after the run, to have changed a
      limit on dealer-arranged car loans that took effect within two quarters of the alarm.
What it cannot establish: that a law caused a move. A large lender entering a state, or changing its own policy, can do the same,
and only loans sold into securities filed with the SEC are seen. No figure for a shelf, a trust or a lender.

    python3 scripts/auto_law_seismograph.py --list L | --shard K N L OUT | --combine DIR L OUT | --selftest
```

## Result (2026-12-24), written after it

368 of 368 trusts, 3,268,096 loans, 48 jurisdictions tested. **Two of three held.** S1 held: North Carolina, fourth quarter of 2023. S2 held: 4 alarmed (North Carolina, Missouri, Arkansas, Kansas). S3 did not hold: no change of law found for the other three. One North Carolina alarm (age 3, line 20%, first quarter of 2023) rests on the rise in the other states, not on a fall in North Carolina.
