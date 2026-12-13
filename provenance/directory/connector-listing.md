# Directory listings for the FinanceRateCalc MCP server (Claude and ChatGPT)

Prepared 2026-12-12. Submitted by the site's owner from his own accounts; this file holds the listing text so it is the same on
both directories and reviewable here.

Server: https://frc-mcp.ziyetis.workers.dev (Streamable HTTP, port 443, no sign-in; public data only)
Tools: 24, each with a title and readOnlyHint: true (none writes or deletes). Documentation: https://financeratecalc.com/mcp-server.html
Privacy policy: https://financeratecalc.com/privacy.html   Support contact: press@financeratecalc.com

## Claude Connectors Directory (claude.ai/directory/manage -> Submit new -> MCP connector)

1. Connection: paste the server URL above. One URL for all users.
2. Tools: sync; all 24 should show as read-only. If any is flagged, fix on the server first.
3. Listing
   - Name (<=100): FinanceRateCalc: US loan and figure receipts
   - One-liner (<=200): Check a US mortgage or car loan offer against what lenders actually wrote, work out a loan's true cost, and get official US figures with their source and date.
   - Description (<=2,000):
     FinanceRateCalc answers money questions with numbers that carry their source. Every figure comes from a public federal record and is returned with the record, the date and a checkable receipt.
     What it does:
     - Where an offer sits: place a mortgage rate or fee among the loans the same lender closed in 2025 (federal HMDA record, 4.5 million loans), or a car loan rate among loans written to borrowers with the same credit score band (loan-level SEC filings, 14 million loans since 2016).
     - True cost of a loan: rate with fees, cost net of inflation, and what a payment plan's real rate is.
     - Official figures: dated US figures (conforming and FHA loan limits, IRS retirement and tax limits, Social Security, Medicare) with the issuing document and the dates the figure applies.
     - Checking a sentence: whether a written claim matches the figure and its stated limits.
     What it does not do: predict whether anyone will be approved, recommend or rank lenders, or take personal data. Independent: no money from lenders or from the AI companies whose answers it measures.
   - Categories: Finance; Data & analytics; Research
   - Documentation URL, privacy policy URL, support contact: as above. Icon: /favicon (gold FRC mark). Slug: financeratecalc
4. Use cases: (a) "Is this mortgage offer high for this lender?" (b) "What rate do people with my credit score get on a used car loan?" (c) "What is the 2027 conforming loan limit, and where does that come from?" Needs: nothing (no account). Reads data only.
5. Company: FinanceRateCalc, https://financeratecalc.com, contact press@financeratecalc.com
6. Authentication: none required.
7. Data handling: own API over public federal data (CFPB HMDA, SEC EDGAR, IRS, HUD, FHFA, SSA, CMS). No personal health data. No sponsored content.
8. Test & launch: no credentials needed. Suggested reviewer calls: where_offer_sits {lender: "Rocket Mortgage", program: "conventional", purpose: "purchase", origination_charges: 4500, loan_amount: 400000}; where_car_loan_sits {lender: "Ally", new_or_used: "used", rate_pct: 11.9, credit_score: 700}; get_official_figure {source: "FHFA", period: "2027", figure: "conforming loan limit"}; true_cost_of_loan {amount: 300000, rate_pct: 6.5, term_months: 360, upfront_fee_pct: 2}. Owner confirms each tool was run from a Claude conversation as a custom connector first.
9. Compliance: one point to read carefully before ticking, "financial transactions": no tool moves money. One tool (screen_counterparties) has a paid tier bought by a person on a web page; the tool never takes payment and its description says an agent cannot complete a purchase.
10. Review and submit.

## ChatGPT app directory (OpenAI Developer Platform -> Apps)

Same server URL, name, one-liner and description. Submission asks for MCP connectivity details, testing guidelines (use the reviewer calls in step 8), directory metadata and country availability (all countries). No payment flows in the app. The OpenAI account used must be the owner's; nothing is paid by or to OpenAI.

## 2026-12-13 resubmission (Claude directory)

Review of 2026-12-12 (automatic): "a safety or privacy claim that the tools contradict". Cause found: the listing said
the tools refuse income and credit score and do not accept borrower details, while where_car_loan_sits takes an
optional credit_score and true_cost_of_loan an optional hourly_wage; the permission summary did not mention that a
licence key given to screen_counterparties is checked with Lemon Squeezy. Tools unchanged (arguments are used only for
the calculation; the worker stores only a daily count per client and tool). Listing text corrected in four fields
(description, prerequisites, permission summary, sensitive data types: "Financial information typed by the user") and
the additional notes; tool list refreshed to the live 24 tools. Resubmitted by the owner 2026-12-13 ~03:18 TRT.
Earlier round (2026-12-11): missing logo, fixed with https://financeratecalc.com/logo-512.png as Icon URL.
- 2026-12-13 ~03:20 TRT: approved (automatic review) after the corrected resubmission; published by the owner at ~03:21 TRT.
  Portal: "Yayımlanmış / Dizinde yayında". Catalog visibility can take up to an hour; health, rank and usage metrics
  appear about a day after the first calls (portal note). Listing text as approved: 24 tools, 3 prompts, auth none,
  categories Financial Services and Data & Analytics.
