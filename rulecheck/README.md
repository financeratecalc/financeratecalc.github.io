# FRC Rule Watch

**Moved.** The action is published from its own repository, https://github.com/financeratecalc/rule-watch, and is listed on the GitHub Marketplace: https://github.com/marketplace/actions/frc-rule-watch (first release v0.2.1, 5 December 2026). This folder stays as the copy this site runs on itself; the table is still generated here.

**For 1 January 2027.** From version 0.2.0 the table also holds ten retirement, tax and Social Security amounts that are replaced on 1 January 2027 (401(k) deferral and the age 60 to 63 catch-up, SIMPLE deferral, the three standard deductions, the gift exclusion, the Social Security taxable maximum and both earnings-test amounts). Until 31 December the check reports each use as `expiring`, with the amount that replaces it and the agency's document; from 1 January it reports a use presented as current as an error. Numbers written `24500`, `24,500` or `24_500` are all read. From version 0.3.0 it also holds the 2025 amounts those replaced (401(k) and SIMPLE deferral, the three standard deductions, the Social Security taxable maximum and both earnings-test amounts), so a 2025 amount still used as the current one is reported today. From version 0.4.0 it holds the 2026 state minimum wage of the sixteen states that change theirs on 1 January 2027 (Arizona, California, Colorado, Connecticut, Maine, Michigan, Minnesota, Montana, Nebraska, New Jersey, Ohio, Rhode Island, South Dakota, Vermont, Virginia, Washington), each read from the state's own page: [min-wage-2027-01-01.json](https://financeratecalc.com/rules/us-states/min-wage-2027-01-01.json). An hourly rate is a short number, so it is reported only where a wage word (`minimum wage`, `min_wage`, ...) and the state's name are both present, and a whole-dollar rate only where the state is named on the same line. It reads the general state rate; tipped, youth, small-employer and local rates are not in the table. Also from 0.4.0, a superseded amount with its replacement beside it ("rose from $13.73 to $15.00") is read as a change note after the change date too. The list of what expires, as data: [expiring.json](https://financeratecalc.com/rules/expiring.json).


Dependabot for mortgage rule constants. Every year the FHA and conforming loan limits change on 1 January; FHA MIP and the VA funding fee change when HUD and VA say so. Code and content that hard-code those numbers keep serving last year's value, silently. Rule Watch finds them.

```yaml
# .github/workflows/rule-watch.yml
on:
  push:
  pull_request:
  schedule:
    - cron: "17 6 * * 1"   # weekly, so a value that expires is caught even without a commit
jobs:
  rule-watch:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: financeratecalc/rule-watch@v0.4.0
        with:
          fail-on: stale        # or: expiring, never
```

What it reports, per line, as a GitHub annotation:

| class | meaning | effect |
|---|---|---|
| `presented_as_current` | a value past its validity date used or described as current (including a value labelled with the wrong year) | error, fails the check |
| `role_misuse` | $726,200 used as a loan limit; it is the FHA annual-MIP base-loan threshold | error |
| `expiring` | a current value that expires within `warn-days` (default 75) | warning |
| `dated_correct`, `changelog`, `test_or_mock`, `unresolved` | historical, already updated beside it, test data, or no signal | notice or ignored |

Each finding names the value, what it was, the date it stopped being valid, its replacement, and the official source. The table is [`constants.json`](constants.json), derived from FinanceRateCalc's dated rule files (https://financeratecalc.com/rules/index.json), with every correction logged at https://financeratecalc.com/corrections.html.

**Which table.** By default the check uses the table shipped with the version you pinned: nothing outside your runner can change its result, and it learns new amounts only when you move to a newer version. With `constants: live` it reads today's table from `financeratecalc.com/rulecheck/constants.json` at each run, so an amount announced by an agency is known to your CI without a version change; if the address cannot be reached it uses the shipped table and says so. That request names Rule Watch and its version (`rule-watch/0.4.0`) and carries nothing about your repository; we keep a count of requests per day and per version and no more, and publish it with our other usage counts.

Ignore a line with `rulecheck:ignore`; ignore a file with `rulecheck:ignore-file` in its first 40 lines.

**Tested on public code (2026-10-18):** 90 files in 53 public repositories that carry superseded mortgage constants. Rule Watch flagged 373 stale uses in 41 files across 29 repositories (one live calculator alone carries a county table of 2025 limits); it caught all 19 cases our earlier scanner had marked as presented-as-current, and found more that the scanner had missed, mostly values labelled with the wrong year (a 2024 FHA floor written as "2025"). Run on our own site, its first catch was three of our own pages (seven stale sentences) (corrections log, 18 October 2026).

Limits: deterministic patterns, no model; it reads the five lines around a match, so a value far from any keyword is not judged. It covers national values, not county tables. It is not legal or underwriting advice.

Licence: MIT (code), CC BY 4.0 (table).

## Discovery layer (candidates, not rules)

`scripts/discover_rule_candidates.py` runs weekly (`.github/workflows/rule-discovery.yml`): it fetches six agency pages (FHFA, HUD, CFPB, VA), stores a text snapshot, and sends only the changed paragraphs that mention a tracked constant to a small model with one job — quote the sentence that states a dated numeric value. Proposals land in `rules/candidates.json` as `pending`, with the verbatim quote, source URL, fetch date and page hash. A human reads the quote against the primary document and moves an approved value into `rules/` and `constants.json` by hand; the script never writes to either. No model consensus, no reward signal, no autonomy: the model reads, a person decides, and `review_seconds` records how long that took.
