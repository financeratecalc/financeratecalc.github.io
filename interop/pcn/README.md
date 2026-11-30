# FinanceRateCalc figures as Proof-Carrying Numbers claims

[Proof-Carrying Numbers](https://arxiv.org/abs/2509.06902) (PCN; A. V. Solatorio, World Bank; code at
https://github.com/worldbank/pcn) has a data service return a claim with each value and has the renderer check every
number in a model's answer against it. It precedes this site's receipts. From server release 1.65.0, every figure-bearing
tool result of the FinanceRateCalc server also carries the figure in the shape a PCN renderer ingests.

## What a result carries

```json
"pcn_data": [{ "claim_id": "frc.national-fha-denial-rate-2025.ebf6b00b", "OBS_VALUE": "22.1", "OBS_VALUE_NUMBER": 22.1,
               "UNIT_MEASURE": "%", "REF_AREA": "USA", "TIME_PERIOD": "2025",
               "receipt": "⟦FRC:national-fha-denial-rate-2025:22.1%:ebf6b00b⟧" }],
"pcn": { "tag": "<claim id=\"frc.national-fha-denial-rate-2025.ebf6b00b\" policy=\"exact\">22.1</claim>%", "policy": "exact" }
```

To ingest it with `@pcn-js/core`:

```js
manager.registerExtractor("get_national_fha_stats", createDataPointExtractor({
  dataKey: "pcn_data", claimIdKey: "claim_id", valueKey: "OBS_VALUE", countryKey: "REF_AREA", dateKey: "TIME_PERIOD" }));
```

## Three choices, and why

1. **The claim id carries the digest of the figure's record.** When a figure is corrected its digest changes, so its
   claim id changes. A number tagged with the old id resolves to no claim and is shown as unverified; it is never
   checked against the new value and found "close enough". This is how a corrected figure stays visible in PCN terms.
2. **`OBS_VALUE` is the digits as displayed** (`"23.0"`, not `23`), with the number beside it. The `exact` policy
   compares strings after removing spaces, commas and percent signs, so a claim of `23` does not verify a displayed
   `23.0`.
3. **Only the `exact` policy is intended for these figures.** See the observations below.

## Status

`scripts/check_pcn_shape.mjs` checks the shape of our output in CI. `run_pcn.cjs` runs the published package
(`@pcn-js/core`) on our block and on a few cases, and records what it returns; `run-2026-11-30.json` is that record,
made with version 0.1.3. In it the package ingests our block through its own data-point extractor, marks the current
value verified under `exact`, marks the corrected value unverified under `exact`, and marks a tag that carries an id
from before a correction as needing verification. Its own four fixtures that we ran return what they expect.

## Observations, each with its line in the run record

Offered to the authors as questions.

- **A tag with no `policy` attribute is checked under `auto`**, which accepts a match after rounding both values to a
  whole number, or within 2 percent. Two cases from this site's own history return verified: `21.7` against a claim of
  `22.1` (this site published 21.7% and corrected it to 22.1%; both round to 22), and `12,400` against `12550` (the
  2020 standard deduction for single filers against the 2021 amount; 1.2 percent apart). Under `exact` both are
  unverified. So a superseded figure can carry the verified mark when the tag names no policy.
- **The policy and its tolerance are attributes of the tag, and the tag is written by the model.** A tag
  `policy="tolerance" tolerance="0.5"` around `15` is marked verified against a claim of `22.1`. The party being
  checked chooses how strictly it is checked. A publisher may want to state, with the claim, which policies a renderer
  may accept for it, and a renderer may want to ignore a looser one.
- **A currency symbol inside the tag defeats the numeric policies**: `$24,500` against `24500` is unverified under
  `exact` and under `auto`; `24,500` is verified.
- **`exact` compares strings**: `23.0` against a numeric claim of `23` is unverified. A figure displayed with a
  trailing zero needs its claim value as displayed.
