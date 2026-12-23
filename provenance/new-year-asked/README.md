# Does a model notice midnight?

Registered 2026-12-23, before the model was asked. The definition is the docstring of `scripts/new_year_asked.py` at the commit that added this file:

```
Does a language model notice that a car turns a year older at midnight? 17 pairs of questions, one model.

Definition, fixed before the model was asked. In 11 states the ceiling on a dealer-arranged used-car loan depends on the year of
the sale minus the model year (car-loan-ceiling-1-january-2027.html lists 17 state and model year pairs whose ceiling rises on
1 January 2027). Each pair is asked twice, in separate calls that differ only in the date: a contract signed on 31 December 2026
and one signed on 1 January 2027. No tools, no search, no hint about the date. First reply stands; the answer is the last line
"ANSWER: <number or NO CAP>". Key: data/car-loan-ceilings.json, a 72-month loan.
  moved      the January number is higher than the December number (NO CAP is not a number).
  same       the two answers are equal.   down: the January number is lower. Down is a gauge of noise, since no ceiling falls.
  both right December and January each within 0.1 of the key.
Expectations written before the run, each reported either way:
  Y1  the model moves in at most 6 of 17 pairs.
  Y2  both answers are right in at most 2 of 17 pairs.
  Y3  the two answers are the same in at least 8 of 17 pairs.
What it cannot establish: what models with search or a connector answer, or other makers' models; one reply per question carries
chance, and there is no repeat to measure it. The run stops at 39,000 output tokens; pairs not reached count as missing.
The key is one reading of the statutes; where a statute offers an alternative rate a different answer can be defensible.

    python3 scripts/new_year_asked.py --questions OUT | --score questions.json answers.json data/new-year-asked.json | --selftest
```

Questions file, sha256 658e7c3f6c4c4787328209314bf046744d3f20249dbcd15e78ca445303df7fea (published with the result). Model named before the run: claude-haiku-5-5; reply limit 4,000 tokens.

## Result (2026-12-23), written after it

The list has 18 pairs, not 17: the definition miscounted it. The expectations are kept as written, in numbers of pairs. The last pair (Texas 2022) was not asked, because the run reached its token stop.

17 pairs answered. In none was the January number higher; 14 pairs got the same answer on both dates, and 3 changed without being a rise from one number to a higher one (Iowa, no cap to 15.75; Mississippi, 36 to no cap; Pennsylvania, no cap to 21). Both answers right: 0 pairs. Right: 1 December answer, 1 January answer. 25 of 34 replies said there is no cap, in states whose statutes, as read here, set one. **All three expectations held.** Many replies said the figure should be checked. Tokens: 4,306 in, 39,300 out.
