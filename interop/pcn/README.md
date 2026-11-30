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

`scripts/check_pcn_shape.mjs` checks the shape of our output. **We have not run the PCN packages against it**; the
statements about PCN's behaviour here and below come from reading `packages/core/src` at commit 80ffbb3 (2026-05-25),
not from executing it.

## Observations from reading the reference implementation

Offered to its authors as questions, with cases in the format of their `specs/fixtures/cases.json`.

- **A tag with no `policy` attribute is checked under `auto`**, which accepts a match after rounding both values to a
  whole number, or within 2 percent. Two cases from this site's own history:
  `{"innerText": "21.7", "policy": {"type": "auto"}, "claim": {"value": 22.1}}`: 21.7% was this site's published
  figure until it was corrected to 22.1%; both round to 22.
  `{"innerText": "12,400", "policy": {"type": "auto"}, "claim": {"value": 12550}}`: the 2020 standard deduction against
  the 2021 one; they differ by 1.2 percent. In both, a superseded figure would carry the verified mark.
- **The policy, and its tolerance, are attributes of the tag, and the tag is written by the model.** The party being
  checked chooses how strictly it is checked. A publisher may want to state, with the claim, which policies a renderer
  may accept for it.
- **A currency symbol inside the tag defeats every numeric policy** (`"$24,500"` against `24500`); the symbol has to
  stay outside the tag.
