# Held-out challenges for the sentence checker

Anyone can test `check_claim_contract` (rule mode) with sentences of their own and keep the answers until the checker has run.
Scores are listed at https://financeratecalc.com/blind-tests.html.

## 1. Send sentences and commitments

Add one folder with one file, `fixtures/held-out/challenges/<your-name>/sentences.json`, by pull request
(`<your-name>`: lowercase letters, digits, hyphens). 1 to 60 cases.

```json
{
 "author": "Your Name",
 "what": "one line on what the set tries",
 "cases_detail": [
  {
   "id": "A01",
   "tool": "check_claim_contract",
   "input": { "passport_id": "frc:rule:irs-retirement-plan-limits-2027",
              "proposed_sentence": "For 2027, the 401(k) elective deferral limit is $25,500." },
   "commitment_sha256": "<64 hex>"
  }
 ]
}
```

`commitment_sha256` is the SHA-256 of the UTF-8 string `<salt>|<id>|<expected_status>|<receipt|no-receipt>`:
`salt` is 32 random hex characters of your own per case; `expected_status` is `pass`, `needs_qualifier` or `block`;
`receipt` means you expect a passing result to carry a rule receipt. Rule ids and tables: `rules/index.json`.

## 2. The run

When the pull request is merged, `scripts/blind_challenge.mjs` runs the checker once on your file and commits `run.json`
beside it: the raw verdicts, the server version and the commit it ran on. Nobody edits the checker between your file
arriving and that run; the run is deterministic, so you can reproduce it from the commit. `run.json` is never overwritten.

## 3. Reveal

Add `reveal.json` to the same folder by a second pull request:

```json
{ "cases": [ { "id": "A01", "salt": "<your salt>", "expected_status": "pass", "receipt": "receipt",
               "reason": "optional: why you expect this" } ] }
```

Every commitment is recomputed and `score.json` is written. A case whose commitment does not recompute is not counted.

## What happens to disagreements

A disagreement is judged by a person against the rule file, not against the checker, and the finding is written into
https://financeratecalc.com/corrections.html with your name if you want it there: a fault of the checker is fixed and
logged, and an expected verdict we think is wrong is logged with the reason. After the checker has been changed in
response to a set, that set is marked used and is not scored again.

No pull request? Send the file to press@financeratecalc.com.
