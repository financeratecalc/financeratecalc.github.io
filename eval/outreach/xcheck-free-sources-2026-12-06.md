# Cross-check of two free figure sources against FRC receipts (2026-12-06)

## us-tax-advantaged-params (bherila), v0.7.0

- 52/52 overlapping values (2025-2027) match FRC rule files.
- IRS COLA table 1989-2025: 307/307 present values match. The package leaves 415(b) null before 2009
  and HCE / SEP minimum null before 1997; its coverage policy only mentions pre-1987 (documentation gap, not an error).
- Notice 2026-66 (2027): all values match, including SIMPLE higher limit 19,100, PLESA 2,700,
  starter 6,500, Roth catch-up threshold 155,000, 415(b) 300,000, 415(c) 75,000.
  Saver's Credit 2027 correctly flagged as ABLE-only (Saver's Match replaces it for plans/IRAs).
- Rev. Proc. 2026-24 (HSA 2027): matches.
- Rev. Proc. 2025-32 (2026 adoption, commuter, FSA, QSEHRA, ABLE 20,000): matches.
- Gaps only (declared via supportedTaxYears): 2027 FSA 3,500 (Rev. Proc. 2026-35), 2027 excepted-benefit HRA
  2,250 (same Rev. Proc. 2026-24 the package already used for HSA 2027), other Rev. Proc. 2026-35 items.
- Verdict: no error found. No correction note.

## Planomy (planomy.net/tax-data/2026.json, v1, lastUpdated 2026-07-27)

Read through WebFetch (direct download blocked by the sandbox allowlist), not byte-for-byte.

Federal figures: all match (contribution limits, std deduction, brackets single/MFJ, phase-outs,
SS wage base, earnings test, QC 1,890, Medicare 202.90 / 283 / 1,736, HSA, HDHP).

Findings:

1. IRMAA tier 4 `partBMonthlySurcharge` = 446.4; CMS publishes $446.30 (total $649.20).
   Disclosed in `medicare.notes` (derived from statutory multipliers). Internal inconsistency:
   202.9 + 446.4 = 649.3, but the file's own total is 649.2.
2. State presets (flagged by Planomy as "planner defaults ... not part of the verified figures"):
   - CA: thresholds are the FTB **2024** schedule, in a 2026 file. MFJ 9.3% threshold is 141,732;
     FTB 2024 schedule says 141,212 (= 2 x 70,606). Transcription error.
   - MN: thresholds are the **2025** amounts (single 32,570 / 106,990 / 198,630). MN DOR 2026 single:
     33,310 / 109,430 / 203,150.
   - NY: rates 4 / 4.5 / 5.25 / 5.5 / 6 are pre-2026. Chapter 59 of the Laws of 2025 cut the five lowest
     rates by 0.1 point for 2026 (MFJ first bracket 3.9%).
   - VA: stored as `kind: flat`, 5.75%. Virginia is graduated (2 / 3 / 5 / 5.75%); a flat 5.75% overstates
     tax by $257.50 for any taxable income of $17,000 or more.
   - MA flat 5% does not include the 4% surtax on income above the millionaire threshold (not verified here).
3. No 2027 file (index lists only 2026), though 2027 federal figures are published.
4. No contact channel found on /data/ (footer: Calculators, Guides, Embed, Pricing, Privacy, Terms).

Status: note drafted below; not sent.

## Draft note to Planomy (English)

Subject: A few 2026 figures in your tax-data file, with official links

Hello,

I run financeratecalc.com, a one-person site that checks dated official figures against their receipts.
I cross-checked https://planomy.net/tax-data/2026.json against our records. Your federal figures all match
the IRS, SSA and CMS documents. I found a few things in the state presets and one in Medicare that you may
want to look at. I know the page marks the state presets as unverified planner defaults; I'm sending these
because the planner still uses them.

1. California: the brackets are the FTB 2024 schedule, not 2026. The married-filing-jointly 9.3% bracket also
   starts at 141,732 in the file; the FTB 2024 schedule says 141,212 (twice the single threshold of 70,606).
   https://www.ftb.ca.gov/forms/2024/2024-540-tax-rate-schedules.pdf

2. Minnesota: the thresholds are the 2025 amounts. For 2026 the Department of Revenue lists single
   33,310 / 109,430 / 203,150.
   https://www.revenue.state.mn.us/minnesota-income-tax-rates-and-brackets

3. New York: for 2026 the five lowest rates are 0.1 point lower (3.9%, 4.4%, 5.15%, 5.4%, 5.9%) under
   Chapter 59 of the Laws of 2025. The file has the earlier 4% to 6% rates.

4. Virginia: the file stores a flat 5.75%. Virginia uses 2% / 3% / 5% / 5.75%, so a flat rate overstates
   the tax by $257.50 for any taxable income of $17,000 or more.
   https://www.tax.virginia.gov/miscellaneous-filing

5. Medicare IRMAA, fourth tier: your note explains that partBMonthlySurcharge (446.4) is derived from the
   statutory multipliers. The file's own total is 649.2, and 202.9 + 446.4 = 649.3, so a planner that
   adds the two gets a premium ten cents above what CMS bills ($649.20, surcharge $446.30).
   https://www.cms.gov/newsroom/fact-sheets/2026-medicare-parts-b-premiums-deductibles

No reply needed, and nothing is for sale here. Thanks for publishing the file openly.

Ziya Yetis
financeratecalc.com
