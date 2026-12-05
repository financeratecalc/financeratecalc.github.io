# Rule Watch outreach: issue drafts, 5 December 2026

Drafts only. Each is posted by the site owner from his own GitHub account, one repository at a time; the address of each posted issue is added to `rl-env/SUBMISSION.md`. Scan behind the choice: `rule-watch-scan-2026-12-05.json`.

Amounts are quoted only from the rule files this site keeps, each with its agency source:
- 2026 retirement limits: https://www.irs.gov/newsroom/401k-limit-increases-to-24500-for-2026-ira-limit-increases-to-7500
- 2027 retirement limits: https://www.irs.gov/newsroom/401k-limit-increases-to-25500-for-2027-ira-limit-remains-7500
- 2027 standard deduction: IRS inflation adjustments for 2027 (rules/irs-inflation-adjustments-2027.json)
- 2027 Social Security taxable maximum: https://www.ssa.gov/news/en/cola/factsheets/2027.html

---

## 1. JoelLewis/decentinvesting

**Title:** Contribution limits in `src/lib/constants.ts` are the 2025 figures

**Body:**

`src/lib/constants.ts` sets `TAX_YEAR = 2025` and uses the 2025 limits as the current ones:

```ts
'401k': { under50: 23_500, over50: 31_000 },
ira: { under50: 7_000, over50: 8_000 },
```

The IRS figures for the years after that:

| | 2026 | 2027 (from 1 January) |
|---|---|---|
| 401(k) employee deferral | 24,500 | 25,500 |
| 401(k) catch-up, age 50+ | 8,000 (so 32,500 total) | 8,500 (so 34,000 total) |
| 401(k) higher catch-up, ages 60 to 63 | 11,250 | 11,750 |
| IRA | 7,500 | 7,500 |
| IRA catch-up, age 50+ | 1,100 (so 8,600 total) | 1,100 (so 8,600 total) |

Sources: IRS, [2026 limits](https://www.irs.gov/newsroom/401k-limit-increases-to-24500-for-2026-ira-limit-increases-to-7500) and [2027 limits](https://www.irs.gov/newsroom/401k-limit-increases-to-25500-for-2027-ira-limit-remains-7500). I did not check the HSA amounts or the Roth income limits in the same file.

Found while testing a small open-source check for dated amounts like these ([FRC Rule Watch](https://github.com/marketplace/actions/frc-rule-watch)). No need to use it; the table above is the point.

---

## 2. jgrazian/finplan

**Title:** 2027 retirement limits are out: the deferral limit constant and the facts table have no 2027 row

**Body:**

Two places hold the 2026 401(k) deferral limit as the one in force:

- `crates/finplan_plan/src/setup.rs`: `GUIDED_SETUP_401K_DEFERRAL_LIMIT: f64 = 24_500.0` (commented as the 2026 figure)
- `web/components/scenario/NewScenarioScreen.tsx`: `EMPLOYEE_401K_DEFERRAL_LIMIT_2026 = 24_500`

and the year table in `crates/finplan_server/src/suggest/ai/tools/facts.rs` stops at 2026. The IRS published the 2027 figures on 12 November 2026 (News Release IR-2026-136, Notice 2026-66):

| | 2026 | 2027 |
|---|---|---|
| Employee deferral | 24,500 | 25,500 |
| Catch-up, age 50+ | 8,000 | 8,500 |
| Higher catch-up, ages 60 to 63 | 11,250 | 11,750 |
| IRA | 7,500 | 7,500 |
| IRA catch-up | 1,100 | 1,100 |

Source: [IRS](https://www.irs.gov/newsroom/401k-limit-increases-to-25500-for-2027-ira-limit-remains-7500). For the same table, the 2027 standard deduction is 16,600 single, 33,200 married filing jointly, 24,925 head of household, and the 2027 Social Security taxable maximum is 192,300 ([SSA](https://www.ssa.gov/news/en/cola/factsheets/2027.html)).

Found while testing a small open-source check for dated amounts ([FRC Rule Watch](https://github.com/marketplace/actions/frc-rule-watch)); your comments already name the year and the source for each figure, which made this easy to read.

---

## 3. monstercameron/CashFlux

**Title:** `internal/taxref`: the years table holds 2025 only

**Body:**

`internal/taxref/taxref.go` keeps one entry per year and, as its comment says, treats a missing year as not known. The table has 2025 only, so 2026 and 2027 currently come back as unknown. The published figures for the fields the 2025 entry uses:

| | 2026 | 2027 |
|---|---|---|
| 401(k) employee deferral | 24,500 | 25,500 |
| 401(k) catch-up, age 50+ | 8,000 | 8,500 |
| IRA | 7,500 | 7,500 |
| IRA catch-up | 1,100 | 1,100 |
| Standard deduction, single / joint | 16,100 / 32,200 | 16,600 / 33,200 |
| Social Security taxable maximum | 184,500 | 192,300 |

Sources: IRS [2026 limits](https://www.irs.gov/newsroom/401k-limit-increases-to-24500-for-2026-ira-limit-increases-to-7500) and [2027 limits](https://www.irs.gov/newsroom/401k-limit-increases-to-25500-for-2027-ira-limit-remains-7500); SSA [2027 fact sheet](https://www.ssa.gov/news/en/cola/factsheets/2027.html). I did not check the HSA amounts.

Found while testing a small open-source check for dated amounts ([FRC Rule Watch](https://github.com/marketplace/actions/frc-rule-watch)).
