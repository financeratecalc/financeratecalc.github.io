---
license: cc-by-4.0
language: [en]
pretty_name: US car loan rates by credit score (loan-level SEC filings)
tags: [finance, auto-loans, interest-rates, credit-score, sec-edgar, abs]
---
# US car loan rates by credit score, from loan-level SEC filings

Contract interest rates on US car loans that were sold into asset-backed securities, read loan by loan from the asset files
(form ABS-EE, exhibit EX-102) that issuers file with the SEC. Not a survey and not advertised rates.

- `rates_by_score_now.csv`: loans originated in the 18 months before the run, by new/used and credit score band; percentiles
  5 to 95 of the original interest rate. 1,001,792 loans; record generated 2026-12-22.
- `rates_by_score_monthly.csv`: the same figure by month of origination since 2016, from every auto loan trust's first
  filing (the pool as sold, before early payoffs). Months marked provisional are still filling as later trusts are sold.

Rules (fixed before each first run, in the source repository): subvented (manufacturer-paid) loans are left out; score bands
are used only where the issuer describes its score as a credit bureau score; a cell needs at least 100 (snapshot) or 300
(monthly) loans; percentiles are nearest rank. Every row carries the sha256 of the sealed record it came from.

What this does not establish: anything about loans that were not securitized; that the mix of issuers is constant over time;
what anyone will be offered; why a loan carries its rate.

Source and definitions: https://github.com/financeratecalc/financeratecalc.github.io (scripts/auto_offer_distribution.py,
scripts/auto_rate_series.py). Human-readable page: https://financeratecalc.com/auto-loan-rates-by-credit-score.html.
Cite as: FinanceRateCalc, US car loan rates by credit score from loan-level SEC filings, with the record's sha256.
FinanceRateCalc takes no money from lenders or dealers.
