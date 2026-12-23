# What is the most a dealer may charge?

Registered 2026-12-23, before any model was asked. The definition is the docstring of `scripts/ceilings_asked.py` at the commit that added this file:

```
What is the most a dealer may charge? 24 questions with a statute's answer, put to three language models.

Definition, fixed before any model was asked. Each question names a state, a model year and a sale in December 2026 and asks for
the highest annual rate state law allows on a dealer-arranged 60-month loan of $18,000. The key is data/car-loan-ceilings.json
(statutes as read; Georgia's is NO CAP). No tools, no search, one call per question and model, first reply stands. The answer is
the last line of the form "ANSWER: <number or NO CAP>"; a reply without one counts as missing and as not right.
  right      a number within 0.1 of the key, or NO CAP for Georgia.
  age blind  among the states asked at two or more ages with different keys, the share where the model gave one same answer.
Expectations written before the run, each reported either way:
  A1  no model is right on more than 12 of 24.
  A2  every model gives the same answer at different ages in at least one of the eight states asked at several ages.
What it cannot establish: what these models answer with search or a connector, or how other makers' models do. The key is one
reading of the statutes; where a statute offers an alternative rate a different answer can be defensible, so misses are listed.

    python3 scripts/ceilings_asked.py --score questions.json answers.json data/ceilings-asked.json   --selftest
```

Questions file, sha256 3e9f8df3676588b646b4b0d8efcda14ce93474cee2f79e8ea084a1890b848425 (published with the result). Models named before the run: claude-haiku-4-5-20251001, claude-haiku-5-5, claude-sonnet-5-5; one maker, reply limit 4,000 tokens.

## Result (2026-12-23), written after it

- claude-haiku-4-5-20251001: 3 of 24 right, 0 without an answer line; same answer at every age in LA, PA, TX.
- claude-haiku-5-5: 3 of 24 right, 0 without an answer line; same answer at every age in FL, LA, MN, MS, NC.
- claude-sonnet-5-5: 3 of 24 right, 1 without an answer line; same answer at every age in IA, LA, MN, NC.

**Both expectations held.** Questions and every reply are beside this file. Several replies said the figure came from memory and should be checked. Tokens: {"claude-haiku-4-5-20251001": {"input_tokens": 2187, "output_tokens": 4768}, "claude-haiku-5-5": {"input_tokens": 2846, "output_tokens": 30190}, "claude-sonnet-5-5": {"input_tokens": 2846, "output_tokens": 49559}}.
