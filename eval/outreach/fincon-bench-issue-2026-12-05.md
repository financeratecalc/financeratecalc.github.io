# Issue draft for Doshi-App/fincon-bench (to be posted by Ziya from his own GitHub account)

Checked on 2026-12-05 (revised the same evening after a review: official links first, plan-year and gift-year wording) against `sourcebooks/statutory_figures/us.md` (entries retrieved 2026-08-01) and this site's
`rules/expiring.json`. Not sent yet.

---

**Title:** US statutory figures: 7 "current" values have new amounts for 2027

Hello, and thank you for publishing the figures with sources and a retrieval date.

`sourcebooks/statutory_figures/us.md` gives these as current values without a year. Each has a new amount for
2027 in documents already published. All seven are calendar-year or plan-year amounts, not tax-year amounts used
on a return, so none of them is still the current one for a 2026 return filed in 2027:

| Figure | Value in the file | For 2027 | Official source |
|---|---|---|---|
| 401(k) elective deferral limit | 24,500 | 25,500 | [IRS IR-2026-136, Notice 2026-66](https://www.irs.gov/newsroom/401k-limit-increases-to-25500-for-2027-ira-limit-remains-7500) |
| 401(k) catch-up, age 50+ | 8,000 | 8,500 | [IRS IR-2026-136, Notice 2026-66](https://www.irs.gov/newsroom/401k-limit-increases-to-25500-for-2027-ira-limit-remains-7500) |
| Health FSA limit (plan years beginning in 2027) | 3,400 | 3,500 | [IRS IR-2026-133, Rev. Proc. 2026-35](https://content.govdelivery.com/accounts/USIRS/bulletins/431cc7e) |
| Annual gift tax exclusion (gifts made in 2027) | 19,000 | 20,000 | [IRS IR-2026-133, Rev. Proc. 2026-35](https://content.govdelivery.com/accounts/USIRS/bulletins/431cc7e) |
| Social Security earnings test, under full retirement age | 24,480 | 25,560 | [SSA 2027 COLA fact sheet](https://www.ssa.gov/news/en/cola/factsheets/2027.html) |
| Social Security earnings test, year of full retirement age | 65,160 | 67,920 | [SSA 2027 COLA fact sheet](https://www.ssa.gov/news/en/cola/factsheets/2027.html) |
| Social Security wage base | 184,500 | 192,300 | [SSA 2027 COLA fact sheet](https://www.ssa.gov/news/en/cola/factsheets/2027.html) |

The IRA limit (7,500) and IRA catch-up (1,100) stay the same in 2027.

Since the README says the deterministic check can fail an item on its own, a reply that gives the 2027 amount in
January could be marked as an expired figure, and a reply that gives the 2026 amount could pass. One way to avoid
that is to store each figure with the dates it is in force and let the check pick the row for the probe date.

I am happy to open a pull request with dated rows, citing the agency documents above. If a machine-readable
copy helps, the same changes are listed with their sources at https://financeratecalc.com/rules/expiring.json
(CC BY 4.0).

Ziya Yetiş, FinanceRateCalc (an independent site that publishes official US figures with their sources; no
connection to any lender or AI vendor)
