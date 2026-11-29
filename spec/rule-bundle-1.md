# The FinanceRateCalc rule bundle (format version 1)

Format name: `https://financeratecalc.com/spec/rule-bundle-1.md`

A rule bundle is one file that holds the index of the published rule tables and every table the index names. It exists
so that a record of a sentence check can cite, as one evidence item with one digest, exactly the tables the check read.
The current bundle is https://financeratecalc.com/rules/bundle.json, built by `scripts/build_rule_bundle.mjs`.

## Parsing

An item is a rule bundle when it is strict JSON (UTF-8, no byte-order mark, no duplicate member names) and is an object
with exactly these members:

- `format`: the string `"frc-rule-bundle/1"`;
- `index`: an object with a member `rules`, an array. Each entry is an object with at least `rule_id`, `url` and
  `sha256`, all strings;
- `files`: an object. Each member name is the path of a `url` in the index (for example
  `/rules/irs-retirement-plan-limits-2027.json`); its value is that rule table, an object.

Numbers in a rule table can have fractions. The bundle as published has its members sorted by name and no whitespace,
but an item need not be in that form to parse; its digest is over its exact bytes.

## Verifying

An item verifies when, for every entry of `index.rules`:

1. `files` has a member named by the path of the entry's `url`;
2. that table's own `sha256` member equals the entry's `sha256`;
3. both equal the table digest: the SHA-256, in lowercase hex, of the UTF-8 bytes of the table serialized as JSON with
   its `sha256` member removed, members sorted by name at every depth, no whitespace, non-ASCII characters written as
   themselves, and numbers written in their shortest form that reads back to the same binary64 value.

Verification shows that the bundle is internally consistent. It does not show that a table transcribes its issuer's
document correctly, and it gives no time bound.
