# Where car loan rates stop

Registered 2026-12-23 in the docstring of `scripts/auto_rate_walls.py` (commit e5a4164ab), before the statutes of the eleven states named in W1 and W2 were read:

```
Where do car loan rates stop? Walls in the rate counts of data/auto-cap-rehearsal.json, state by state.

A wall is a half-point step (above x-0.5, up to x) with at least 100 loans, at least as many as the step below it, and at least
five times as many as the step above it (an empty step counts as one). Steps from 10% to 39.5%.

The walls were seen on 2026-12-23 before this text was written, so they are not a prediction. What was not known is the law of
the states below, whose statutes this site had not read. Written before reading them:
  W1  in at least 3 of the 5 unread states with a wall below 30% (Maine 18, Rhode Island 18 and 21, Hawaii 24, West Virginia 25,
      Wyoming 21) a statute names that same percentage as a limit that can apply to a dealer-arranged car loan.
  W2  in at least 5 of the 6 unread states with 10,000 loans or more and no wall below 30% (California, Kansas, Nevada, New
      Jersey, New Mexico, Tennessee) the statute for dealer-arranged car contracts sets no fixed ceiling below 30%.
Left out because a text had already been seen: Vermont and the District of Columbia.
What it cannot establish: why rates stop at a line. A statute, a lender's own policy, or a buyer of the loans could each do it.
Only loans sold into securities filed with the SEC are seen, so loans above a line may exist elsewhere.

    python3 scripts/auto_rate_walls.py [--check | --selftest]
```

## Result (2026-12-23), written after it

**Both held.** W1: 4 of 5 (Maine, Rhode Island, Hawaii, Wyoming; not West Virginia, whose section names 18%). W2: 5 of 6 (Kansas, Nevada, New Jersey, New Mexico, Tennessee; California not settled and not counted). Texts and sources: `data/auto-rate-walls-statutes.json`.
