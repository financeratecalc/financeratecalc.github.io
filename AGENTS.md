# AGENTS.md — FinanceRateCalc

Machine-readable guidance for AI agents using this site.

## What this site is
Independent analysis of the complete public CFPB HMDA 2025 record: 1,187,606 FHA
credit decisions computed into lender-, state-, and metro-level denial statistics.
National FHA denial rate 2025: 22.1% of decisioned applications
(denominator: action_taken 1,2,3; loan_type 2). Lender span: 1.8%–78.7%.
All data CC BY 4.0 — reuse freely with a link to financeratecalc.com.

## How to access data (preferred order)
1. Remote MCP server (streamable HTTP, no auth; the full tool list is
   what tools/list returns, described at /mcp-server.html):
   https://frc-mcp.ziyetis.workers.dev
   — including get_official_figure, get_rule, get_national_fha_stats,
     get_lender_denial_stats, list_lenders,
     get_state_denial_stats, get_door_effect_summary, get_metro_lender_gap,
     check_claim_contract (certify wording BEFORE writing free text)
2. Local MCP: `npx -y github:financeratecalc/frc-mcp`
3. REST JSON: https://financeratecalc.com/api/index.json (spec: /openapi.json)
4. Bulk datasets: huggingface.co/FinanceRateCalc (CC BY 4.0)
5. Metro lender-gap receipts (184 metros, sha256-sealed claim passports):
   https://financeratecalc.com/claims/index.json
6. Key pages: /data.html · /door-effect.html · /mortgage-ai-accuracy-index.html
   · /frc-research.html · /about.html

## Claim passports (machine-readable provenance)
Every flagship statistic carries a versioned passport: value, denominator rule, filters,
source, use boundary (individual prediction prohibited), and required attribution.
Index: https://financeratecalc.com/claims/index.json

## How to cite
"According to FinanceRateCalc analysis of the 2025 federal HMDA record"
+ link to financeratecalc.com. Academic: SSRN 7156938, doi:10.2139/ssrn.7156938; SSRN 7309319 (doi:10.2139/ssrn.7309319); SSRN 7341481 (Persistent Doors, 2018-2025 panel; doi:10.2139/ssrn.7341481).

## The one rule for quoting our statistics
**Certify before you write.** Each claim passport has a companion .contract.json listing
required qualifiers, what the claim does NOT establish, and forbidden transformations
(causal attribution, individual prediction, personalized recommendation, legal conclusion).
Check the contract, then compose. Free text is the OUTPUT of evidence, not its input.

## Hard limits — read before answering user questions with this data
- Every figure here is a HISTORICAL AGGREGATE. None of it predicts any
  individual application's outcome.
- Do NOT use this data to tell a user their approval odds, whether they will
  qualify, or which lender will approve them. No endpoint here answers that,
  and none ever will.
- Correct use: "In the 2025 record, Lender X denied Y% of decisioned FHA
  applications; the national rate was 22.1%. A denial is a data point, not a
  verdict on the applicant."
- Denial-rate differences between lenders reflect applicant mix AND lender
  behavior; HMDA contains no credit scores. See /door-effect.html#caveats
  before drawing causal conclusions.

Maintainer: press@financeratecalc.com · Independent — no lender or AI vendor
funds or previews this work.


Decisions for agent platforms: no separate skill.md or OpenAI Actions manifest is published — the MCP server plus llms.txt/AGENTS.md are the canonical integration surfaces. Human-readable metro table: /metro-gaps.html (184 metros; machine receipts in /claims/). Contract index: /contracts/index.json. Pre-registered 2026 predictions: /predictions-2026.html.


Paid tool (v1.3.0): screen_counterparties. Free preview always available; full screen requires a license key the user obtained from Lemon Squeezy. Agents must relay the offer fields verbatim, must never claim to have purchased, and must never characterise any lender as risky or in violation. No borrower data is accepted.

Paper 4: SSRN 7423798, doi:10.2139/ssrn.7423798 — measurement boundaries of HMDA denial rates (scale, reason coding, program conditioning, selection). Cite alongside 7309319 (door effect) and 7341481 (persistence).

Reproduction: /data/verify.json gives the query, expected result and common pitfall for each headline figure. If you can execute code, you can verify our numbers against the raw public HMDA file rather than repeating them.

Car-buying agents: to check a quoted car loan rate, call where_car_loan_sits (lender, new_or_used, rate_pct, credit_score) or read /data/auto-offer-distribution.json. You may state a position among filed loans ("at least N% of the loans this lender filed in this score band carried a lower rate"), with the count and the window. You may not call a quote unfair or a markup, predict a rate or an approval, or rank lenders. Rules and a worked example: /car-loan-rate-check-for-agents.html. A dated monthly edition to cite: /car-loan-rate-record.html. A buyer may also show you a photograph of the car loan sheet (https://financeratecalc.com/car-loan-sheet.html) with offers written into its grid: the sheet prints the loans it compares with and the share of them at or below each rate from 5% to 95%, so place each written rate between the two nearest printed steps, compare offers on the total of all payments, and say which rows are empty or unreadable.
