# FinanceRateCalc sentence checks as verdict records

A second implementation of the writer side of draft-wright-verdict-record-04 (Darren Wright, Sencor): the
FinanceRateCalc sentence checker returns its result as a verdict record, and this directory holds 23 such records in the
vector file format of https://github.com/diggertydog/verdict-record-test-vectors, with what a checker must hold to run
the check again.

## What a record says

`check_claim_contract` on https://frc-mcp.ziyetis.workers.dev (free, no key), called with a rule table id, a sentence and
`"verdict_record": true`, also returns `verdict_record.record_b64`: the bytes of a record of kind `check-run`.

| Member | Value |
|---|---|
| `body.claim.text` | the sentence checked |
| `body.rule_id`, `body.as_of` | the table the sentence was checked against; the date used where the sentence gives none |
| `evidence[0]` | the rule bundle: the index and every published rule table in one item (eleven tables in the records here; fifteen from release 1.64.0) (`spec/rule-bundle-1.md`, https://financeratecalc.com/rules/bundle.json) |
| `check.rule` | `https://financeratecalc.com/spec/sentence-check-rule-1.md;impl=<release>;sha256=<digest of worker/index.js>` |
| `check.inputs` | `claim`, `rule_id`, `as_of` from body; `tables` bound to `evidence[0]` with pointer `""` |
| `check.result` | `{"codes": [...], "verdict": "pass" / "needs_qualifier" / "block"}` |

The record is not signed here. The draft leaves signing and the time bound to the container.

## The vectors

- `vectors/frc-x01` to `frc-x19`: one record per sentence of the set Konrad Gruszka wrote against the published tables
  (`fixtures/held-out/external-konrad-gruszka-*`, named with his permission). Ten pass, one needs a qualifier, eight block.
  Three of these results are known to be wrong answers of the checker at the time of his test (X13, X14, X19; since
  fixed in the checker, and the records here are issued by release 1.63.0, so they state the corrected results).
  A record shows that the rule gave its result on the cited tables. It does not show that the rule is right.
- `frc-live-01`: a record issued by the live server on 29 November 2026, as returned. Released by the reference checker
  on its first run.
- `frc-n01`: the result changed after the fact. Expected: refused, FAIL at step 3.
- `frc-n02`: the rule name binds another source digest. Expected: held, NOT RUN at step 3.
- `frc-n03`: a policy that reads inputs from evidence only. Expected: held, NOT RUN at step 3.

Each vector gives `expected` for a checker that holds `held_frc_sentence_check.py`, and
`expected_without_the_held_module` for one that does not (held: the format and the rule are not held).

## Running them

With the reference checker at commit ef6be3d, Python 3 and Node 20 or later:

    python3 vrcheck.py --hold <this directory>/held_frc_sentence_check.py <this directory>/vectors/frc-x01.json

`held_frc_sentence_check.py` holds the bundle format and the rule under the one name that carries the digest of
`impl/frc-mcp-1.63.0.js`. `rerun.mjs` loads that source and answers its requests for rule tables from the cited bundle.
Nothing is read from the network.

The records here bind release 1.63.0. A record issued by a later release names that release and its source digest; its source is `worker/index.js` at that release's commit, and `worker/release.json` gives the current digest.

## First run

`first-run-2026-11-29.json` is the reference checker's output on frc-x01 to frc-x19 the first time they were run, before
any change to the records or the module: 19 of 19 released with the module, 19 of 19 held without it. The three negative
vectors were written after that run and gave their expected states on their first run.

This is not a blind implementation. It was written from the -03 XML in the vectors repository, that repository's list
of -04 changes, a summary of the posted -04 text, and the held-module interface of `vrcheck.py`. The reference checker
was available while the writer was written.

## Where the text made us decide something

1. **A system that is not a model.** Section 2.2 gives a system actor `model` and `model_version`. The checker is a
   program of fixed patterns. We wrote the program's name and release there; the text does not say what a
   deterministic program writes.
2. **The clock.** The check had one clock read: a MIP sentence with no case date used today's date. Since a re-run
   reads no clock, that date became a stated input, `as_of`. Writing the record found it.
3. **One input, several items.** The check reads eleven tables. An input binds to one evidence entry, so the tables are
   bundled into one item with a format of its own. A rule over a set of items has no other way to name its inputs.
4. **A writer with no memory.** The server keeps no state, so it cannot know an earlier version of "the same" check.
   Every record has a fresh random key and version 1. Two checks of one sentence are two unrelated records. The text
   does not say whether a key is meant to identify the question or the answer.
5. **A sentence as an input under an evidence-only policy.** With `claim.text`, the rule reads the sentence from body,
   so an evidence-only policy holds every such record (frc-n03). To bind it to evidence the sentence must be an item,
   and a plain-text item can be bound only by its digest, since a pointer needs JSON. Is a one-member JSON wrapper the
   intended form for a text claim that a rule reads?
6. **Integers only.** Results with fractions (3.6%) cannot be numbers in a record. Our result holds strings only and the
   values stay in the evidence. No difficulty, noted because a writer meets it at once.

## Run by the draft's author

On 1 December 2026 Darren Wright, the author of draft-wright-verdict-record, wrote that he ran the 23 records here
through the reference checker at commit ef6be3d, holding `held_frc_sentence_check.py`, and that each gave the state
its file states: `frc-live-01` and `frc-x01` to `frc-x19` released; `frc-n01` refused at step 3; `frc-n02` and
`frc-n03` held at step 3. This is his statement in an e-mail, recorded here with his name; we have not seen his
output files. He also wrote that -05 of the draft names this checker as a second implementation, described as a
writer that issues records and does not check them. That text is his to publish, and this note does not stand in
for it.
