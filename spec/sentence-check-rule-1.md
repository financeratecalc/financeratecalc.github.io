# The FinanceRateCalc sentence check as a rule (version 1)

Rule name: `https://financeratecalc.com/spec/sentence-check-rule-1.md`

This page states the sentence check of the FinanceRateCalc server (`check_claim_contract`, rule sentence mode) as a rule
that another party can run again, in the terms of draft-wright-verdict-record-04, Sections 1.3 and 4.3.

## What the rule is

The rule is software. It has no description apart from its source that is complete enough to give the same result on
every sentence, so a record names the rule together with the release that ran:

    https://financeratecalc.com/spec/sentence-check-rule-1.md;impl=<release>;sha256=<SHA-256 of the release's source>

The source of a release is one file, `worker/index.js` of
https://github.com/financeratecalc/financeratecalc.github.io at that release. `worker/release.json` gives the digest of
the current release. A checker holds the rule under a name only if the source it holds has the digest in that name.

## Inputs

The rule takes exactly four inputs.

| Input | JSON type | Meaning |
|---|---|---|
| `claim` | object with exactly one member, `text`, a string | The sentence that is checked. |
| `rule_id` | string | The id of the rule table the sentence is checked against, as the tables' index gives it. |
| `as_of` | string, `YYYY-MM-DD` | The date used where the sentence states none. Only a sentence about the FHA annual MIP that gives no case-number date reads it. The rule does not read a clock. |
| `tables` | object | A rule bundle, parsed: the index and every rule table it names (format: `rule-bundle-1.md`). |

Any other set of inputs, or an input of another type, is not an input of this rule.

How the rule reads numbers. Numbers in `tables` are read as IEEE 754 binary64 values. Figures in the sentence are read
from their digits (thousands separators removed) as binary64 values. A figure in the sentence is compared with a table
value by equality of those values.

How the inputs are compared. The sentence is compared with the table that `rule_id` names. Each dollar or percent figure
is bound to the role named in its own clause and compared with that cell. Every figure is also classified against the
other tables of the same domain in `tables`. A figure in the sentence that is in no table is not treated as absent from
the tables by default: it gives a code (below). A table value the sentence does not state gives nothing.

## Results

The result is a JSON object with exactly two members:

- `verdict`: `"pass"`, `"needs_qualifier"`, `"block"` or `"not-comparable"`;
- `codes`: an array of strings, the reason codes, each once, sorted by code point. It is empty when the verdict is `pass`.

`not-comparable`, with the one code `UNKNOWN_RULE`, is the result when `tables` holds no table with the id `rule_id`.
That is the result by which the rule declines to decide. The rule gives a result for every set of inputs of the types above.

The codes a release can give are those in its source. Release 1.63.0 gives, among others: `VALUE_MISMATCH`,
`STALE_VALUE`, `VALUE_FROM_OTHER_RULE`, `UNVERIFIED_VALUE`, `PERIOD_MISMATCH`, `RULE_NOT_IN_FORCE`, `QUALIFIER_DELETED`,
`SCOPE_TOO_BROAD`, `PROGRAM_MISMATCH`, `DOCUMENT_ID_MISMATCH`, `CONDITION_INVALID`, `INDIVIDUAL_PREDICTION_PROHIBITED`.

## What a result speaks to

A result says whether the sentence states the values of the named table under the roles, period, units and qualifiers
the table gives them, as far as the fixed patterns of that release read the sentence.

A result does not say:

- that the table transcribes the issuer's document correctly (the table names its source document; compare them);
- that the sentence is true of any person, loan or application;
- that a sentence the rule passes is complete, or that every wrong sentence is blocked. Measured misses of the check
  are published at https://financeratecalc.com/blind-tests.html;
- anything about a figure that is in none of the tables, beyond that it is in none of them.

## Running it again

`interop/verdict-record/rerun.mjs` in the repository runs a release's source on the four inputs with no network: each
request the source makes for a rule table is answered from `tables`, every other request is answered "not found".
