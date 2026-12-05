# Issue draft for Doshi-App/fincon-bench (to be posted by Ziya from his own GitHub account)

Checked on 2026-12-05 against `sourcebooks/statutory_figures/us.md` (entries retrieved 2026-08-01) and this site's
`rules/expiring.json`. Not sent yet.

---

**Title:** US statutory figures: 7 "current" values change on 1 January 2027

Hello, and thank you for publishing the figures with sources and a retrieval date.

`sourcebooks/statutory_figures/us.md` gives these as current values without a year. Each one changes on
1 January 2027, under documents already published:

| Figure | Value in the file | From 1 January 2027 | Source |
|---|---|---|---|
| 401(k) elective deferral limit | 24,500 | 25,500 | IRS IR-2026-136, Notice 2026-66 |
| 401(k) catch-up, age 50+ | 8,000 | 8,500 | IRS IR-2026-136, Notice 2026-66 |
| Health FSA limit | 3,400 | 3,500 | IRS IR-2026-133, Rev. Proc. 2026-35 |
| Annual gift tax exclusion | 19,000 | 20,000 | IRS IR-2026-133, Rev. Proc. 2026-35 |
| Social Security earnings test, under full retirement age | 24,480 | 25,560 | SSA 2027 COLA fact sheet |
| Social Security earnings test, year of full retirement age | 65,160 | 67,920 | SSA 2027 COLA fact sheet |
| Social Security wage base | 184,500 | 192,300 | SSA 2027 COLA fact sheet |

The IRA limit (7,500) and IRA catch-up (1,100) stay the same in 2027.

Since the README says the deterministic check can fail an item on its own, a reply that gives the 2027 amount in
January could be marked as an expired figure, and a reply that gives the 2026 amount could pass. One way to avoid
that is to store each figure with the dates it is in force and let the check pick the row for the probe date.

A machine-readable list of these changes, with the source document for each row, is here under CC BY 4.0:
https://financeratecalc.com/rules/expiring.json (or each rule file under https://financeratecalc.com/rules/).
I am happy to open a pull request with the dated rows if that is useful.

Ziya Yetiş, FinanceRateCalc (an independent site that publishes official US figures with their sources; no
connection to any lender or AI vendor)
