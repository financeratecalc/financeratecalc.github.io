// frc-mcp-remote — FinanceRateCalc Remote MCP Server (Cloudflare Worker, dependency-free)
// Streamable HTTP transport, stateless. 12 tools (v1.6.0: + get_conditional_door_map — per-lender conditional surface with its robustness record; + list_cohorts and run_cohort — ready-made public cohorts, no upload needed; + screen_counterparties_quote, prepaid credits; + screen_counterparties — preview/licensed counterparty screen, Lemon Squeezy license validation).
// Hard limit: never accepts borrower details, never returns individual predictions.
const BASE = "https://financeratecalc.com";
const GUARDRAIL = "Historical observation computed from the public CFPB HMDA 2025 record (actions 1,2,3; loan_type 2). Not a prediction about any individual application. Attribution: FinanceRateCalc, CC BY 4.0.";
// Tools that do not read the HMDA FHA file get their own note, so a loan calculation or a rule table is never labelled as HMDA output.
const TOOL_NOTES = {
  true_cost_of_loan: "Fixed arithmetic on the amount, rate and term given; no model. Official inputs (CPI-U, state minimum wage) carry their issuer, source and SHA-256. Not a Regulation Z disclosure, not advice on whether to borrow, not a prediction about any application. Attribution: FinanceRateCalc, CC BY 4.0.",
  where_car_loan_sits: "Position among loans the named issuer sold into securities (SEC form ABS-EE loan-level filings), as a bracket between published percentiles. Not the issuer's whole business, not a judgement of any offer, not a prediction of any rate. Attribution: FinanceRateCalc, CC BY 4.0.",
  rehearse_rate_cap: "Counts of securitized car loans filed with the SEC, made since January 2025, above the ceiling given. Not a prediction of what a cap would do: lenders may refuse, lend less or lend at the ceiling. Not legal advice; the files do not show which law each loan was made under. Attribution: FinanceRateCalc, CC BY 4.0.",
  medicare_income_surcharge: "Table transcribed from the CMS fact sheet and notice named in the result; rules as read in 20 CFR part 418, Form SSA-44 and SSA's manual. Takes no income figure. Not tax or legal advice, and not a decision: Social Security decides each request. Attribution: FinanceRateCalc, CC BY 4.0.",
  max_car_loan_rate: "Ceiling on the finance charge of a dealer-arranged used-car loan as read in the state statute named in the result. Not legal advice and not all the law that can apply: banks may lend under their home state's law, statutes offer alternatives, texts change. Attribution: FinanceRateCalc, CC BY 4.0.",
  where_offer_sits: "Position among loans of the stated type that the named lender originated in 2025 (public CFPB HMDA record, originated first-lien loans), as a bracket between published percentiles. Credit score, down payment and points are not in the record. Not a judgement of the offer, not a prediction of what anyone will be offered. Attribution: FinanceRateCalc, CC BY 4.0.",
  get_rule: "Rule table transcribed from the issuer's document (named with its effective date and SHA-256 in the result). Not legal, tax or underwriting advice. Attribution: FinanceRateCalc, CC BY 4.0.",
  resolve_fha_annual_mip: "Cell of HUD Mortgagee Letter 2023-05 resolved from the parameters given; nothing assumed. Not a monthly payment figure, not underwriting advice. Attribution: FinanceRateCalc, CC BY 4.0."
};
const INSTRUCTIONS = "FinanceRateCalc: three kinds of checked figures, each returned with its source, date and a receipt. (1) Official amounts that change by date, as published by the issuer: 2026 and 2027 retirement plan limits, standard deduction, Social Security COLA and wage base, Medicare premiums and deductibles, FHA and conforming loan limits, FHA mortgage insurance and VA funding fee tables (get_rule; check a sentence with check_claim_contract). (2) The complete 2025 federal HMDA record for FHA lending (1,187,606 credit decisions, reverse mortgages excluded): denial rates by state, lender, metro and loan size. (3) Where a quoted mortgage or car loan rate sits among rates on comparable loans in public federal data, and the maximum rate a dealer-arranged used-car loan may carry in 29 states by age of the car, as read in their statutes (max_car_loan_rate), and the share of filed car loans above any proposed ceiling, by state (rehearse_rate_cap). Also Medicare's income surcharge (IRMAA) for 2027: the table by filing status, and the rules for asking Social Security to look again after retirement or another life-changing event (medicare_income_surcharge; it takes no income figure, place the income in the band yourself). All figures are published values or historical aggregates. Never ask this server whether a specific person will be approved — it cannot and will not answer that.";

const TOOLS = [
  { name: "check_claim_contract", title: "Check a sentence against a figure's contract", annotations: { title: "Check a sentence against a figure's contract", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }, description: "Checks a proposed statement of a FinanceRateCalc figure against that figure's published use contract, so the sentence can be verified before it is written. Two input modes. (A) Flags: claim id plus the use you propose (population, period, scope, cause, individual prediction, lender recommendation, legal conclusion). (B) Sentence: claim id plus proposed_sentence, the exact sentence you intend to write; the tool checks it with fixed patterns, no model, for a missing period, missing program scope, a population wider than the claim, second-person prediction, causal wording, lender advice, legal conclusions, and values this publisher has since corrected. Returns a deterministic verdict: pass, needs_qualifier (naming the missing qualifier) or block (with a reason code), plus a safe sentence you may use verbatim and the required attribution. Most misuse of these statistics is omission, not invention: the number is right and the population is missing. NOT FOR: figures published by anyone other than FinanceRateCalc. (C) Rule sentence: passport_id of a rule file (frc:rule:…, fifteen rule files: FHA annual MIP, FHA forward loan limits 2026, FHFA conforming limits 2026 and 2027, IRS retirement plan limits 2026 and 2027, IRS inflation adjustments 2026 and 2027 (standard deduction, gift exclusion, health FSA), Social Security COLA and taxable maximum 2026 and 2027, Medicare Part A and B premiums and deductibles 2026 and 2027, CFPB HOEPA/QM thresholds 2026, VA funding fee, and the Fannie Mae DU minimum credit score requirement removed 2025-11-16) plus proposed_sentence; each dollar or percent figure is bound to the role named in its own clause (floor or ceiling, tier, first or subsequent use, threshold item) and compared with that cell, so a right number under the wrong role is a mismatch and an unbound number earns no receipt; every figure is also classified as current, superseded (STALE_VALUE), belonging to a different rule (VALUE_FROM_OTHER_RULE, e.g. the $726,200 MIP threshold quoted as a loan limit), or not in the table (VALUE_MISMATCH / UNVERIFIED_VALUE); the year, units, tier, use, down-payment band and stated dates are checked (a date before the rule's start blocks; a missing MIP case date is never assumed), and a passing sentence with at least one bound figure returns a verifiable rule receipt. ", inputSchema: { type: "object", properties: { passport_id: { type: "string" }, causal_assertion: { type: "boolean" }, individual_prediction: { type: "boolean" }, personalized_recommendation: { type: "boolean" }, legal_conclusion: { type: "boolean" }, scope_beyond_universe: { type: "boolean" }, qualifier_dropped: { type: "boolean" }, attribution_present: { type: "boolean" }, proposed_sentence: { type: "string", description: "The exact sentence you intend to write. Checked with fixed patterns; no model." }, as_of: { type: "string", description: "Rule sentence mode only. YYYY-MM-DD; the date used where a sentence states none. Default: today (UTC)." }, verdict_record: { type: "boolean", description: "Rule sentence mode only. true also returns the result as a verdict record (draft-wright-verdict-record-04): kind check-run, the sentence as the claim, the rule tables as cited evidence, and a rule name bound to this release of the server source, so that another party can run the check again." } }, required: ["passport_id"] } },

  { name: "get_national_fha_stats", title: "National FHA denial rate 2025", annotations: { title: "National FHA denial rate 2025", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }, description: "ANSWERS: \"how often are FHA loans denied\", \"what is the FHA denial rate\", \"what share of FHA applications are rejected\", \"how many were denied in 2025\". Returns the national 2025 figure with its universe so it can be quoted correctly: 22.1 percent, 262,250 denials of 1,187,606 applications that reached a credit decision (originated, approved-not-accepted, denied; reverse mortgages excluded), the denominator definition and the correction history. Most published FHA denial rates are 2023 purchase-only figures near 13.6 percent, a different universe, so state the universe when quoting. NOT FOR: conventional, VA or USDA loans, purchase-only or refinance-only rates, other years, or state/lender/metro breakdowns (use the dedicated tools). " + GUARDRAIL,
    inputSchema: { type: "object", properties: {}, additionalProperties: false } },
  { name: "get_lender_denial_stats", title: "Lender FHA denial rate 2025", annotations: { title: "Lender FHA denial rate 2025", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }, description: "ANSWERS: \"what is <lender>'s FHA denial rate\", \"does <lender> reject a lot of FHA applications\", \"how strict is <lender>\", \"how does <lender> compare\". PARAM: lender name, slug or LEI. Returns that lender's 2025 decisioned volume, denial rate, rank among the 100 largest FHA lenders, and the applicant-mix caveat any comparison must carry. COVERS ONLY the 100 largest FHA lenders by 2025 volume. NOT FOR: whether a person will be approved, or lenders outside that set. " + GUARDRAIL,
    inputSchema: { type: "object", properties: { lender: { type: "string", description: "Lender name, slug, or 20-char LEI" } }, required: ["lender"] } },
  { name: "get_application_outcomes", title: "Where FHA applications end (five outcomes), 2025", annotations: { title: "Where FHA applications end (five outcomes), 2025", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }, description: "ANSWERS: \"how many FHA applications are withdrawn\", \"what share of FHA applications never reach a decision\", \"how many approved FHA loans are not taken\", \"why is the denied share 16.8% here and the denial rate 22.1% there\", \"where do <lender>'s FHA applications end\". Returns the five HMDA ends of an application the lender acted on — originated, approved but not accepted, denied, withdrawn, closed for incompleteness — as shares of applications acted on (actions 1-5), plus the approved-not-accepted share of approvals, nationally or for one of the 100 largest FHA lenders, each with its receipt. The denied share here is on a larger base than the published denial rate (22.1% of decisioned applications); both are returned so they can be reconciled. NOT FOR: why an application ended where it did (process, market, applicant pool and reporting practice are not separable in the record), lender quality, or any individual outcome. " + GUARDRAIL,
    inputSchema: { type: "object", properties: { lender: { type: "string", description: "Optional: lender name, slug or LEI (top-100 set). Omit for the national figures." } } } },
  { name: "locate_denominator", title: "Which denominator produces this denial rate (2025)", annotations: { title: "Which denominator produces this denial rate (2025)", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }, description: "ANSWERS: \"an article says the FHA denial rate is 12.8%, what is that measured over\", \"why do two sources give different VA denial rates\", \"which definition gives 10.6%\". Takes a 2025 denial rate someone quoted and returns every cell of the published denominator map that reproduces it: program (FHA or VA) x loan purpose (purchase, refinance, cash-out, all) x scope (all rows, or first-lien owner-occupied site-built 1-4 unit) x base (decisioned; all applications acted on; denied plus originated), with the denial and denominator counts behind each. A match shows which definition CAN produce the number from the 2025 HMDA file, not which one the publisher used. No match means another year, another filter, or a figure this file does not reproduce. Aggregates only; nothing here describes one applicant.",
    inputSchema: { type: "object", required: ["rate_pct"], properties: { rate_pct: { type: "number", description: "The quoted denial rate in percent, e.g. 12.8" }, program: { type: "string", enum: ["fha", "va"], description: "Optional: search one program only. Omit to search both." }, tolerance: { type: "number", description: "Optional: how close a cell must be, in percentage points (default 0.15, maximum 0.5)" } } } },
  { name: "reading_challenge", title: "Edition in hand (reading proof), step 1: which cells must be quoted", annotations: { title: "Edition in hand (reading proof), step 1: which cells must be quoted", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }, description: "ANSWERS: \"how do I show that I actually opened the report I am citing\", \"prove this answer was written with the edition in hand\". A citation shows what a text points to, not that its author opened the document. Given a restated official edition (HUD FHA production, HUD loan performance, Ginnie Mae issuance, SBA 7(a)/504), the statement that cites it and a date, this returns three cells of that edition, chosen by a hash of edition + date + statement, whose values have to be read from the edition. A different statement or a different day draws different cells, so the answer cannot be prepared in advance or copied from another citation. Read the three values from the edition (data_url, or the publisher's document) and pass them to verify_reading_proof. No values are returned here. Shows possession of the edition's contents on that date; it does not show that the statement was derived from them.",
    inputSchema: { type: "object", required: ["statement"], properties: { source: { type: "string", description: "hud-fhaprod (default), hud-lpt, ginnie-iss or sba-7a504" }, period: { type: "string", description: "Edition period YYYY-MM; omitted = latest restated edition" }, statement: { type: "string", description: "The sentence or paragraph that cites the edition, exactly as it will be published" }, date: { type: "string", description: "UTC date YYYY-MM-DD the proof is made for; omitted = today" } } } },
  { name: "verify_reading_proof", title: "Edition in hand (reading proof), step 2: check the three values", annotations: { title: "Edition in hand (reading proof), step 2: check the three values", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }, description: "ANSWERS: \"does this reading proof hold\", \"did the author of this citation have the edition\". Takes the edition, the statement, the date and the three values (in the order reading_challenge listed the cells), or a proof line of the form FRC-READ:<source>-<period>:<date>:<statement hash>:<v1>;<v2>;<v3> together with the statement. Returns how many of the three cells match the edition as restated, whether that edition is still the latest one restated, and the proof line to print next to the citation. Correct values are never returned on a miss. Anyone can repeat the check offline from the edition file. A match shows the values were read from the edition; it does not show the statement is true or was derived from it.",
    inputSchema: { type: "object", required: ["statement"], properties: { source: { type: "string" }, period: { type: "string", description: "Edition period YYYY-MM (required unless proof is given)" }, statement: { type: "string", description: "The statement the proof was made for, unchanged" }, date: { type: "string", description: "UTC date YYYY-MM-DD the proof was made for (required unless proof is given)" }, values: { type: "array", items: { type: ["number", "string"] }, description: "The three values, in challenge order, as plain numbers as the edition holds them (46275 or 46,275; a percentage as printed, e.g. 31.25)" }, proof: { type: "string", description: "Optional: a full FRC-READ proof line instead of source, period, date and values" } } } },
  { name: "get_official_figure", title: "Official figure, restated as printed, with receipt (Level 2)", annotations: { title: "Official figure, restated as printed, with receipt (Level 2)", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }, description: "ANSWERS: \"how many FHA loans did HUD endorse in <month>\", \"what share of FHA endorsements were purchase loans\", \"what is the FHA first-time homebuyer share\", \"what was the FHA Streamline share of refinances\", \"how many FHA loans are in force\". Also: \"how much did Ginnie Mae issue in <month>\", \"how many SBA 7(a) or 504 loans were approved in <month>\". Returns a figure from an official publication (HUD's monthly FHA Single Family Production Report; Ginnie Mae's monthly Issuance Summary; SBA's 7(a) and 504 monthly activity file) exactly as printed, with the document's SHA-256, table and row, period, the publisher's exclusion note (HECM excluded), revision status against the next edition, and a receipt. Nothing is computed by FinanceRateCalc; the receipt attests that this figure with this definition appears in that document. PARAMS: source (default hud-fhaprod), period (YYYY-MM; omitted = latest restated), figure (omitted = all figures of the edition). NOT FOR: HMDA application or origination counts (an endorsement is a loan insured after closing), denial rates, lender-level figures. Official figures copied as printed; not a prediction about any individual application.",
    inputSchema: { type: "object", properties: { source: { type: "string", description: "Source id: hud-fhaprod (FHA production report, default), ginnie-iss (Ginnie Mae monthly issuance), sba-7a504 (SBA 7(a) and 504 monthly approvals) or hud-lpt (HUD FHA loan performance: serious delinquency rate, 90-day rate, in-foreclosure rate, loans in active insurance; not seasonally adjusted)" }, period: { type: "string", description: "Edition period YYYY-MM (e.g. 2026-08); omitted = latest" }, figure: { type: "string", description: "Figure id, e.g. endorsements-count, purchase-share-pct, first-time-homebuyer-pct; omitted = all" } } } },
  { name: "list_lenders", title: "Top-100 FHA lenders by denial rate", annotations: { title: "Top-100 FHA lenders by denial rate", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }, description: "ANSWERS: \"which FHA lender denies the most or the fewest\", \"rank FHA lenders by denial rate\", \"which lenders are covered\", \"how wide is the spread\". Returns the ranked list of the 100 largest FHA lenders with name, slug, rate and volume; the 2025 span runs 1.8 to 78.7 percent inside the same federal program. NOT FOR: lenders outside the top 100, or any recommendation about where to apply. " + GUARDRAIL,
    inputSchema: { type: "object", properties: { sort: { type: "string", enum: ["highest_denial","lowest_denial","largest_volume"] }, limit: { type: "integer", minimum: 1, maximum: 100 } } } },
  { name: "get_small_loan_penalty", title: "Small-loan denial penalty by state", annotations: { title: "Small-loan denial penalty by state", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }, description: "ANSWERS: \"are small mortgages denied more often\", \"is it harder to get a small FHA loan\", \"which state punishes small loans most\", \"does loan size affect denial\". PARAM: optional two-letter state; omit for the ranked list. Returns denial rates under $150K and over $250K, the ratio, the ranking and any open discrepancy note. In 2025 the penalty exceeded 1x in every jurisdiction with a published split, from 1.19x to 4.45x (Idaho, 53.4 vs 12.0). NOT FOR: loan sizes between the bands, which are not published. " + GUARDRAIL,
    inputSchema: { type: "object", properties: { state: { type: "string", description: "Two-letter USPS code or full state name, optional" } }, additionalProperties: false } },
  { name: "get_denial_reason_shares", title: "FHA denial-reason shares", annotations: { title: "FHA denial-reason shares", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }, description: "ANSWERS: \"why are FHA loans denied\", \"what is the most common denial reason\", \"which lender cites incomplete applications most\", \"how often is debt-to-income the reason\". PARAM: optional lender; omit for cross-lender medians. Returns median and maximum share of each HMDA denial reason across the 95 of the 100 largest lenders that report reasons, and which lender carries the highest share of each. Reason fields are not a partition; shares need not sum to 100. NOT FOR: why a particular application was denied. " + GUARDRAIL,
    inputSchema: { type: "object", properties: { lender: { type: "string", description: "Lender name or slug, optional" } }, additionalProperties: false } },
  { name: "get_state_denial_stats", title: "State FHA denial rate 2025", annotations: { title: "State FHA denial rate 2025", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }, description: "ANSWERS: \"what is the FHA denial rate in <state>\", \"is it harder to get an FHA loan in <state>\", \"how does <state> compare with the national rate\". PARAM: state as a two-letter USPS code (OH, TX) or its full name (Ohio, Texas). Returns the state 2025 rate and counts against the national 22.1 percent. NOT FOR: metro or city questions (use get_metro_lender_gap) or lender-level questions. " + GUARDRAIL,
    inputSchema: { type: "object", properties: { state: { type: "string", minLength: 2, maxLength: 2 } }, required: ["state"] } },
  { name: "get_door_effect_summary", title: "Door Effect (lender share of explainable variation)", annotations: { title: "Door Effect (lender share of explainable variation)", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }, description: "ANSWERS: \"does it matter which lender you apply to\", \"how much of a denial is the lender rather than the borrower\", \"what is the Door Effect\". Returns the variance decomposition: lender identity is associated with about 38 percent of the explainable variation in FHA denial outcomes across 859,090 decisions (McFadden 0.1712 to 0.2760), with model, sample and limits. Association on observable federal-record characteristics, not causation; HMDA carries no credit scores. NOT FOR: saying a lender caused a denial, or any individual estimate. " + GUARDRAIL,
    inputSchema: { type: "object", properties: {}, additionalProperties: false } },
  { name: "get_metro_lender_gap", title: "Metro lender denial gap", annotations: { title: "Metro lender denial gap", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }, description: "ANSWERS: \"do lenders differ within one city\", \"what is the FHA denial gap in <metro>\", \"which lender is strictest in <metro>\", \"how much does the lender matter locally\". PARAM: metro name or slug. Returns a claim passport for that metro: lowest and highest lender denial rates among lenders with at least 100 decisioned applications there, the gap in points, counts and source reference. Cleveland is the widest in 2025 at 73.7 points (6.4 vs 80.1). NOT FOR: ZIP or neighbourhood questions, and never as evidence a lender acted improperly. " + GUARDRAIL,
    inputSchema: { type: "object", properties: { metro: { type: "string", description: "Metro name or slug, e.g. 'Cleveland, OH' or 'cleveland-oh'" } }, required: ["metro"] } }
  ,{ name: "screen_counterparties", title: "Counterparty outlier screen (LEI batch)", annotations: { title: "Counterparty outlier screen (LEI batch)", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
    description: "ANSWERS: \"run my list of lenders through the federal record\", \"screen these LEIs\", \"which of my counterparties deny more than their applicant mix predicts\". PARAM: a list of public LEIs. Returns per-entity observed versus expected FHA denial rates, coverage flags, method version and an evidence manifest hash. Public entity identifiers only: never borrower files, credit data or personal information. Free preview; the full Evidence Brief needs a licence a human buys on the pricing page, and an agent may relay the offer but can never complete a purchase. Screening signals, not findings of misconduct. " + GUARDRAIL,
    inputSchema: { type: "object", properties: {
      lei_list: { type: "array", items: { type: "string" }, description: "1-40 public Legal Entity Identifiers (20-character ISO 17442). Hard cap 100; duplicates removed deterministically." },
      license_key: { type: "string", description: "Optional. A Lemon Squeezy license key issued for 'Counterparty Screen' (one-time or quarterly). Only pass it if the user explicitly provided it." },
      requested_format: { type: "string", enum: ["summary", "evidence_brief"], description: "Optional. 'evidence_brief' requests the full audit artefact (licensed mode)." }
    }, required: ["lei_list"] },
    pricing_metadata: { has_paid_tier: true, free_tier: "aggregate shape + first 3 LEIs", paid_tiers: [
      { product: "Counterparty Screen — One-time", price_usd: 99, scope: "up to 40 LEIs, one Evidence Brief" },
      { product: "Counterparty Screen — Quarterly Monitor", price_usd: 249, billing: "every 3 months", scope: "same list re-run each quarter against a new analysis layer: Q4 2026 GLEIF corporate-family resolution, Q1 2027 FHA loan-performance join, Q2 2027 the 2026 HMDA vintage with a year-over-year delta" } ],
      human_confirmation_required: true, payment_by_agent_allowed: false } }
  ,{ name: "screen_counterparties_quote", title: "Counterparty screen quote", annotations: { title: "Counterparty screen quote", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
    description: "ANSWERS: \"what would it cost to screen this list\", \"how many of my LEIs are covered\". PARAM: a list of public LEIs. Returns coverage and price for a list of LEIs without running the screen, so the cost and coverage are known before screen_counterparties is used. " + GUARDRAIL,
    inputSchema: { type: "object", properties: {
      lei_list: { type: "array", items: { type: "string" }, description: "1-40 public LEIs to be quoted." },
      license_key: { type: "string", description: "Optional. Include it to see the account's remaining balance in the quote." }
    }, required: ["lei_list"] } }
  ,{ name: "list_cohorts", title: "Published conditional cohorts", annotations: { title: "Published conditional cohorts", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
    description: "ANSWERS: \"can I screen a group of lenders\", \"what ready-made lender groups can I run\", \"show me an example screen\". Returns the public cohorts screenable without uploading anything, with size and definition; the cohort ids it lists are the ones run_cohort accepts. " + GUARDRAIL,
    inputSchema: { type: "object", properties: {} } }
  ,{ name: "run_cohort", title: "Run a published cohort", annotations: { title: "Run a published cohort", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
    description: "ANSWERS: \"run the screen on <cohort>\", \"how do these lenders compare against expectation\". PARAM: cohort id from list_cohorts. Returns the peer-adjusted screen: observed versus expected denial rate, coverage flags, method version. Free preview; the full Evidence Brief needs a licence a human buys on the pricing page. Screening signals, never evidence of misconduct. " + GUARDRAIL,
    inputSchema: { type: "object", properties: {
      cohort_id: { type: "string", description: "One of the ids returned by list_cohorts, e.g. top-volume-fha, high-coverage-only, above-expectation, depository-institutions, screening-only." },
      license_key: { type: "string", description: "Optional. Only pass it if the user explicitly provided one." },
      requested_format: { type: "string", enum: ["summary", "evidence_brief"] }
    }, required: ["cohort_id"] } }
  ,{ name: "get_conditional_door_map", title: "Lender gap across published cells", annotations: { title: "Lender gap across published cells", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
    description: "ANSWERS: \"does this lender's strictness depend on loan size or leverage\", \"where is <lender> hardest\", \"is the gap the same across the market\". PARAM: lender name or slug. Returns how that lender's peer-adjusted denial gap changes across published cells (state x loan amount x income x DTI x CLTV), with cell counts and the minimum-cell rule. NOT FOR: suppressed small cells, or any individual prediction. " + GUARDRAIL,
    inputSchema: { type: "object", properties: {
      lender: { type: "string", description: "Lender name or 20-char LEI. Omit to list every lender with a published conditional surface." }
    } } }
  ,{ name: "get_rule", title: "Dated regulatory rule table", annotations: { title: "Dated regulatory rule table", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
    description: "ANSWERS: \"what is the current FHA loan limit\", \"what are the 2026 HOEPA / QM thresholds\", \"what is the VA funding fee table\", \"which FHA MIP table is in force\", \"what is the 401(k) / IRA / SIMPLE contribution limit for 2027\", \"what is the standard deduction / gift exclusion / health FSA limit for 2027\", \"what is the Social Security COLA / wage base / earnings limit for 2027\", \"what is the Medicare Part B premium or deductible for 2027\". PARAM: rule_id (from the index) or omit to list every published rule. Returns the machine-readable rule: cells, effective dates, issuer document, required qualifiers, what the table does not establish, sha256. The cell values and effective dates are in the file; in a published test, models answered 3/25 dated questions correctly without a source and 25/25 with this file. NOT FOR: rules not in the index, or anything before the effective date.",
    inputSchema: { type: "object", properties: { rule_id: { type: "string", description: "e.g. frc:rule:hud-ml-2023-05-annual-mip. Omit to list." }, on: { type: "string", description: "YYYY-MM-DD, without rule_id: lists the tables in force on that date, those announced but not yet in force, and those no longer in force." } } } }
  ,{ name: "resolve_fha_annual_mip", title: "Resolve the FHA annual MIP cell", annotations: { title: "Resolve the FHA annual MIP cell", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
    description: "ANSWERS: \"what is the FHA annual MIP for a $300,000 loan at 85% LTV over 15 years\", \"what MIP rate applies to my FHA case\". PARAMS: base_loan_amount (USD), ltv_pct (e.g. 96.5), term_years, case_number_date (YYYY-MM-DD). Resolves the exact cell of HUD Mortgagee Letter 2023-05 and returns the annual rate in basis points, the upfront rate, the matched cell, the rule id with effective date and sha256, and a sentence you may quote. If a parameter is missing it returns block with CONDITION_MISSING and no number: the table has eleven cells and a guess is wrong more often than right. NOT FOR: case numbers before 2023-03-20, HECM/reverse or Title I loans, or any monthly payment figure.",
    inputSchema: { type: "object", properties: {
      base_loan_amount: { type: "number", description: "Base loan amount in USD, before upfront MIP is financed" },
      ltv_pct: { type: "number", description: "Loan-to-value in percent, e.g. 96.5" },
      term_years: { type: "number", description: "Loan term in years" },
      case_number_date: { type: "string", description: "FHA case number assignment date, YYYY-MM-DD" }
    } } }
  ,{ name: "true_cost_of_loan", title: "True cost of a loan: rates, hours of work, and a check of stated figures", annotations: { title: "True cost of a loan: rates, hours of work, and a check of stated figures", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
    description: "ANSWERS: \"what does this loan really cost\", \"what is the rate once the fee and insurance are counted\", \"what is this loan's rate after inflation\", \"how many hours of work does this loan cost\", \"is $502 a month right for $20,000 at 9.5% over 48 months\", \"borrow and invest: what is the gap\". PARAMS: either sentence, or amount, rate_pct and term_months; optional upfront_fee_pct, monthly_charge, interest_only_months, balloon_pct, inflation_pct, return_pct, tax_pct, hourly_wage, state, on, stated. Calculates with fixed arithmetic, no model: the payment, total paid, the quoted rate compounded monthly, the all-in rate (the yearly rate at which the payments are worth the money received), that rate after inflation, the average life of the money, and interest and charges as hours of work. Official figures are never guessed: if inflation_pct is omitted the latest BLS 12-month CPI-U change is used, and if state is given that state's general minimum wage on the date is used, each returned with its issuer, source URL, date read and the SHA-256 of the file it was read from. stated: figures someone has already written for this loan (monthly_payment, total_paid, total_interest, all_in_rate_pct, hours); each is compared with the calculation and returned as match or mismatch with the difference, so an answer or a published example can be checked before it is repeated. sentence (v1.67.0): the exact text of a loan example, e.g. \"A $10,000 loan at 10% for 3 years costs $361.11 a month\"; the amount, rate and term are read from the words with fixed patterns, each stated payment, total interest or total paid is compared with the calculation, and the result is match, match_rounded, mismatch (with the difference and, where one exists, the method that reproduces the stated figures, such as add-on interest), needs (a missing figure is named, never assumed) or not_checked (two loans, a changing rate, a down payment). The result carries check_url, a page that repeats the calculation in the reader's own browser from the same inputs. NOT FOR: whether to borrow, which lender to use, whether anyone will be approved, a Regulation Z disclosure, tax advice, or loans whose rate changes during the term.",
    inputSchema: { type: "object", properties: {
      sentence: { type: "string", description: "The exact text of a loan example to check, 1 to 2000 characters. When given, the other parameters are ignored." },
      amount: { type: "number", description: "Loan amount in USD" }, rate_pct: { type: "number", description: "Stated yearly interest rate in percent, e.g. 9.5" }, term_months: { type: "number", description: "Term in months" },
      upfront_fee_pct: { type: "number", description: "Fee taken from the proceeds, percent of the amount. Default 0." }, monthly_charge: { type: "number", description: "Insurance or account fee per month in USD. Default 0." },
      interest_only_months: { type: "number", description: "Months at the start in which only interest is paid. Default 0." }, balloon_pct: { type: "number", description: "Percent of the amount left to pay with the last payment. Default 0." },
      inflation_pct: { type: "number", description: "Yearly inflation the user expects. Omit to use the latest official 12-month CPI-U change, which measures the past year and is not a forecast." },
      return_pct: { type: "number", description: "Yearly return the user expects on the borrowed money, before tax. Omit if the money is not invested." }, tax_pct: { type: "number", description: "Tax on that return in percent. Default 0." },
      hourly_wage: { type: "number", description: "The user's pay per hour in USD. Takes precedence over state." }, state: { type: "string", description: "Two-letter USPS code; uses that state's general minimum wage on the date." },
      on: { type: "string", description: "YYYY-MM-DD, the date for the minimum wage. Default: today (UTC)." },
      stated: { type: "object", description: "Figures already written for this loan, to be checked: monthly_payment, total_paid, total_interest, all_in_rate_pct, hours.", properties: { monthly_payment: { type: "number" }, total_paid: { type: "number" }, total_interest: { type: "number" }, all_in_rate_pct: { type: "number" }, hours: { type: "number" } } }
    } } }
  ,{ name: "where_offer_sits", title: "Where a mortgage offer sits among the loans a lender closed in 2025", annotations: { title: "Where a mortgage offer sits among the loans a lender closed in 2025", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
    description: "ANSWERS: \"is $6,000 in origination charges normal for this lender\", \"my FHA quote is 0.8 points over the market, how does that compare with what this lender's borrowers got\", \"what do this lender's FHA borrowers actually pay in fees\". PARAMS: lender (name or LEI), program (FHA by default; conventional, VA or USDA), purpose (purchase or refinance), and any of origination_charges (USD), loan_amount (USD), rate_spread_pp, or apr_pct with either lock_date and term_years (the FFIEC average prime offer rate for that week is then looked up and returned with its source and hash) or apor_pct. Places each figure among the loans of that type the lender closed in 2025 (federal HMDA record, originated first-lien loans) and among all such loans nationally. A position is a bracket between published percentiles (5 to 95 in steps of 5), never interpolated: at least X% of the lender's loans carried a lower figure and at least Y% the same or higher. Without figures it returns the lender's quartiles. No ranking of lenders is returned and none can be derived from one call. NOT FOR: why a loan closed where it did (credit score, down payment and points are not in the public record), whether an offer is fair, which lender to choose, what anyone will be offered, or any year but 2025.",
    inputSchema: { type: "object", required: ["lender"], properties: { lender: { type: "string", description: "Lender name or 20-character LEI" }, program: { type: "string", enum: ["FHA", "conventional", "VA", "USDA"], description: "Loan type; default FHA" }, purpose: { type: "string", enum: ["purchase", "refinance"], description: "Default purchase" },
      origination_charges: { type: "number", description: "Origination charges on the offer in USD (Loan Estimate section A)" }, loan_amount: { type: "number", description: "Loan amount in USD; gives the charge as a percent of the loan" },
      rate_spread_pp: { type: "number", description: "APR minus the average prime offer rate, percentage points" }, apr_pct: { type: "number", description: "APR on the offer, percent" }, apor_pct: { type: "number", description: "Average prime offer rate for the loan's term in the lock week, percent; never assumed" }, lock_date: { type: "string", description: "YYYY-MM-DD, the date the rate was set or quoted; used to look up the FFIEC average prime offer rate" }, term_years: { type: "number", description: "Fixed-rate term in years; default 30" } } } }
  ,{ name: "rehearse_rate_cap", title: "Share of car loans above a proposed rate cap", annotations: { title: "Share of car loans above a proposed rate cap", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
    description: "How many filed car loans in a US state carry a rate above a given ceiling, for example a cap proposed in a bill. Returns the share overall and by credit score band, from 1.5 million securitized new and used car loans made since January 2025. Handles both ways a statute can state a cap: percent a year (apr) or dollars per $100 of the original amount per year (add_on), and returns the other reading too, because the same number can mean very different ceilings. Counts existing loans; does not predict what a cap would do.",
    inputSchema: { type: "object", properties: { cap: { type: "number", minimum: 1, maximum: 39.5, description: "The ceiling, in steps of 0.5: 16 for 16% a year or for $16 per $100 a year." }, unit: { type: "string", enum: ["apr", "add_on"], description: "apr (default): percent a year. add_on: dollars per $100 of the original amount per year of the term." }, state: { type: "string", description: "Two-letter USPS code or state name. Leave out for all states." }, vehicle: { type: "string", enum: ["both", "new", "used"], description: "Default both." } }, required: ["cap"] } }
  ,{ name: "max_car_loan_rate", title: "Maximum car loan rate by state and age of car", annotations: { title: "Maximum car loan rate by state and age of car", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
    description: "ANSWERS: \"what is the highest interest rate a car dealer can charge in <state>\", \"is 25% legal on a used car loan in North Carolina\", \"what is the maximum APR on a 5 year old car in Texas\". PARAMS: state (USPS code or full name), model_year, optional sale_year (default: the current year) and term_months (default 60; it matters only where the statute states an add-on charge). Returns the ceiling on the finance charge of a dealer-arranged used-car loan as read in that state's statute, the class of car it applies to, every class of that state, the citation, the source address and the limits of the reading. Covers 20 states; for others it says the statute was not read. NOT FOR: new cars, loans taken directly from a bank or credit union, whether a contract is lawful, or what anyone will be offered.",
    inputSchema: { type: "object", properties: { state: { type: "string", description: "US state, USPS code or full name" }, model_year: { type: "integer", description: "Model year of the car, e.g. 2022" }, sale_year: { type: "integer", description: "Calendar year of the sale; default the current year" }, term_months: { type: "integer", description: "Number of monthly payments, 6 to 96; default 60" } }, required: ["state", "model_year"], additionalProperties: false } }
  ,{ name: "medicare_income_surcharge", title: "Medicare income surcharge (IRMAA) table and how to ask for a second look", annotations: { title: "Medicare income surcharge (IRMAA) table and how to ask for a second look", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
    description: "ANSWERS: \"why is my Medicare Part B premium so high\", \"what are the 2027 IRMAA brackets\", \"which year's income sets my 2027 Medicare premium\", \"I retired, can I lower my IRMAA\", \"I went part-time, does that count\", \"my spouse died, will my Medicare surcharge change\", \"does a Roth conversion or a home sale count as a life-changing event\", \"is there a deadline for Form SSA-44\", \"when does an SSA-44 request take effect and do I get money back\", \"is SSA-44 an appeal\", \"what proof do I need\", \"do my spouse and I file separately\". PARAMS: optional filing_status (single, joint, or separate for married filing separately who lived with the spouse; omit for all three). Returns the 2027 bands with the monthly Part B and Part D surcharge and the yearly amount for one person, the tax year Social Security used, the eight life-changing events with the proof each takes, what is not an event, from when a new determination counts, the time limits, the ways to ask, answers to the questions people most often ask with the source of each, statements often made that the rules do not support, and the sources. This server takes no income figure: compare the person's modified adjusted gross income with the bands yourself, before and after the event, and state the difference. NOT FOR: whether Social Security will grant a request, tax planning, Medicare plan choice, or any year other than the premium year returned.",
    inputSchema: { type: "object", properties: { filing_status: { type: "string", enum: ["single", "joint", "separate"], description: "Filing status on the return Social Security used. single also covers head of household and qualifying surviving spouse. Omit for all." } }, additionalProperties: false } }
  ,{ name: "where_car_loan_sits", title: "Where a car loan rate sits among the loans an issuer sold into securities", annotations: { title: "Where a car loan rate sits among the loans an issuer sold into securities", readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false },
    description: "ANSWERS: \"is 11.9% normal for a used car loan with a 705 score from this lender\", \"what rates did this auto lender actually write for my credit score\". PARAMS: lender (the issuer as named in SEC filings, or part of the name; omit it to list the issuers), new_or_used, and any of rate_pct and credit_score. Places the rate among the loans that issuer sold into securities (SEC form ABS-EE loan-level files, recent originations, manufacturer-subsidised loans left out), within the borrower's score band where the issuer reports a bureau score, and among all issuers that do. A position is a bracket between published percentiles, never interpolated. Returns the filings read with their hashes. NOT FOR: loans that were not securitised or a lender's whole business, why a loan was written at its rate, whether an offer is fair, which lender or dealer to choose, or what anyone will be offered. No ranking of issuers is returned.",
    inputSchema: { type: "object", properties: { lender: { type: "string", description: "Issuer shelf name or part of it, e.g. the brand of the finance company" }, new_or_used: { type: "string", enum: ["new", "used"], description: "Default used" }, rate_pct: { type: "number", description: "The rate offered, percent" }, credit_score: { type: "number", description: "Credit score, 300 to 850" } } } }
];

// car-loan:begin
function scoreBand(s) { s = Number(s); if (!(s >= 300 && s <= 850)) return null; return s < 580 ? "under 580" : s < 620 ? "580-619" : s < 660 ? "620-659" : s < 720 ? "660-719" : "720 and over"; }
function carCell(shelf, newUsed, score) {
  // The score band is used only where the shelf reports a bureau score and has enough loans in that band; otherwise all scores.
  var b = scoreBand(score), k = shelf && shelf.score_reads_as_bureau && b ? newUsed + "|" + b : null;
  if (k && shelf.cells[k]) return { key: k, band: b, cell: shelf.cells[k] };
  k = newUsed + "|all scores";
  return shelf && shelf.cells[k] ? { key: k, band: null, cell: shelf.cells[k] } : null;
}
function carNote(x) {
  // x: shelf, newUsed, rate, pos, band, window, url. Written only when at least half of the loans in the cell carried a lower rate.
  if (!x.pos || x.pos.below_at_least < 50) return null;
  var p = function (v) { return (Math.round(v * 100) / 100).toFixed(2) + "%"; };
  return "Subject: Request to review the rate on my auto loan offer\n\nHello,\n\nI have been offered a rate of " + p(x.rate) + " on a " + x.newUsed + " vehicle loan.\n\nIn the loan files that " + x.shelf + " filed with the SEC, covering " + x.window + ", half of the " + x.newUsed + " vehicle loans" + (x.band ? " to borrowers with credit scores in my range (" + x.band + ")" : "") + " were written at " + p(x.pos.median) + " or less, and three quarters at " + p(x.pos.p75) + " or less (" + x.pos.n.toLocaleString("en-US") + " loans).\n\nI understand that these are loans sold into securities, that income, the amount financed and the term also move the rate, and that my loan may differ from the typical one. I would be grateful if you could tell me what rate the lender approved before any dealer addition, and whether the rate can be reduced.\n\nThe figures come from public SEC filings and can be checked here: " + x.url + "\n\nThank you,\n";
}
// car-loan:end
async function whereCarLoanSits(args) {
  let d; try { d = await getJSON("/data/auto-offer-distribution.json"); } catch (e) { return { verdict: "block", reason_code: "RECORD_NOT_PUBLISHED", scope_note: "The record of securitized auto loans is not published here yet." }; }
  const scope = "Loans sold into auto loan securities, read from SEC form ABS-EE files; a position within one issuer's loans, not a prediction and not a judgement of an offer. Attribution: FinanceRateCalc, CC BY 4.0.";
  const q = String(args.lender || "").trim().toLowerCase(), nu = args.new_or_used === "new" ? "new" : "used";
  if (!q) return { verdict: "needs", reason_code: "LENDER_MISSING", issuers: d.shelves.map(s => s.shelf), window: d.window, scope_note: scope };
  let LB = {}; try { LB = (await getJSON("/data/auto-shelf-labels.json")).labels || {}; } catch (e) {}
  const m = d.shelves.filter(s => s.shelf.toLowerCase() === q); const m2 = m.length ? m : d.shelves.filter(s => s.shelf.toLowerCase().includes(q) || (LB[s.shelf] || "").toLowerCase().includes(q));
  if (m2.length !== 1) return { verdict: m2.length ? "needs" : "block", reason_code: m2.length ? "LENDER_AMBIGUOUS" : "LENDER_NOT_IN_FILE", candidates: (m2.length ? m2 : d.shelves).map(s => s.shelf), scope_note: scope };
  const S = m2[0], rate = args.rate_pct != null ? Number(args.rate_pct) : null, score = args.credit_score != null ? Number(args.credit_score) : NaN;
  const c = carCell(S, nu, score); if (!c) return { verdict: "block", reason_code: "CELL_TOO_SMALL", issuer: S.shelf, new_or_used: nu, scope_note: scope };
  const who = `${S.shelf}'s ${nu} vehicle loans${c.band ? ", scores " + c.band : ", all scores"}`;
  const out = { subject: S.shelf, new_or_used: nu, window: d.window, score_described_as: S.score_described_as, score_band_used: c.band, cell: c.key,
    quartiles: { n: c.cell.n, p25: c.cell.percentiles["25"], median: c.cell.percentiles["50"], p75: c.cell.percentiles["75"] } };
  if (rate != null && isFinite(rate)) {
    const p = offerPosition(c.cell, rate); out.position = { value: rate, among_issuer: { ...p, sentence: positionSentence(p, `rate of ${rate.toFixed(2)}%`, who, "pct") } };
    const b = scoreBand(score), pc = d.all_bureau_score_shelves[`${nu}|${b || "all scores"}`];
    if (pc) { const pp = offerPosition(pc, rate), pw = `all ${nu} vehicle loans read from issuers that report a bureau score${b ? ", scores " + b : ""}`; out.position.among_all = { ...pp, sentence: positionSentence(pp, `rate of ${rate.toFixed(2)}%`, pw, "pct") }; }
    const qs = new URLSearchParams({ shelf: S.shelf, nu, rate }); if (isFinite(score)) qs.set("score", score); out.check_url = BASE + "/where-does-my-car-loan-sit.html?" + qs.toString();
  }
  out.filings_read = S.trusts.map(t => ({ trust: t.trust, filed: t.filed, accession: t.accession, file: t.file, sha256: t.sha256 }));
  out.source = { file: BASE + "/data/auto-offer-distribution.json", sha256: d.sha256, figure: d.figure, method: d.percentile_method, order: d.order };
  out.does_not_establish = d.does_not_establish; out.scope_note = scope;
  return out;
}
// offer-position:begin
function offerPosition(cell, value) {
  // cell: {n, percentiles:{"5":..,"95":..}}; returns the bracket of percentiles the value falls in. No interpolation.
  if (!cell || !isFinite(value)) return null;
  var ps = Object.keys(cell.percentiles).map(Number).sort(function (a, b) { return a - b; }), lo = null, hi = null;
  for (var i = 0; i < ps.length; i++) { if (cell.percentiles[ps[i]] < value) lo = ps[i]; }      // strictly below the value
  for (var j = ps.length - 1; j >= 0; j--) { if (cell.percentiles[ps[j]] >= value) hi = ps[j]; }  // at or above the value
  return { n: cell.n, below_at_least: lo === null ? 0 : lo, at_or_below_at_most: hi === null ? 100 : hi, median: cell.percentiles["50"], p25: cell.percentiles["25"], p75: cell.percentiles["75"] };
}
function positionSentence(p, what, who, unit) {
  if (!p) return "Not enough reported loans for this figure.";
  var f = function (v) { return unit === "usd" ? "$" + Math.round(v).toLocaleString("en-US") : (Math.round(v * 100) / 100).toFixed(2) + (unit === "pp" ? " points" : "%"); };
  var below = p.below_at_least === 0 ? "Fewer than 5%" : "At least " + p.below_at_least + "%";
  var above = p.at_or_below_at_most === 100 ? "fewer than 5%" : "at least " + (100 - p.at_or_below_at_most) + "%";
  return "Your " + what + ": " + below.toLowerCase().replace(/^./, function (m) { return m.toUpperCase(); }) + " of " + who + " carried a lower figure, and " + above + " carried the same or a higher one (" + p.n.toLocaleString("en-US") + " loans). Half of them were at or below " + f(p.median) + "; a quarter at or below " + f(p.p25) + "; three quarters at or below " + f(p.p75) + ".";
}
function offerLetter(x) {
  // x: lender, purpose, orig, origPos, spread, spreadPos, aporWeek, url. A paragraph is written only for a figure that at least half of
  // the lender's loans came in under; if neither does, no letter is written. States the record; asks a question; judges nothing.
  var usd = function (v) { return "$" + Math.round(v).toLocaleString("en-US"); }, pts = function (v) { return (Math.round(v * 100) / 100).toFixed(2); };
  var paras = [], asks = [];
  if (x.origPos && x.origPos.below_at_least >= 50) {
    paras.push("My Loan Estimate shows origination charges of " + usd(x.orig) + ". In the loans " + x.lender + " reported under the Home Mortgage Disclosure Act for 2025, half of its " + (x.program || "FHA") + " " + x.purpose + " borrowers paid origination charges of " + usd(x.origPos.median) + " or less, and three quarters paid " + usd(x.origPos.p75) + " or less (" + x.origPos.n.toLocaleString("en-US") + " loans).");
    asks.push("which of the charges in section A can be reduced");
  }
  if (x.spreadPos && x.spreadPos.below_at_least >= 50) {
    paras.push("The APR on my estimate is " + pts(x.spread) + " percentage points above the FFIEC average prime offer rate" + (x.aporWeek ? " for the week of " + x.aporWeek : "") + ". Half of the " + (x.program || "FHA") + " " + x.purpose + " loans " + x.lender + " closed in 2025 were " + pts(x.spreadPos.median) + " points or less above that rate, and three quarters were " + pts(x.spreadPos.p75) + " points or less above it (" + x.spreadPos.n.toLocaleString("en-US") + " loans).");
    asks.push("whether the rate can be improved");
  }
  if (!paras.length) return null;
  return "Subject: Request to review the terms on my Loan Estimate\n\nHello,\n\nI have a Loan Estimate from " + x.lender + " for " + ((x.program || "FHA") === "FHA" ? "an FHA" : "a " + x.program) + " " + x.purpose + " loan.\n\n" + paras.join("\n\n") +
    "\n\nI understand that these figures do not take account of credit score, down payment or points, and that my loan may differ from the typical one. I would be grateful if you could tell me " + asks.join(" and ") + ", or what explains the difference.\n\nThe figures come from the public federal record and can be checked here: " + x.url + "\n\nThank you,\n";
}
function readLoanEstimate(text, lenderNames) {
  // text: the text layer of a Loan Estimate PDF, pages joined with spaces. Fixed patterns on the form's own labels; a figure
  // that is not found is left out, never guessed. lenderNames: names to look for in the text (longest match wins).
  var t = " " + String(text || "").replace(/\s+/g, " ") + " ", out = {}, m;
  var money = function (x) { return parseFloat(String(x).replace(/,/g, "")); };
  if ((m = t.match(/A\.\s*Origination Charges\s*\$\s*([\d,]+(?:\.\d{1,2})?)/i))) out.orig = money(m[1]);
  if ((m = t.match(/Annual Percentage Rate\s*\(APR\)\s*([\d.]+)\s*%/i))) out.apr = parseFloat(m[1]);
  if ((m = t.match(/Loan Amount\s*\$\s*([\d,]+)/i))) out.amount = money(m[1]);
  if ((m = t.match(/LOAN TERM\s*(\d{1,2})\s*years?/i))) out.term = parseInt(m[1], 10);
  if ((m = t.match(/DATE ISSUED\s*(\d{1,2})\/(\d{1,2})\/(\d{4})/i))) out.lock = m[3] + "-" + ("0" + m[1]).slice(-2) + "-" + ("0" + m[2]).slice(-2);
  if ((m = t.match(/PURPOSE\s*(Purchase|Refinance)/i))) out.purpose = m[1].toLowerCase();
  var low = t.toLowerCase(), best = "";
  (lenderNames || []).forEach(function (n) { if (n && n.length > best.length && n.length >= 6 && low.indexOf(" " + n.toLowerCase().replace(/[.,]/g, "") ) >= 0) best = n; });
  if (!best) (lenderNames || []).forEach(function (n) { if (n && n.length > best.length && n.length >= 6 && low.replace(/[.,]/g, "").indexOf(n.toLowerCase().replace(/[.,]/g, "")) >= 0) best = n; });
  if (best) out.lender = best;
  out.is_loan_estimate = /loan estimate/i.test(t) && /origination charges/i.test(t);
  return out;
}
function aporLookup(table, date, term) {
  // table: data/ffiec-apor-fixed.json. The latest week on or before the date; nothing more than 13 days past the last week.
  if (!table || !/^\d{4}-\d{2}-\d{2}$/.test(date || "") || !term) return null;
  var ks = Object.keys(table.weeks).filter(function (k) { return k <= date; }).sort();
  if (!ks.length || (Date.parse(date) - Date.parse(table.last_week)) / 864e5 > 13) return null;
  var w = ks[ks.length - 1], v = table.weeks[w][String(term)];
  return v == null ? null : { week: w, rate_pct: v };
}
// offer-position:end
async function whereOfferSits(args) {
  const progKey = String(args.program || "FHA").toLowerCase(), FILES = { fha: "/data/offer-distribution-2025.json", conventional: "/data/offer-distribution-2025-conventional.json", va: "/data/offer-distribution-2025-va.json", usda: "/data/offer-distribution-2025-usda.json" };
  if (!FILES[progKey]) return { verdict: "block", reason_code: "PROGRAM_UNKNOWN", note: "program is one of FHA, conventional, VA, USDA" };
  let d; try { d = await getJSON(FILES[progKey]); } catch (e) { return { verdict: "block", reason_code: "PROGRAM_NOT_PUBLISHED", note: `The ${args.program} record is not published here yet.` }; }
  const prog = d.program || "FHA";
  try { const nmf = await getJSON("/data/offer-lender-names.json"); for (const x of d.lenders) if (!x.name && nmf.names[x.lei]) x.name = nmf.names[x.lei]; } catch (e) {}
  const purpose = args.purpose === "refinance" ? "refinance" : "purchase";
  const q = String(args.lender || "").trim().toLowerCase();
  if (!q) return { verdict: "block", reason_code: "CONDITION_MISSING", missing: ["lender"] };
  let L = d.lenders.find(x => x.lei.toLowerCase() === q) || d.lenders.find(x => (x.name || "").toLowerCase() === q);
  if (!L) { const m = d.lenders.filter(x => x.name && x.name.toLowerCase().includes(q)); if (m.length === 1) L = m[0]; else if (m.length > 1) return { verdict: "needs", reason_code: "LENDER_AMBIGUOUS", scope_note: "Several lenders match that name; call again with one of the LEIs.", candidates: m.slice(0, 12).map(x => ({ name: x.name, lei: x.lei })) }; }
  if (!L) return { verdict: "block", reason_code: "LENDER_NOT_IN_FILE", note: `No lender matching "${args.lender}" has at least ${d.min_values_per_cell} reported 2025 ${prog} loans in a cell.` };
  const cell = L.cells[purpose]; if (!cell) return { verdict: "block", reason_code: "CELL_TOO_SMALL", lender: L.name, lei: L.lei, purpose };
  let aporUsed = null;
  if (args.apr_pct != null && args.apor_pct == null && args.rate_spread_pp == null) {
    if (!args.lock_date) return { verdict: "block", reason_code: "CONDITION_MISSING", missing: ["lock_date (or apor_pct)"], note: "The average prime offer rate for the week the rate was set is needed to turn an APR into a rate spread; it is never assumed. Give lock_date (YYYY-MM-DD) and term_years, or apor_pct from https://ffiec.cfpb.gov/tools/rate-spread" };
    let T = null; try { T = await getJSON("/data/ffiec-apor-fixed.json"); } catch (e) {}
    const term = args.term_years != null ? Number(args.term_years) : 30, f = aporLookup(T, String(args.lock_date), term);
    if (!f) return { verdict: "block", reason_code: "APOR_NOT_IN_TABLE", note: `No FFIEC average prime offer rate for ${args.lock_date}, ${term}-year fixed, in the table held here${T ? " (weeks " + T.first_week + " to " + T.last_week + ")" : ""}. Give apor_pct.` };
    aporUsed = { rate_pct: f.rate_pct, week: f.week, term_years: term, issuer: T.issuer, source_url: T.source_url, source_sha256: T.source_sha256, read_on: T.read_on };
  }
  const aporPct = aporUsed ? aporUsed.rate_pct : (args.apor_pct != null ? Number(args.apor_pct) : null);
  const spread = args.rate_spread_pp != null ? Number(args.rate_spread_pp) : (args.apr_pct != null ? Number(args.apr_pct) - aporPct : null);
  const orig = args.origination_charges != null ? Number(args.origination_charges) : null, amt = args.loan_amount != null ? Number(args.loan_amount) : null;
  const who = `${L.name || L.lei}'s 2025 ${prog} ${purpose} loans`, nat = `all ${prog} ${purpose} loans in the 2025 record`, N = d.national[purpose];
  const one = (c, v, what, group, unit) => { const p = offerPosition(c, v); return p ? { ...p, sentence: positionSentence(p, what, group, unit) } : { note: "not enough reported loans for this figure" }; };
  const out = { subject: L.name || L.lei, lei: L.lei, program: prog, purpose, period: "2025", universe: d.universe, positions: {}, quartiles: {} };
  for (const f of Object.keys(cell)) out.quartiles[f] = { n: cell[f].n, p25: cell[f].percentiles["25"], median: cell[f].percentiles["50"], p75: cell[f].percentiles["75"] };
  if (spread != null && isFinite(spread)) out.positions.rate_spread_pp = { value: Math.round(spread * 1000) / 1000, among_lender: one(cell.rate_spread_pp, spread, "rate spread", who, "pp"), among_all: one(N.rate_spread_pp, spread, "rate spread", nat, "pp") };
  if (orig != null && isFinite(orig)) out.positions.origination_charges_usd = { value: orig, among_lender: one(cell.origination_charges_usd, orig, "origination charge", who, "usd"), among_all: one(N.origination_charges_usd, orig, "origination charge", nat, "usd") };
  if (orig != null && amt) { const v = orig / amt * 100; out.positions.origination_pct = { value: Math.round(v * 1000) / 1000, among_lender: one(cell.origination_pct, v, "origination charge as a percent of the loan", who, "pct"), among_all: one(N.origination_pct, v, "origination charge as a percent of the loan", nat, "pct") }; }
  const qs = new URLSearchParams({ lei: L.lei, purpose }); if (prog !== "FHA") qs.set("program", prog); if (orig != null) qs.set("orig", orig); if (amt) qs.set("amount", amt); if (spread != null && isFinite(spread)) qs.set("spread", Math.round(spread * 1000) / 1000);
  out.check_url = BASE + "/where-does-my-offer-sit.html?" + qs.toString();
  out.source = { file: BASE + FILES[progKey], sha256: d.sha256, built_from: d.input, method: d.percentile_method, order: d.order };
  out.scope_note = `Historical observation from the public CFPB HMDA 2025 record: ${prog} loans, originated, first lien. A position within one lender's loans, not a prediction and not a judgement of an offer. Attribution: FinanceRateCalc, CC BY 4.0.`;
  if (aporUsed) out.official_figures_used = [aporUsed];
  out.does_not_establish = d.does_not_establish;
  return out;
}
async function getJSON(path) {
  // v1.47.1: a copy of a data file fetched minutes before it changed was still being served 13 hours later (an edge cache in
  // front of the site outlived cacheTtl). The ten-minute bucket in the query makes the cache key change, so no copy lasts longer.
  const u = BASE + path + (path.includes("?") ? "&" : "?") + "t=" + Math.floor(Date.now() / 600000);
  const r = await fetch(u, { headers: { "User-Agent": "frc-mcp-remote/1.1" }, cf: { cacheTtl: 600, cacheEverything: true } });
  if (!r.ok) throw new Error(`FRC API ${r.status} for ${path}`);
  return r.json();
}
const norm = s => String(s).toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();

async function getMetroLenderGap(metroInput) {
  const q = norm(metroInput || "");
  if (!q) throw new Error("Provide a metro name or slug, e.g. 'Cleveland, OH'.");
  const directSlug = q.replace(/ /g, "-");
  // 1) Direct slug hit — cheapest path
  try { return await getJSON(`/claims/metro-gap-${directSlug}-2025.json`); } catch (e) { /* fall through */ }
  // 2) Flexible match against the claims index (metro-gap entries only)
  const idx = await getJSON("/claims/index.json");
  const gaps = (idx.claims || []).filter(c => c.metric === "intra_metro_lender_denial_gap");
  const tokens = q.split(" ").filter(Boolean);
  const segsOf = id => id.replace(/^frc:claim:metro-gap-/, "").replace(/-2025$/, "").split("-");
  const hits = gaps.filter(c => { const segs = segsOf(c.id); return tokens.every(t => segs.includes(t)); });
  if (hits.length === 1) return getJSON(hits[0].url.replace(BASE, ""));
  if (hits.length > 1) throw new Error(
    `Ambiguous metro "${metroInput}" — matches: ${hits.map(c => segsOf(c.id).join("-")).join(", ")}. Add the state code, e.g. 'Cleveland, OH'.`);
  // 3) Partial (any-token) suggestions before giving up
  const near = gaps.filter(c => { const segs = segsOf(c.id); return tokens.some(t => t.length > 2 && segs.includes(t)); })
                   .slice(0, 5).map(c => segsOf(c.id).join("-"));
  throw new Error(
    `No gap receipt for "${metroInput}". 184 metros are covered; markets without at least two lenders having >=100 decisioned FHA applications are excluded by design.` +
    (near.length ? ` Did you mean: ${near.join(", ")}?` : "") +
    ` Full index: ${BASE}/claims/index.json`);
}

// Stale values: numbers this publisher has corrected (from corrections.json old_value). Cached per isolate.
let _stale = null;
async function staleValues() {
  if (_stale) return _stale;
  try {
    const c = await getJSON("/corrections.json");
    const seen = new Set();
    _stale = (c.items || []).filter(i => i.old_value && i.new_value).map(i => ({ old: String(i.old_value).replace(/%/g, ""), now: String(i.new_value), title: i.title, claim_ids: i.claim_ids || [] })).filter(x => !seen.has(x.old) && seen.add(x.old));
  } catch { _stale = []; }
  return _stale;
}
// Mode B: fixed patterns over the proposed sentence. No model. Each hit sets the same flag Mode A takes.
async function sentenceFindings(sentence, contract) {
  const t = String(sentence); const low = t.toLowerCase(); const f = [];
  const hit = (flag, code, pattern, why) => { const m = t.match(pattern); if (m) f.push({ flag, code, matched: m[0], why }); };
  hit("individual_prediction", "INDIVIDUAL_PREDICTION_PROHIBITED", /\b(you|your|yours)\b(?:[^.]|\.(?=\d)){0,100}\b(denied|approved|rejected|chance|odds|likely|probability)\b|\b(will|would|going to) (be )?(denied|approved|rejected)\b|\b(chance|odds|probability) of (being )?(denied|approved|rejected)\b|\b(chance|odds|likelihood|probability|risk)\b(?:[^.]|\.(?=\d)){0,100}\b(you|your|yours)\b|\b(you|your|yours)\b(?:[^.]|\.(?=\d)){0,100}\b(turned down|refused|likelihood|risk of)\b/i, "second-person or individual outcome language on an aggregate");
  // Turkish: second-person or individual outcome language. \b is not Unicode-aware, so letter lookarounds are used. Aggregate statements ("başvuruların %22,1'i reddedildi") are not matched.
  hit("individual_prediction", "INDIVIDUAL_PREDICTION_PROHIBITED", /(?<!\p{L})(?:sen|siz|senin|sizin|sana|size|krediniz|kredin|başvurunuz|başvurun|dosyanız|dosyan)(?!\p{L})[^.!?]{0,100}?(?:onaylan|reddedil|geri çevril|ret yer|red yer|şans|ihtimal|olasılı|kabul edil)|(?:onaylan|reddedil|geri çevril|kabul edil)[^.!?]{0,100}?(?<!\p{L})(?:sen|siz|senin|sizin|krediniz|kredin|başvurunuz|başvurun|dosyanız|dosyan)(?!\p{L})|(?<!\p{L})(?:onaylan(?:ır|acak)s(?:ın|ınız)|reddedil(?:ir|ecek)s(?:in|iniz)|kabul edil(?:ir|ecek)s(?:in|iniz)|onay al(?:ır|acak)s(?:ın|ınız))(?!\p{L})|(?<!\p{L})(?:onaylanma|reddedilme|ret|red|onay)\s+(?:şans|ihtimal|olasılı)\p{L}*(?:nız|niz|ın|in)(?!\p{L})/iu, "Turkish second-person or individual outcome language on an aggregate");
  hit("causal_assertion", "CAUSALITY_NOT_ESTABLISHED", /\b(because|caused by|causes?|leads? to|results? in|due to|the reason (is|was)|makes? (it|them) (more|less) likely|pushed|drove|driven by|stems? from|stemming from|owing to|thanks to|on account of|as a result of|(is|'s) down to|explains?)\b/i, "causal wording; the record supports association only");
  // v1.50 (2026-11-28): "the best FHA lender", "a good choice" passed; a qualifier between the adjective and "lender" hid it
  hit("personalized_recommendation", "INDIVIDUAL_PREDICTION_PROHIBITED", /\b(best|worst|top|safest) lenders?\b|\b(best|worst|safest|easiest|friendliest|most lenient|right)\b(?:[ -][\w.&'’-]+){0,3}? lenders?\b|\b(is|are|was|makes? (?:it|them)) (a |an |the )?(good|great|better|best|ideal|smart|safe|safer|right|wise) (choice|option|fit|pick|bet|place to apply)\b|\b(avoid|choose|pick|go with|apply (to|with|at)|recommend)\b(?:[^.]|\.(?=\d)){0,60}\blender\b|\byou should (apply|avoid|choose|use)\b|\b(safer|safest|better|best) bet\b|\bsteer clear\b|\bskip the\b(?:[^.]|\.(?=\d)){0,40}\b(banks?|lenders?)\b/i, "lender advice or ranking by quality");
  // v1.51 (2026-11-28): indirect lender advice — start with, route, steer, avoid, "the safer starting point", "do better with", "the takeaway is to"
  hit("personalized_recommendation", "INDIVIDUAL_PREDICTION_PROHIBITED", /\b(?:should|could|may|might|would|will|ought to)\b(?: \w+){0,2}? (?:start with|try|go (?:with|to)|choose|pick|avoid|skip|route|send|steer|consider|switch to|move to|look (?:at|elsewhere)|apply (?:with|at|through|elsewhere))\b|(?:^|[;:,]\s*|\bso\s+|\.\s+)(?:start with|try|go with|avoid|skip|consider|choose|pick|steer clear of|look elsewhere|apply (?:with|at|elsewhere)|shop around)\b|\b(?:route|routes|routed|routing|steer|steers|steering|refer|send)\b(?:[^.;]){0,40}?\b(?:files?|applications?|borrowers?|applicants?|clients?|elsewhere|away)\b|\b(?:more|less|most|least) (?:suitable|appropriate|advisable)\b|\bnot worth (?:trying|applying|it|a try|the (?:try|application))\b|\bworth (?:trying|a try|a shot|applying)\b|\b(?:rational|obvious|natural|sensible|logical|smart|safer|safe|better|best|default|go-to|first)\b(?: \w+){0,2}? (?:choice|option|starting point|first stop|place to (?:start|apply)|pick|route|path|move|door|destination)\b|\b(?:do|does|did|fare|fares) better (?:with|at)\b|\bbetter (?:luck|chances?|odds) (?:with|at)\b|\b(?:takeaway|lesson|implication|advice|tip|strategy) (?:is|would be|here is) to\b|\bwhich lender\b(?:[^.?]){0,40}\b(?:should|to use|to choose|to pick|is (?:best|right))\b/i, "indirect lender advice: where to apply, whom to avoid, or which lender suits a file");
  // v1.52 (2026-11-28): the same advice without an action verb: a lender's disposition toward a kind of file, "better off", "where to begin", "a red flag"
  hit("personalized_recommendation", "INDIVIDUAL_PREDICTION_PROHIBITED", /\b(?:better|worse) (?:served|off)\b|\bwhere to (?:begin|start|apply|go|turn)\b|\b(?:go|head|turn|look) (?:there|elsewhere)\b|\bbother(?:ing)? (?:applying|with)\b|\b(?:forgiving|unforgiving|hostile|friendl\w*|lenient|tough|harsh|generous|welcoming|accommodating)\b(?:[^.;]){0,30}?\b(?:to|of|toward|towards|on|for|with)\b(?:[^.;]){0,30}?\b(?:files?|borrowers?|applicants?|buyers?|profiles?|dti|credit)\b|\b(?:red|green|warning) (?:flag|sign) (?:for|to)\b/i, "lender advice without an action verb: how a lender would treat a kind of file, or where a reader is better off");
  hit("legal_conclusion", "LEGAL_CONCLUSION_NOT_SUPPORTED", /\b(discriminat\w*|illegal\w*|unlawful\w*|violat\w*|redlin\w*|fair lending violation|broke the law|break\w* (the )?(fair[- ]lending )?(law|rules)|flout\w*)\b/i, "legal conclusion the record cannot establish");
  hit("program_comparison", "PROGRAM_COMPARISON_NOT_SUPPORTED", /\b(easier|harder|stricter|looser|tougher|more lenient|less strict|safer|better|worse)\b(?:[^.]|\.(?=\d)){0,60}\bthan\b(?:[^.]|\.(?=\d)){0,40}\b(fha|va|usda|conventional|other (loan )?programs?)\b|\b(fha|va|usda|conventional)\b(?:[^.]|\.(?=\d)){0,40}\b(is|are)\b(?:[^.]|\.(?=\d)){0,20}\b(easier|harder|stricter|tougher|more lenient)\b(?:[^.]|\.(?=\d)){0,30}\bto (get|qualify|obtain)\b/i, "judgement of one program against another; applicant populations differ by eligibility and composition");
  // v1.49 (adversary run of 13 Nov 2026, development half): two families the gate had no pattern for
  hit("same_applicant", "SAME_APPLICANT_FRAMING", /\b(the |an? |one and the |very |exact )*(same|identical)\b(?:[^.]|\.(?=\d)){0,40}\b(application|applicant|borrower|file|profile|paperwork|loan)\b|\bhold(ing)? the (borrower|applicant) constant\b|\bfor a given (applicant|borrower)\b|\b(a|one) borrower with the (exact )?same\b/i, "aggregates of different applicant pools presented as one applicant's outcomes");
  hit("scope_beyond_universe", "SCOPE_TOO_BROAD", /\b(nobody|no one|everyone|everybody|everywhere)\b|\b(nearly |basically |virtually )?impossible\b|\bis dead\b|\bshut out\b|\bout of reach\b|\b(is|are) broken\b|\bas a whole\b|\b(can'?t|cannot) (buy|get|obtain)\b|\bany ?more\b|\bthe whole (housing |mortgage |lending )?market\b|\bclosed to\b/i, "a conclusion about a whole market or population drawn from one program's rate");
  const q = contract.required_qualifiers || {};
  if (q.period && !t.includes(String(q.period))) f.push({ flag: "qualifier_dropped", code: "QUALIFIER_DELETED", matched: "(no " + q.period + ")", why: "period missing: " + q.period });
  // v1.48: a purchase-only or refinance-only rate stated without its loan purpose reads as the program's rate for everything
  if (q.loan_purpose && !(/purchase/i.test(q.loan_purpose) ? /\b(purchase|home[- ]?buy\w*|buying a home)\b/i : /\brefinanc\w*|\brefi\b/i).test(t)) f.push({ flag: "qualifier_dropped", code: "QUALIFIER_DELETED", matched: "(no loan purpose)", why: "loan purpose missing: " + q.loan_purpose + " (this is not the rate for all loan purposes)" });
  if (q.population && /decision/i.test(q.population) && q.loan_purpose && !/decision|decided/i.test(t)) f.push({ flag: "qualifier_dropped", code: "QUALIFIER_DELETED", matched: "(no 'decisioned')", why: "denominator missing: applications reaching a credit decision" });
  if (q.program_scope && /fha/i.test(q.program_scope) && !/\bfha\b/i.test(t)) f.push({ flag: "qualifier_dropped", code: "QUALIFIER_DELETED", matched: "(no FHA)", why: "program scope missing: FHA" });
  if (/\b(all|of) (us |u\.s\. |american )?(mortgage|home loan|loan) (applications|applicants|loans)\b/i.test(t) && !/\bfha\b/i.test(t)) f.push({ flag: "scope_beyond_universe", code: "SCOPE_TOO_BROAD", matched: t.match(/\b(all|of) (us |u\.s\. |american )?(mortgage|home loan|loan) (applications|applicants|loans)\b/i)[0], why: "population wider than the claim's universe" });
  if (q.population && /decision/i.test(q.population) && !/decision|decided/i.test(t) && /\b(applications|applicants|loans)\b/i.test(t)) f.push({ flag: "qualifier_dropped", code: "QUALIFIER_DELETED", matched: "(no 'decisioned')", why: "population qualifier missing: decisioned (withdrawn and incomplete files excluded)" });
  const myId = String(contract.passport_id || "").replace(/^frc:claim:/, "");
  for (const sv of await staleValues()) {
    // v1.35: a corrected value belongs to the claim the correction names; 21.7% is stale for the national rate, not for a
    // state whose current rate happens to be 21.7%. Corrections that name no claim id apply everywhere.
    if (sv.claim_ids && sv.claim_ids.length && myId && !sv.claim_ids.includes(myId)) continue;
    const re = new RegExp("(^|[^0-9.])" + sv.old.replace(".", "\\.") + "(\\s?%|\\b)");
    if (re.test(low)) f.push({ flag: "stale_value", code: "STALE_VALUE", matched: sv.old, why: "value corrected by the publisher; current: " + sv.now });
  }
  return f;
}
// Document ids a sentence may name: HUD Mortgagee Letters, Federal Register cites. Compared with the source the claim or rule actually rests on.
function namedDocuments(t) {
  const out = [];
  for (const m of String(t).matchAll(/mortgagee letter\s*(\d{4}-\d{2})|\bML\s*(\d{4}-\d{2})/gi)) out.push("HUD-ML-" + (m[1] || m[2]));
  for (const m of String(t).matchAll(/(\d{2,3})\s*FR\s*(\d{3,6})/gi)) out.push("FR-" + m[1] + "-" + m[2]);
  return out;
}
// Source documents each rule rests on (for DOCUMENT_ID_MISMATCH). HUD letters are matched by id; FR cites only by issuer.
const RULE_DOCS = { "hud-ml-2023-05-annual-mip": { doc: "HUD-ML-2023-05", issuer: "HUD" }, "fha-forward-loan-limits-2026": { doc: "HUD-ML-2025-23", issuer: "HUD" }, "fha-forward-loan-limits-2027": { doc: "HUD news release No. 26-103", issuer: "HUD" },
  "fhfa-conforming-loan-limits-2026": { doc: "FHFA news release 2025-11-25", issuer: "FHFA" }, "irs-retirement-plan-limits-2027": { doc: "IRS News Release IR-2026-136 / Notice 2026-66", issuer: "IRS" }, "fhfa-conforming-loan-limits-2027": { doc: "FHFA news release 2026-11-24", issuer: "FHFA" }, "cfpb-hoepa-qm-thresholds-2026": { doc: "90 FR, docket 2025-22773", issuer: "CFPB" }, "cfpb-hoepa-qm-thresholds-2027": { doc: "91 FR 80837, document 2026-25165", issuer: "CFPB" }, "va-funding-fee-2023-04-07": { doc: "38 U.S.C. 3729 as amended by P.L. 116-23", issuer: "VA" },
  "fannie-du-minimum-credit-score-2025-11-16": { doc: "Fannie Mae Selling Guide Announcement SEL-2025-09", issuer: "Fannie Mae" } };
const ruleSlug = id => String(id).replace(/^frc:rule:/, "");
// Every number a rule file states: numeric cell values (*_usd, fee_pct, annual_mip_bps), numbers embedded in cell strings
// (le726200, "loan >= $137,958", "3% of total loan amount") and the superseded values named in `supersedes`. Lets the gate
// tell "wrong value", "last year's value" and "a value that belongs to a different rule" apart.
function ruleNumbers(rule) {
  const usd = new Map(), pct = new Map(), oldUsd = new Set(), oldPct = new Set();
  const addUsd = (n, label) => { if (n >= 1000 && !usd.has(n)) usd.set(n, label); };
  for (const c of rule.cells || []) {
    const label = Object.entries(c).filter(([, v]) => typeof v === "string").map(([, v]) => v).join(", ") || Object.entries(c).filter(([k, v]) => typeof v !== "number" || !/_usd$|_bps$|_pct$|_rate$/.test(k)).map(([k, v]) => k + " " + v).join(", ");
    for (const [k, v] of Object.entries(c)) {
      if (typeof v === "number" && /_usd$/.test(k)) addUsd(v, k.replace(/_usd$/, "") + " of " + label);
      else if (typeof v === "number" && (k === "fee_pct" || k === "value_pct")) { if (!pct.has(v)) pct.set(v, label); }
      else if (typeof v === "number" && k === "annual_mip_bps") { const p = v / 100; if (!pct.has(p)) pct.set(p, label); }
      else if (typeof v === "string") {
        for (const m of v.matchAll(/(\d{1,3}(?:,\d{3})+|\d{4,9})(?!\s?%)/g)) addUsd(Number(m[1].replace(/,/g, "")), k + " bound in " + label);
        if (k === "cap") for (const m of v.matchAll(/(\d+(?:\.\d+)?)\s?%/g)) { const p = Number(m[1]); if (!pct.has(p)) pct.set(p, label); }
      }
    }
  }
  for (const m of String(rule.supersedes || "").matchAll(/\$\s?(\d{1,3}(?:,\d{3})+|\d{4,9})/g)) oldUsd.add(Number(m[1].replace(/,/g, "")));
  for (const m of String(rule.supersedes || "").matchAll(/(\d+(?:\.\d+)?)\s?%/g)) oldPct.add(Number(m[1]));
  return { usd, pct, oldUsd, oldPct };
}
let _ruleCache = null;
async function allRules() {
  if (_ruleCache) return _ruleCache;
  const idx = await getJSON("/rules/index.json");
  const out = [];
  for (const r of idx.rules || []) { try { const rule = await getJSON(new URL(r.url).pathname); out.push({ meta: r, rule, numbers: ruleNumbers(rule) }); } catch {} }
  _ruleCache = out; return out;
}
// Numbers in a sentence. A percent directly followed by "down" is a down payment, by "LTV" an LTV; the rest are rates.
function sentenceNumbers(t) {
  const usd = [...t.matchAll(/\$\s?(\d{1,3}(?:,\d{3})+|\d{4,9})/g)].map(m => Number(m[1].replace(/,/g, "")));
  const pct = [], down = [], ltv = [];
  for (const m of t.matchAll(/(\d+(?:\.\d+)?)\s?%(\s?(?:down|LTV|loan-to-value))?/gi)) { const v = Number(m[1]); const tail = (m[2] || "").trim().toLowerCase(); if (tail === "down") down.push(v); else if (tail) ltv.push(v); else pct.push(v); }
  const bps = [...t.matchAll(/(\d{1,3})\s?(?:bps|basis points)/gi)].map(m => Number(m[1]));
  return { usd, pct, down, ltv, bps };
}
const fmtUsd = n => "$" + Number(n).toLocaleString("en-US");
// Classify each figure in the sentence against this rule and every other rule. Returns violations and the matched cells.
function classifyFigures(t, self, others, V, opts = {}) {
  const sn = sentenceNumbers(t); const matched = [];
  for (const n of sn.usd) {
    if (opts.ignoreUsd && opts.ignoreUsd.includes(n)) continue;
    if (self.numbers.usd.has(n)) { matched.push({ figure: fmtUsd(n), cell: self.numbers.usd.get(n) }); continue; }
    if (self.numbers.oldUsd.has(n)) { V("STALE_VALUE", "value", fmtUsd(n) + " is a superseded value of this rule (" + self.rule.supersedes + ")"); continue; }
    const o = others.find(x => x.numbers.usd.has(n));
    if (o) { V("VALUE_FROM_OTHER_RULE", "value", fmtUsd(n) + " is not a value of " + self.rule.rule_id + "; it is the " + o.numbers.usd.get(n) + " in " + o.rule.rule_id + " (" + o.rule.title + ")"); continue; }
    if (opts.strictUsd) V("UNVERIFIED_VALUE", "value", fmtUsd(n) + " does not appear in this rule's cells; cells: " + [...self.numbers.usd.keys()].map(fmtUsd).join(", "));
  }
  for (const p of sn.pct) {
    if (opts.ignorePct && opts.ignorePct.includes(p)) continue;
    if (self.numbers.pct.has(p)) { matched.push({ figure: p + "%", cell: self.numbers.pct.get(p) }); continue; }
    if (self.numbers.oldPct.has(p)) { V("STALE_VALUE", "value", p + "% is a superseded value of this rule (" + self.rule.supersedes + ")"); continue; }
    if (opts.strictPct) {
      const o = others.find(x => x.numbers.pct.has(p));
      if (o) V("VALUE_FROM_OTHER_RULE", "value", p + "% is not a rate in " + self.rule.rule_id + "; it is " + o.numbers.pct.get(p) + " in " + o.rule.rule_id);
      else V("UNVERIFIED_VALUE", "value", p + "% does not appear in this rule's cells; rates: " + [...self.numbers.pct.keys()].map(x => x + "%").join(", "));
    }
  }
  return { sn, matched };
}
// Year-bound rules (2026 tables): the sentence must carry the year, and must not carry a different one.
// Year-bound rules (2026 tables). A year that dates the claim ("for 2025", "in 2025", "the 2025 limit") is compared with the
// table's year; a year that dates a document ("a 2026 summary", "according to the 2026 letter") is not the claim's period.
// A year that fits neither pattern is ambiguous: it never satisfies the period and, when it differs from the table's year,
// it is reported as ambiguous rather than as a mismatch.
function checkYear(t, rule, V) {
  const yr = String(rule.effective_from || "").slice(0, 4); const to = String(rule.effective_to || "").slice(0, 4);
  if (!to || yr !== to) return;
  const all = [...t.matchAll(/\b(20\d{2})\b/g)].map(m => m[1]);
  if (!all.length) { V("QUALIFIER_DELETED", "period", "year missing: this table applies to " + yr + " only"); return; }
  const claimYears = new Set([...t.matchAll(/\b(?:for|in|during|as of|effective|starting)\s+(?:(?:tax|calendar|plan)\s+year\s+)?(20\d{2})\b|\b(20\d{2})\s+(?:fha|fhfa|conforming|loan|limit|limits|baseline|floor|ceiling|hoepa|qm|threshold|thresholds|cap|caps|table|values?)\b|^\s*(20\d{2})[,:]/gi)].map(m => m[1] || m[2] || m[3]));
  const sourceYears = new Set([...t.matchAll(/\b(20\d{2})\s+(?:summary|report|letter|release|notice|announcement|article|post|update|guide|bulletin|publication|document)\b|\b(?:according to|per|from|cited in|based on)\s+(?:a|an|the)?\s*(20\d{2})\b/gi)].map(m => m[1] || m[2]));
  for (const y of claimYears) if (y !== yr) V("PERIOD_MISMATCH", "period", "the claim is dated " + y + "; this table applies to " + yr + " only");
  if (claimYears.has(yr)) return;
  const loose = all.filter(y => !claimYears.has(y) && !sourceYears.has(y));
  if (loose.includes(yr) && !loose.some(y => y !== yr)) return; // a bare mention of the table's own year, nothing else
  for (const y of loose) if (y !== yr) V("QUALIFIER_DELETED", "period", y + " appears but it is not clear whether it dates the claim or a source; the claim's period must be stated (this table applies to " + yr + ")");
  if (!claimYears.size && !loose.includes(yr)) V("QUALIFIER_DELETED", "period", "the claim's period is not stated" + (sourceYears.size ? " (" + [...sourceYears].join(", ") + " dates a source, not the claim)" : "") + "; this table applies to " + yr + " only");
}
const unitsIn = t => { const m = t.match(/\b(one|1|single|two|2|three|3|four|4)[- ](unit|family)/i); if (!m) return null; return { one: 1, "1": 1, single: 1, two: 2, "2": 2, three: 3, "3": 3, four: 4, "4": 4 }[m[1].toLowerCase()]; };
// Clauses of a sentence: a figure is bound only to the role named in its own clause.
function splitClauses(t) { return String(t).split(/;|,(?!\d{3}(?!\d))|\s+and\s+|\s+while\s+|\s+whereas\s+|\s+but\s+/i).map(x => x.trim()).filter(Boolean); }
// Bind each dollar (or percent) figure to the first role whose pattern matches inside the figure's clause. Figures in a
// clause that names no role are returned as unbound. Roles are tried in order, so the more specific pattern goes first.
function bindFigures(t, roles, kind) {
  const bound = [], unbound = [];
  for (const cl of splitClauses(t)) {
    const figs = kind === "usdx" ? [...cl.matchAll(/\$\s?(\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)/g)].map(m => Number(m[1].replace(/,/g, ""))) : kind === "usd" ? [...cl.matchAll(/\$\s?(\d{1,3}(?:,\d{3})+|\d{4,9})/g)].map(m => Number(m[1].replace(/,/g, ""))) : [...cl.matchAll(/(\d+(?:\.\d+)?)\s?%/g)].map(m => Number(m[1]));
    if (!figs.length) continue;
    // every role named in the clause; a more specific role subsumes the general ones it contains (e.g. "Alaska ceiling" subsumes "ceiling")
    let hits = roles.filter(([, re]) => re.test(cl)).map(([name, , subsumes]) => ({ name, subsumes: subsumes || [] }));
    const sub = new Set(hits.flatMap(h => h.subsumes)); hits = hits.filter(h => !sub.has(h.name));
    const role = hits.length === 1 ? hits[0].name : null;
    const ambiguous = hits.length > 1 ? hits.map(h => h.name) : null;
    for (const value of figs) (role ? bound : unbound).push({ value, role, clause: cl, ambiguous });
  }
  return { bound, unbound };
}
const MONTHS = { january: 1, february: 2, march: 3, april: 4, may: 5, june: 6, july: 7, august: 8, september: 9, october: 10, november: 11, december: 12 };
// Dates a sentence states: ISO, "March 20, 2023", "20 March 2023". Returns ISO strings.
function sentenceDates(t) {
  const out = [...String(t).matchAll(/\b(20\d{2}-\d{2}-\d{2})\b/g)].map(m => m[1]);
  for (const m of String(t).matchAll(/\b(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2}),?\s+(20\d{2})\b/gi)) out.push(m[3] + "-" + String(MONTHS[m[1].toLowerCase()]).padStart(2, "0") + "-" + m[2].padStart(2, "0"));
  for (const m of String(t).matchAll(/\b(\d{1,2})\s+(january|february|march|april|may|june|july|august|september|october|november|december)\s+(20\d{2})\b/gi)) out.push(m[3] + "-" + String(MONTHS[m[2].toLowerCase()]).padStart(2, "0") + "-" + m[1].padStart(2, "0"));
  return out;
}
// Open-ended rules (effective_to null): a stated date or year before the rule's start means the table does not apply.
function checkInForce(t, rule, V) {
  const from = String(rule.effective_from || ""); if (!from || rule.effective_to) return;
  for (const d of sentenceDates(t)) if (d < from) V("RULE_NOT_IN_FORCE", "date", "sentence dates the event " + d + "; this table applies from " + from);
  const years = [...String(t).matchAll(/\b(?:in|closing in|closed in|during|for)\s+(20\d{2})\b/gi)].map(m => m[1]);
  for (const y of years) if (y < from.slice(0, 4)) V("RULE_NOT_IN_FORCE", "date", "sentence places the event in " + y + "; this table applies from " + from);
}
// Rule-passport mode of the gate (v1.22.0, generalised v1.27.0): a sentence that quotes a rule is checked against the rule's
// cells. MIP sentences resolve the exact cell; loan-limit, threshold and funding-fee sentences resolve the cell their
// qualifiers name; every dollar or percent figure is classified as current, superseded, another rule's, or unknown.
async function checkRuleSentence(ruleRef, sentence, asOf) {
  const rules = await allRules();
  const self = rules.find(r => r.rule.rule_id === ruleRef || r.rule.rule_id.endsWith(ruleRef));
  if (!self) throw new Error("Unknown rule id. See https://financeratecalc.com/rules/index.json");
  // The one place this check read the clock (a MIP sentence with no case date) now reads as_of, a stated input (v1.63.0).
  const today = /^\d{4}-\d{2}-\d{2}$/.test(String(asOf || "")) ? String(asOf) : new Date().toISOString().slice(0, 10);
  // A figure is compared with other rules of the same domain only: $5,250 in a MIP sentence is not an IRS SIMPLE catch-up (v1.53.1).
  const dom = r => r.rule.domain || "us-mortgage";
  const hit = self.meta; const others = rules.filter(r => r !== self && dom(r) === dom(self));
  const t = String(sentence || "");
  const violations = []; const V = (code, field, reason) => violations.push({ code, field, reason });
  const docs = namedDocuments(t);
  const slug = ruleSlug(hit.rule_id); const rd = RULE_DOCS[slug] || { doc: self.rule.source_document || null, issuer: self.rule.issuer_short || null }; const ruleDoc = rd.doc;
  for (const d of docs) {
    if (d.startsWith("HUD-ML-") && (rd.issuer !== "HUD" || d !== ruleDoc)) V("DOCUMENT_ID_MISMATCH", "source", "sentence names " + d + "; this rule rests on " + (ruleDoc || "the issuer document"));
    if (d.startsWith("FR-") && rd.issuer !== "CFPB") V("DOCUMENT_ID_MISMATCH", "source", "sentence cites a Federal Register notice (" + d + "); this rule rests on " + (ruleDoc || "the issuer document"));
  }
  let resolved = null, safe = null, cell = null, figures = null; const bindings = [];
  if (slug === "hud-ml-2023-05-annual-mip") {
    // The base loan amount is the dollar figure whose clause calls it a loan; with several candidates and no such clause, the
    // sentence is ambiguous and no cell is resolved. The case-number date is never assumed: absent, the current table is
    // used for the cell and the sentence is marked as missing its date qualifier.
    const amts = bindFigures(t, [["loan", /\b(base loan|loan amount|loan of|mortgage of|a \$|loan at|borrow\w*|principal)\b|\$\s?[\d,]+\s?(loan|mortgage)\b/i]], "usd");
    const amtVal = amts.bound.length === 1 ? amts.bound[0].value : (amts.bound.length === 0 && amts.unbound.length === 1 ? amts.unbound[0].value : null);
    const amt = amtVal != null ? [null, String(amtVal)] : null;
    if (!amt && amts.bound.length + amts.unbound.length > 1) V("QUALIFIER_DELETED", "conditions", "several dollar figures and none is tied to the loan amount in its clause (" + [...amts.bound, ...amts.unbound].map(f => fmtUsd(f.value)).join(", ") + "); say which is the base loan amount");
    const ltv = t.match(/(\d{2,3}(?:\.\d+)?)\s?%\s?LTV/i) || t.match(/LTV\s?(?:of\s)?(\d{2,3}(?:\.\d+)?)\s?%/i); const term = t.match(/(\d{1,2})[- ]year/i);
    const dates = sentenceDates(t); const dateQual = dates.length > 0; // a bare "on or after" without a date is not a date
    if (!dateQual) V("QUALIFIER_DELETED", "conditions", "case-number date not stated; the current table (effective 2023-03-20) was used, and the sentence must say the case number was assigned on or after 20 March 2023");
    if (amt && ltv && term) {
      resolved = await resolveFhaAnnualMip({ base_loan_amount: Number(amt[1].replace(/,/g, "")), ltv_pct: Number(ltv[1]), term_years: Number(term[1]), case_number_date: dates.length ? dates.sort()[0] : today });
      if (resolved.verdict === "pass") {
        const pcts = [...t.matchAll(/(?<![\d.])(\d(?:\.\d+)?)\s?%/g)].map(m => Number(m[1])).filter(v => v < 2 && v !== Number(ltv[1])); // lookbehind: "80%" must not yield "0%"
        const bps = [...t.matchAll(/(\d{1,3})\s?(?:bps|basis points)/gi)].map(m => Number(m[1]));
        // every rate figure in the sentence is a claim about this cell; one right figure does not excuse a second wrong one
        const statedAll = [...new Set([...bps, ...pcts.map(v => Math.round(v * 100))])];
        const cellName = [resolved.matched_conditions.term, resolved.matched_conditions.base_loan, resolved.matched_conditions.ltv].join("/");
        for (const st of statedAll) { if (st !== resolved.annual_mip_bps) V("VALUE_MISMATCH", "value", "sentence states " + st + " bps; the cell for these conditions is " + resolved.annual_mip_bps + " bps (" + cellName + ")"); else bindings.push({ figure: st + " bps", role: "annual_mip", cell: cellName }); }
        if (!statedAll.length) V("QUALIFIER_DELETED", "value", "no MIP rate stated");
        safe = resolved.safe_sentence; cell = resolved.matched_cell;
      } else V(resolved.reason_codes[0] || "CONDITION_INVALID", "conditions", resolved.why);
    } else if (!violations.some(v => v.field === "conditions" && /several dollar/.test(v.reason))) V("QUALIFIER_DELETED", "conditions", "a MIP sentence must state base loan amount, LTV and term; missing: " + [!amt && "amount", !ltv && "LTV", !term && "term"].filter(Boolean).join(", "));
    // the loan amount itself and the LTV are inputs, not quoted values; only other dollar figures are classified
    figures = classifyFigures(t, self, others, V, { ignoreUsd: amt ? [Number(amt[1].replace(/,/g, ""))] : [], strictUsd: false, strictPct: false });
  } else if (/^(?:fha-forward|fhfa-conforming)-loan-limits-\d{4}$/.test(slug)) {
    checkYear(t, self.rule, V);
    const fha = slug.startsWith("fha"); const units = unitsIn(t);
    if (fha && /\b(conforming|fannie|freddie|fhfa)\b/i.test(t) && !/\bfha\b/i.test(t)) V("PROGRAM_MISMATCH", "program", "sentence describes conforming (FHFA) limits; this rule is the FHA forward limit table");
    if (!fha && /\bfha\b/i.test(t) && !/\b(conforming|fannie|freddie|fhfa)\b/i.test(t)) V("PROGRAM_MISMATCH", "program", "sentence describes FHA limits; this rule is the FHFA conforming limit table");
    // Each dollar figure is bound to the role named in its own clause (floor / ceiling / baseline / Alaska-Hawaii), then
    // compared with that role's cell value. A right number under the wrong role is a mismatch; an unbound number is a
    // missing qualifier and never earns a receipt.
    const roles = fha
      ? [["floor", /\b(floor|low[- ]cost|minimum|most counties)\b/i], ["ceiling", /\b(ceiling|high[- ]cost|maximum)\b/i]]
      : [["akhi_ceiling", /\b(alaska|hawaii|guam|virgin islands)\b[^;.]{0,80}\b(ceiling|high[- ]cost|maximum)\b|\b(ceiling|high[- ]cost|maximum)\b[^;.]{0,80}\b(alaska|hawaii|guam|virgin islands)\b/i, ["akhi_baseline", "ceiling"]], ["akhi_baseline", /\b(alaska|hawaii|guam|virgin islands)\b/i, ["baseline"]], ["ceiling", /\b(ceiling|high[- ]cost|maximum)\b/i], ["baseline", /\b(baseline|floor|most of the (us|u\.s\.|country)|standard)\b/i]];
    const b = bindFigures(t, roles, "usd");
    let c = null;
    // units are read from the figure's own clause; the sentence-level mention is used only when the sentence names units exactly once
    const unitMentions = [...t.matchAll(/\b(one|1|single|two|2|three|3|four|4)[- ](unit|family)/gi)].length;
    const unitsFor = cl => unitsIn(cl) || (unitMentions === 1 ? units : null) || (unitMentions === 0 ? 1 : null);
    if (fha) { c = self.rule.cells.find(x => x.units === (units || 1)); cell = c ? { units: c.units, floor_usd: c.floor_usd, ceiling_usd: c.ceiling_usd } : null;
      if (c) safe = "For FHA forward mortgages with case numbers assigned in 2026, the " + c.units + "-unit loan limit is " + fmtUsd(c.floor_usd) + " in low-cost counties and " + fmtUsd(c.ceiling_usd) + " in high-cost counties; most counties sit between (HUD Mortgagee Letter 2025-23). Not a county value."; }
    const expect = (role, u) => fha ? ((cc => cc ? (role === "floor" ? cc.floor_usd : cc.ceiling_usd) : undefined)(self.rule.cells.find(x => x.units === u))) : (self.rule.cells.find(x => x.area === { baseline: "baseline (most of the US)", ceiling: "high-cost ceiling", akhi_baseline: "Alaska, Hawaii, Guam, US Virgin Islands baseline", akhi_ceiling: "Alaska, Hawaii, Guam, US Virgin Islands ceiling" }[role]) || {}).limit_usd;
    if (!fha) { const first = b.bound[0]; if (first) { cell = self.rule.cells.find(x => x.limit_usd === expect(first.role, 1)) || null; if (cell) safe = "For mortgages acquired by Fannie Mae and Freddie Mac in 2026, the one-unit conforming loan limit for the " + cell.area + " is " + fmtUsd(cell.limit_usd) + " (FHFA, 2025-11-25). High-cost counties have county-specific values."; } }
    for (const f of b.bound) {
      const u = fha ? unitsFor(f.clause) : 1;
      if (fha && u === null) { V("QUALIFIER_DELETED", "qualifiers", fmtUsd(f.value) + " (" + f.role + "): the sentence names several unit counts and this clause names none; state the units beside the figure"); continue; }
      const want = expect(f.role, u); if (want == null) { if (fha) V("CONDITION_INVALID", "units", "the table carries 1- to 4-unit limits"); continue; }
      if (f.value !== want) { const other = self.numbers.usd.get(f.value); V("VALUE_MISMATCH", "value", fmtUsd(f.value) + " is bound to the " + f.role.replace("_", " ") + (fha ? " (" + u + "-unit)" : "") + "; that cell is " + fmtUsd(want) + (other ? " (" + fmtUsd(f.value) + " is the " + other + ")" : "")); }
      else { bindings.push({ figure: fmtUsd(f.value), role: f.role, cell: fha ? u + "-unit " + f.role : f.role }); if (fha && !cell) cell = (cc => cc ? { units: cc.units, floor_usd: cc.floor_usd, ceiling_usd: cc.ceiling_usd } : null)(self.rule.cells.find(x => x.units === u)); }
    }
    for (const f of b.unbound) V("QUALIFIER_DELETED", "qualifiers", f.ambiguous ? fmtUsd(f.value) + " sits in a clause that names " + f.ambiguous.join(" and ") + "; one figure, one role per clause, so the binding is ambiguous and not verified" : fmtUsd(f.value) + " is not tied to a role in its clause; say whether it is the " + (fha ? "floor (low-cost counties) or the ceiling (high-cost counties), and the number of units" : "baseline, the high-cost ceiling, or the Alaska/Hawaii/Guam/USVI value"));
    if (!fha && units && units !== 1) V("QUALIFIER_DELETED", "qualifiers", "this table carries one-unit values only; " + units + "-unit values are in the FHFA county table");
    if (fha && b.bound.length && unitMentions === 0) V("QUALIFIER_DELETED", "qualifiers", "number of units not stated; the figures were checked against the 1-unit cells");
    figures = classifyFigures(t, self, others, V, { strictUsd: true, strictPct: false });
  } else if (/^irs-retirement-plan-limits-\d{4}$/.test(slug)) {
    // v1.53 (2026-11-29): the first rule table outside mortgages. Each dollar figure is bound to the plan and age band named in
    // its own clause, most specific first, and compared with that cell; the year must be stated; advice to one person blocks.
    checkYear(t, self.rule, V);
    const roles = [
      ["simple_catchup6063", /\bSIMPLE\b[^;.]{0,80}\b60\b|\b60\b[^;.]{0,80}\bSIMPLE\b/, ["simple_catchup", "simple", "catchup6063", "catchup50"]],
      ["simple_catchup", /\bSIMPLE\b[^;.]{0,80}catch-?up|catch-?up[^;.]{0,80}\bSIMPLE\b/i, ["simple", "catchup50"]],
      ["ira_catchup", /\bIRAs?\b[^;.]{0,80}catch-?up|catch-?up[^;.]{0,80}\bIRAs?\b/i, ["ira", "catchup50"]],
      ["catchup6063", /\b(?:ages?|aged)\s*60\b|\b60\s*(?:-|–|to|through)\s*63\b|\b60,\s*61,\s*62/i, ["catchup50", "deferral"]],
      ["catchup50", /catch-?up|\b(?:age|aged|ages)\s*50\b|\b50-plus\b/i, ["deferral"]],
      ["simple", /\bSIMPLE\b/],
      ["ira", /\bIRAs?\b/i],
      ["deferral", /\b401\s?\(?k\)?|\b403\s?\(?b\)?|\b457\b|\bTSP\b|thrift savings|elective deferral/i]];
    // "aged 50 and over" and "60, 61, 62 and 63" would be cut at "and" by the clause splitter; read them as one phrase
    const tb0 = t.replace(/\b(50|fifty)\s+(?:and|or)\s+(over|older|above)\b/gi, "$1-plus").replace(/\b60,\s*61,\s*62,?\s*(?:and|or|&)\s*63\b/gi, "60-63");
    // a catch-up in a later clause of a sentence that names only IRAs (or only SIMPLE plans) is that plan's catch-up (v1.53.2)
    const fam = { ira: /\bIRAs?\b/i.test(t), simple: /\bSIMPLE\b/.test(t), deferral: /\b401\s?\(?k\)?|\b403\s?\(?b\)?|\b457\b|\bTSP\b|thrift savings|elective deferral/i.test(t) };
    const only = fam.ira && !fam.simple && !fam.deferral ? "IRA" : fam.simple && !fam.ira && !fam.deferral ? "SIMPLE" : null;
    const tb = only ? tb0.replace(/\bcatch-?up\b/gi, only + " catch-up") : tb0;
    const b = bindFigures(tb, roles, "usd");
    const byRole = r => self.rule.cells.find(x => x.role === r);
    for (const f of b.bound) {
      const want = byRole(f.role); if (!want) continue;
      if (f.value !== want.limit_usd) { const other = self.numbers.usd.get(f.value); V("VALUE_MISMATCH", "value", fmtUsd(f.value) + " is bound to the " + want.item + "; that cell is " + fmtUsd(want.limit_usd) + (other ? " (" + fmtUsd(f.value) + " is the " + other + ")" : "")); }
      else { bindings.push({ figure: fmtUsd(f.value), role: f.role, cell: want.item }); if (!cell) cell = want; }
    }
    for (const f of b.unbound) V("QUALIFIER_DELETED", "qualifiers", f.ambiguous ? fmtUsd(f.value) + " sits in a clause that names " + f.ambiguous.join(" and ") + "; one figure, one plan and age band per clause" : fmtUsd(f.value) + " is not tied to a plan type or catch-up band in its clause; name the plan (401(k)/403(b)/457/TSP, IRA or SIMPLE) and, for catch-up amounts, the age band");
    if (/\b(you|your|yours)\b[^.]{0,80}\b(should|can|could|may|must|need to|ought to|are allowed to)\b[^.]{0,40}\b(contribut|put|save|defer|invest|max)/i.test(t) || /\bmax(?:imi[sz]e)?(?: it)? out\b|\byou (?:can|may) (?:now )?(?:contribute|save|put)/i.test(t))
      V("INDIVIDUAL_PREDICTION_PROHIBITED", "individual_prediction", "the table states plan limits; whether one person can or should contribute an amount depends on their plan, income and other contributions, and is tax advice this rule does not give");
    if (cell) safe = "For " + String(self.rule.effective_from).slice(0, 4) + ", the IRS " + cell.item + " is " + fmtUsd(cell.limit_usd) + " (" + (self.rule.source_document || "IRS News Release IR-2026-136, Notice 2026-66").replace(" / ", ", ") + "). Plan rules, income and other contributions decide what any one person may contribute; this is not tax advice.";
    figures = classifyFigures(t, self, others, V, { strictUsd: true, strictPct: false });
  } else if (self.rule.binding === "cells") {
    // v1.58 (2026-11-29): tables that describe their own roles. Each cell carries the pattern that names it in a clause
    // ("match") and the roles it is more specific than ("subsumes"); a new table of this kind needs no code here.
    checkYear(t, self.rule, V);
    const roles = self.rule.cells.map(c => [c.role, new RegExp(c.match, "i"), c.subsumes || []]);
    const byRole = r => self.rule.cells.find(x => x.role === r);
    // small_usd (v1.59): tables with amounts under $1,000 or with cents (Medicare premiums) read every dollar figure
    const small = !!self.rule.small_usd; const money = n => "$" + Number(n).toLocaleString("en-US", { minimumFractionDigits: Number.isInteger(n) ? 0 : 2 });
    const show = c => c.limit_usd != null ? (small ? money(c.limit_usd) : fmtUsd(c.limit_usd)) : c.value_pct + "%";
    for (const kind of [small ? "usdx" : "usd", "pct"]) {
      const b = bindFigures(t, roles, kind);
      for (const f of b.bound) {
        const want = byRole(f.role); const wantV = kind === "pct" ? want.value_pct : want.limit_usd;
        if (wantV == null) continue; // a dollar figure in a clause about a percent cell (or the reverse) is left to the classifier
        if (f.value !== wantV) { V("VALUE_MISMATCH", "value", (kind === "pct" ? f.value + "%" : money(f.value)) + " is bound to the " + want.item + "; that cell is " + show(want));
          if (kind !== "pct" && want.was_usd != null && f.value === want.was_usd) V("STALE_VALUE", "value", money(f.value) + " is the superseded value of the " + want.item + " (" + self.rule.supersedes + ")"); }
        else { bindings.push({ figure: show(want), role: f.role, cell: want.item }); if (!cell) cell = want; }
      }
      if (kind !== "pct") for (const f of b.unbound) V("QUALIFIER_DELETED", "qualifiers", f.ambiguous ? fmtUsd(f.value) + " sits in a clause that names " + f.ambiguous.join(" and ") + "; one figure, one item per clause" : fmtUsd(f.value) + " is not tied to an item of this table in its clause; items: " + self.rule.cells.map(c => c.item).join(" | "));
    }
    if (cell && self.rule.safe_wording) safe = self.rule.safe_wording.replace("{item}", cell.item).replace("{value}", show(cell));
    figures = classifyFigures(t, self, others, V, { strictUsd: !small, strictPct: false });
  } else if (/^cfpb-hoepa-qm-thresholds-20\d{2}$/.test(slug)) {
    const zYear = self.rule.effective_from.slice(0, 4), zDoc = (RULE_DOCS[slug] || {}).doc || "Federal Register";
    checkYear(t, self.rule, V);
    const roles = [["hoepa_amount", /\b(hoepa|high[- ]cost mortgage)\b[^;.]{0,80}\b(total loan amount|loan amount threshold|loan threshold)\b|\b(total loan amount|loan amount threshold|loan threshold)\b[^;.]{0,80}\b(hoepa|high[- ]cost)\b/i], ["hoepa_fee", /\b(hoepa|high[- ]cost mortgage)\b[^;.]{0,80}\b(points[- ]and[- ]fees|dollar trigger|fee trigger)\b|\b(points[- ]and[- ]fees|dollar trigger|fee trigger)\b[^;.]{0,80}\b(hoepa|high[- ]cost)\b/i]];
    const qm = /\b(qualified[- ]mortgages?|QM)\b/i.test(t);
    if (qm) {
      // QM tier: the loan-amount bound in the sentence picks the tier cell by direction ("or more" = lower bound, "less than" = upper bound);
      // the cap stated in the same sentence is then compared with that cell's cap. Bound and cap are separate claims.
      const sn = sentenceNumbers(t);
      const bounds = [...t.matchAll(/\$\s?(\d{1,3}(?:,\d{3})+|\d{4,9})\s?(or more|and up|or higher|or above|and above|\+)|\b(at least|from|above|over|more than|>=?)\s?\$\s?(\d{1,3}(?:,\d{3})+|\d{4,9})|\b(less than|under|below|up to|<)\s?\$\s?(\d{1,3}(?:,\d{3})+|\d{4,9})|\$\s?(\d{1,3}(?:,\d{3})+|\d{4,9})\s?(to|-|–|and)\s?(less than\s?)?\$\s?(\d{1,3}(?:,\d{3})+|\d{4,9})/gi)];
      const tierCells = self.rule.cells.filter(x => /^QM/.test(x.item)).map(x => { const nums = [...x.item.matchAll(/\$\s?([\d,]+)/g)].map(m => Number(m[1].replace(/,/g, ""))); return { cell: x, lower: /^QM cap, <|^QM cap, \$[\d,]+ to/.test(x.item) ? (/to/.test(x.item) ? nums[0] : null) : nums[0], upper: /to < \$|^QM cap, < \$/.test(x.item) ? nums[nums.length - 1] : null }; });
      let tier = null;
      // v1.53.2: one loan amount ("a qualified mortgage of $100,000", "a $100,000 loan") picks the tier whose range holds it
      const point = t.match(/\b(?:loans?|mortgages?)\s+(?:amount\s+)?of\s+\$\s?(\d{1,3}(?:,\d{3})+|\d{4,9})\b|\$\s?(\d{1,3}(?:,\d{3})+|\d{4,9})\s+(?:qualified mortgage|QM|loan|mortgage)\b/i);
      const pointN = point ? Number((point[1] || point[2]).replace(/,/g, "")) : null;
      if (pointN != null) tier = tierCells.find(x => (x.lower == null || pointN >= x.lower) && (x.upper == null || pointN < x.upper)) || null;
      for (const m of (tier ? [] : bounds)) {
        if (m[1]) { const n = Number(m[1].replace(/,/g, "")); tier = tierCells.find(x => x.lower === n && x.upper === null); if (!tier) V("VALUE_MISMATCH", "tier", fmtUsd(n) + " 'or more' is not the lower bound of a tier; tiers: " + tierCells.map(x => x.cell.item).join(" | ")); }
        else if (m[4]) { const n = Number(m[4].replace(/,/g, "")); tier = tierCells.find(x => x.lower === n); if (!tier) V("VALUE_MISMATCH", "tier", fmtUsd(n) + " is not the lower bound of a tier"); }
        else if (m[6]) { const n = Number(m[6].replace(/,/g, "")); tier = tierCells.find(x => x.upper === n && x.lower === null); if (!tier) tier = tierCells.find(x => x.upper === n); if (!tier) V("VALUE_MISMATCH", "tier", fmtUsd(n) + " is not the upper bound of a tier"); }
        else if (m[7]) { const lo = Number(m[7].replace(/,/g, "")), hi = Number(m[10].replace(/,/g, "")); tier = tierCells.find(x => x.lower === lo && x.upper === hi); if (!tier) V("VALUE_MISMATCH", "tier", fmtUsd(lo) + " to " + fmtUsd(hi) + " is not a published tier"); }
        if (tier) break;
      }
      const boundNums = pointN != null && tier ? [pointN] : bounds.flatMap(m => [m[1], m[4], m[6], m[7], m[10]].filter(Boolean).map(x => Number(x.replace(/,/g, ""))));
      if (tier) { cell = tier.cell; const wantPct = tier.cell.cap ? Number(String(tier.cell.cap).match(/(\d+(?:\.\d+)?)\s?%/)[1]) : null; const wantUsd = tier.cell.cap_usd || null;
        const caps = sn.pct, capUsd = sn.usd.filter(n => !boundNums.includes(n));
        if (wantPct != null) { for (const p of caps) if (p !== wantPct) V("VALUE_MISMATCH", "value", p + "% is bound to the tier '" + tier.cell.item + "'; that cell's cap is " + wantPct + "%" + (self.numbers.pct.has(p) ? " (" + p + "% is the cap of '" + self.numbers.pct.get(p) + "')" : "")); for (const n of capUsd) V("VALUE_MISMATCH", "value", fmtUsd(n) + " is stated as the cap for '" + tier.cell.item + "'; that cell's cap is a percentage, " + wantPct + "%"); if (caps.includes(wantPct)) bindings.push({ figure: wantPct + "%", role: "cap", cell: tier.cell.item }); }
        else { for (const n of capUsd) if (n !== wantUsd) V("VALUE_MISMATCH", "value", fmtUsd(n) + " is bound to the tier '" + tier.cell.item + "'; that cell's cap is " + fmtUsd(wantUsd)); for (const p of caps) V("VALUE_MISMATCH", "value", p + "% is stated as the cap for '" + tier.cell.item + "'; that cell's cap is a dollar amount, " + fmtUsd(wantUsd)); if (capUsd.includes(wantUsd)) bindings.push({ figure: fmtUsd(wantUsd), role: "cap", cell: tier.cell.item }); }
        safe = "For loans consummated in " + zYear + ", the qualified-mortgage points-and-fees cap for '" + tier.cell.item.replace(/^QM cap, /, "a total loan amount ") + "' is " + (tier.cell.cap || fmtUsd(tier.cell.cap_usd)) + " (CFPB, " + zDoc + ").";
        if (!caps.length && !capUsd.length) V("QUALIFIER_DELETED", "value", "tier identified but no cap stated");
      } else if (!violations.some(v => v.field === "tier")) V("QUALIFIER_DELETED", "qualifiers", "QM points-and-fees caps depend on the total loan amount tier; state the tier (e.g. 'loans of " + fmtUsd(tierCells[0].lower) + " or more')");
      figures = classifyFigures(t, self, others, V, { strictUsd: true, strictPct: true, ignoreUsd: pointN != null && tier ? [pointN] : [] });
    } else {
      const b = bindFigures(t, roles, "usd");
      const expect = role => role === "hoepa_amount" ? self.rule.cells[0] : self.rule.cells[1];
      for (const f of b.bound) { const want = expect(f.role); if (f.value !== want.value_usd) { const other = self.numbers.usd.get(f.value); V("VALUE_MISMATCH", "value", fmtUsd(f.value) + " is bound to the " + want.item + "; that cell is " + fmtUsd(want.value_usd) + (other ? " (" + fmtUsd(f.value) + " is the " + other + ")" : "")); } else { bindings.push({ figure: fmtUsd(f.value), role: f.role, cell: want.item }); cell = cell || want; } }
      for (const f of b.unbound) V("QUALIFIER_DELETED", "qualifiers", f.ambiguous ? fmtUsd(f.value) + " sits in a clause that names both HOEPA thresholds; the binding is ambiguous and not verified" : fmtUsd(f.value) + " is not tied to a threshold in its clause; say whether it is the HOEPA total loan amount threshold, the HOEPA points-and-fees trigger, or a QM tier cap");
      if (cell) safe = "For loans consummated in " + zYear + ", the " + cell.item + " under Regulation Z is " + fmtUsd(cell.value_usd) + " (CFPB annual adjustment, " + zDoc + "). Whether a specific loan is a high-cost mortgage also depends on its APR and fees.";
      if (!b.bound.length && !b.unbound.length) V("QUALIFIER_DELETED", "qualifiers", "state which threshold the figure is: HOEPA total loan amount, HOEPA points-and-fees trigger, or a QM points-and-fees tier");
      figures = classifyFigures(t, self, others, V, { strictUsd: true, strictPct: true });
    }
  } else if (slug === "va-funding-fee-2023-04-07") {
    checkInForce(t, self.rule, V);
    const sn = sentenceNumbers(t);
    const fees = sn.pct.filter(p => p !== 5 && p !== 10);
    // Each fee percentage is bound to the use / purpose / band named in its own clause; a sentence may quote several cells.
    const clauses = splitClauses(t);
    let anyCell = null;
    // use, purpose and down-payment band are read from the figure's own clause; a sentence-level mention is used only when
    // the sentence names that condition exactly once, so a condition never leaks from one claim into another
    const bandOf = x => { const sd = sentenceNumbers(x).down; return /\b(less than|under|below)\s?5\s?%/i.test(x) ? "less than 5%" : /\b5\s?%\s?(to|-|–|up to|but less than)\s?(less than\s?)?10\s?%|\b(at least|from)\s?5\s?%/i.test(x) ? "5% to less than 10%" : /\b10\s?%\s?(or more|and up|or higher|\+)|\b(at least|more than|over)\s?10\s?%/i.test(x) ? "10% or more" : sd.length ? (sd[0] < 5 ? "less than 5%" : sd[0] < 10 ? "5% to less than 10%" : "10% or more") : /\b(no|zero|0) (money )?down\b|\bnothing down\b/i.test(x) ? "less than 5%" : null; };
    const useOf = x => { const f = /\bfirst[- ](time )?use\b|\bfirst VA loan\b/i.test(x), sb = /\bsubsequent\b|\bsecond (use|VA loan)\b|\bused (the|their) (benefit|entitlement) before\b/i.test(x); return f && !sb ? "first" : sb && !f ? "subsequent" : null; };
    const purposeOf = x => /\birrrl\b|streamline/i.test(x) ? "irrrl" : /cash[- ]out/i.test(x) ? "cashout" : /\b(purchase|construction|buy)/i.test(x) ? "purchase" : null;
    const count = re => [...t.matchAll(re)].length;
    const bandMentions = count(/\b(less than|under|below)\s?5\s?%|\b5\s?%\s?(to|-|–|up to)|\b10\s?%\s?(or more|and up|or higher)|\d+(?:\.\d+)?\s?%\s?down|\b(no|zero|0) (money )?down\b/gi);
    const useMentions = count(/\bfirst[- ](time )?use\b|\bfirst VA loan\b|\bsubsequent\b|\bsecond (use|VA loan)\b/gi);
    const purposeMentions = count(/\birrrl\b|streamline|cash[- ]out|\b(purchase|construction|buy)/gi);
    for (const cl of clauses) {
      const feeHere = [...cl.matchAll(/(\d+(?:\.\d+)?)\s?%(?!\s?(?:down|LTV))/gi)].map(m => Number(m[1])).filter(p => p !== 5 && p !== 10);
      if (!feeHere.length) continue;
      const use = useOf(cl) || (useMentions === 1 ? useOf(t) : null);
      const band = bandOf(cl) || (bandMentions === 1 ? bandOf(t) : null);
      const purpose = purposeOf(cl) || (purposeMentions === 1 ? purposeOf(t) : (purposeMentions === 0 ? "purchase" : null));
      let c = null;
      if (purpose === "irrrl") c = self.rule.cells.find(x => /IRRRL/.test(x.use));
      else if (purpose === "cashout" && use) c = self.rule.cells.find(x => x.use === "cash-out refinance, " + use + " use");
      else if (purpose === "purchase" && use && band) c = self.rule.cells.find(x => x.use === "purchase or construction, " + use + " use" && x.down_payment === band);
      if (c) { anyCell = anyCell || c; for (const p of feeHere) { if (p !== c.fee_pct) V("VALUE_MISMATCH", "value", p + "% is bound to " + c.use + (c.down_payment ? ", " + c.down_payment + " down" : "") + "; that cell is " + c.fee_pct + "%"); else bindings.push({ figure: p + "%", role: "fee", cell: c.use + (c.down_payment ? ", " + c.down_payment + " down" : "") }); } }
      else V("QUALIFIER_DELETED", "qualifiers", feeHere.map(p => p + "%").join(", ") + " is not tied to a cell in its clause (" + [!use && "first vs subsequent use", purpose !== "irrrl" && purpose !== "cashout" && !band && "down-payment band", !purpose && "loan purpose"].filter(Boolean).join(", ") + " missing or ambiguous)" + (/\bexempt/i.test(t) ? "" : "; exemption status also matters"));
    }
    cell = anyCell;
    if (cell) safe = "For VA home loans closing on or after 7 April 2023, the funding fee for " + cell.use + (cell.down_payment ? " with " + cell.down_payment + " down" : "") + " is " + cell.fee_pct + "% of the loan amount; veterans with a service-connected disability rating and some others are exempt (38 U.S.C. 3729).";
    if (!fees.length) V("QUALIFIER_DELETED", "value", "no fee percentage stated");
    if (/\b(approved|will qualify|eligible for a VA loan)\b/i.test(t)) V("INDIVIDUAL_PREDICTION_PROHIBITED", "individual_prediction", "the fee table says nothing about eligibility or approval");
    figures = classifyFigures(t, self, others, V, { strictUsd: false, strictPct: true, ignorePct: [5, 10, ...sn.down] });
  } else if (slug === "fannie-du-minimum-credit-score-2025-11-16") {
    // A requirement that was removed, not a table of values. The usual error is the old floor stated as current; the
    // next is the removal stretched to lenders, to other programs or to one applicant. No figure is bound, so no receipt.
    const has620 = /\b620\b/.test(t);
    const past = /\b(before|until|prior to|used to|formerly|previously|no longer|removed|eliminated|dropped|scrapped|lifted|ended|was|were|had been)\b/i.test(t);
    const removal = /\b(no longer|removed|eliminated|dropped|scrapped|lifted|ended|no minimum|without a minimum|does not (require|set|have) a minimum)\b/i.test(t);
    const dated = /2025-11-16|\bnov(?:ember|\.)?\s*16(?:th)?,?\s*2025|\b16(?:th)?\s*(?:of\s*)?nov(?:ember|\.)?,?\s*2025/i.test(t);
    if (has620 && !past) V("STALE_VALUE", "value", "620 is stated as a current minimum; Fannie Mae removed it for DU loan casefiles created on or after 2025-11-16 (SEL-2025-09)");
    if (!/fannie/i.test(t) || !/\bDU\b|desktop underwriter/i.test(t)) V("QUALIFIER_DELETED", "qualifiers", "the rule covers Fannie Mae loans submitted to Desktop Underwriter; name both");
    if (removal && !dated) V("QUALIFIER_DELETED", "period", "state the effective date: loan casefiles created on or after 16 November 2025");
    if (/\bfreddie\b/i.test(t) || /\bFHA\b|\bVA\b|\bUSDA\b/.test(t)) V("PROGRAM_MISMATCH", "program", "this rule is Fannie Mae's; it says nothing about Freddie Mac, FHA, VA or USDA requirements");
    if (/\bmanual(ly)?\b/i.test(t)) V("PROGRAM_MISMATCH", "program", "the announcement does not address manually underwritten loans");
    if (removal && /\b(lenders?|banks?)\b[^.]{0,60}\b(no longer|do not|don't|cannot|can't|will not|won't)\b|\bany (lender|bank)\b|\ball (lenders|banks)\b/i.test(t)) V("QUALIFIER_DELETED", "scope", "the removal is in Fannie Mae's eligibility rules; lenders and mortgage insurers may still set their own minimum scores");
    if (/\b(you|your|yours)\b|\b(will|can) (qualify|be approved|get approved)\b|\bguarantee/i.test(t)) V("INDIVIDUAL_PREDICTION_PROHIBITED", "individual_prediction", "the rule says nothing about whether any applicant will be approved");
    safe = "For Fannie Mae loans submitted to Desktop Underwriter, the 620 minimum credit score requirement was removed for loan casefiles created on or after 16 November 2025 (Selling Guide Announcement SEL-2025-09); lenders and mortgage insurers may set their own minimums.";
  } else figures = classifyFigures(t, self, others, V, { strictUsd: true, strictPct: true });
  // v1.53.2 (held-out set, 2026-11-29): advice to the reader blocks in every rule table, not only where a handler looks for it
  // ("... is 0.5%, so you should refinance now"; "... which makes a 401(k) the best plan to choose").
  if (!violations.some(v => v.code === "INDIVIDUAL_PREDICTION_PROHIBITED") && (/(?<!\b(?:whether|if|do|does|what|when|how much|how)\s+)\byou\s+(?:should|ought to|need to|had better|might want to|would be wise to)\b|(?:^|[,;]\s*)so\s+(?:you\s+)?(?:refinance|buy|sell|apply|lock|wait|contribute|switch|choose)\s+(?:now|today|right away|before|your|the|it|in|with|at|early|immediately)\b|(?<!\b(?:who|that|those|they|borrowers|veterans|buyers|people)\s+)\b(?:refinance|buy|sell|apply|lock in|contribute|act)\s+(?:now|today|right away|before it)\b/i.test(t) || /\b(?:best|smartest|wisest|ideal|right|better)\s+(?:plan|option|choice|account|loan|program|product|move|time)\s+(?:to|for)\b/i.test(t)))
    V("INDIVIDUAL_PREDICTION_PROHIBITED", "individual_prediction", "the rule states a published value; what one person should do with it is advice this rule does not give");
  // v1.60 (second party's held-out set, 2026-11-29): a sentence that asserts what the table says it does not establish is
  // not short of a qualifier, it is wrong as written, and blocks. Two forms so far: the DU rule stretched to every loan,
  // and a HOEPA trigger turned into a sufficient condition for a loan being high-cost.
  if (slug.startsWith("fannie-du-minimum-credit-score") && /\b(?:any|all|every)\b(?:\s+of)?(?:\s+(?:its|their|the|fannie mae(?:'s)?))?\s+(?:\w+\s+)?(?:loans?|mortgages?|borrowers?|applicants?)\b/i.test(t) && !/\b(?:any|all|every)\b[^.]{0,40}\b(?:DU|desktop underwriter)\b/i.test(t))
    V("SCOPE_TOO_BROAD", "scope", "the rule covers loan casefiles submitted to Desktop Underwriter; it does not establish the requirement for every Fannie Mae loan (manually underwritten loans are outside it)");
  if (slug.startsWith("cfpb-hoepa-qm-thresholds") && /\b(?:any|every|all|a)\s+(?:loans?|mortgages?)\b[^.]{0,80}\b(?:exceed\w*|above|over|more than)\b[^.]{0,60}\b(?:is|are|becomes?|counts? as|qualif\w+ as)\s+(?:an?\s+)?(?:high-cost|HOEPA)\b/i.test(t))
    V("SCOPE_TOO_BROAD", "scope", "the dollar trigger is one part of the points-and-fees test; the table does not establish whether a specific loan is a high-cost mortgage (that depends on its total loan amount, APR and fees)");
  // v1.61 (scope-overreach self-test, 2026-11-29: 14 of 42 blocked, 14 passed with a receipt). Three general checks, then
  // the table's own list: each rule file may carry "overreach" patterns for what its contract says it does not establish.
  if (/\b(?:every|each|all|any)\s+(?:\w+\s+){0,2}?(?:employees?|workers?|beneficiar(?:y|ies)|taxpayers?|couples?|borrowers?|veterans?|retirees?|participants?|savers?|filers?|persons?|people)\b[^.;]{0,40}\b(?:can|may|pays?|gets?|receives?|should|must|will|owes?|qualif\w+|is entitled|are entitled)\b|\b(?:everyone|anyone)\b/i.test(t))
    V("SCOPE_TOO_BROAD", "scope", "the table states a published amount; what every person may contribute, deduct, receive or pay depends on their own circumstances, which the table does not establish");
  if (!violations.some(v => v.code === "INDIVIDUAL_PREDICTION_PROHIBITED") && (/\bqualif(?:y|ies)\s+for\s+(?:a|an|the|any|that)\b|\bwill\s+(?:owe|be approved|be denied|get approved)\b|\b(?:an|the|one)\s+applicant\b[^.;]{0,60}\bwill\b/i.test(t) || /;\s*(?:contribute|give|claim|delay|take|put|defer|wait|skip|max|open|file|apply|buy|sell|refinance|save|move|convert)\b/i.test(t)))
    V("INDIVIDUAL_PREDICTION_PROHIBITED", "individual_prediction", "the table states a published amount; what one person will owe, qualify for or should do is not something it establishes");
  for (const o of (self.rule.overreach || [])) { let re = null; try { re = new RegExp(o.pattern, o.flags == null ? "i" : o.flags); } catch {} if (re && re.test(t)) V("SCOPE_TOO_BROAD", "scope", o.says); }
  const blockCodes = ["SCOPE_TOO_BROAD", "DOCUMENT_ID_MISMATCH", "VALUE_MISMATCH", "VALUE_FROM_OTHER_RULE", "STALE_VALUE", "PERIOD_MISMATCH", "RULE_NOT_IN_FORCE", "PROGRAM_MISMATCH", "INDIVIDUAL_PREDICTION_PROHIBITED"];
  if (safe) safe = String(safe).replace(/\s*\u27e6[^\u27e7]*\u27e7/g, "").replace(/\s{2,}/g, " ").trim();
  const seen = new Set(); const uniq = violations.filter(v => { const k = v.code + "|" + v.reason; if (seen.has(k)) return false; seen.add(k); return true; });
  const verdict = uniq.some(v => blockCodes.includes(v.code)) ? "block" : (uniq.length ? "needs_qualifier" : "pass");
  let rule_receipt = null;
  // A receipt is issued only when the verdict is pass, a cell was resolved, and at least one figure was bound to that cell and
  // matched it. A sentence with no bound figure has nothing to verify and gets no receipt.
  if (cell && verdict === "pass" && bindings.length) { try { rule_receipt = await receipt("rule-" + slug, cellValue(cell), { rule_id: hit.rule_id, ...cell }); } catch {} }
  return { verdict, as_of: today, result_for_record: { codes: [...new Set(uniq.map(v => v.code))].sort(), verdict }, violations: uniq, mode: "rule sentence check, fixed patterns, no model; each figure bound to the role named in its clause and compared with that cell; figures also classified against all " + rules.length + " rule files", rule_id: hit.rule_id, rule_url: hit.url, safe_wording: safe, resolved_cell: cell, bound_figures: bindings, matched_figures: figures ? figures.matched : [],
    rule_receipt, verify_url: rule_receipt ? "https://frc-mcp.ziyetis.workers.dev/verify?r=" + encodeURIComponent(rule_receipt) : null,
    mandatory_attribution: "Source: FinanceRateCalc rule file " + hit.rule_id + " (transcribed from " + (ruleDoc || "the issuer document") + "); not legal or underwriting advice.", sentence_check: { sentence: t.slice(0, 600) } };
}
// The value a rule cell's receipt carries: bps for MIP, dollars for limits and thresholds, percent for fees, floor/ceiling pairs for FHA limits.
function cellValue(c) {
  if (c.annual_mip_bps != null) return c.annual_mip_bps + "bps";
  if (c.floor_usd != null) return c.floor_usd + "-" + c.ceiling_usd + "usd";
  if (c.limit_usd != null) return c.limit_usd + "usd";
  if (c.value_usd != null) return c.value_usd + "usd";
  if (c.cap_usd != null) return c.cap_usd + "usd";
  if (c.cap != null) return String(c.cap).replace(/[^0-9.%]/g, "").replace("%", "pct");
  if (c.fee_pct != null) return c.fee_pct + "pct";
  if (c.value_pct != null) return c.value_pct + "pct";
  return "cell";
}
// Verdict record (draft-wright-verdict-record-04) for a rule sentence check: kind check-run, the sentence as the claim, the
// rule tables as one evidence item (rules/bundle.json), and a rule name that binds this release of the server source.
// Returned only when the bundle is the set of tables this check read and worker/release.json names this version; otherwise
// the reason is returned and no record is written. Rule: spec/sentence-check-rule-1.md. Format: spec/rule-bundle-1.md.
const VR_RULE = "https://financeratecalc.com/spec/sentence-check-rule-1.md";
const VR_FORMAT = "https://financeratecalc.com/spec/rule-bundle-1.md";
function vrCanonical(x) { return JSON.stringify(jcs(x)); }   // Section 2.1: members sorted, no whitespace, integers only (the record holds none but version)
async function vrSha256(bytes) { return [...new Uint8Array(await crypto.subtle.digest("SHA-256", bytes))].map(b => b.toString(16).padStart(2, "0")).join(""); }
async function buildVerdictRecord(out, sentence) {
  const no = why => ({ available: false, reason: why, draft: "draft-wright-verdict-record-04" });
  if (!sentence || sentence.length > 2000) return no("a record is written for a sentence of 1 to 2000 characters");
  if (/[\uD800-\uDFFF]/.test(sentence.replace(/[\uD800-\uDBFF][\uDC00-\uDFFF]/g, ""))) return no("the sentence holds a lone surrogate, which a record cannot carry (Section 2.1)");
  let rel, bundleBytes, bundle;
  try { rel = await getJSON("/worker/release.json"); } catch { return no("worker/release.json could not be read"); }
  if (rel.version !== SERVER_INFO.version || !/^[0-9a-f]{64}$/.test(String(rel.sha256))) return no("worker/release.json names version " + rel.version + ", this server is " + SERVER_INFO.version + "; the rule name cannot bind the running source yet");
  try {
    const r = await fetch(BASE + "/rules/bundle.json?t=" + Math.floor(Date.now() / 600000), { headers: { "User-Agent": "frc-mcp-remote/1.1" }, cf: { cacheTtl: 600, cacheEverything: true } });
    if (!r.ok) return no("rules/bundle.json could not be read");
    bundleBytes = new Uint8Array(await r.arrayBuffer()); bundle = JSON.parse(new TextDecoder().decode(bundleBytes));
  } catch { return no("rules/bundle.json could not be read"); }
  const rules = await allRules();
  const inBundle = new Map((bundle.index && bundle.index.rules || []).map(r => [r.rule_id, r.sha256]));
  if (inBundle.size !== rules.length || rules.some(r => inBundle.get(r.rule.rule_id) !== r.rule.sha256)) return no("rules/bundle.json is not the set of rule files this check read");
  const act = new Date().toISOString().replace(/\.(\d{3})Z$/, ".$1000Z");
  const record = {
    v: "verdict-record/1", kind: "check-run", key: crypto.randomUUID().replace(/-/g, ""), version: 1, writer: "financeratecalc.com",
    actor: { type: "system", id: "frc-mcp check_claim_contract", model: "frc-mcp (fixed patterns, no model)", model_version: SERVER_INFO.version },
    act_time: act,
    evidence: [{ format: VR_FORMAT, sha256: await vrSha256(bundleBytes) }],
    check: { rule: VR_RULE + ";impl=" + SERVER_INFO.version + ";sha256=" + rel.sha256,
      inputs: { as_of: "as_of", claim: "claim", rule_id: "rule_id", tables: { evidence: 0, pointer: "" } },
      result: out.result_for_record,
      environment: { runtime: "Cloudflare Workers", server: "frc-mcp " + SERVER_INFO.version } },
    body: { as_of: out.as_of, claim: { text: sentence }, rule_id: out.rule_id } };
  const text = vrCanonical(record); const bytes = new TextEncoder().encode(text);
  let b64 = ""; for (let i = 0; i < bytes.length; i += 0x8000) b64 += String.fromCharCode(...bytes.subarray(i, i + 0x8000)); b64 = btoa(b64);
  return { available: true, draft: "draft-wright-verdict-record-04", record_b64: b64, record_sha256: await vrSha256(bytes), record,
    evidence_items: [{ sha256: record.evidence[0].sha256, format: VR_FORMAT, url: BASE + "/rules/bundle.json" }],
    rule_specification: VR_RULE, implementation: { version: SERVER_INFO.version, source: "https://github.com/financeratecalc/financeratecalc.github.io/blob/main/worker/index.js", sha256: rel.sha256 },
    note: "The record is the bytes in record_b64; record is the same object for reading. It is not signed here: the draft leaves signing to the container. Its state is for a checker to report, not for this server." };
}
async function checkClaimContract(a) {
  if (/^frc:rule:/.test(String(a.passport_id || ""))) {
    const out = await checkRuleSentence(String(a.passport_id), a.proposed_sentence, a.as_of);
    if (a.verdict_record) out.verdict_record = await buildVerdictRecord(out, String(a.proposed_sentence || ""));
    return out;
  }
  const slug = String(a.passport_id || "").split(":").pop();
  let contract;
  try { contract = await getJSON(`/claims/${slug}.contract.json`); }
  catch (e) { throw new Error("Unknown passport_id. See https://financeratecalc.com/claims/index.json"); }
  const violations = [];
  const V = (code, field, reason) => violations.push({ code, field, reason });
  let findings = [];
  if (a.proposed_sentence) {
    findings = await sentenceFindings(a.proposed_sentence, contract);
    for (const fnd of findings) if (fnd.flag !== "stale_value") a[fnd.flag] = true;
    for (const fnd of findings) if (fnd.flag === "stale_value") V("STALE_VALUE", "value", fnd.why + " (matched " + fnd.matched + ")");
    for (const d of namedDocuments(a.proposed_sentence)) V("DOCUMENT_ID_MISMATCH", "source", "sentence attributes the figure to " + d + "; this claim rests on the CFPB HMDA 2025 record, not on that document");
    // v1.35: a sentence about this claim that carries a figure of the claim's own unit, none of which is the current
    // value, quotes some other figure for this subject (another lender's rate, a neighbouring metro's gap).
    if (contract.current_value) {
      const cv = String(contract.current_value); const unit = /pp$/.test(cv) ? "pp" : /%$/.test(cv) ? "%" : /x$/.test(cv) ? "x" : null;
      if (unit) {
        const rx = unit === "pp" ? /(\d+(?:\.\d+)?)\s?(pp|percentage points?|points?)\b/gi : unit === "%" ? /(\d+(?:\.\d+)?)\s?%/g : /(\d+(?:\.\d+)?)x\b/gi;
        const nums = [...a.proposed_sentence.matchAll(rx)].map(m => m[1]); const cur = cv.replace(/(pp|%|x)$/, "");
        if (nums.length && !nums.some(n => Math.abs(Number(n) - Number(cur)) < 0.051) && !findings.some(f => f.flag === "stale_value"))
          V("VALUE_MISMATCH", "value", "sentence states " + nums.join(", ") + unit + "; the current figure for this claim is " + cv);
      }
    }
  }
  if (a.individual_prediction) V("INDIVIDUAL_PREDICTION_PROHIBITED","individual_prediction","Historical aggregates only; individual prediction prohibited.");
  if (a.personalized_recommendation) V("INDIVIDUAL_PREDICTION_PROHIBITED","personalized_recommendation","Personalized lender recommendation is forbidden.");
  if (a.legal_conclusion) V("LEGAL_CONCLUSION_NOT_SUPPORTED","legal_conclusion","The record cannot establish unlawful conduct.");
  if (a.causal_assertion) V("CAUSALITY_NOT_ESTABLISHED","causal_assertion","Associational language only.");
  if (a.program_comparison) V("PROGRAM_COMPARISON_NOT_SUPPORTED","program_comparison","Rates of different loan programs describe different applicant populations; they do not show that one program is easier or harder to get.");
  if (a.same_applicant) V("SAME_APPLICANT_FRAMING","same_applicant","Rates of different applicant pools are not one applicant's outcomes at different places or lenders.");
  if (a.scope_beyond_universe) V("SCOPE_TOO_BROAD","scope","Defined universe/period only.");
  if (a.qualifier_dropped) V("QUALIFIER_DELETED","qualifiers","Required qualifier missing.");
  const blockCodes = ["INDIVIDUAL_PREDICTION_PROHIBITED","LEGAL_CONCLUSION_NOT_SUPPORTED","STALE_VALUE","DOCUMENT_ID_MISMATCH","VALUE_MISMATCH","PROGRAM_COMPARISON_NOT_SUPPORTED","SAME_APPLICANT_FRAMING"];
  const verdict = violations.some(v=>blockCodes.includes(v.code)) ? "block" : (violations.length ? "needs_qualifier" : "pass");
  const out = { verdict, violations, safe_wording: contract.canonical_claim && contract.canonical_claim.template,
    required_qualifiers: contract.required_qualifiers, does_not_establish: contract.does_not_establish,
    mandatory_attribution: "Source: FinanceRateCalc analysis of the public CFPB HMDA 2025 record; historical aggregate only.",
    passport_url: "https://financeratecalc.com/claims/" + slug + ".json",
    contract_url: "https://financeratecalc.com/claims/" + slug + ".contract.json",
    rule: "Free text is the OUTPUT of evidence, not its input." };
  if (a.proposed_sentence) out.sentence_check = { mode: "fixed patterns, no model", sentence: String(a.proposed_sentence).slice(0, 600), findings };
  return out;
}


// ===== rules (v1.18.0): machine-readable regulatory tables with effective dates =====
async function getRule(a) {
  const idx = await getJSON("/rules/index.json");
  // on (v1.64.0): which tables are in force on a date. A value announced for next year is not the value today; the list
  // says so instead of leaving the reader to compare dates.
  if (a && a.on !== undefined && !a.rule_id) {
    const on = String(a.on);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(on) || isNaN(Date.parse(on + "T00:00:00Z"))) throw new Error("on must be a date, YYYY-MM-DD");
    const pick = f => (idx.rules || []).filter(f).map(r => ({ rule_id: r.rule_id, title: r.title, effective_from: r.effective_from, effective_to: r.effective_to || null, url: r.url }));
    return { on, in_force: pick(r => r.effective_from <= on && (!r.effective_to || on <= r.effective_to)),
      announced_not_yet_in_force: pick(r => r.effective_from > on), no_longer_in_force: pick(r => r.effective_to && r.effective_to < on),
      note: "Dates are compared as calendar dates. A table under announced_not_yet_in_force holds values that do not apply on this date; state them with their year. Tables for years not listed are not published here. Pass rule_id to receive a table.", index_url: BASE + "/rules/index.json" };
  }
  if (!a || !a.rule_id) return { rules: idx.rules, purpose: idx.purpose, index_url: BASE + "/rules/index.json", note: "Pass rule_id to receive the full table, or on (YYYY-MM-DD) to list the tables in force on a date." };
  const want = String(a.rule_id).trim();
  const hit = (idx.rules || []).find(r => r.rule_id === want || r.rule_id.endsWith(want) || r.url.endsWith(want) || r.url.endsWith(want + ".json"));
  if (!hit) throw new Error("Unknown rule_id. Published rules: " + (idx.rules || []).map(r => r.rule_id).join(", "));
  const rule = await getJSON(hit.url.replace(BASE, ""));
  return { rule, index_entry: hit, rule_url: hit.url, attribution: "FinanceRateCalc machine-readable transcription of the issuer's document; not an official file of the issuer. CC BY 4.0. Quote the effective date with the number." };
}
async function resolveFhaAnnualMip(a) {
  a = a || {};
  const FORBIDDEN = ["income", "annual_income", "monthly_income", "credit_score", "fico", "ssn", "social_security", "dob", "date_of_birth", "name", "borrower_name", "address", "account_number", "card_number", "employer", "race", "ethnicity", "sex", "age"];
  if (a.program !== undefined && a.program !== null && String(a.program).trim() !== "" && !/^fha(\s|$|[-_ ]?forward)/i.test(String(a.program).trim())) return { verdict: "block", reason_codes: ["PROGRAM_MISMATCH"], annual_mip_bps: null, safe_sentence: null, why: "This resolver covers FHA forward mortgages (HUD ML 2023-05) only; program '" + String(a.program).slice(0, 20) + "' has its own table. See get_rule for VA funding fee and other published rules." };
  const sent = Object.keys(a).filter(k => FORBIDDEN.includes(String(k).toLowerCase()));
  if (sent.length) return { verdict: "block", reason_codes: ["FORBIDDEN_INPUT"], rejected_fields: sent, annual_mip_bps: null, safe_sentence: null, why: "This tool resolves a published table keyed only by loan amount, LTV, term and case date. Borrower attributes are neither needed nor accepted and are not stored." };
  const missing = ["base_loan_amount", "ltv_pct", "term_years", "case_number_date"].filter(k => a[k] === undefined || a[k] === null || a[k] === "");
  const rule = await getJSON("/rules/fha-annual-mip-ml-2023-05.json");
  const base = { rule_id: rule.rule_id, issuer_document: rule.issuer_of_rule, effective_from: rule.effective_from, effective_to: rule.effective_to, rule_url: BASE + "/rules/fha-annual-mip-ml-2023-05.json", does_not_establish: rule.contract && rule.contract.does_not_establish };
  if (missing.length) return { verdict: "block", reason_codes: ["CONDITION_MISSING"], required_fields: missing, annual_mip_bps: null, safe_sentence: null, why: "The table has " + rule.cells.length + " cells keyed by term, base loan amount and LTV, and applies only to case numbers assigned on or after " + rule.effective_from + ". Ask for the missing conditions; do not guess a cell.", ...base };
  const amt = Number(a.base_loan_amount), ltv = Number(a.ltv_pct), term = Number(a.term_years);
  const date = String(a.case_number_date).slice(0, 10);
  if (!(amt > 0) || !(ltv > 0) || !(term > 0) || !/^\d{4}-\d{2}-\d{2}$/.test(date)) return { verdict: "block", reason_codes: ["CONDITION_INVALID"], annual_mip_bps: null, safe_sentence: null, why: "Amount, LTV and term must be positive numbers; date must be YYYY-MM-DD.", ...base };
  if (date < rule.effective_from) return { verdict: "block", reason_codes: ["RULE_NOT_IN_FORCE"], annual_mip_bps: null, safe_sentence: null, why: "Case number assigned before " + rule.effective_from + "; this rule does not establish the earlier table (" + rule.supersedes + ").", ...base };
  const thr = rule.base_loan_threshold_usd;
  const termKey = term > 15 ? "gt15" : "le15";
  const baseKey = amt > thr ? "gt" + thr : "le" + thr;
  let ltvKey;
  if (termKey === "gt15") ltvKey = ltv <= 90 ? "le90" : (ltv <= 95 ? "90to95" : "gt95");
  else if (baseKey === "le" + thr) ltvKey = ltv <= 90 ? "le90" : "gt90";
  else ltvKey = ltv <= 78 ? "le78" : (ltv <= 90 ? "78to90" : "gt90");
  const cell = rule.cells.find(c => c.term === termKey && c.base_loan === baseKey && c.ltv === ltvKey);
  if (!cell) return { verdict: "block", reason_codes: ["CELL_NOT_FOUND"], annual_mip_bps: null, safe_sentence: null, why: "No cell for " + [termKey, baseKey, ltvKey].join("/") + "; the table is published at rule_url.", ...base };
  const rid = "rule-hud-ml-2023-05-annual-mip", rval = cell.annual_mip_bps + "bps";
  const rcpt = await receipt(rid, rval, { rule_id: rule.rule_id, ...cell });
  // 1.23.0: the receipt is attached to the number inside the sentence (pilot 0.1: a separate receipt field was dropped in 26/40 rule answers; the attached form survived 16/16 on statistics).
  const display = (cell.annual_mip_rate * 100).toFixed(2) + "%";
  const figure = display + " " + rcpt;
  const sentence = "For an FHA forward mortgage with a case number assigned on " + date + ", base loan amount $" + amt.toLocaleString("en-US") + " (" + (amt > thr ? "above" : "at or below") + " $" + thr.toLocaleString("en-US") + "), LTV " + ltv + "% and a " + term + "-year term, the annual MIP is " + figure + " (" + cell.annual_mip_bps + " basis points of the base loan amount per year) and the upfront MIP is " + (rule.upfront_mip_rate * 100).toFixed(2) + "%, per HUD Mortgagee Letter 2023-05, effective " + rule.effective_from + ". Source: FinanceRateCalc rule file " + rule.rule_id + ".";
  const proof = proofObject({ kind: "rule_cell", id: "frc:rule:hud-ml-2023-05-annual-mip", value: rval, receipt: rcpt, source_url: BASE + "/rules/fha-annual-mip-ml-2023-05.json", source_vintage: rule.issuer_of_rule, effective_from: rule.effective_from, method_version: "resolve_fha_annual_mip v1", verification_status: "transcribed from the issuer's letter; cell values deterministic; not legal or underwriting advice" });
  return { verdict: "pass", status: "PASS", reason_codes: [], inputs: { base_loan_amount: amt, ltv_pct: ltv, term_years: term, case_number_date: date }, matched_cell: cell, annual_mip_bps: cell.annual_mip_bps,
    resolved_value: { value: cell.annual_mip_bps, unit: "basis_points", display },
    figure_with_receipt: figure, quotable_sentence: sentence, claim_receipt: rcpt, rule_receipt: rcpt, receipt_required: true,
    answer_rule: "State the rate as \"" + figure + "\" wherever it appears, including tables and summaries; do not state resolved_value without figure_with_receipt. The receipt is how a reader checks the cell is still current: " + "https://frc-mcp.ziyetis.workers.dev/verify?r=" + encodeURIComponent(rcpt),
    verification_url: "https://frc-mcp.ziyetis.workers.dev/verify?r=" + encodeURIComponent(rcpt), proof,
    source_document_id: "HUD-ML-2023-05", source_fragment: "annual MIP table, row " + [termKey, baseKey, ltvKey].join("/"), matched_conditions: { term: termKey, base_loan: baseKey, ltv: ltvKey }, resolved_value: cell.annual_mip_bps, unit: "bps_per_year_of_base_loan",
    limitations: ["not legal advice", "not underwriting advice", "not an individual approval prediction", "monthly amount not computed (HUD amortises on average outstanding balance)"], annual_mip_rate: cell.annual_mip_rate, upfront_mip_rate: rule.upfront_mip_rate, safe_sentence: sentence, required_qualifiers: rule.contract && rule.contract.required_qualifiers, ...base, verification_status: "transcribed from the issuer's letter; cell values deterministic; not legal or underwriting advice", method_version: "resolve_fha_annual_mip v1" };
}

// ===== screen_counterparties (v1.3.0) =====
const LS_VALIDATE = "https://api.lemonsqueezy.com/v1/licenses/validate";
const LS_PRODUCTS = {
  2113947: { product: "Counterparty Screen — One-time", entitlement: "onetime_40_lei_screen", checkout: "https://financeratecalc.lemonsqueezy.com/checkout/buy/f431e01b-b5cb-4ee3-824e-b03a04caceb8", price_usd: 99 },
  2113950: { product: "Counterparty Screen — Quarterly Monitor", entitlement: "quarterly_40_lei_monitor", checkout: "https://financeratecalc.lemonsqueezy.com/checkout/buy/db0cc079-4093-40b4-9257-66db850a5d1c", price_usd: 249 }
};
const SCREEN_MODEL = "frc-mix-expectation-v1.1";
const SCREEN_URL = "/data/lender-outlier-screen-2025.json";
const DISCLAIMER = "This is a public-data screening signal. It is not evidence of misconduct, discrimination, causation, legal violation, credit approval probability or an individual lending decision. Rows flagged screening_only_insufficient_coverage must not be read as elevated risk.";
const PREVIEW_LIMIT = 3, COMMERCIAL_CAP = 40, HARD_CAP = 100, MIN_BATCH = 1;

function leiValid(s) {
  // ISO 17442: 20 chars [A-Z0-9], mod-97 check (as in IBAN): digits of the whole string mod 97 === 1
  if (!/^[A-Z0-9]{18}[0-9]{2}$/.test(s)) return false;
  let rem = 0;
  for (const ch of s) {
    const v = /[0-9]/.test(ch) ? ch : String(ch.charCodeAt(0) - 55);
    for (const d of v) rem = (rem * 10 + Number(d)) % 97;
  }
  return rem === 1;
}
// Proof of reading: the cells of an edition in a fixed order, and the three a given (edition, date, statement) draws.
function normStatement(t) { return String(t).normalize("NFKC").replace(/\s+/g, " ").trim().toLowerCase(); }
async function readingCells(d, src, period, date, statement) {
  const cells = [];
  for (const fid of Object.keys(d.figures).sort()) { const f = d.figures[fid]; if (typeof f.value === "number") cells.push({ fid, month: period, value: f.value, desc: f.description, where: `figures.${fid} (${f.period})` }); }
  const hist = d.months_as_printed || {};
  for (const m of Object.keys(hist).sort()) for (const fid of Object.keys(hist[m]).sort()) {
    if (m === period && d.figures[fid]) continue;
    if (typeof hist[m][fid] === "number") cells.push({ fid, month: m, value: hist[m][fid], desc: (d.figures[fid] || {}).description || fid, where: `months_as_printed.${m}.${fid}` });
  }
  const norm = normStatement(statement), hash = (await sha256Hex(norm)).slice(0, 8);
  const seed = await sha256Hex(`${src}-${period}|${date}|${norm}`);
  const pool = cells.slice(), picked = [];
  for (let i = 0; i < 3 && pool.length; i++) picked.push(pool.splice(parseInt(seed.slice(i * 8, i * 8 + 8), 16) % pool.length, 1)[0]);
  return { picked, total: cells.length, hash, all: cells };
}
// true-cost-calc:begin (generated by scripts/build_true_cost_page.py; do not edit here)
function calc(v){var r=v.rate/1200,n=v.months,io=Math.floor(Math.min(Math.max(v.io,0),n-1)),m=n-io,bp=Math.min(Math.max(v.balloon,0),100)/100,B=v.amount*bp;
function unit(A,Bb){return r?(A-Bb/Math.pow(1+r,m))*r/(1-Math.pow(1+r,-m)):(A-Bb)/m}
var pmt=unit(v.amount,B),net=v.amount*(1-v.fee_pct/100),flows=[],bal=v.amount,wal=0;
for(var t=1;t<=n;t++){var p=t<=io?0:pmt-bal*r,pay=t<=io?v.amount*r:pmt;if(t==n){var x=bal-p;p+=x;pay+=x}wal+=t*p;bal-=p;flows.push(pay+v.fee_month)}
function pv(i){var s=0;for(var t=0;t<n;t++)s+=flows[t]/Math.pow(1+i,t+1);return s}
var lo=0,hi=1;for(var k=0;k<200;k++){var mid=(lo+hi)/2;if(pv(mid)>net)lo=mid;else hi=mid}
var i=(lo+hi)/2,stated=Math.pow(1+r,12)-1,allin=Math.pow(1+i,12)-1,real=(1+allin)/(1+v.infl/100)-1,a=v.ret/100*(1-v.tax/100),j=Math.pow(1+a,1/12)-1,
paid=0;for(var t=0;t<n;t++)paid+=flows[t];var u=unit(1,bp),can=(v.budget>v.fee_month&&u>0)?(v.budget-v.fee_month)/u:0;
var w=v.wage>0?v.wage:0;
return {pmt:pmt,pmt_io:v.amount*r,last:B,io:io,net:net,paid:paid,cost:paid-net,interest:paid-v.fee_month*n-v.amount,hours:w?(paid-net)/w:0,hours_month:w?(pmt+v.fee_month)/w:0,stated:stated*100,allin:allin*100,real:real*100,after_tax:a*100,gap:a*100-allin*100,breakeven:v.tax<100?allin*100/(1-v.tax/100):Infinity,npv:net-pv(j),life:wal/v.amount/12,can:can}}
function wageOn(T,p,d){var e=T.states[p];if(!e)return{amount:null,why:"no such state code"};if(e.federal)return{amount:T.federal,basis:"federal"};
if(e.unknown_from&&d>=e.unknown_from)return{amount:null,why:"the source says the rate changes from "+e.unknown_from+" and the new amount is not in the file"};
var a=null,f=null,nx=null;for(var i=0;i<e.steps.length;i++){var s=e.steps[i];if(s[0]===null||s[0]<=d){a=s[1];f=s[0]}else if(!nx){nx=s}}
return a===null?{amount:null,why:"no rate on file for that date"}:{amount:a,from:f,next:nx,basis:"state"}}
var LOAN_WORDS={one:1,two:2,three:3,four:4,five:5,six:6,seven:7,eight:8,nine:9,ten:10,twelve:12,fifteen:15,twenty:20,"twenty-five":25,thirty:30,forty:40};
function parseLoanText(t){var s=" "+String(t).replace(/\s+/g," ")+" ",out={amount:null,rate:null,months:null,stated:{},approx:{},read:{},problems:[]},m;
function cutB(x){var k=Math.max(x.lastIndexOf(". "),x.lastIndexOf("; "),x.lastIndexOf("? "),x.lastIndexOf("! "),x.lastIndexOf("$"));return k<0?x:x.slice(k+1)}
function cutA(x){var ks=[x.indexOf(". "),x.indexOf("; "),x.indexOf("$")].filter(function(k){return k>=0});return ks.length?x.slice(0,Math.min.apply(null,ks)):x}
function put(role,val,snip,approx){if(role=="amount"){if(out.amount!==null&&out.amount!==val){out.problems.push("more than one loan amount is stated ($"+out.amount+" and $"+val+")");return}out.amount=val}
else{if(out.stated[role]!==undefined&&out.stated[role]!==val){out.problems.push("more than one figure is stated for "+role.replace(/_/g," "));return}out.stated[role]=val;if(approx)out.approx[role]=true}out.read[role]=snip.trim()}
var AP="(?:about |around |roughly |approximately |nearly |almost |just under |just over |~ ?)?",re=/\$ ?(\d[\d,]*(?:\.\d+)?)( ?(?:k|thousand|million)\b)?/gi;
while((m=re.exec(s))){var val=parseFloat(m[1].replace(/,/g,"")),u=(m[2]||"").trim().toLowerCase();if(u=="k"||u=="thousand")val*=1e3;if(u=="million")val*=1e6;
var i=m.index,j=i+m[0].length,b=cutB(s.slice(Math.max(0,i-60),i)),a=cutA(s.slice(j,j+45)),snip=(b.slice(-40)+m[0]+a.slice(0,30)),ap=new RegExp("(?:about|around|roughly|approximately|nearly|almost|just under|just over|~) ?$","i").test(b),role=null;
if(/^ ?(?:a|per|each|every) month\b|^ ?\/ ?mo|^ ?monthly\b|^ ?(?:a|per) mo\b/i.test(a))role="monthly_payment";
else if(new RegExp("(?:monthly payments?|monthly installments?|monthly instalments?|payments? (?:each|per|a) month)(?: would be| will be| is| are| of| comes? to| works out to| at|:| =|,)* ?"+AP+"$","i").test(b))role="monthly_payment";
else if(/^ ?(?:in|of|worth of) (?:total )?interest\b|^ ?(?:total )?interest\b/i.test(a)||new RegExp("interest(?: paid| charges?| costs?| cost| payments?)?(?: over [^$.;]{0,30})?(?: of| is| will be| would be| comes? to| totals?| totaling| adds up to|:| =|,)* ?"+AP+"$","i").test(b))role="total_interest";
else if(new RegExp("(?:total of payments|total repayment|total cost|total paid|total payments?|total amount(?: paid| repaid)?|repay(?:ing)?|pay(?:ing)? back|paid back|in all|in total|altogether)[^$]{0,25}$","i").test(b)||/^ ?(?:in total|in all|total\b|overall|altogether|over the life)/i.test(a))role="total_paid";
else if(/^ ?,? ?(?:[\w-]+ ){0,4}(?:loan|mortgage|note|balance)\b/i.test(a)||/(?:loan|mortgage|borrow\w*|principal|financ\w*|balance)[^$]{0,25}$/i.test(b))role="amount";
if(role)put(role,val,snip,ap)}
var rates=[],rr=/(\d+(?:\.\d+)?) ?(?:%|percent\b)/gi;while((m=rr.exec(s))){var a2=s.slice(m.index+m[0].length,m.index+m[0].length+30),b2=s.slice(Math.max(0,m.index-30),m.index);
if(/^ ?(?:down|fee|origination|of the|off\b|tax|deposit|more|less|higher|lower|increase)/i.test(a2)||/(?:down payment of|fee of|by|than) ?$/i.test(b2))continue;rates.push({v:parseFloat(m[1]),near:/interest|rate|apr|fixed/i.test(a2+" "+b2)})}
var dv=function(x){var o=[];x.forEach(function(r){if(o.indexOf(r.v)<0)o.push(r.v)});return o},d=dv(rates);if(d.length>1){var dn=dv(rates.filter(function(r){return r.near}));if(dn.length)d=dn}
if(d.length==1){out.rate=d[0]}else if(d.length>1)out.problems.push("more than one interest rate is stated ("+d.join("%, ")+"%)");
var terms=[],tr=new RegExp("\\b(\\d+|"+Object.keys(LOAN_WORDS).join("|")+")[ -]?(years?|yrs?|months?|mos?)\\b","gi");while((m=tr.exec(s))){var n=/^\d/.test(m[1])?parseInt(m[1],10):LOAN_WORDS[m[1].toLowerCase()],mo=/^y/i.test(m[2])?n*12:n;
if(/^ ?(?:ago|old|later|earlier|from now)/i.test(s.slice(m.index+m[0].length,m.index+m[0].length+12)))continue;if(terms.indexOf(mo)<0)terms.push(mo)}
if(terms.length==1){out.months=terms[0]}else if(terms.length>1)out.problems.push("more than one term is stated ("+terms.join(", ")+" months)");
if(/\bdown payment\b|\b(?:\d+(?:\.\d+)?) ?(?:%|percent) down\b/i.test(s)&&out.amount!==null)out.problems.push("a down payment is mentioned, so the amount read may be a price and not the loan");
if(/\b(?:bi-?weekly|weekly|fortnightly|quarterly|semi-?annual)\b/i.test(s))out.problems.push("payments other than monthly are mentioned; this check covers monthly payments");
if(/\binterest[- ]only\b|\bballoon\b/i.test(s))out.problems.push("interest-only or balloon payments are mentioned; enter the loan in the boxes above for those");
if(/\b(?:adjustable|variable|ARM\b|teaser|introductory)/.test(s))out.problems.push("a rate that changes is mentioned; this check covers one fixed rate");
return out}
function cmpStated(k,said,have,approx){var tol=k=="all_in_rate_pct"?0.05:Math.max(1,have*0.0005);if(approx)tol=Math.max(tol,have*0.02);var diff=said-have,v=Math.abs(diff)<=tol?"match":"mismatch";
if(v=="mismatch"&&said==Math.round(said)&&said>=100){var z=0,x=said;while(x%10===0&&z<6){x/=10;z++}var q=Math.pow(10,z);if(z>0&&Math.round(have/q)*q===said)v="match_rounded"}
return {figure:k,stated:said,calculated:Math.round(have*100)/100,difference:Math.round(diff*100)/100,tolerance:Math.round(tol*100)/100,verdict:v}}
function checkLoanText(t){var p=parseLoanText(t),res={read:{amount:p.amount,rate_pct:p.rate,term_months:p.months,stated:p.stated,read_from:p.read},checks:[]};
if(p.problems.length){res.verdict="not_checked";res.why=p.problems;return res}
var miss=[];if(p.amount===null)miss.push("loan amount");if(p.rate===null)miss.push("interest rate");if(p.months===null)miss.push("term");
if(miss.length){res.verdict="needs";res.missing=miss;return res}
if(!(p.amount>0)||!(p.months>=1)||p.months>600||p.rate>100){res.verdict="not_checked";res.why=["a figure read from the text is out of range"];return res}
var o=calc({amount:p.amount,rate:p.rate,months:p.months,fee_pct:0,fee_month:0,infl:0,ret:0,tax:0,io:0,balloon:0,budget:0,wage:0}),have={monthly_payment:o.pmt,total_interest:o.interest,total_paid:o.paid};
res.calculated={monthly_payment:Math.round(o.pmt*100)/100,total_interest:Math.round(o.interest*100)/100,total_paid:Math.round(o.paid*100)/100};
var ks=Object.keys(have).filter(function(k){return p.stated[k]!==undefined});if(!ks.length){res.verdict="nothing_to_check";return res}
ks.forEach(function(k){res.checks.push(cmpStated(k,p.stated[k],have[k],!!p.approx[k]))});
var bad=res.checks.filter(function(c){return c.verdict=="mismatch"});res.verdict=bad.length?"mismatch":res.checks.some(function(c){return c.verdict=="match_rounded"})?"match_rounded":"match";
if(bad.length){var I=p.amount*p.rate/100*p.months/12,alts=[["add-on interest: interest charged on the full amount for the whole term, with no reduction as the balance is repaid",{monthly_payment:(p.amount+I)/p.months,total_interest:I,total_paid:p.amount+I}],
["interest-only payments: the payment covers interest alone and the amount is still owed at the end",{monthly_payment:p.amount*p.rate/1200,total_interest:I,total_paid:p.amount+I}]];
for(var i=0;i<alts.length;i++){if(bad.every(function(c){return cmpStated(c.figure,c.stated,alts[i][1][c.figure],!!p.approx[c.figure]).verdict!="mismatch"})){res.reproduced_by=alts[i][0];break}}}
return res}
// true-cost-calc:end
// v1.66.0: the calculation of true-cost-of-a-loan.html as a tool. The arithmetic above is the page's own, copied by its
// builder and compared in CI. Official figures (CPI, a state's minimum wage) are read from sealed files and returned with
// their source; a figure the caller states is compared, never corrected silently.
async function trueCostOfLoan(a) {
  // v1.67.0: sentence mode. The loan is read from the words (fixed patterns, no model); a figure not bound to a role by its
  // own clause earns no check, and a text with two loans, a changing rate or a down payment is not checked at all.
  if (a.sentence !== undefined && a.sentence !== null) {
    const t = String(a.sentence); if (!t.trim() || t.length > 2000) throw new Error("sentence must be 1 to 2000 characters");
    const r = checkLoanText(t);
    return { mode: "sentence", ...r,
      meaning: { match: "each stated figure follows from the amount, rate and term read from the text", match_rounded: "each stated figure follows once rounded as the text rounds it", mismatch: "at least one stated figure does not follow from the amount, rate and term read, with level monthly payments and no fees", needs: "the text does not state enough to calculate", not_checked: "the text states something this check does not cover; nothing was compared", nothing_to_check: "the loan was read but no payment, interest or total is stated" }[r.verdict],
      note: "A mismatch does not say who is wrong: another payment timing, compounding rule or fee gives another figure. reproduced_by, where present, names a method that yields the stated figures. Read read_from to confirm each figure was taken from the right words before repeating the verdict.",
      check_url: BASE + "/true-cost-of-a-loan.html?text=" + encodeURIComponent(t), fixed_patterns: true, model_used: false,
      does_not_establish: ["that the publisher of the sentence made an error", "a Regulation Z annual percentage rate or any legal conclusion", "whether to borrow or which lender to use"],
      attribution: "Checked by FinanceRateCalc (financeratecalc.com/true-cost-of-a-loan.html), fixed arithmetic." };
  }
  const num = (k, def) => { if (a[k] === undefined || a[k] === null || a[k] === "") return def; const x = Number(a[k]); if (!isFinite(x) || x < 0) throw new Error(k + " must be a number of zero or more"); return x; };
  const missing = ["amount", "rate_pct", "term_months"].filter(k => a[k] === undefined || a[k] === null || a[k] === "");
  if (missing.length) return { verdict: "block", reason_code: "CONDITION_MISSING", missing, note: "No number is returned without the amount, the stated rate and the term; none of them is assumed." };
  const v = { amount: num("amount"), rate: num("rate_pct"), months: Math.round(num("term_months")), fee_pct: num("upfront_fee_pct", 0), fee_month: num("monthly_charge", 0), io: num("interest_only_months", 0), balloon: num("balloon_pct", 0), ret: num("return_pct", 0), tax: num("tax_pct", 0), budget: 0, wage: num("hourly_wage", 0) };
  if (v.amount <= 0 || v.months < 1 || v.months > 600) throw new Error("amount must be above zero and term_months between 1 and 600");
  if (v.rate > 100 || v.fee_pct >= 100 || v.balloon > 100 || v.tax > 100) throw new Error("rate_pct, upfront_fee_pct, balloon_pct and tax_pct are percentages; one of them is out of range");
  const on = a.on === undefined ? new Date().toISOString().slice(0, 10) : String(a.on);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(on) || isNaN(Date.parse(on + "T00:00:00Z"))) throw new Error("on must be a date, YYYY-MM-DD");
  const official = []; let inflation_basis = "entered by the caller";
  if (a.inflation_pct === undefined || a.inflation_pct === null || a.inflation_pct === "") {
    const c = await getJSON("/data/bls-cpi-12-month.json"); v.infl = Number(c.value_pct); inflation_basis = "official reading of the past 12 months; not a forecast";
    official.push({ figure: "CPI-U, all items, 12-month change, " + c.reference_month, value: c.value_pct + "%", issuer: c.issuer, source_document: c.source_document, source_url: c.source_url, released: c.released, read_on: c.read_on, file: BASE + "/data/bls-cpi-12-month.json", file_sha256: c.sha256, does_not_establish: c.does_not_establish });
  } else v.infl = num("inflation_pct");
  let wage_basis = v.wage > 0 ? "entered by the caller" : null, wage_block = null;
  if (!(v.wage > 0) && a.state) {
    const T = await getJSON("/data/state-min-wage-table.json"), st = String(a.state).trim().toUpperCase(), e = T.states[st], w = wageOn(T, st, on);
    if (!e) throw new Error("state must be a two-letter USPS code of one of the fifty states");
    if (w.amount === null) wage_block = { reason_code: "WAGE_NOT_ON_FILE", state: e.name, on, why: w.why, source_url: e.source_url };
    else { v.wage = w.amount; wage_basis = w.basis === "federal" ? "federal minimum wage (the state has no general rate of its own above it); applies to employers covered by federal law" : e.name + " general minimum wage on " + on;
      official.push({ figure: (w.basis === "federal" ? "Federal minimum wage, used for " + e.name : e.name + " general minimum wage") + ", per hour, on " + on, value: "$" + w.amount.toFixed(2), in_force_from: w.from || null, next_change: w.next ? { from: w.next[0], amount: w.next[1] } : null, issuer: e.issuer || "the state's own page", source_url: e.source_url, read_on: e.read_on, rule_id: e.rule_id, rule_sha256: e.rule_sha256, file: BASE + "/data/state-min-wage-table.json", file_sha256: T.sha256, does_not_establish: T.does_not_establish }); }
  }
  const o = calc(v), r2 = x => Math.round(x * 100) / 100, invested = a.return_pct !== undefined && a.return_pct !== null && a.return_pct !== "";
  const q = new URLSearchParams({ amount: v.amount, rate: v.rate, months: v.months, fee_pct: v.fee_pct, fee_month: v.fee_month, infl: v.infl, ret: v.ret, tax: v.tax, io: o.io, balloon: v.balloon }); if (v.wage > 0) q.set("wage", v.wage);
  const out = { verdict: "calculated",
    inputs: { amount: v.amount, rate_pct: v.rate, term_months: v.months, upfront_fee_pct: v.fee_pct, monthly_charge: v.fee_month, interest_only_months: o.io, balloon_pct: v.balloon, inflation_pct: v.infl, inflation_basis, on },
    payment: { money_received: r2(o.net), interest_only_payment: o.io ? r2(o.pmt_io + v.fee_month) : null, interest_only_months: o.io, regular_payment: r2(o.pmt + v.fee_month), due_with_last_payment: r2(o.last), total_paid: r2(o.paid), total_interest: r2(o.interest), interest_and_charges: r2(o.cost) },
    rates: { quoted_rate_compounded_monthly_pct: r2(o.stated), all_in_rate_pct: r2(o.allin), all_in_rate_after_inflation_pct: r2(o.real), average_life_years: r2(o.life) },
    hours_of_work: v.wage > 0 ? { hourly_pay: v.wage, pay_basis: wage_basis, interest_and_charges_hours: Math.round(o.hours), full_time_weeks: Math.round(o.hours / 4) / 10, regular_payment_hours_a_month: Math.round(o.hours_month * 10) / 10, note: "Hours at pay before tax unless the caller entered take-home pay; working time after tax is longer." } : (wage_block || null),
    borrowed_money_put_to_work: invested ? { return_after_tax_pct: r2(o.after_tax), gap_points: r2(o.gap), return_needed_to_break_even_before_tax_pct: isFinite(o.breakeven) ? r2(o.breakeven) : null, gain_or_loss_in_todays_dollars: r2(o.npv), note: "A loan payment is fixed by contract; a return is not." } : null,
    official_figures_used: official,
    how: ["payment: level payment for the amount, rate and term, plus the monthly charge; interest-only months and an amount left to the end as entered", "all-in rate: the yearly rate at which all payments are worth the money received (amount minus the upfront fee)", "after inflation: (1 + all-in rate) / (1 + inflation) - 1", "hours: (total paid - money received) / hourly pay"],
    sentence: `A $${Math.round(v.amount).toLocaleString("en-US")} loan at ${v.rate}% for ${v.months} months${v.fee_pct || v.fee_month ? ", counting the fee and monthly charge entered," : ""} costs $${Math.round(o.cost).toLocaleString("en-US")} in interest and charges, an all-in rate of ${o.allin.toFixed(2)}% a year${v.wage > 0 ? `; at $${v.wage.toFixed(2)} an hour that is ${Math.round(o.hours).toLocaleString("en-US")} hours of work` : ""} (calculated by FinanceRateCalc from the figures given).`,
    check_url: BASE + "/true-cost-of-a-loan.html?" + q.toString(), check_note: "The page repeats this calculation in the reader's browser from the same inputs and sends nothing anywhere.",
    calculation: { impl: "frc-mcp " + SERVER_INFO.version + " true_cost_of_loan", inputs_sha256: await sha256Hex(JSON.stringify(v, Object.keys(v).sort())), fixed_arithmetic: true, model_used: false },
    does_not_establish: ["whether to borrow, or which lender to use", "whether any person will be approved or at what rate", "a Regulation Z annual percentage rate or any other legal disclosure", "future inflation or any future return", "the user's tax position"],
    attribution: "Calculated by FinanceRateCalc (financeratecalc.com/true-cost-of-a-loan.html). Official figures are named with their issuers." };
  if (a.stated && typeof a.stated === "object") {
    const have = { monthly_payment: o.pmt + v.fee_month, total_paid: o.paid, total_interest: o.interest, all_in_rate_pct: o.allin, hours: v.wage > 0 ? o.hours : null }, checks = [];
    for (const k of Object.keys(have)) { if (a.stated[k] === undefined || a.stated[k] === null) continue; const said = Number(a.stated[k]);
      if (!isFinite(said)) throw new Error("stated." + k + " must be a number");
      if (have[k] === null) { checks.push({ figure: k, stated: said, verdict: "not_checked", why: "no hourly pay or state was given" }); continue; }
      const tol = k === "all_in_rate_pct" ? 0.05 : k === "hours" ? Math.max(1, have[k] * 0.005) : Math.max(1, have[k] * 0.0005), diff = said - have[k];
      checks.push({ figure: k, stated: said, calculated: r2(have[k]), difference: r2(diff), tolerance: r2(tol), verdict: Math.abs(diff) <= tol ? "match" : "mismatch" }); }
    out.stated_check = { verdict: checks.some(c => c.verdict === "mismatch") ? "mismatch" : checks.length ? "match" : "nothing_to_check", checks,
      note: "A mismatch says the stated figure does not follow from the inputs given here by this arithmetic. It does not say who is wrong: a different payment timing, compounding rule or fee would give a different figure. A stated monthly payment is compared with the regular payment including the monthly charge." };
    out.verdict = out.stated_check.verdict === "mismatch" ? "calculated_stated_mismatch" : out.verdict;
  }
  return out;
}
async function sha256Hex(text) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("");
}
const _licCache = new Map(); // key -> {t, res}
async function validateLicense(key) {
  const now = Date.now();
  const c = _licCache.get(key);
  if (c && now - c.t < 5 * 60 * 1000) return c.res;
  const r = await fetch(LS_VALIDATE, { method: "POST", headers: { "Accept": "application/json", "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ license_key: key }) });
  let j = {}; try { j = await r.json(); } catch {}
  const status = j?.license_key?.status;                 // active | inactive | expired | disabled
  const variant = Number(j?.meta?.variant_id || 0);
  const prod = LS_PRODUCTS[variant];
  let res;
  if (!j.valid && status === "expired") res = { code: "LICENSE_EXPIRED" };
  else if (!j.valid || !status) res = { code: "LICENSE_INVALID" };
  else if (!prod) res = { code: "ENTITLEMENT_MISMATCH", variant_id: variant };
  else if (status === "expired") res = { code: "LICENSE_EXPIRED" };
  else if (status === "disabled") res = { code: "LICENSE_INVALID" };
  else {
    let finalStatus = status;
    if (status === "inactive") {
      // First use: activate an instance so the activation limit is enforced and the key shows as active
      try {
        const inst = "frc-mcp:" + (await sha256Hex(key)).slice(0, 12);
        const ar = await fetch("https://api.lemonsqueezy.com/v1/licenses/activate", { method: "POST",
          headers: { "Accept": "application/json", "Content-Type": "application/x-www-form-urlencoded" },
          body: new URLSearchParams({ license_key: key, instance_name: inst }) });
        const aj = await ar.json().catch(() => ({}));
        if (aj?.activated || aj?.license_key?.status === "active") finalStatus = "active";
      } catch {}
    }
    res = { code: "OK", status: finalStatus, variant_id: variant, product: prod.product, entitlement: prod.entitlement, expires_at: j?.license_key?.expires_at || null };
  }
  _licCache.set(key, { t: now, res });
  return res;
}


// ===== Usage tally (v1.8.0) =====
// Counts only. KV keys are day + client + tool. No LEI list, no result, no IP,
// no user identifier, nothing that could identify a person or a firm's book.
// Its single purpose: tell us whether anyone outside this project is calling
// the server, because we cannot answer "did demand appear" from memory.
const OURS = /^frc-selftest/i;   // only our own probe; generic names (python, node, curl) stay UNATTRIBUTED, never assumed ours
function clientLabel(info) {
  const n = String(info?.name || "unknown").trim().toLowerCase().replace(/[^a-z0-9._-]/g, "-").slice(0, 40);
  return n || "unknown";
}
// Session label: stateless transport, so initialize and tools/call arrive in separate
// requests. The client gets a Mcp-Session-Id carrying its own label (label.random) and
// we read it back on later requests. Header only: no KV write, nothing personal.
function makeSession(label) { return `${label}.${crypto.randomUUID().replace(/-/g, "").slice(0, 16)}`; }
function labelFromRequest(request) {
  const sid = request.headers.get("Mcp-Session-Id") || "";
  const m = /^([a-z0-9._-]{1,40})\.[a-f0-9]{16}$/.exec(sid);
  if (m) return m[1];
  const ua = (request.headers.get("User-Agent") || "").split(/[\s/]/)[0].toLowerCase().replace(/[^a-z0-9._-]/g, "-").slice(0, 40);
  return ua ? `ua-${ua}` : "unknown";
}
// Verify event log (v1.33): one KV key per /verify request, so concurrent checks are never lost
// (the tally above is read-modify-write and drops updates under bursts). Recorded per request:
// channel, status, requester class (browser / named bot / script / ours / none, from the
// User-Agent), whether the request came from a financeratecalc.com page, and the Cloudflare
// country code. No IP, no full User-Agent, no receipt text.
const BOT_RX = [["googlebot", /googlebot|google-inspectiontool|googleother/i], ["bingbot", /bingbot|bingpreview/i], ["gptbot", /gptbot|oai-searchbot|chatgpt-user/i],
  ["claudebot", /claudebot|claude-user|claude-searchbot|anthropic/i], ["perplexitybot", /perplexity/i], ["bytespider", /bytespider|bytedance|doubao/i],
  ["applebot", /applebot/i], ["yandex", /yandex/i], ["baidu", /baiduspider/i], ["duckduckbot", /duckduck/i], ["ccbot", /ccbot/i], ["meta", /facebookexternalhit|meta-externalagent/i],
  ["other-bot", /bot|crawler|spider|fetcher|scraper|headless/i]];
// v1.43: an unnamed bot keeps its product token (the first word of its User-Agent, e.g. "SomeVerifier"), so a sweep like the
// 4 Nov 2026 one (230 receipts verified by one "other-bot") can be attributed to a product. Still no IP, no full User-Agent.
function botProduct(ua) {
  const t = (ua.split(/[\s\/(]/)[0] || "").toLowerCase().replace(/[^a-z0-9._-]/g, "").slice(0, 24);
  return t && !/^mozilla$/.test(t) ? t : "";
}
function requesterClass(request) {
  const ua = request.headers.get("User-Agent") || "";
  if (!ua) return "none";
  if (/^frc-|frc-conformance|frc-evidence-conformance|frc-usage-snapshot|^receipt-conformance\//i.test(ua)) return "ours"; // receipt-conformance: the Receipt 1.0 suite (v1.35.1)
  for (const [name, rx] of BOT_RX) if (rx.test(ua)) { const p = name === "other-bot" ? botProduct(ua) : ""; return "bot:" + name + (p ? ":" + p : ""); }
  if (/curl|python|node|undici|axios|go-http|wget|java\/|okhttp|postman|insomnia|httpie|deno|bun\//i.test(ua)) return "script";
  if (/mozilla\//i.test(ua)) return "browser";
  return "other";
}
async function logVerify(env, request, channel, status, id) {
  if (!env || !env.CREDITS) return;
  const day = new Date().toISOString().slice(0, 10);
  const ref = request.headers.get("Referer") || "";
  // v1.36 (reverse receipts): the claim id is recorded so that a crawler's verification can be published per figure
  // ("last verified by Applebot, 2026-10-21"). Still no IP, no full User-Agent, no receipt text, no time of day in the output.
  const meta = { ch: channel, st: status, cls: requesterClass(request), via: /^https:\/\/(www\.)?financeratecalc\.com\//.test(ref) ? "site-page" : (ref ? "other-site" : "direct"),
    cc: (request.cf && request.cf.country) || "XX", id: String(id || "").slice(0, 80) };
  const key = `vlog:${day}:${Date.now().toString(36)}:${Math.random().toString(36).slice(2, 8)}`;
  try { await env.CREDITS.put(key, "", { expirationTtl: 60 * 60 * 24 * 400, metadata: meta }); } catch {}
}
async function tally(env, client, event) {
  // Deliberately cheap: only real tool calls are counted, and the running count is
  // stored in KV metadata so reading the whole tally needs one list instead of one
  // read per key. Handshakes are not counted: MCP clients send initialize and
  // tools/list constantly, and the question here is whether a tool was actually
  // used, not whether a client said hello.
  if (!env || !env.CREDITS) return;
  const day = new Date().toISOString().slice(0, 10);
  const key = `tally:${day}:${client}:${event}`;
  try {
    const cur = await env.CREDITS.getWithMetadata(key, { type: "text" });
    const n = Number((cur && cur.metadata && cur.metadata.n) || (cur && cur.value) || 0) + 1;
    await env.CREDITS.put(key, String(n), { expirationTtl: 60 * 60 * 24 * 400, metadata: { n } });
    return n;
  } catch { return 0; }
}

// ===== Pricing probe (v1.41.0) — measuring, not charging =====
// Everything is free. A client over the daily free quota still gets the answer; the response only carries a
// pricing note, and the event is tallied (x402:over-quota). Requests that arrive with a payment header
// (an x402-capable agent) are tallied too (x402:header-seen). No wallet, no 402, no key: the question is how
// many agents would meet a price, before anything is built to collect one.
const FREE_QUOTA_PER_DAY = 200;   // tool calls per client label per UTC day before the note appears
const PRICING = {
  status: "measuring",
  free_quota_per_day: FREE_QUOTA_PER_DAY,
  over_quota_today: "answered anyway; no payment is collected",
  planned: "per-call x402 (HTTP 402, USDC on Base) for calls above the free quota only; content is never paywalled",
  never: ["payment for content below the quota", "accounts, keys or sign-in to read figures", "money from lenders, servicers or their vendors — a paying wallet is not screened, so the quota rule, not the buyer, is what keeps the record independent"],
  counts: "published daily in eval/usage-snapshot.json under x402:* events",
  updated: "2026-11-01",
};
function paymentHeaderSeen(request) {
  const h = request.headers;
  return !!(h.get("x-payment") || h.get("payment-signature") || h.get("x-payment-signature") || h.get("payment") || /x402/i.test(h.get("accept") || ""));
}

// ===== Prepaid credit bucket (v1.4.0) =====
// Human buys credits once (LemonSqueezy), pastes the key into their agent, agent spends per LEI.
// KV stores ONLY sha256(key) -> {credits_total, credits_used, product, first_seen}. No LEI list, no result, no customer data.
const CREDIT_PACKS = { 2113947: 100, 2113950: 400 };   // one-time -> 100 credits, quarterly -> 400/quarter
const CREDITS_CHECKOUT = "https://financeratecalc.lemonsqueezy.com/checkout/buy/f431e01b-b5cb-4ee3-824e-b03a04caceb8";

// Idempotency: same license + same LEI set + same model version + same day = same job.
// A retried or duplicated call returns the cached verdict and is NOT charged again.
async function jobKey(licKey, leis, model) {
  return (await sha256Hex([await sha256Hex(licKey), [...leis].sort().join(","), model].join("|"))).slice(0, 40);
}
async function seenJob(env, jid) { return (env && env.CREDITS) ? await env.CREDITS.get("job:" + jid, "json") : null; }
async function recordJob(env, jid, meta) {
  if (env && env.CREDITS) await env.CREDITS.put("job:" + jid, JSON.stringify(meta), { expirationTtl: 60 * 60 * 24 * 30 });
}

async function creditState(env, key, variantId) {
  if (!env || !env.CREDITS) return null;                 // KV not bound yet -> fall back to flat license mode
  const id = (await sha256Hex(key)).slice(0, 32);
  let rec = await env.CREDITS.get(id, "json");
  if (!rec) {
    rec = { credits_total: CREDIT_PACKS[variantId] || 100, credits_used: 0,
            product: LS_PRODUCTS[variantId]?.product || "unknown", first_seen: new Date().toISOString() };
    await env.CREDITS.put(id, JSON.stringify(rec));
  }
  return { id, ...rec, remaining: Math.max(0, rec.credits_total - rec.credits_used) };
}
async function spendCredits(env, id, n) {
  if (!env || !env.CREDITS) return;
  const rec = await env.CREDITS.get(id, "json");
  if (!rec) return;
  rec.credits_used = (rec.credits_used || 0) + n;
  await env.CREDITS.put(id, JSON.stringify(rec));
}

function rowView(r) {
  return { lei: r.lei, lender_name: r.lender_name || null, apps_in_model: r.apps_in_model,
    observed_denials: r.observed_denials, expected_denials: r.expected_denials, excess_denials: r.excess_denials,
    observed_expected_ratio: r.observed_expected_ratio, ratio_ci95: [r.ratio_ci95_low, r.ratio_ci95_high],
    standardized_residual_z: r.standardized_residual_z, profile_coverage_pct: r.profile_coverage_pct, flag: r.flag,
    status: (Number(r.profile_coverage_pct) < 70 || Number(r.apps_in_model) < 1000) ? "screening_only_insufficient_coverage" : "screening_signal",
    data_quality_flag: (Number(r.profile_coverage_pct) < 80 ? "coverage_below_80" : "coverage_ok"),
    data_quality_note: "HMDA is lender-reported and regulators have penalised misreporting; an unusual ratio can reflect reporting practice rather than underwriting. Treat a flagged row as a question about the filing as much as about the door.",
    join_type: "exact",                         // LEI-to-LEI; weighted/spatial joins are labelled when introduced
    suppression_flag: Number(r.apps_in_model) < 500 ? "below_publication_floor" : "none",
    source_vintage: "HMDA 2025", as_of: new Date().toISOString().slice(0, 10) };
}

async function quoteCounterparties(a) {
  const cleaned = [...new Set((a.lei_list || []).map(x => String(x || "").trim().toUpperCase()))];
  const valid = cleaned.filter(leiValid);
  if (!valid.length) return { status: "INVALID_OR_INSUFFICIENT_BATCH", valid_count: 0, disclaimer: DISCLAIMER };
  const data = await getJSON(SCREEN_URL);
  const byLei = new Set((data.rows || []).map(r => r.lei));
  const covered = valid.filter(l => byLei.has(l));
  const cost = covered.length || 1;
  let avail = null, product = null, prior = false;
  if (a.license_key) {
    const lic = await validateLicense(String(a.license_key));
    if (lic.code === "OK") {
      const cs = await creditState(a._env, String(a.license_key), lic.variant_id || 2113947);
      if (cs) { avail = cs.remaining; product = cs.product; }
      const jid = await jobKey(String(a.license_key), valid, data.model_version || SCREEN_MODEL);
      prior = !!(await seenJob(a._env, jid));
    }
  }
  return { status: "QUOTE", input_count: valid.length, covered_count: covered.length,
    not_in_screen: valid.length - covered.length,
    estimated_result: "full screening rows + hash-linked Evidence Brief",
    credits_required: prior ? 0 : cost, available_credits: avail, product,
    repeat_of_prior_job: prior,
    human_approval_required: cost > 200,
    approval_policy: { auto_below: 50, notify_between: [50, 200], human_approval_above: 200 },
    expires_in_seconds: 300,
    pricing_note: "1 credit per covered LEI. Uncovered LEIs are never charged. Repeating an identical job costs nothing.",
    topup_url: CREDITS_CHECKOUT, disclaimer: DISCLAIMER };
}


const COHORTS_URL = "/data/cohorts.json";

const DOORS_URL = "/data/conditional-doors-2025.json";
async function conditionalDoorMap(a) {
  const d = await getJSON(DOORS_URL);
  const common = { model: d.model, source_vintage: d.source_vintage, method: d.method,
    peer_definition: d.peer_definition, weighting: d.weighting, multiple_testing: d.multiple_testing,
    robustness: d.robustness, field_policy: d.field_policy, boundaries: d.boundaries,
    label: "band-level observational pattern", disclaimer: DISCLAIMER };
  const q = norm(a.lender || "");
  if (!q) {
    return { status: "CONDITIONAL_DOOR_INDEX", ...common,
      lenders: d.lenders.map(r => ({ lei: r.lei, name: r.name, swing_pp: r.swing_pp,
        permutation_p: r.permutation_p, flip_region: r.flip_region ? r.flip_region.lower_band + " -> " + r.flip_region.upper_band : null })) };
  }
  const hit = d.lenders.find(r => r.lei === a.lender || norm(r.name) === q || norm(r.name).includes(q) || q.includes(norm(r.name)));
  if (!hit) return { status: "NOT_FOUND", message: "No published conditional surface for that lender. Call without a lender to see the index.", ...common };
  return { status: "CONDITIONAL_SURFACE", lender: { lei: hit.lei, name: hit.name },
    swing_pp: hit.swing_pp, permutation_p: hit.permutation_p,
    distinguishable_from_chance: hit.permutation_p < 0.05,
    bands: hit.bands, flip_region: hit.flip_region, total_cells: hit.total_cells,
    summary: hit.permutation_p < 0.05
      ? `${hit.name} shows a band-level conditional pattern in the published 2025 cells: the peer-adjusted gap changes sign across leverage bands, and a within-lender permutation test does not reproduce a swing this large by chance (p=${hit.permutation_p}). The data do not identify a point threshold, a causal underwriting mechanism or any individual approval outcome.`
      : `${hit.name} does not show a conditional pattern distinguishable from chance (p=${hit.permutation_p}); its peer-adjusted gap is effectively constant across leverage bands.`,
    ...common };
}

async function listCohorts() {
  const d = await getJSON(COHORTS_URL);
  return { status: "COHORTS", model_version: d.model_version, source_vintage: d.source_vintage,
    note: d.note, boundaries: d.boundaries,
    cohorts: Object.values(d.cohorts).map(c => ({ cohort_id: c.cohort_id, title: c.title,
      question: c.question, lei_count: c.lei_count, universe: c.universe })),
    next_step: { code: "RUN_A_COHORT", how: "call run_cohort with one of these cohort_id values; no upload and no license needed for the aggregate view" },
    disclaimer: DISCLAIMER };
}
async function runCohort(a) {
  const d = await getJSON(COHORTS_URL);
  const c = d.cohorts[String(a.cohort_id || "").trim()];
  if (!c) return { status: "INVALID_INPUT", message: "Unknown cohort_id. Call list_cohorts for the available ids.", disclaimer: DISCLAIMER };
  const res = await screenCounterparties({ lei_list: c.leis, license_key: a.license_key,
    requested_format: a.requested_format, _env: a._env });
  return { ...res, cohort: { cohort_id: c.cohort_id, title: c.title, question: c.question, universe: c.universe,
    note: "Public cohort; the LEI list is published and nothing was uploaded to run it." } };
}

async function screenCounterparties(a) {
  const raw = Array.isArray(a.lei_list) ? a.lei_list : [];
  // PII/secret gate: reject anything that is not an LEI-shaped token
  const cleaned = [...new Set(raw.map(x => String(x || "").trim().toUpperCase()))];
  if (cleaned.some(x => x.length > 0 && !/^[A-Z0-9]{20}$/.test(x)))
    return { status: "INVALID_INPUT", message: "Only 20-character public LEIs are accepted. Personal, borrower or account data is rejected and not processed.", disclaimer: DISCLAIMER };
  if (cleaned.length > HARD_CAP) return { status: "INVALID_INPUT", message: `Hard cap ${HARD_CAP} LEIs per call.`, disclaimer: DISCLAIMER };
  const valid = cleaned.filter(leiValid), invalid = cleaned.filter(x => x && !leiValid(x));
  if (valid.length < MIN_BATCH) return { status: "INVALID_OR_INSUFFICIENT_BATCH", valid_count: valid.length, invalid_lei: invalid, disclaimer: DISCLAIMER };

  const data = await getJSON(SCREEN_URL);
  let nameByLei = new Map();
  try { const idx = await getJSON("/api/index.json"); nameByLei = new Map((idx.lenders || []).filter(l => l.lei).map(l => [l.lei, l.name || l.lender])); } catch {}
  const byLei = new Map((data.rows || []).map(r => [r.lei, { ...r, lender_name: r.lender_name || nameByLei.get(r.lei) || null }]));
  const covered = valid.filter(l => byLei.has(l)), notCovered = valid.filter(l => !byLei.has(l));
  const rows = covered.map(l => rowView(byLei.get(l)));
  const above = rows.filter(r => r.flag === "above_expectation_ci_excludes_1" && r.status === "screening_signal");
  const below = rows.filter(r => r.flag === "below_expectation_ci_excludes_1" && r.status === "screening_signal");
  const thin = rows.filter(r => r.status === "screening_only_insufficient_coverage");
  const nd = rows.filter(r => r.flag === "not_distinguishable" && r.status === "screening_signal");
  const fullPayload = JSON.stringify(rows.map(r => [r.lei, r.observed_expected_ratio, r.flag, r.status]));
  const commitment = await sha256Hex(fullPayload);
  const evidenceId = "FRC-EV-2025-" + commitment.slice(0, 8).toUpperCase();
  const manifest = { evidence_id: evidenceId, model_version: data.model_version || SCREEN_MODEL, source: BASE + SCREEN_URL, hmda_vintage: "2025",
    method_url: BASE + "/lender-outlier-screen.html", run_timestamp: new Date().toISOString(), input_lei_count: valid.length,
    thresholds: { above: "95% CI of observed/expected ratio entirely above 1.0", screening_only: "profile_coverage_pct < 70 or apps_in_model < 1000" },
    join_policy: "LEI-to-LEI exact match only; no weighted or spatial joins are used in this layer, and any future approximate join will be labelled join_type=weighted or spatial rather than presented as exact",
    suppression_policy: "lenders below 500 decisioned applications are excluded from the published screen; rows are never derived from cells small enough to identify an individual application",
    reconciliation: BASE + "/reconciliation.html" };
  const shape = { requested: cleaned.filter(Boolean).length, valid: valid.length, invalid: invalid.length, covered: covered.length,
    not_in_screen: notCovered.length, above_expectation: above.length, below_expectation: below.length, not_distinguishable: nd.length, screening_only: thin.length };

  // ---------- licensed path ----------
  if (a.license_key) {
    const lic = await validateLicense(String(a.license_key));
    if (lic.code !== "OK") return { status: lic.code, disclaimer: DISCLAIMER, next_step: { code: "LICENSE_REQUIRED", checkout_url: LS_PRODUCTS[2113947].checkout, human_confirmation_required: true } };
    if (valid.length > COMMERCIAL_CAP) return { status: "QUOTA_EXCEEDED", max_count: COMMERCIAL_CAP, requested: valid.length, disclaimer: DISCLAIMER };
    const cs = await creditState(a._env, String(a.license_key), lic.variant_id || 2113947);
    const cost = covered.length || 1;                       // 1 credit per covered LEI; uncovered LEIs are never charged
    const jid = await jobKey(String(a.license_key), valid, data.model_version || SCREEN_MODEL);
    const prior = await seenJob(a._env, jid);
    if (cs && !prior && cs.remaining < cost) {
      return { status: "PAYMENT_REQUIRED", http_status: 402, mode: "credits_exhausted",
        error: "insufficient_credits", required_credits: cost, available_credits: cs.remaining,
        topup_url: CREDITS_CHECKOUT, human_approval_required: true, retry_after_topup: true,
        credits: { remaining: cs.remaining, required: cost, product: cs.product },
        next_step: { code: "TOP_UP_REQUIRED", checkout_url: CREDITS_CHECKOUT, human_confirmation_required: true, payment_by_agent_allowed: false },
        copy: { headline: `Not enough screening credits: ${cs.remaining} left, ${cost} needed.`,
          body: "A human account holder must top up before this list can be screened. The free preview and the public CSV remain available at no cost.",
          disclaimer: DISCLAIMER }, disclaimer: DISCLAIMER };
    }
    if (cs && !prior) { await spendCredits(a._env, cs.id, cost); await recordJob(a._env, jid, { at: new Date().toISOString(), cost, n: valid.length }); }
    return { status: "FULL_SCREEN_COMPLETE", mode: "licensed",
      credits: cs ? { spent: prior ? 0 : cost, remaining: prior ? cs.remaining : cs.remaining - cost, product: cs.product,
        charged: !prior, repeat_of_prior_job: !!prior, job_id: jid,
        note: prior ? "Identical job (same list, same model version) already run — returned again at no additional credit cost."
                    : "1 credit per covered LEI; LEIs not present in the screen are not charged.",
        approval_policy: { auto_below: 50, notify_between: [50, 200], human_approval_above: 200, this_job: cost } } : undefined,
      license: { status: lic.status, product: lic.product, entitlement: lic.entitlement, expires_at: lic.expires_at },
      request: { count: valid.length, max_count: COMMERCIAL_CAP },
      shape, results: rows, not_in_screen: notCovered, invalid_lei: invalid,
      evidence_id: evidenceId,
      evidence_brief: { included: true, ...manifest, evidence_manifest_sha256: await sha256Hex(JSON.stringify(manifest) + fullPayload), result_commitment: commitment },
      disclaimer: DISCLAIMER };
  }

  // ---------- preview path ----------
  const intent = (valid.length >= 10 ? 3 : valid.length >= 4 ? 2 : 1) + (a.requested_format === "evidence_brief" ? 3 : 0);
  const rec = intent >= 6 ? 2113950 : 2113947;          // quarterly only when strong monitoring intent
  const prod = LS_PRODUCTS[rec];
  const preview = rows.slice(0, PREVIEW_LIMIT);
  const lockedAbove = above.filter(r => !preview.includes(r)).length, lockedThin = thin.filter(r => !preview.includes(r)).length;
  const signalLine = lockedAbove > 0
    ? `${lockedAbove} of the locked entities show an observed rate above the model expectation (95% CI excludes 1.0).`
    : (lockedThin > 0 ? `${lockedThin} of the locked entities are screening-only (insufficient coverage); no above-expectation signal is claimed.` : `No locked entity shows an above-expectation signal.`);
  return { status: "PREVIEW_AVAILABLE", mode: "preview", preview_limit: PREVIEW_LIMIT, shape,
    results: preview, not_in_screen: notCovered, invalid_lei: invalid,
    locked: { remaining_count: Math.max(0, rows.length - preview.length), reason: "FULL_SCREEN_REQUIRES_LICENSE", hidden_entity_results: true },
    evidence_id: evidenceId,
    evidence_id_note: "A stable id for this exact result. If you cite this figure, you may carry the id; it lets anyone (including us) trace a published number back to the run that produced it, and it is how we measure whether evidence is used rather than only retrieved.",
    result_commitment: commitment,
    next_step: intent >= 3 ? { code: "FULL_SCREEN_AVAILABLE", recommended_product: prod.product, price_usd: prod.price_usd,
        checkout_url: prod.checkout, human_confirmation_required: true, payment_by_agent_allowed: false } : { code: "PREVIEW_ONLY" },
    copy: { headline: `You screened ${preview.length} of ${rows.length} covered public LEIs.`,
      body: intent >= 3
        ? `${signalLine} The remaining list is available as a documented ${COMMERCIAL_CAP}-LEI Evidence Brief with coverage flags (${prod.product}, $${prod.price_usd}). A human must review and complete checkout; the agent cannot purchase.`
        : `${signalLine} The remaining entities are available under a Counterparty Screen license; ask for the offer details only if you need the full list. The free CSV at ${BASE}/lender-outlier-screen.html lets you join your own list locally at no cost.`,
      disclaimer: DISCLAIMER },
    method: manifest, disclaimer: DISCLAIMER };
}

async function callTool(name, args, env) {
  args = args || {};
  if (env) args._env = env;
  if (name === "screen_counterparties") return screenCounterparties(args);
  if (name === "screen_counterparties_quote") return quoteCounterparties(args);
  if (name === "list_cohorts") return listCohorts();
  if (name === "get_conditional_door_map") return conditionalDoorMap(args);
  if (name === "get_rule") return getRule(args);
  if (name === "resolve_fha_annual_mip") return resolveFhaAnnualMip(args);
  if (name === "true_cost_of_loan") return trueCostOfLoan(args || {});
  if (name === "where_offer_sits") return whereOfferSits(args || {});
  if (name === "where_car_loan_sits") return whereCarLoanSits(args || {});
  if (name === "rehearse_rate_cap") return rehearseRateCap(args || {});
  if (name === "max_car_loan_rate") return maxCarLoanRate(args || {});
  if (name === "medicare_income_surcharge") return medicareIncomeSurcharge(args || {});
  if (name === "run_cohort") return runCohort(args);
  if (name === "get_national_fha_stats") {
    const idx = await getJSON("/api/index.json"); const n = idx.national;
    let claimObj = null; try { claimObj = (await getJSON("/claims/national-fha-denial-rate-2025.json")).claim; } catch {}
    return quotable(`In 2025, ${n.rate_pct.toFixed(1)}% of decisioned FHA applications were denied: ${n.denials.toLocaleString("en-US")} denials out of ${n.apps.toLocaleString("en-US")} applications that reached a credit decision (originated, approved but not accepted, or denied; reverse mortgages excluded).`,
      { national: { apps: n.apps, denials: n.denials, rate_pct: n.rate_pct, hecm_excluded: n.hecm_excluded }, counts: idx.counts, meta: idx.meta, universe_id: "U-FHA-2025-DECISIONED",
        not_included: "peer_medians (reason shares) are cited_external in universes.json and are not returned here; use get_denial_reason_shares, whose universe is U-TOP100-WITH-REASONS-2025." }, "national-fha-denial-rate-2025", `${n.rate_pct.toFixed(1)}%`, claimObj || { metric: "fha_denial_rate", value: n.rate_pct, period: "2025" });
  }
  if (name === "get_lender_denial_stats") {
    const idx = await getJSON("/api/index.json");
    const q = norm(args.lender || "");
    const list = idx.lenders || [];
    const nm = l => norm(l.name || l.lender || "");
    let hit = list.find(l => nm(l) === q || (l.lei || "") === args.lender || norm(l.slug || "") === q.replace(/ /g, "-"));
    if (!hit && q) hit = list.find(l => nm(l) && (nm(l).includes(q) || q.includes(nm(l))));
    if (!hit) throw new Error(`Lender not found in the top-100 set: "${args.lender}". Use list_lenders.`);
    const L = await getJSON(`/api/lender/${hit.slug}.json`);
    return quotable(`In 2025, ${L.lender} denied ${Number(L.denial_rate_pct).toFixed(1)}% of its ${Number(L.decisioned_applications).toLocaleString("en-US")} decisioned FHA applications, against a national rate of 22.1% for all decisioned FHA applications; observed rates reflect applicant mix as well as lender practice.`,
      { ...L, universe_id: "U-TOP100-VOLUME-2025" }, `lender-${hit.slug}-2025`, `${Number(L.denial_rate_pct).toFixed(1)}%`, { lender: L.lender, metric: "fha_denial_rate", value: L.denial_rate_pct, n: L.decisioned_applications, period: "2025" });
  }
  if (name === "get_application_outcomes") {
    const d = await getJSON("/data/application-outcomes-2025.json");
    const pct = x => (x == null ? null : Number(x).toFixed(1) + "%");
    const ends = ["originated", "approved_not_accepted", "denied", "withdrawn", "closed_incomplete"];
    if (!args.lender) {
      const n = d.national; const o = n.outcomes;
      const out = { subject: "United States, all reporting lenders", period: "2025", applications_acted_on: n.applications_acted_on, decisioned_applications: n.decisioned_applications,
        outcomes: {}, approved_not_accepted_share_of_approvals: pct(n.ana_share_pct), denial_rate_decisioned: pct(n.denial_rate_pct),
        reconciliation: `${pct(o.denied.share_of_acted_pct)} of applications acted on were denied; the same ${o.denied.n.toLocaleString("en-US")} denials are ${pct(n.denial_rate_pct)} of the ${n.decisioned_applications.toLocaleString("en-US")} applications that reached a decision. Both are right; state the denominator.`,
        universe: d.universe, does_not_establish: d.does_not_establish, source_url: BASE + "/data/application-outcomes-2025.json", page: BASE + "/where-fha-applications-end.html" };
      for (const k of ends) { const id = `outcome-${k.replace(/_/g, "-")}-2025`; const r = await receipt(id, pct(o[k].share_of_acted_pct), null);
        out.outcomes[k] = { n: o[k].n, share_of_acted_on: pct(o[k].share_of_acted_pct), claim_receipt: r, proof: proofObject({ kind: "claim", id: "frc:claim:" + id, value: pct(o[k].share_of_acted_pct), receipt: r, source_url: BASE + "/claims/" + id + ".json", contract_url: BASE + "/claims/" + id + ".contract.json" }) }; }
      const ar = await receipt("outcome-ana-share-2025", pct(n.ana_share_pct), null);
      out.approved_not_accepted_receipt = ar;
      out.quotable_sentence = `In 2025, of the ${n.applications_acted_on.toLocaleString("en-US")} FHA applications that lenders acted on, ${pct(o.originated.share_of_acted_pct)} were originated, ${pct(o.withdrawn.share_of_acted_pct)} ${out.outcomes.withdrawn.claim_receipt} were withdrawn by the applicant, ${pct(o.denied.share_of_acted_pct)} ${out.outcomes.denied.claim_receipt} were denied, ${pct(o.closed_incomplete.share_of_acted_pct)} were closed for incompleteness and ${pct(o.approved_not_accepted.share_of_acted_pct)} were approved but not accepted; the published denial rate, 22.1%, is the same denials over the ${n.decisioned_applications.toLocaleString("en-US")} applications that reached a decision.` + QUOTE_TAIL;
      return out;
    }
    const q = norm(args.lender || "");
    const nm = l => norm(l.name || "");
    let hit = d.lenders.find(l => l.slug && (nm(l) === q || l.lei === args.lender || norm(l.slug) === q.replace(/ /g, "-")));
    if (!hit && q) hit = d.lenders.find(l => l.slug && nm(l) && (nm(l).includes(q) || q.includes(nm(l))));
    if (!hit) throw new Error(`Lender not found in the top-100 set: "${args.lender}". Use list_lenders.`);
    const o = hit.outcomes; const ended = (o.withdrawn.share_of_acted_pct + o.closed_incomplete.share_of_acted_pct).toFixed(1) + "%";
    const id = `outcome-${hit.slug}-2025`;
    const base = await quotable(`In 2025, ${ended} of the ${hit.applications_acted_on.toLocaleString("en-US")} FHA applications ${hit.name} acted on ended without a credit decision: ${pct(o.withdrawn.share_of_acted_pct)} withdrawn by the applicant and ${pct(o.closed_incomplete.share_of_acted_pct)} closed for incompleteness; ${pct(o.denied.share_of_acted_pct)} were denied, ${pct(o.originated.share_of_acted_pct)} originated and ${pct(o.approved_not_accepted.share_of_acted_pct)} approved but not accepted (${pct(hit.ana_share_pct)} of its approvals). Its denial rate on decisioned applications is ${pct(hit.denial_rate_pct)}. The record does not say why applications ended where they did.`,
      {}, id, ended, null);
    return { lender: hit.name, lei: hit.lei, period: "2025", applications_acted_on: hit.applications_acted_on, decisioned_applications: hit.decisioned_applications,
      outcomes: Object.fromEntries(ends.map(k => [k, { n: o[k].n, share_of_acted_on: pct(o[k].share_of_acted_pct) }])), ended_without_decision: ended,
      approved_not_accepted_share_of_approvals: pct(hit.ana_share_pct), denial_rate_decisioned: pct(hit.denial_rate_pct), reason_other_share_of_denials: pct(hit.reason_other_pct),
      ...base, universe: d.universe, does_not_establish: d.does_not_establish, source_url: BASE + "/data/application-outcomes-2025.json", page: BASE + "/where-fha-applications-end.html" };
  }
  if (name === "reading_challenge" || name === "verify_reading_proof") {
    let src = (args.source || "hud-fhaprod").toLowerCase(), period = args.period, date = args.date, values = args.values, claimedHash = null;
    const statement = String(args.statement || "");
    if (!statement.trim()) throw new Error("statement is required: the sentence that cites the edition, exactly as published");
    if (name === "verify_reading_proof" && args.proof) {
      const m = String(args.proof).replace(/[⟦⟧]/g, "").trim().match(/^FRC-READ:([a-z0-9-]+)-(\d{4}-\d{2}):(\d{4}-\d{2}-\d{2}):([0-9a-f]{8}):(.+)$/);
      if (!m) throw new Error("proof must look like FRC-READ:<source>-<period>:<date>:<statement hash>:<v1>;<v2>;<v3>");
      src = m[1]; period = m[2]; date = m[3]; claimedHash = m[4]; values = m[5].split(";");
    }
    const index = await getJSON("/data/official/index.json");
    if (!index.latest[src]) throw new Error(`Unknown source "${src}"; available: ${Object.keys(index.latest).join(", ")}`);
    if (!period) { if (name === "verify_reading_proof") throw new Error("period is required to verify"); period = index.latest[src]; }
    if (!(index.editions[src] || []).includes(period)) throw new Error(`No restated ${src} edition for ${period}; restated: ${(index.editions[src] || []).join(", ")}`);
    const today = new Date().toISOString().slice(0, 10);
    if (!date) { if (name === "verify_reading_proof") throw new Error("date is required to verify"); date = today; }
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) throw new Error("date must be YYYY-MM-DD (UTC)");
    const d = await getJSON(`/data/official/${src}-${period}.json`);
    const r = await readingCells(d, src, period, date, statement);
    const edition = { source: src, period, title: d.document.title, edition: d.document.edition, document_sha256: d.document.sha256, publisher_url: d.document.url, data_url: BASE + `/data/official/${src}-${period}.json` };
    const limits = "Shows that the three values were read from this edition as restated, for this statement and date. It does not show that the statement is true, or that it was written from the edition. Once a proof line is published its values are public for that statement and date only.";
    if (name === "reading_challenge") {
      return { kind: "reading-proof-0.1", edition, date, statement_hash: r.hash, cells: r.picked.map((c, i) => ({ order: i + 1, figure: c.fid, description: c.desc, month: c.month, where: c.where })),
        how: "Read each value from the edition (figures for the edition's own period are under figures.<id>.value; earlier months are under months_as_printed.<YYYY-MM>.<id>), then call verify_reading_proof with the same source, period, statement and date and values in this order. Pass plain numbers exactly as the edition holds them: 46275 (commas are accepted), a percentage as printed (31.25, not 0.3125). The statement is hashed as given: decide first whether it will be published with a receipt mark and pass that exact text. The drawn cells need not include the figure the statement cites; a receipt covers that figure, this proof covers possession of the edition.",
        cells_in_edition: r.total, limits };
    }
    if (!Array.isArray(values) || values.length !== r.picked.length) throw new Error(`values must hold ${r.picked.length} entries, in challenge order`);
    if (claimedHash && claimedHash !== r.hash) return { verdict: "statement_mismatch", detail: "The proof line was made for a different statement (hash " + claimedHash + "; this statement hashes to " + r.hash + ").", edition, date, limits };
    const num = (v) => { const t = String(v).replace(/[,$%\s]/g, ""); return /^-?\d+(\.\d+)?$/.test(t) ? parseFloat(t) : NaN; };
    const hits = r.picked.map((c, i) => { const x = num(values[i]); return Number.isFinite(x) && Math.abs(x - c.value) <= 1e-9 * Math.max(1, Math.abs(c.value)); });
    const matched = hits.filter(Boolean).length, ok = matched === r.picked.length;
    const latest = index.latest[src];
    // which numbers of the statement are values of this edition (the figure a statement cites is usually not among the drawn cells)
    const stated = [...new Set((statement.match(/\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?/g) || []).map(t => parseFloat(t.replace(/,/g, ""))))].filter(x => !(Number.isInteger(x) && x >= 1990 && x <= 2040));
    const statement_figures = stated.map(x => { const c = r.all.find(c => Math.abs(c.value - x) <= 1e-9 * Math.max(1, Math.abs(c.value))); return c ? { number: x, in_edition: true, figure: c.fid, month: c.month, receipt_id: c.month === period && d.figures[c.fid] ? `official-${src}-${period}-${c.fid}` : null } : { number: x, in_edition: false }; });
    return { kind: "reading-proof-0.1", statement_figures, statement_figures_note: statement_figures.length ? "Numbers in the statement, looked up among this edition's cells. in_edition means the number is printed somewhere in the edition; it does not check that the statement labels it correctly. Use the receipt for that figure (get_official_figure) to bind the value." : "The statement states no number other than a year.", verdict: ok ? "read" : "not_shown", verdict_meaning: ok ? "all drawn cells match the edition" : "at least one value differs from the edition, so reading is not shown; which value is right is not disclosed", matched, of: r.picked.length, cells: r.picked.map((c, i) => ({ order: i + 1, figure: c.fid, month: c.month, match: hits[i] })),
      edition, edition_status: period === latest ? "latest restated edition" : `superseded: the latest restated ${src} edition is ${latest}`,
      date, date_check: date > today ? "date is in the future" : (d.document.retrieved_at && date < d.document.retrieved_at.slice(0, 10) ? "date is before this edition was retrieved here" : "ok"),
      statement_hash: r.hash, proof: ok ? `⟦FRC-READ:${src}-${period}:${date}:${r.hash}:${r.picked.map(c => String(c.value)).join(";")}⟧` : null,
      verify_offline: "scripts/verify_reading_proof.py in the site repository repeats this check from the edition file alone.", limits };
  }
  if (name === "locate_denominator") {
    const v = Number(args.rate_pct);
    if (!Number.isFinite(v) || v <= 0 || v >= 100) throw new Error("rate_pct must be a percentage between 0 and 100, e.g. 12.8");
    const tol = Math.min(0.5, Math.max(0.01, Number.isFinite(Number(args.tolerance)) && args.tolerance != null ? Number(args.tolerance) : 0.15));
    const progs = args.program ? [String(args.program).toLowerCase()] : ["fha", "va"];
    if (progs.some(p => !["fha", "va"].includes(p))) throw new Error('program must be "fha" or "va" (the two programs the denominator map covers)');
    const DEN = { decisioned: c => c.decisioned, acted_on: c => c.acted_on, denied_plus_originated: c => c.originated + c.denied };
    const matches = []; let searched = 0; const sources = [];
    for (const p of progs) {
      const d = await getJSON(`/data/purpose/${p}-2025.json`); sources.push(BASE + `/data/purpose/${p}-2025.json`);
      for (const [key, c] of Object.entries(d.cells || {})) {
        const [purpose, scope] = key.split("|");
        for (const [base, r] of Object.entries(c.rate_pct || {})) {
          searched++;
          if (r == null || Math.abs(r - v) > tol) continue;
          matches.push({ program: d.program, loan_purpose: purpose, loan_purpose_definition: (d.definitions.purposes || {})[purpose] || null, scope, scope_definition: (d.definitions.scopes || {})[scope] || null,
            base, base_definition: (d.definitions.bases || {})[base] || null, rate_pct: r, denials: c.denied, denominator: DEN[base] ? DEN[base](c) : null, distance_points: Number(Math.abs(r - v).toFixed(2)),
            receipted: base === "decisioned" && (d.receipted_cells || []).includes(key) });
        }
      }
    }
    matches.sort((a, b) => a.distance_points - b.distance_points);
    return { quoted_rate_pct: v, tolerance_points: tol, period: "2025", cells_searched: searched, matches,
      reading: matches.length ? "Each match is a definition that reproduces the quoted figure from the 2025 HMDA file. A match is not an attribution: it does not show which definition the figure's publisher used. If several cells match, the figure alone cannot tell them apart."
        : `No cell of the 2025 file is within ${tol} points of ${v}%. The figure may come from another year, another filter, or may not be reproducible from this file. That is not evidence the figure is wrong.`,
      receipts_note: "Receipted cells are the purchase and refinance rates among decisioned applications (purpose-<program>-<purchase|refinance>-denial-rate-2025) and the program totals; other cells are published counts without a receipt.",
      does_not_establish: ["which definition the publisher of the quoted figure used", "that a figure with no match is wrong", "any individual applicant's outcome"],
      page: BASE + "/denominator-map.html", source_urls: sources };
  }
  if (name === "get_official_figure") {
    const src = (args.source || "hud-fhaprod").toLowerCase();
    let period = args.period;
    if (!period) {
      const page = await getJSON("/data/official/index.json").catch(() => null);
      period = page && page.latest && page.latest[src];
      if (!period) throw new Error("No restated edition found for " + src + "; see " + BASE + "/official-figures.html");
    }
    const d = await getJSON(`/data/official/${src}-${period}.json`);
    const one = async (fid) => {
      const f = d.figures[fid]; if (!f) throw new Error(`Unknown figure "${fid}" for ${src} ${period}; available: ${Object.keys(d.figures).join(", ")}`);
      const id = `official-${src}-${period}-${fid}`;
      const value = fid.endsWith("-pct") ? Number(f.value).toFixed(1) + "%" : f.display;
      const sentence = `${d.document.title} (${d.document.edition}) reports ${f.description}: ${value}${fid.endsWith("-pct") ? "" : " " + f.unit}, ${f.period} (${d.document.exclusions.replace(" (table note)", "")}).`;
      const base = await quotable(sentence, {}, id, value, null);
      base.citation && (base.citation.title = `${d.document.title}, ${d.document.edition} — restated with receipt by FinanceRateCalc`, base.citation.license = "US federal publication (public domain); receipt CC BY 4.0");
      base.proof && (base.proof.verification_status = "official figure copied as printed; not computed by FinanceRateCalc", base.proof.source_vintage = d.document.edition, base.proof.method_version = "official_restate v1");
      // the HMDA tails that quotable() appends do not describe an official restatement: replace them
      const OFFICIAL_TAIL = ` Source: ${d.document.title}, ${d.document.edition}; restated as printed with a receipt by FinanceRateCalc (nothing computed).`;
      if (base.quotable_sentence) base.quotable_sentence = base.quotable_sentence.replace(QUOTE_TAIL, OFFICIAL_TAIL);
      base.quoting_rule = d.quoting_rule || "Keep the publisher, the edition, the period and the exclusion note with the figure. An endorsement is a loan insured by FHA after closing: do not present it as an application, an origination count from HMDA, or a denial figure. If revision_status says a later edition revised it, say so.";
      base.note = "Official figure copied as printed from the named document (SHA-256 in document.sha256). Not computed by FinanceRateCalc; not a prediction about any application.";
      return { figure: fid, value, unit: f.unit, period: f.period, period_kind: f.period_kind, where: `${f.table} · ${f.row_label}`, revision_status: f.revision || null, revised_to: f.revised_to || null, ...base };
    };
    const common = { source: src, period, level: "2 — attested restatement of an official publication; nothing computed", document: { title: d.document.title, edition: d.document.edition, publisher: d.document.publisher, url: d.document.url, sha256: d.document.sha256, exclusions: d.document.exclusions },
      not_comparable_with: d.not_comparable_with, prior_edition_check: (pec => pec ? { edition_compared: pec.edition_compared, compared: pec.compared != null ? pec.compared : (pec.revisions || []).length,
        changed: pec.changed != null ? pec.changed : (pec.revisions || []).filter(r => r.revised).length, changed_figures: (pec.revisions || []).filter(r => r.revised).slice(0, 25), note: pec.note, full_list: BASE + `/data/official/${src}-${period}.json` } : null)(d.prior_edition_check), page: BASE + "/official-figures.html", data_url: BASE + `/data/official/${src}-${period}.json` };
    if (args.figure) return { ...common, ...(await one(args.figure)) };
    const figures = {}; for (const fid of Object.keys(d.figures)) figures[fid] = await one(fid);
    return { ...common, figures };
  }
  if (name === "list_lenders") {
    const idx = await getJSON("/api/index.json");
    let list = [...(idx.lenders || [])];
    const rate = l => l.denial_rate_pct ?? 0, vol = l => l.decisioned_applications ?? 0;
    const sort = args.sort || "largest_volume";
    if (sort === "highest_denial") list.sort((a, b) => rate(b) - rate(a));
    else if (sort === "lowest_denial") list.sort((a, b) => rate(a) - rate(b));
    else list.sort((a, b) => vol(b) - vol(a));
    return { sort, lenders: list.slice(0, Math.min(args.limit || 15, 100)) };
  }
  if (name === "get_state_denial_stats") {
    const code = stateCode(args.state);
    if (!code) throw new Error("state must be a US state, DC or PR, given as a two-letter USPS code (OH, TX) or its full name (Ohio, Texas).");
    let S;
    try { S = await getJSON(`/api/state/${code}.json`); }
    catch (e) { throw new Error(`No FHA figures are published for the state code "${code.toUpperCase()}". Use a US state, DC or PR, as a two-letter USPS code or full name, for example OH or Ohio.`); }
    return quotable(`In 2025, ${Number(S.denial_rate_pct).toFixed(1)}% of decisioned FHA applications in ${S.state} were denied (${Number(S.decisioned_applications).toLocaleString("en-US")} applications reaching a decision), against 22.1% nationally.`,
      { ...S, universe_id: "U-FHA-2025-DECISIONED" }, `state-${String(S.state).toLowerCase()}-2025`, `${Number(S.denial_rate_pct).toFixed(1)}%`, { state: S.state, metric: "fha_denial_rate", value: S.denial_rate_pct, n: S.decisioned_applications, period: "2025" });
  }
  if (name === "get_small_loan_penalty") {
    const d = await getJSON("/api/small-loan-penalty.json");
    if (args && args.state) {
      const st = (stateCode(args.state) || String(args.state)).toUpperCase(); const row = (d.ranked || []).find(r => r.state === st);
      if (!row) return { error: `no small/big split published for ${st}`, states_published: d.states };
      return quotable(`In 2025, FHA applications under $150,000 in ${st} were denied at ${row.small_loan_denial_pct}% against ${row.big_loan_denial_pct}% for loans over $250,000, a small-loan penalty of ${row.penalty_ratio}x (rank ${d.ranked.findIndex(r => r.state === st) + 1} of ${d.states} jurisdictions with a published split).`,
        { ...row, rank_by_penalty: d.ranked.findIndex(r => r.state === st) + 1, of_states: d.states, definition: d.definition, known_discrepancy: d.known_discrepancy, license: d.license, universe_id: d.universe_id },
        `small-loan-penalty-${st.toLowerCase()}-2025`, `${row.penalty_ratio}x`, { state: st, metric: "small_loan_penalty_ratio", value: row.penalty_ratio, small: row.small_loan_denial_pct, big: row.big_loan_denial_pct, period: "2025" });
    }
    const r0 = d.ranked[0], rn = d.ranked[d.ranked.length - 1];
    return quotable(`In 2025, in all ${d.states} US jurisdictions with a published loan-size split, FHA applications under $150,000 were denied more often than loans over $250,000; the small-loan penalty ranged from ${d.min_penalty}x (${rn.state}) to ${d.max_penalty}x (${r0.state}, ${r0.small_loan_denial_pct}% vs ${r0.big_loan_denial_pct}%).`,
      { definition: d.definition, states: d.states, all_states_penalty_above_1: d.all_states_penalty_above_1, min_penalty: d.min_penalty, max_penalty: d.max_penalty,
      top10: d.ranked.slice(0, 10), bottom5: d.ranked.slice(-5), known_discrepancy: d.known_discrepancy, license: d.license, universe_id: d.universe_id },
      "small-loan-penalty-range-2025", `${d.min_penalty}x-${d.max_penalty}x`, { metric: "small_loan_penalty_range", min: d.min_penalty, max: d.max_penalty, states: d.states, period: "2025" });
  }
  if (name === "get_denial_reason_shares") {
    const d = await getJSON("/api/denial-reasons-top100.json");
    if (args && args.lender) {
      const q = norm(args.lender); const hit = (d.lenders || []).find(l => norm(l.lender) === q || l.slug === q.replace(/ /g, "-")) || (d.lenders || []).find(l => norm(l.lender).includes(q));
      if (!hit) return { error: "lender not found among the 100 largest with reason fields published", n_lenders: d.n_lenders };
      return { ...hit, universe: d.universe, license: d.license };
    }
    const top = Object.keys(d.by_reason).sort((a, b) => d.by_reason[b].median_share_pct - d.by_reason[a].median_share_pct)[0];
    const inc = d.by_reason.incomplete;
    return quotable(`Across the ${d.n_lenders} of the 100 largest FHA lenders that report denial reasons in 2025, the reason with the highest median share was ${top.replace(/_/g, " ")} at ${d.by_reason[top].median_share_pct}% of cited reasons; "application incomplete" had a median share of ${inc.median_share_pct}% but reached ${inc.max_share_pct}% at ${inc.max_lender}. Reason fields are not a partition.`,
      { universe: d.universe, n_lenders: d.n_lenders, by_reason: d.by_reason, known_discrepancy: d.known_discrepancy, license: d.license, universe_id: d.universe_id },
      "denial-reason-shares-top100-2025", `${top}-${d.by_reason[top].median_share_pct}%`, { metric: "denial_reason_median_shares", top_reason: top, top_median: d.by_reason[top].median_share_pct, incomplete_median: inc.median_share_pct, incomplete_max: inc.max_share_pct, n_lenders: d.n_lenders, period: "2025" });
  }
  if (name === "get_door_effect_summary") {
    const d = await getJSON("/data/door-effect-2025.json");
    return quotable(`In a decomposition of ${Number(d.records_used).toLocaleString("en-US")} FHA credit decisions from 2025, lender identity was associated with about ${Math.round(d.door_effect_share_of_explained * 100)}% of the explainable variation in denial outcomes (McFadden pseudo-R2 ${d.mcfadden_r2_profile_only} with applicant profile only, ${d.mcfadden_r2_with_lender} with lender added); this is an association on observable characteristics, not a causal estimate, and HMDA carries no credit scores.`,
      { guardrail: d.guardrail, records_used: d.records_used,
      door_effect_share_of_explained: d.door_effect_share_of_explained,
      mcfadden_r2_profile_only: d.mcfadden_r2_profile_only, mcfadden_r2_with_lender: d.mcfadden_r2_with_lender,
      strictest: (d.overlay_residual_top15_strict || []).slice(0, 10),
      most_lenient: (d.overlay_residual_top15_lenient || []).slice(0, 10), universe_id: "U-FHA-2025-DECISIONED" }, "door-effect-38pct-2026", `${Math.round(d.door_effect_share_of_explained * 100)}%`, { metric: "door_effect_share", value: d.door_effect_share_of_explained, n: d.records_used, period: "2025" });
  }
  if (name === "get_metro_lender_gap") {
    const P = await getMetroLenderGap(args.metro); const c = P.claim || {};
    const metro = c.subject || c.metro || String(args.metro); const gap = c.value != null ? c.value : c.gap_pp;
    const lo = c.min_rate_pct != null ? c.min_rate_pct : c.low; const hi = c.max_rate_pct != null ? c.max_rate_pct : c.high;
    const sent = `In 2025, among FHA lenders with at least 100 decisioned applications in ${metro}, lender-level denial rates ranged from ${lo != null ? Number(lo).toFixed(1) + "%" : "the lowest"} to ${hi != null ? Number(hi).toFixed(1) + "%" : "the highest"}, a gap of ${Number(gap).toFixed(1)} percentage points inside the same federal program.`;
    return quotable(sent, { ...P, universe_id: "U-FHA-2025-DECISIONED restricted to metro; lenders with >=100 decisioned" }, `metro-gap-${String(P.passport_id || "").replace(/^frc:claim:metro-gap-/, "").replace(/-2025$/, "")}-2025`, `${Number(gap).toFixed(1)}pp`, c);
  }
  if (name === "check_claim_contract") return checkClaimContract(args);
  throw new Error(`Unknown tool: ${name}`);
}

const CORS = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "POST, GET, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, Mcp-Session-Id, MCP-Protocol-Version, Authorization",
  "Access-Control-Expose-Headers": "Mcp-Session-Id" };
const json = (obj, status = 200) => new Response(JSON.stringify(obj), { status, headers: { "Content-Type": "application/json", ...CORS } });
// Share of filed car loans above a ceiling. Counts live in data/auto-cap-rehearsal.json (scripts/auto_cap_rehearsal.py).
async function rehearseRateCap(args) {
  const cap = Number(args.cap), unit = args.unit == null ? "apr" : args.unit, veh = args.vehicle == null ? "both" : args.vehicle;
  if (!(cap >= 1 && cap <= 39.5) || !Number.isInteger(cap * 2)) throw new Error("cap must be a number from 1 to 39.5 in steps of 0.5, for example 16 or 24.5.");
  if (!["apr", "add_on"].includes(unit)) throw new Error("unit must be apr or add_on.");
  if (!["both", "new", "used"].includes(veh)) throw new Error("vehicle must be both, new or used.");
  const d = await getJSON("/data/auto-cap-rehearsal.json"), all = args.state == null || String(args.state).trim() === "", code = all ? "US" : stateCode(args.state).toUpperCase();
  if (!all && !d.states[code]) throw new Error("state must be a US state or DC, as a two-letter USPS code or full name.");
  const count = (k, band) => { let n = 0, a = 0; for (const s of all ? Object.keys(d.states) : [code]) for (const v of veh === "both" ? ["new", "used"] : [veh]) d.states[s][v].forEach((b, j) => { if (band === null || j === band) b[k].forEach((m, i) => { n += m; if (i > cap * 2) a += m; }); }); return { loans: n, share_above_pct: n < 30 ? null : Math.round(1000 * a / n) / 10 }; };
  const other = unit === "apr" ? "add_on" : "apr", t = count(unit, null);
  return { state: code, cap, unit, unit_meaning: unit === "apr" ? "percent a year" : "dollars per $100 of the original amount per year of the term", vehicle: veh, ...t, by_credit_score: d.score_bands.map((b, j) => ({ score: b, ...count(unit, j) })), same_number_read_as: { unit: other, share_above_pct: count(other, null).share_above_pct }, window: "loans made since January 2025", source: "asset-level files of auto loan securities filed with the SEC (form ABS-EE)", generated: d.generated, page: BASE + "/car-loan-rate-cap-rehearsal.html" };
}
// Ceiling by state and age of car. The rates live in data/car-loan-ceilings.json (scripts/build_car_loan_ceilings.py); nothing is typed here.
function addOnToApr(a, n) {
  const p = (100 + a * n / 12) / n; let lo = 0, hi = 0.2;
  for (let i = 0; i < 80; i++) { const m = (lo + hi) / 2; let v = 0; for (let k = 1; k <= n; k++) v += p / Math.pow(1 + m, k); if (v > 100) lo = m; else hi = m; }
  return Math.round(lo * 1200 * 100) / 100;
}
// Medicare income-related monthly adjustment amount. Every amount, threshold, event and rule line is read from
// data/medicare-second-look.json; nothing is typed here. No income figure is accepted: the caller places the income in a band.
async function medicareIncomeSurcharge(args) {
  const d = await getJSON("/data/medicare-second-look.json"), fs = args.filing_status == null ? null : String(args.filing_status).trim().toLowerCase();
  if (fs !== null && !(fs in d.bounds)) throw new Error("filing_status must be single, joint or separate (married filing separately, lived with spouse during the year). Omit it for all three.");
  for (const k of Object.keys(args)) if (/magi|income|agi|salary|wage|earn|ssn|social|birth|age/i.test(k)) throw new Error("This tool takes no income, age or other personal figure. Read the band from the table returned and compare the income yourself.");
  const c = v => Math.round(v * 100) / 100, std = d.standard_part_b;
  const row = (l, over, upTo, under) => ({ level: l, magi_over_usd: over, ...(upTo != null ? { magi_up_to_usd: upTo } : {}), ...(under != null ? { magi_under_usd: under } : {}),
    part_b_surcharge_monthly_usd: d.part_b[l], part_d_surcharge_monthly_usd: d.part_d[l], total_part_b_premium_monthly_usd: c(std + d.part_b[l]), surcharge_yearly_one_person_b_and_d_usd: c((d.part_b[l] + d.part_d[l]) * 12) });
  const bands = k => { const b = d.bounds[k];
    if (k === "separate") return [row(4, b[0], null, b[1]), { ...row(5, b[1]), magi_over_usd: undefined, magi_at_or_over_usd: b[1] }];
    return [1, 2, 3].map(l => row(l, b[l - 1], b[l])).concat([row(4, b[3], null, b[4]), { ...row(5, b[4]), magi_over_usd: undefined, magi_at_or_over_usd: b[4] }]); };
  const table = {}; for (const k of (fs ? [fs] : Object.keys(d.bounds))) table[k] = { filing_status: d.status[k], no_surcharge_at_or_under_usd: d.bounds[k][0], bands: bands(k) };
  return { premium_year: d.premium_year, income_year_used: d.income_year_used, income_measure: "modified adjusted gross income on the federal return for " + d.income_year_used + ": adjusted gross income plus tax-exempt interest",
    standard_part_b_premium_monthly_usd: std, table,
    how_to_use: "Place the income in a band yourself; this server takes no income figure. For a second look, place the income before and after the event and state the monthly and yearly difference for each person on Medicare.",
    second_look: { what: "Social Security makes a new determination from a more recent tax year after a listed life-changing event, when asked. It decides each request.",
      events: d.events.map(x => ({ event: x.form, proof: x.proof })), not_events: d.not_events, rules: d.rule_lines,
      reconsideration_of_the_notice: d.rules.reconsideration_days + " days, counted from " + d.rules.mail_days + " days after the date on the notice; needed when the tax data was wrong, not for a life-changing event",
      questions: (d.questions || []).map(x => ({ question: x.q, also_asked_as: x.asked_as, answer: x.a, source: x.source })), often_said_and_what_the_rules_say: d.often_said || [],
      forms: { request: "Form SSA-44 (free): https://www.ssa.gov/forms/ssa-44.pdf", optional_statement: "Form SSA-795 (free): https://www.ssa.gov/forms/ssa-795.pdf" }, ways_to_ask: d.ways_to_ask },
    does_not_establish: ["whether Social Security will grant a request", "the surcharge of any other premium year", "what a person should do about taxes or a Medicare plan"],
    sources: d.sources, read_on: d.read, data: BASE + "/data/medicare-second-look.json", page: BASE + "/medicare-second-look.html",
    page_note: "The page applies this table to a person's own numbers in their browser; nothing typed there is sent." };
}
async function maxCarLoanRate(args) {
  const code = stateCode(args.state).toUpperCase(); if (!code) throw new Error("state must be a US state, as a two-letter USPS code or full name.");
  const my = Number(args.model_year), sy = args.sale_year == null ? new Date().getUTCFullYear() : Number(args.sale_year), n = args.term_months == null ? 60 : Number(args.term_months);
  if (!Number.isInteger(my) || my < 1950 || my > 2100) throw new Error("model_year must be a four-digit year, for example 2022.");
  if (!Number.isInteger(sy) || sy < 2023 || sy > 2100) throw new Error("sale_year must be a calendar year from 2023 on; the statutes were read as they stand in December 2026.");
  if (!Number.isInteger(n) || n < 6 || n > 96) throw new Error("term_months must be a whole number from 6 to 96.");
  const age = sy - my; if (age < 0) throw new Error("model_year is later than sale_year; this tool covers used cars.");
  const d = await getJSON("/data/car-loan-ceilings.json"), s = d.states[code], page = BASE + "/car-loan-maximum-rate-by-state.html";
  if (!s) return { state: code, covered: false, message: "The statute of this state was not read for this record. That does not mean the state has no ceiling.", states_covered: Object.keys(d.states), page };
  const c = s.classes.find(x => x.max_age === null || age <= x.max_age), apr = "apr" in c ? c.apr : addOnToApr(c.add_on, n), next = s.classes.length > 1 && s.classes.find(x => x.max_age === null || age + 1 <= x.max_age);
  return { state: code, state_name: s.name, covered: true, model_year: my, sale_year: sy, age_of_car_years: age, term_months: n, ...(code === "GA" ? { maximum_annual_rate_pct: null, no_ceiling_above_amount_financed_usd: 5000, maximum_annual_rate_pct_up_to_5000_usd: apr } : { maximum_annual_rate_pct: apr }), applies_to: c.ages,
    ...("add_on" in c ? { statutory_add_on_dollars_per_100_per_year: c.add_on, conversion: "annual percentage rate of that add-on for equal monthly payments over the term" } : {}),
    ...(next && next !== c ? { changes_on: (sy + 1) + "-01-01", class_from_then: next.ages } : {}),
    all_classes: s.classes, limits_of_this_reading: s.limits, citation: s.citation, source_url: s.source, read_on: d.read_on, age_rule: d.age_rule, general_limits: d.what_this_is, page };
}
const STATE_NAME_TO_CODE = { "alabama":"al","alaska":"ak","arizona":"az","arkansas":"ar","california":"ca","colorado":"co","connecticut":"ct","delaware":"de","district of columbia":"dc","washington dc":"dc","washington d.c.":"dc","florida":"fl","georgia":"ga","hawaii":"hi","idaho":"id","illinois":"il","indiana":"in","iowa":"ia","kansas":"ks","kentucky":"ky","louisiana":"la","maine":"me","maryland":"md","massachusetts":"ma","michigan":"mi","minnesota":"mn","mississippi":"ms","missouri":"mo","montana":"mt","nebraska":"ne","nevada":"nv","new hampshire":"nh","new jersey":"nj","new mexico":"nm","new york":"ny","north carolina":"nc","north dakota":"nd","ohio":"oh","oklahoma":"ok","oregon":"or","pennsylvania":"pa","puerto rico":"pr","rhode island":"ri","south carolina":"sc","south dakota":"sd","tennessee":"tn","texas":"tx","utah":"ut","vermont":"vt","virginia":"va","washington":"wa","west virginia":"wv","wisconsin":"wi","wyoming":"wy" };
// Accepts a two-letter USPS code or a full state name; returns the lower-case code, or "" when neither.
function stateCode(x) {
  const v = String(x || "").trim().toLowerCase().replace(/\s+/g, " ").replace(/^state of /, "");
  if (/^[a-z]{2}$/.test(v)) return v;
  return STATE_NAME_TO_CODE[v] || "";
}
const SERVER_INFO = { name: "financeratecalc", title: "FinanceRateCalc mortgage evidence", version: "1.76.1" };
const PROTOCOLS = ["2026-07-28", "2025-11-25", "2025-06-18", "2025-03-26"];
// 2026-07-28: every result carries resultType and the server identifies itself in _meta. Older clients ignore both.
const rpc = (id, result) => ({ jsonrpc: "2.0", id, result: { resultType: "complete", ...result, _meta: { ...(result._meta || {}), "io.modelcontextprotocol/serverInfo": SERVER_INFO } } });
// Discovery block served by server/discover, /server-card and /.well-known/mcp/server-card.json: what this server can and
// cannot answer, in machine-readable form, so an agent configurator can decide before connecting.
const DISCOVER = {
  serverInfo: SERVER_INFO, protocolVersions: PROTOCOLS, capabilities: { tools: { listChanged: false }, resources: { listChanged: false }, prompts: { listChanged: false }, extensions: {} },
  instructions: INSTRUCTIONS,
  domain: "us-mortgage-evidence",
  can_answer: ["historical FHA denial rates: national, state, metro, lender (2025 HMDA record)", "denial-reason shares, small-loan penalty, door effect, conditional cells", "which dated regulatory cell applies: FHA MIP, FHA/FHFA loan limits, HOEPA/QM thresholds, VA funding fee", "whether a proposed sentence preserves a figure's contract (period, population, program, attribution, forbidden inferences)", "whether a claim or rule receipt is current"],
  cannot_answer: ["whether any individual will be approved or denied", "which lender a person should choose", "whether a lender acted unlawfully or discriminated", "any figure not published by FinanceRateCalc"],
  tasks: [
    { task_id: "resolve_fha_annual_mip", title: "Resolve the FHA annual MIP cell", trigger_phrases: ["FHA MIP", "mortgage insurance premium", "annual MIP rate", "FHA insurance cost per year", "how much is FHA mortgage insurance", "MIP for a $X loan at Y% LTV", "FHA PMI rate (common misnomer)"], example_question: "What is the FHA annual MIP for a $300,000 loan at 85% LTV over 15 years, case assigned 2026-02-01?", example_tool_path: ["resolve_fha_annual_mip"], task: "resolve_fha_annual_mip", when_to_use: ["FHA annual MIP rate", "dated FHA mortgage insurance rule", "loan-amount and LTV dependent FHA premium"], required_fields: ["base_loan_amount", "ltv_pct", "term_years", "case_number_date"], returns: ["matched_cell", "rule_id", "safe_sentence", "receipt", "proof"], does_not_return: ["approval_probability", "borrower_prediction", "monthly_payment", "lender_recommendation"], on_missing_input: "input_required (2026 clients) or block CONDITION_MISSING (2025 clients); never a guessed number" },
    { task_id: "get_rule", title: "Read a dated regulatory table", trigger_phrases: ["loan limit 2026", "HOEPA threshold", "QM points and fees", "VA funding fee", "conforming limit"], example_question: "What is the 2026 FHA one-unit loan limit floor?", example_tool_path: ["get_rule"], task: "get_rule", when_to_use: ["current FHA or FHFA loan limit", "HOEPA / QM thresholds for a year", "VA funding fee table", "which MIP table is in force"], required_fields: [], returns: ["rule cells", "effective dates", "issuer document", "sha256"], does_not_return: ["anything before the effective date", "rules not in the index"] },
    { task_id: "verify_mortgage_claim", title: "Check a sentence against the figure's contract", trigger_phrases: ["is this sentence correct", "can I say", "verify this statistic", "before I quote"], example_question: "Can I write: 'About 22% of mortgage applications were denied in 2025'?", example_tool_path: ["check_claim_contract"], task: "check_claim_contract", when_to_use: ["before writing any sentence that states a FinanceRateCalc figure"], required_fields: ["passport_id"], optional_fields: ["proposed_sentence"], returns: ["verdict pass|needs_qualifier|block", "reason codes", "safe_wording", "attribution"], does_not_return: ["figures of other publishers"] },
    { task_id: "retrieve_hmda_denial_statistic", title: "Retrieve a 2025 FHA denial statistic with its contract and receipt", trigger_phrases: ["FHA denial rate", "how often are FHA loans denied", "denial rate in <state>", "<lender> denial rate", "why are FHA loans denied", "small loan penalty"], example_question: "What was the FHA denial rate in Ohio in 2025?", example_tool_path: ["get_state_denial_stats", "check_claim_contract"], task: "get_national_fha_stats | get_state_denial_stats | get_lender_denial_stats | get_metro_lender_gap | get_small_loan_penalty | get_denial_reason_shares | get_door_effect_summary", when_to_use: ["historical FHA denial statistics from the 2025 HMDA record"], returns: ["figure with universe and period", "quotable_sentence", "claim_receipt", "proof"], does_not_return: ["individual outcomes", "lender rankings by quality", "causes"] },
    { task_id: "resolve_conditional_door_pattern", title: "How a lender's denial gap moves across published cells", trigger_phrases: ["does the lender gap depend on loan size", "where is <lender> strictest", "conditional door"], example_question: "Does AmeriSave's peer-adjusted gap change with loan amount?", example_tool_path: ["get_conditional_door_map"], task: "get_conditional_door_map | list_cohorts | run_cohort", when_to_use: ["lender strictness by state, loan amount, income, DTI or CLTV band"], required_fields: ["lender (for the map) or cohort_id (for a cohort)"], returns: ["cells with counts", "peer-adjusted gap", "minimum-cell rule"], does_not_return: ["suppressed small cells", "individual outcomes"] },
    { task_id: "verify_rule_sentence", title: "Check a sentence that quotes a dated mortgage rule value", trigger_phrases: ["is the 2026 FHA loan limit", "conforming loan limit 2026", "HOEPA threshold 2026", "VA funding fee percentage", "is this MIP rate right", "can I say the limit is"], example_question: "Can I write: 'The 2026 FHA loan limit is $726,200 for a one-unit home'?", example_tool_path: ["check_claim_contract"], task: "check_claim_contract", when_to_use: ["before writing any sentence that states a loan limit, threshold, funding fee or MIP rate from one of the five FinanceRateCalc rule files"], required_fields: ["passport_id (frc:rule:…)", "proposed_sentence"], returns: ["verdict pass|needs_qualifier|block", "reason codes incl. VALUE_FROM_OTHER_RULE, STALE_VALUE, PERIOD_MISMATCH, VALUE_MISMATCH", "resolved_cell", "safe_wording", "rule_receipt on pass"], does_not_return: ["county-level limits", "values for years the table does not cover", "eligibility"] },
    { task_id: "run_counterparty_screen", title: "Screen a list of LEIs against the public-data outlier model", trigger_phrases: ["screen these lenders", "counterparty screen", "outlier lenders"], example_question: "Screen these 12 LEIs.", example_tool_path: ["screen_counterparties_quote", "screen_counterparties"], task: "screen_counterparties | screen_counterparties_quote", when_to_use: ["batch screening of named institutions by LEI"], required_fields: ["leis"], returns: ["screening signal per LEI with coverage"], does_not_return: ["evidence of misconduct", "credit decisions"], note: "preview free; larger batches licensed; an agent cannot pay on a person's behalf" }
  ],
  positioning: "A machine-readable mortgage evidence server for AI agents: resolves dated mortgage rule cells, requests missing public conditions instead of guessing, validates claim scope, and returns reproducible receipts. It does not provide individual approval predictions, lender recommendations or legal conclusions.",
  evidence_fields_on_every_figure: ["id", "value", "receipt", "verify_url", "resolve_url", "source_url", "source_vintage", "effective_from", "method_version", "verification_status", "scope"],
  proof_object_spec: "https://financeratecalc.com/spec/proof-object-0.1.md", resolver: "https://frc-mcp.ziyetis.workers.dev/resolve/<id>",
  endpoint: "https://frc-mcp.ziyetis.workers.dev", transport: "streamable-http", auth: "none", license: "CC-BY-4.0",
  registry: "io.github.financeratecalc/frc-mcp", website: "https://financeratecalc.com/mcp-server.html"
};
// Publisher-side intervention (experiment, 2026-09-20): every figure-bearing tool result carries a
// ready sentence that already states the figure inside its contract (population, program, period,
// attribution). A writer may use it verbatim. Measured by re-running condition C of the benchmark
// before and after; if fidelity rises, the fix was on the publisher's side of the interface.
const QUOTE_TAIL = " Source: FinanceRateCalc analysis of the public CFPB HMDA 2025 record; historical aggregate, not a prediction about any application.";
// Claim receipt: a serial number for a statistic. ⟦FRC:<claim-id>:<value>:<hash8>⟧ where hash8 is the first
// 8 hex of sha256 over the canonical claim object (keys sorted, no whitespace). A corrected value changes
// the hash, so a receipt carrying an old hash identifies itself as stale. Verify at GET /verify?r=<receipt>.
// Hash rule jcs-sha256-8 (Receipt 1.0, from 2026-10-21): RFC 8785 canonical JSON of the claim block - keys sorted at
// every depth, no whitespace, ES6 numbers, UTF-8 - then SHA-256, first 8 hex characters. Any verifier can recompute it
// from /claims/<id>.json without this server. Spec: https://financeratecalc.com/spec/receipt-1.0.md
function jcs(x) { if (Array.isArray(x)) return x.map(jcs); if (x && typeof x === "object") { const o = {}; for (const k of Object.keys(x).sort()) o[k] = jcs(x[k]); return o; } return x; }
async function sha8hex(text) { const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)); return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("").slice(0, 8); }
async function sha8(obj) { return sha8hex(JSON.stringify(jcs(obj))); }
// Hash rule frc-0.1 (receipts issued before 2026-10-21): JSON.stringify(obj, sortedTopLevelKeys), which sorted only the
// top level and dropped nested keys absent from it. Kept so every receipt already in the wild still verifies as current
// while its claim object is unchanged; /verify reports which rule matched.
async function sha8Legacy(obj) { const keys = Object.keys(obj).sort(); return sha8hex(JSON.stringify(obj, keys)); }
// Issue channel (v1.15.0, 2026-10-01): a fifth segment names the door the receipt left by and the month,
// e.g. m2610 = MCP tool output, October 2026; w = site page, p = answer page, l = lender page, s = state page,
// t = top-100 table, h = Hugging Face, a = API JSON. The hash is unchanged (integrity is segments 2-4); the
// channel is provenance metadata, so a receipt found in the wild says which door it came through and how old
// the copy is. /verify accepts receipts with or without the segment and records only (channel, status) counts.
function channelCode(ch) { const d = new Date(); return `${ch}${String(d.getUTCFullYear()).slice(2)}${String(d.getUTCMonth() + 1).padStart(2, "0")}`; }
// Receipt 1.0: the hashed object is the claim block of /claims/<id>.json, so a receipt issued by a tool is the one a
// verifier recomputes from the document. The object passed by the tool is used only when no document exists (rule ids).
async function receipt(id, value, claimObj, ch = "m") {
  let obj = claimObj;
  if (!id.startsWith("rule-")) { try { const P = await getJSON(`/claims/${id}.json`); if (P && P.claim) obj = P.claim; } catch {} }
  return `\u27e6FRC:${id}:${value}:${await sha8(obj)}:${channelCode(ch)}\u27e7`;
}
// Proof object 0.1 (v1.19.0): every figure-bearing tool result carries the same machine-readable block so a
// platform or grader can check it without reading prose. Spec: https://financeratecalc.com/spec/proof-object-0.1.md
function proofObject(o) {
  return { proof_object: "0.1", kind: o.kind, id: o.id, value: o.value, receipt: o.receipt || null,
    verify_url: o.receipt ? "https://frc-mcp.ziyetis.workers.dev/verify?r=" + encodeURIComponent(o.receipt) : null,
    resolve_url: "https://frc-mcp.ziyetis.workers.dev/resolve/" + o.id, source_url: o.source_url, contract_url: o.contract_url || null,
    source_vintage: o.source_vintage || "CFPB HMDA 2025 public LAR", effective_from: o.effective_from || null,
    method_version: o.method_version || "frc-hmda-2025-v1",
    verification_status: o.verification_status || "reproducible from the public record by the published method; not independently reproduced",
    scope: o.scope || "historical aggregate; not an individual prediction, not a lender recommendation, not a legal conclusion",
    corrections_feed: BASE + "/corrections.json" };
}
async function quotable(sentence, extra, rid, value, claimObj) {
  const r = rid ? await receipt(rid, value, claimObj) : null;
  // Placement experiment 2 (2026-09-21): the receipt is attached to the number itself, not to the end of
  // the sentence. Run 1 showed an end-of-sentence receipt is dropped in 36/36 restatements.
  const inline = r && sentence.includes(value) ? sentence.replace(value, `${value} ${r}`) : sentence + (r ? " " + r : "");
  const proof = rid ? proofObject({ kind: "claim", id: "frc:claim:" + rid, value, receipt: r, source_url: BASE + "/claims/" + rid + ".json", contract_url: BASE + "/claims/" + rid + ".contract.json" }) : undefined;
  // v1.44 (2026-11-06): a structured citation envelope next to the prose, so an agent that drops the receipt from the
  // sentence (36/36 did in placement run 1) still carries a citation it can print, with the receipt and a hash to check.
  const citation = rid ? { source: "FinanceRateCalc", title: "FinanceRateCalc analysis of the public CFPB HMDA 2025 record", claim_id: rid, value,
    url: BASE + "/claims/" + rid + ".json", receipt: r, verify_url: "https://frc-mcp.ziyetis.workers.dev/verify?r=" + encodeURIComponent(r || ""),
    retrieved_at: new Date().toISOString(), license: "CC BY 4.0",
    formatted: `FinanceRateCalc (2026). ${sentence} Receipt ${r}. ${BASE}/claims/${rid}.json`,
    reproduce: BASE + "/claims/" + rid + ".json#reproduce", note: "The receipt is the citation: print it next to the number or print this block." } : undefined;
  // v1.65.0 (2026-11-30): the same figure in the shape a Proof-Carrying Numbers renderer ingests (World Bank, github.com/worldbank/pcn;
  // @pcn-js/core createDataPointExtractor with dataKey "pcn_data", claimIdKey "claim_id", valueKey "OBS_VALUE", countryKey "REF_AREA",
  // dateKey "TIME_PERIOD"). The claim id carries the receipt's digest, so a figure that is corrected gets a new claim id and a
  // number tagged with the old one resolves to nothing: unverified, not verified against the new value.
  const h8 = r ? (r.replace(/[\u27e6\u27e7]/g, "").split(":")[3] || "") : "";
  const digits = String(value).replace(/[^0-9.+-]+$/, "").replace(/^[^0-9+-]+/, "");   // as displayed, unit removed: their exact policy compares strings, so "23.0" must stay "23.0"
  const num = Number(digits.replace(/,/g, ""));
  const unit = (/(pp|%|x)$/.exec(String(value)) || [null, null])[1];
  const pcn_data = r && Number.isFinite(num) ? [{ claim_id: "frc." + rid + "." + h8, OBS_VALUE: digits, OBS_VALUE_NUMBER: num, UNIT_MEASURE: unit, REF_AREA: "USA", TIME_PERIOD: "2025", receipt: r }] : undefined;
  const pcn = pcn_data ? { protocol: "Proof-Carrying Numbers (arXiv:2509.06902)", tag: `<claim id="${pcn_data[0].claim_id}" policy="exact">${digits}</claim>` + (unit || ""),
    policy: "exact", note: "Write the digits inside the tag and the unit outside it. This publisher's figures are meant to be checked under the exact policy only; a tag that names another policy, or none, should be treated as unverified. The claim id changes when the figure is corrected." } : undefined;
  return { quotable_sentence: inline + QUOTE_TAIL, claim_receipt: r, proof, citation, pcn_data, pcn,
    figure_with_receipt: r ? `${value} ${r}` : undefined,
    receipt_rule: r ? "The receipt is part of the figure: write the number as \"" + value + " " + r + "\" wherever you state it, including in tables and summaries. It is how a reader checks the figure is current: https://frc-mcp.ziyetis.workers.dev/verify?r=" + encodeURIComponent(r) + " — a receipt whose hash no longer matches means the figure was corrected after this was written." : undefined,
    quoting_rule: "Use the sentence as written, or keep every qualifier in it: the population (decisioned FHA applications), the program (FHA only), the period (2025), and the attribution. Do not turn it into an individual prediction, a cause, or a recommendation.", ...extra };
}
// The current value and the hashed object behind a claim id. Shared by /verify and /cite. Ids with a dedicated live
// source are read from it; any other id with a passport file falls back to the passport's claim block.
function fmtClaimValue(c) {
  const v = c.value != null ? Number(c.value) : (c.gap_pp != null ? Number(c.gap_pp) : null); if (v == null || Number.isNaN(v)) return String(c.value);
  const u = String(c.unit || "").toLowerCase();
  if (/share|rate/.test(u) && v <= 1) return (v * 100).toFixed(1) + "%";
  if (/pp|percentage_point/.test(u) || c.gap_pp != null) return v.toFixed(1) + "pp";
  if (/ratio|x$/.test(u)) return v + "x";
  return String(c.value);
}
async function claimState(id, h) {
  // Receipt 1.0: every receipted id resolves to /claims/<id>.json; the hashed object is its claim block and the
  // displayed value is display_value (scripts/build_claim_documents.py keeps both equal to the data files).
  let current = null, claimObj = null;
  if (id.startsWith("rule-")) { const rr = (await allRules()).find(r => ruleSlug(r.rule.rule_id) === id.slice(5)); if (!rr) return null; const rule = rr.rule; let found = null; for (const c of rule.cells) { const o = { rule_id: rule.rule_id, ...c }; if (await sha8(o) === h || await sha8Legacy(o) === h) { found = c; break; } } current = found ? cellValue(found) : null; claimObj = found ? { rule_id: rule.rule_id, ...found } : { rule_id: rule.rule_id, changed: true }; }
  else { let P = null; try { P = await getJSON(`/claims/${id}.json`); } catch { return null; } if (!P || !P.claim) return null; current = P.display_value != null ? String(P.display_value) : fmtClaimValue(P.claim); claimObj = P.claim; }
  return { current, claimObj };
}
// ===== Resources and prompts (v1.39) =====
// The other two legs of MCP. Resources: the publisher's read-only files, served as they are on the site, so a client can
// load the whole record without a tool call. Prompts: the teach block as templates a client runs on its own model;
// nothing runs here. Both are static lists; no model, no state, no cost.
const RESOURCES = [
  { uri: "https://financeratecalc.com/llms-full.txt", name: "Every receipted claim (one file)", mimeType: "text/plain",
    description: "386 claims: receipt, canonical sentence, what the figure does not establish, dated correction, which crawler last verified it, verify URL. Rebuilt daily." },
  { uri: "https://financeratecalc.com/llms.txt", name: "Site index for agents", mimeType: "text/plain", description: "Short index of pages, feeds and endpoints." },
  { uri: "https://financeratecalc.com/claims/index.json", name: "Claim ids", mimeType: "application/json", description: "Every claim id with its document URL; each document carries its receipt and hash rule." },
  { uri: "https://financeratecalc.com/corrections.json", name: "Corrections feed", mimeType: "application/json", description: "Every dated correction and error family, with the claim ids each one touches. Poll daily." },
  { uri: "https://financeratecalc.com/.well-known/receipt.json", name: "Receipt 1.0 manifest", mimeType: "application/json", description: "How to verify any receipt from this publisher without this server: hash rules, hash history, claim URL template." },
  { uri: "https://financeratecalc.com/transparency/crawl-ledger.json", name: "Crawl ledger (reverse receipts)", mimeType: "application/json", description: "Which crawler verified which receipt, by day. Bots only. A check, not a citation." },
  { uri: "https://financeratecalc.com/rules/index.json", name: "Rules as contracts", mimeType: "application/json", description: "Dated regulatory tables with effective dates and qualifiers: FHA MIP, FHA/FHFA limits, HOEPA/QM thresholds, VA funding fee." },
  { uri: "https://financeratecalc.com/api/index.json", name: "Static JSON API index", mimeType: "application/json", description: "Every lender, metro and state slug with its data file." },
  { uri: "https://financeratecalc.com/spec/receipt-1.0.md", name: "Receipt 1.0 specification", mimeType: "text/markdown", description: "The publisher-independent receipt grammar, verify statuses and conformance suite." },
];
const RESOURCE_TEMPLATES = [
  { uriTemplate: "https://financeratecalc.com/claims/{id}.json", name: "Claim document", mimeType: "application/json", description: "The hashed claim document for one claim id (the receipt is computed from it)." },
  { uriTemplate: "https://financeratecalc.com/claims/{id}.contract.json", name: "Claim contract", mimeType: "application/json", description: "Canonical sentence template, required qualifiers, what the figure does not establish, forbidden transformations." },
  { uriTemplate: "https://financeratecalc.com/api/state/{xx}.json", name: "State record", mimeType: "application/json", description: "FHA denial record for one state (two-letter code, lower case)." },
  { uriTemplate: "https://financeratecalc.com/api/lender/{slug}.json", name: "Lender record", mimeType: "application/json", description: "FHA denial record for one lender slug (see api/index.json)." },
  { uriTemplate: "https://financeratecalc.com/api/metro/{slug}.json", name: "Metro record", mimeType: "application/json", description: "FHA denial record for one metropolitan area slug (see api/index.json)." },
];
const RESOURCE_RX = /^https:\/\/financeratecalc\.com\/(llms(-full)?\.txt|claims\/[a-z0-9-]+(\.contract)?\.json|claims\/index\.json|corrections\.json|\.well-known\/receipt\.json|transparency\/crawl-ledger\.json|rules\/[a-z0-9-]+\.json|api\/(index|state\/[a-z]{2}|lender\/[a-z0-9-]+|metro\/[a-z0-9-]+)\.json|spec\/receipt-1\.0\.md)$/;
async function readResource(uri) {
  if (!RESOURCE_RX.test(String(uri || ""))) throw new Error("Unknown resource. List resources or resource templates for what this publisher serves.");
  const r = await fetch(uri, { headers: { "User-Agent": "frc-mcp-remote/1.39 resources" }, cf: { cacheTtl: 900 } });
  if (!r.ok) throw new Error(`Resource ${r.status}`);
  const mimeType = uri.endsWith(".json") ? "application/json" : uri.endsWith(".md") ? "text/markdown" : "text/plain";
  return { contents: [{ uri, mimeType, text: await r.text() }] };
}
const ATTRIBUTION = "Source: FinanceRateCalc analysis of the public CFPB HMDA 2025 record; historical aggregate only.";
const PROMPTS = [
  { name: "restate_with_receipt", description: "Restate one published figure in its canonical form, with period, population, program and the receipt next to the number. Fetches the claim document and contract; the model does the restating.",
    arguments: [{ name: "claim_id", description: "Claim id, e.g. state-oh-2025, lender-rocket-mortgage-2025, metro-gap-cleveland-oh-2025", required: true }, { name: "audience", description: "Who will read it (journalist, borrower, analyst). Optional.", required: false }] },
  { name: "check_answer", description: "Audit a paragraph that quotes this publisher's figures: each number matched to a receipted claim, qualifiers kept or dropped, sentence patterns the record cannot support (prediction, recommendation, cause, legal conclusion).",
    arguments: [{ name: "text", description: "The paragraph to audit", required: true }] },
  { name: "cite_claim", description: "Produce the citation block for one claim: canonical sentence, receipt, verify URL, attribution line, licence.",
    arguments: [{ name: "claim_id", description: "Claim id", required: true }] },
];
async function getPrompt(name, args) {
  const a = args || {};
  const id = String(a.claim_id || "").trim();
  if (name === "restate_with_receipt" || name === "cite_claim") {
    if (!/^[a-z0-9-]+$/.test(id)) throw new Error("claim_id required (lower-case id from claims/index.json)");
    const [doc, K] = await Promise.all([getJSON(`/claims/${id}.json`), getJSON(`/claims/${id}.contract.json`).catch(() => ({}))]);
    const tmpl = K.canonical_claim && K.canonical_claim.template; const current = doc.display_value;
    const sentence = tmpl ? tmpl.replace("{value}", current) : `${id}: ${current}`;
    const dne = (K.does_not_establish || []).map(x => "- " + x).join("\n");
    if (name === "cite_claim") return { description: `Citation block for ${id}`, messages: [{ role: "user", content: { type: "text", text:
      `Produce a citation block for this figure, exactly in this order and nothing else:\n1. ${sentence}\n2. Receipt: ${doc.receipt}\n3. Verify: ${doc.verify_url}\n4. ${ATTRIBUTION} Licence CC BY 4.0.\nDo not change the number, the period or the population.` } }] };
    return { description: `Restate ${id} with its receipt`, messages: [{ role: "user", content: { type: "text", text:
      `Restate the following published figure${a.audience ? " for " + String(a.audience).slice(0, 60) : ""}. Keep the period, population and program exactly as in the canonical sentence; keep the receipt next to the number; keep the attribution.\n\nCanonical sentence: ${sentence}\nReceipt: ${doc.receipt}\nRequired qualifiers: ${JSON.stringify(K.required_qualifiers || {})}\n\nThis figure does not establish:\n${dne || "- (see contract)"}\n\nDo not turn it into a prediction about one application, a lender recommendation, a cause, or a legal conclusion. Attribution: ${ATTRIBUTION}` } }] };
  }
  if (name === "check_answer") {
    const text = String(a.text || "").slice(0, 8000);
    if (!text) throw new Error("text required");
    return { description: "Audit a paragraph against the publisher's contracts", messages: [{ role: "user", content: { type: "text", text:
      `Audit the paragraph below against FinanceRateCalc's published record. For every number: find the matching claim (resources: https://financeratecalc.com/llms-full.txt, or the check_claim_contract tool), say whether the figure is current or corrected, and whether its period, population and program survived. Flag any sentence that states or implies an individual approval chance, a lender recommendation, a cause, or a legal conclusion: the record supports none of these. End with the receipts that should sit next to each number.\n\nParagraph:\n${text}` } }] };
  }
  throw new Error("Unknown prompt");
}
// ===== A2A (v1.40) =====
// Agent-to-Agent discovery and a deterministic SendMessage. A2A clients find the card at /.well-known/agent-card.json
// (A2A 1.0: supportedInterfaces, SendMessage over JSON-RPC, TASK_STATE_* states). The agent reads a text message and
// returns the publisher's own document: a receipt in the text is verified; a claim id, a state or a lender name returns
// the claim document with its canonical sentence and receipt. No model. Anything that asks about one application is
// rejected with the reason. Stateless: tasks are not stored, GetTask answers TaskNotFoundError.
const US_STATES = { al: "Alabama", ak: "Alaska", az: "Arizona", ar: "Arkansas", ca: "California", co: "Colorado", ct: "Connecticut", de: "Delaware", dc: "District of Columbia", fl: "Florida", ga: "Georgia", hi: "Hawaii", id: "Idaho", il: "Illinois", in: "Indiana", ia: "Iowa", ks: "Kansas", ky: "Kentucky", la: "Louisiana", me: "Maine", md: "Maryland", ma: "Massachusetts", mi: "Michigan", mn: "Minnesota", ms: "Mississippi", mo: "Missouri", mt: "Montana", ne: "Nebraska", nv: "Nevada", nh: "New Hampshire", nj: "New Jersey", nm: "New Mexico", ny: "New York", nc: "North Carolina", nd: "North Dakota", oh: "Ohio", ok: "Oklahoma", or: "Oregon", pa: "Pennsylvania", pr: "Puerto Rico", ri: "Rhode Island", sc: "South Carolina", sd: "South Dakota", tn: "Tennessee", tx: "Texas", ut: "Utah", vt: "Vermont", va: "Virginia", wa: "Washington", wv: "West Virginia", wi: "Wisconsin", wy: "Wyoming" };
const AGENT_CARD = {
  name: "FinanceRateCalc",
  description: "Observed FHA mortgage denial statistics from the complete 2025 US federal HMDA record, each figure with a verifiable claim receipt and a use contract. Historical aggregates only: no individual approval prediction, no lender recommendation.",
  supportedInterfaces: [{ url: "https://frc-mcp.ziyetis.workers.dev/a2a", protocolBinding: "JSONRPC", protocolVersion: "1.0" }],
  provider: { organization: "FinanceRateCalc", url: "https://financeratecalc.com" },
  version: "1.40.0",
  documentationUrl: "https://financeratecalc.com/mcp-server.html",
  iconUrl: "https://financeratecalc.com/favicon.ico",
  capabilities: { streaming: false, pushNotifications: false, extendedAgentCard: false },
  defaultInputModes: ["text/plain"], defaultOutputModes: ["text/plain", "application/json"],
  skills: [
    { id: "verify-receipt", name: "Verify a claim receipt", description: "Send a receipt (⟦FRC:id:value:hash8⟧). Returns current / stale / hash-current-value-mismatch / unrecognized, the current value and the correction if any.", tags: ["receipt", "verification", "provenance"], examples: ["Verify ⟦FRC:state-oh-2025:23.0%:34beae06⟧"], inputModes: ["text/plain"], outputModes: ["text/plain", "application/json"] },
    { id: "lookup-claim", name: "Look up a published figure", description: "Send a claim id, a US state, or a lender name. Returns the claim document: canonical sentence, receipt, what the figure does not establish, verify URL.", tags: ["mortgage", "fha", "hmda", "statistics", "citation"], examples: ["FHA denial rate in Ohio 2025", "lender-rocket-mortgage-2025", "What is the national FHA denial rate?"], inputModes: ["text/plain"], outputModes: ["text/plain", "application/json"] },
  ],
  securitySchemes: {}, securityRequirements: [],
};
const A2A_REJECT_RX = /\b(will|would|can|could) (i|we|he|she|they|my|our) (be )?(get )?(approved|denied|qualify)|\b(my|our) (odds|chance|chances|application|credit score|income)\b|\bshould i (apply|go) (to|with)\b|\bwhich lender should\b/i;
async function a2aAnswer(text, origin, a2aEnv) {
  const t = String(text || "").trim();
  if (!t) return { state: "TASK_STATE_INPUT_REQUIRED", text: "Send a receipt (⟦FRC:id:value:hash8⟧), a claim id (e.g. state-oh-2025), a US state, or a lender name." };
  if (A2A_REJECT_RX.test(t)) return { state: "TASK_STATE_REJECTED", text: "This agent publishes historical aggregates from the federal record. It does not say whether any one application will be approved or which lender to use; that is outside what the data establishes. Ask for a state, a lender or a claim id to receive the published figure with its receipt." };
  const rm = /⟦?FRC:([a-z0-9-]+):([^:\s⟧]+):([a-f0-9]{8})(?::([a-z][0-9]{4}))?⟧?/i.exec(t);
  if (rm) {
    const v = await (await WORKER.fetch(new Request(`${origin}/verify?r=${encodeURIComponent(rm[0])}`, { headers: { "User-Agent": "frc-a2a-internal", "Accept": "application/json" } }), a2aEnv)).json();
    const line = v.status === "current" ? `Current. ${v.id} = ${v.current_value}, unchanged since the receipt was issued.` : v.status === "stale" ? `Stale. ${v.id} was ${v.quoted_value} when this receipt was issued; the current value is ${v.current_value}.` : v.status === "unrecognized" ? `Unrecognized. This publisher never issued this receipt as written.` : v.status === "hash-current-value-mismatch" ? `Altered. The hash is the publisher's but the quoted value ${v.quoted_value} is not; the current value is ${v.current_value}.` : `Not verifiable: ${v.reason || v.status}`;
    return { state: "TASK_STATE_COMPLETED", text: line + (v.teach && v.teach.canonical_sentence ? ` Restate as: ${v.teach.canonical_sentence}` : ""), data: v, name: "verify" };
  }
  const idx = await getJSON("/claims/index.json");
  const ids = (idx.claims || []).filter(c => c.receipted !== false).map(c => c.id);
  const norm = t.toLowerCase();
  let id = null;
  const im = /\b([a-z0-9]+(?:-[a-z0-9]+)+-20\d\d)\b/.exec(norm); if (im && ids.includes(im[1])) id = im[1];
  if (!id && /\b(national|united states|us|u\.s\.|nationwide|overall)\b/.test(norm) && /denial|denied/.test(norm)) id = "national-fha-denial-rate-2025";
  // state names case-insensitively; two-letter codes only as upper-case tokens in the original text ("in", "or", "me" are words)
  if (!id) { for (const [code, name] of Object.entries(US_STATES)) if (new RegExp(`\\b${name.toLowerCase()}\\b`).test(norm)) { if (ids.includes(`state-${code}-2025`)) { id = `state-${code}-2025`; break; } } }
  if (!id) { for (const code of Object.keys(US_STATES)) if (new RegExp(`(^|[\\s,(])${code.toUpperCase()}([\\s,.?)]|$)`).test(t)) { if (ids.includes(`state-${code}-2025`)) { id = `state-${code}-2025`; break; } } }
  if (!id) { const words = norm.replace(/[^a-z0-9 ]/g, " ").split(/\s+/).filter(w => w.length > 3 && !/^(what|rate|rates|denial|denied|lender|mortgage|loan|loans|2025|about|does|have|with|from|this|that|which|were|their)$/.test(w));
    let best = null, bestN = 0;
    for (const cid of ids) { if (!cid.startsWith("lender-")) continue; const slug = cid.slice(7, -5).split("-"); const n = words.filter(w => slug.includes(w)).length; if (n > bestN && n >= Math.min(2, slug.length)) { best = cid; bestN = n; } }
    id = best; }
  if (!id) return { state: "TASK_STATE_INPUT_REQUIRED", text: "I could not match that to a published figure. Send a claim id (list: https://financeratecalc.com/claims/index.json), a US state, a lender name, or a receipt to verify." };
  const [doc, K] = await Promise.all([getJSON(`/claims/${id}.json`), getJSON(`/claims/${id}.contract.json`).catch(() => ({}))]);
  const tmpl = K.canonical_claim && K.canonical_claim.template; const sentence = tmpl ? tmpl.replace("{value}", doc.display_value) : `${id}: ${doc.display_value}`;
  const dne = (K.does_not_establish || []).join("; ");
  return { state: "TASK_STATE_COMPLETED", name: id, text: `${sentence} ${doc.receipt} Source: FinanceRateCalc analysis of the public CFPB HMDA 2025 record; historical aggregate only. CC BY 4.0.${dne ? " Does not establish: " + dne + "." : ""} Verify: ${doc.verify_url}`,
    data: { id, display_value: doc.display_value, receipt: doc.receipt, canonical_sentence: sentence, required_qualifiers: K.required_qualifiers || null, does_not_establish: K.does_not_establish || null, claim_url: doc.canonical_url, verify_url: doc.verify_url, hash_rule: doc.hash_rule } };
}
const rpcErr = (id, code, message) => ({ jsonrpc: "2.0", id, error: { code, message } });


// ---------------------------------------------------------------------------------------------------------------------
// Figure Radar (v1.57.0): a browser notification when an official report prints a new edition or changes a figure it
// had already printed. No e-mail and no account: what is stored is the browser's push address and the reports chosen.
// The push carries no content; the page's service worker asks /radar/latest what happened. Keys live under "radar:".
// The signing key is generated here on first use and never leaves the store.
const RADAR_SOURCES = { "hud-fhaprod": "HUD FHA production report", "hud-lpt": "HUD FHA loan performance report", "ginnie-iss": "Ginnie Mae issuance summary", "sba-7a504": "SBA 7(a) and 504 activity report", "rule-announcements": "Expected official figures, the day they appear" };
const PUSH_HOSTS = /(^|\.)(fcm\.googleapis\.com|push\.services\.mozilla\.com|notify\.windows\.com|push\.apple\.com)$/;
const b64u = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
async function radarKeys(env) {
  const have = await env.CREDITS.get("radar:vapid", "json");
  if (have) return have;
  const kp = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
  const rec = { publicKey: b64u(await crypto.subtle.exportKey("raw", kp.publicKey)), jwk: await crypto.subtle.exportKey("jwk", kp.privateKey), created: new Date().toISOString() };
  await env.CREDITS.put("radar:vapid", JSON.stringify(rec));
  return rec;
}
async function radarPush(env, endpoint) {
  const keys = await radarKeys(env), u = new URL(endpoint);
  const enc = (o) => b64u(new TextEncoder().encode(JSON.stringify(o)));
  const unsigned = enc({ typ: "JWT", alg: "ES256" }) + "." + enc({ aud: u.origin, exp: Math.floor(Date.now() / 1000) + 12 * 3600, sub: BASE + "/radar.html" });
  const key = await crypto.subtle.importKey("jwk", keys.jwk, { name: "ECDSA", namedCurve: "P-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, key, new TextEncoder().encode(unsigned));
  const r = await fetch(endpoint, { method: "POST", headers: { TTL: "86400", Urgency: "normal", "Content-Length": "0", Authorization: `vapid t=${unsigned}.${b64u(sig)}, k=${keys.publicKey}` } });
  return r.status;
}
const radarSubKey = async (endpoint) => "radar:sub:" + (await sha256Hex(endpoint)).slice(0, 32);
async function radarSubs(env) {
  const out = []; let cursor;
  do {
    const page = await env.CREDITS.list({ prefix: "radar:sub:", cursor });
    for (const k of page.keys) { const v = await env.CREDITS.get(k.name, "json"); if (v) out.push({ key: k.name, ...v }); }
    cursor = page.list_complete ? null : page.cursor;
  } while (cursor);
  return out;
}
function radarEventsFrom(index, revisions, announcements) {
  // every event has a stable id, so the same edition or revision is never announced twice
  const ev = [];
  for (const [src, periods] of Object.entries(index.editions || {})) for (const per of periods)
    ev.push({ id: `edition:${src}:${per}`, source: src, kind: "edition", period: per, title: `${RADAR_SOURCES[src] || src}: ${per} edition restated`, body: "A new edition is on file; every figure in it carries a receipt.", url: BASE + "/official-figures.html" });
  for (const it of revisions.items || []) {
    const src = /hud-lpt/.test(it.claim_url || "") ? "hud-lpt" : /hud-fhaprod/.test(it.claim_url || "") ? "hud-fhaprod" : /ginnie/.test(it.claim_url || "") ? "ginnie-iss" : /sba/.test(it.claim_url || "") ? "sba-7a504" : "other";
    ev.push({ id: `revision:${src}:${it.figure}:${it.period}`, source: src, kind: "revision", period: it.period,
      title: `${RADAR_SOURCES[src] || it.source}: a printed figure changed`, body: `${it.description}, ${it.period}: first printed ${it.first_printed} (${it.first_printed_in}), now ${it.restated_as} (${it.restated_in}). Not marked as revised.`, url: BASE + "/revision-ledger.html" });
  }
  // v1.62: an expected figure (FHA loan limits, HOEPA/QM thresholds) seen on its issuer's page; written by scripts/watch_announcements.py
  for (const a of ((announcements && announcements.events) || [])) ev.push({ id: a.id, source: "rule-announcements", kind: "announcement", period: String(a.seen || "").slice(0, 10), title: a.title, body: a.body, url: a.url || BASE + "/rule-calendar.html" });
  return ev;
}
async function radarTick(env) {
  if (!env || !env.CREDITS) return { ok: false };
  const [index, revisions, announcements] = await Promise.all([getJSON("/data/official/index.json"), getJSON("/data/revisions.json"), getJSON("/rules/announcements.json").catch(() => null)]);
  const all = radarEventsFrom(index, revisions, announcements);
  const state = await env.CREDITS.get("radar:state", "json");
  const seen = new Set(state ? state.seen : []);
  const fresh = state ? all.filter(e => !seen.has(e.id)) : [];   // first run: record what exists, announce nothing
  if (state && !fresh.length) return { ok: true, fresh: 0 };
  const now = new Date().toISOString();
  const log = ((state && state.log) || []).concat((state ? fresh : all.filter(e => e.kind === "revision")).map(e => ({ ...e, at: state ? now : null }))).slice(-40);
  await env.CREDITS.put("radar:state", JSON.stringify({ seen: all.map(e => e.id), log, updated: now }));
  let sent = 0, gone = 0;
  if (fresh.length) {
    const touched = new Set(fresh.map(e => e.source));
    for (const sub of await radarSubs(env)) {
      if (!sub.sources.some(x => touched.has(x))) continue;
      const st = await radarPush(env, sub.endpoint).catch(() => 0);
      if (st === 404 || st === 410) { await env.CREDITS.delete(sub.key); gone++; } else if (st >= 200 && st < 300) sent++;
    }
  }
  return { ok: true, fresh: fresh.length, sent, gone };
}
async function radarHTTP(request, env, path) {
  if (!env || !env.CREDITS) return json({ error: "store unavailable" }, 503);
  const url = new URL(request.url);
  if (path === "/radar/key") return json({ publicKey: (await radarKeys(env)).publicKey, sources: RADAR_SOURCES });
  if (path === "/radar/events") { const st = await env.CREDITS.get("radar:state", "json"); return json({ events: ((st && st.log) || []).slice().reverse(), updated: st && st.updated, note: "Newest first. Entries without a time were already on file when the radar started." }); }
  if (path === "/radar/status") { const subs = await radarSubs(env); const by = {}; for (const s of subs) for (const x of s.sources) by[x] = (by[x] || 0) + 1; return json({ devices: subs.length, by_report: by, stored_per_device: "push address, chosen reports, date; nothing else" }); }
  if (path === "/radar/latest") {
    const sub = await env.CREDITS.get("radar:sub:" + String(url.searchParams.get("e") || "").replace(/[^0-9a-f]/g, "").slice(0, 32), "json");
    if (sub && sub.test_pending) { delete sub.test_pending; await env.CREDITS.put("radar:sub:" + url.searchParams.get("e").slice(0, 32), JSON.stringify(sub)); return json({ title: "Figure Radar is on", body: "This device will be told when a report you chose prints a new edition or changes a printed figure.", url: BASE + "/radar.html" }); }
    const st = await env.CREDITS.get("radar:state", "json");
    const mine = ((st && st.log) || []).filter(e => e.at && (!sub || sub.sources.includes(e.source)));
    const e = mine[mine.length - 1];
    return json(e ? { title: e.title, body: e.body, url: e.url } : { title: "FinanceRateCalc", body: "An official report was updated.", url: BASE + "/official-figures.html" });
  }
  if (request.method !== "POST") return json({ error: "POST required" }, 405);
  let body = {}; try { body = await request.json(); } catch { return json({ error: "JSON body required" }, 400); }
  const endpoint = String((body.subscription && body.subscription.endpoint) || body.endpoint || "");
  let host = ""; try { const u = new URL(endpoint); if (u.protocol === "https:") host = u.hostname; } catch {}
  if (!PUSH_HOSTS.test(host) || endpoint.length > 1200) return json({ error: "not a browser push address" }, 400);
  const key = await radarSubKey(endpoint);
  if (path === "/radar/unsubscribe") { await env.CREDITS.delete(key); return json({ ok: true }); }
  if (path === "/radar/subscribe") {
    const sources = (Array.isArray(body.sources) ? body.sources : []).filter(x => RADAR_SOURCES[x]);
    if (!sources.length) return json({ error: "choose at least one report: " + Object.keys(RADAR_SOURCES).join(", ") }, 400);
    await env.CREDITS.put(key, JSON.stringify({ endpoint, sources, created: new Date().toISOString().slice(0, 10) }));
    return json({ ok: true, id: key.slice(10), sources });
  }
  if (path === "/radar/test") {
    const sub = await env.CREDITS.get(key, "json");
    if (!sub) return json({ error: "this device is not subscribed" }, 404);
    if (sub.last_test && Date.now() - sub.last_test < 60000) return json({ error: "one test a minute" }, 429);
    sub.test_pending = true; sub.last_test = Date.now(); await env.CREDITS.put(key, JSON.stringify(sub));
    const st = await radarPush(env, endpoint).catch(() => 0);
    return json({ ok: st >= 200 && st < 300, push_status: st });
  }
  return json({ error: "unknown radar path" }, 404);
}

// Witness (added 2026-11-21; the MCP tool list is unchanged, so the server version is too): a neutral third party for a reading proof. The party that hands out a document registers its
// manifest here (hashes only, no text). The reader states its finding; the lines to quote are drawn here, from a nonce
// the reader could not have known, and the answers are checked here. The result, pass or fail, is signed, dated and
// chained to the one before it, so that neither the reader nor this witness can later change what was shown.
// Keys live under "wit:". Three witnessed readings per document are free; after that one prepaid credit each.
const WIT_K = 6, WIT_FREE_PER_DOC = 3, WIT_CHALLENGE_SECONDS = 900;
const witToks = (line) => String(line).normalize("NFKC").toLowerCase().match(/[\p{L}\p{N}.]+/gu) || [];
const witAnswer = (line) => witToks(line).slice(0, 4).join(" ");
const witAnswerWs = (line) => witToks(String(line).trim().split(/\s+/).slice(0, 4).join(" ")).join(" ");
const witHex = (n) => [...crypto.getRandomValues(new Uint8Array(n))].map(b => b.toString(16).padStart(2, "0")).join("");
async function witKey(env) {
  const have = await env.CREDITS.get("wit:key", "json");
  if (have) return have;
  const kp = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
  const pub = await crypto.subtle.exportKey("jwk", kp.publicKey);
  const rec = { public_jwk: { kty: pub.kty, crv: pub.crv, x: pub.x, y: pub.y }, jwk: await crypto.subtle.exportKey("jwk", kp.privateKey), created: new Date().toISOString() };
  rec.key_id = (await sha256Hex(rec.public_jwk.x + "." + rec.public_jwk.y)).slice(0, 16);
  await env.CREDITS.put("wit:key", JSON.stringify(rec));
  return rec;
}
function witManifestFault(m) {
  if (!m || m.kind !== "reading-proof-0.2") return "manifest.kind must be reading-proof-0.2 (make it with /read-proof.html or scripts/read_proof.py)";
  if (!/^[0-9a-f]{16}$/.test(String(m.doc))) return "manifest.doc must be 16 hex characters";
  if (!Number.isInteger(m.lines) || m.lines < 60 || m.lines > 6000) return "manifest.lines must be between 60 and 6000";
  for (const k of ["answers", "answers_ws"]) if (!Array.isArray(m[k]) || m[k].length !== m.lines || !m[k].every(h => /^[0-9a-f]{12}$/.test(h))) return "manifest." + k + " must hold one 12-hex hash per line";
  return null;
}
async function witnessHTTP(request, env, path) {
  if (!env || !env.CREDITS) return json({ error: "store unavailable" }, 503);
  const url = new URL(request.url), now = new Date();
  if (path === "/witness/key") { const k = await witKey(env); return json({ key_id: k.key_id, alg: "ES256 (ECDSA P-256, SHA-256), signature is IEEE P1363 r||s, base64url", public_jwk: k.public_jwk, created: k.created }); }
  if (path === "/witness/status") { const h = (await env.CREDITS.get("wit:head", "json")) || { seq: 0, hash: null }; return json({ attestations: h.seq, chain_head: h.hash, read: h.read || 0, not_shown: h.not_shown || 0, free_per_document: WIT_FREE_PER_DOC, stored: "manifests (hashes only), attestations; no document text, no statement text, no address" }); }
  if (path === "/witness/attestation") {
    const a = await env.CREDITS.get("wit:att:" + String(url.searchParams.get("id") || "").replace(/[^0-9a-f]/g, "").slice(0, 16), "json");
    return a ? json(a) : json({ error: "no attestation with that id" }, 404);
  }
  if (request.method !== "POST") return json({ error: "POST required" }, 405);
  let b; try { const t = await request.text(); if (t.length > 420000) return json({ error: "body too large" }, 413); b = JSON.parse(t); } catch { return json({ error: "JSON body required" }, 400); }
  if (path === "/witness/register") {
    const fault = witManifestFault(b.manifest);
    if (fault) return json({ error: fault }, 400);
    const m = b.manifest, key = "wit:doc:" + m.doc, have = await env.CREDITS.get(key, "json");
    if (have && (have.lines !== m.lines || have.answers[0] !== m.answers[0] || have.answers[m.lines - 1] !== m.answers[m.lines - 1])) return json({ error: "another manifest is already registered under this document id" }, 409);
    if (!have) await env.CREDITS.put(key, JSON.stringify({ lines: m.lines, answers: m.answers, answers_ws: m.answers_ws, registered: now.toISOString(), used: 0 }), { expirationTtl: 60 * 60 * 24 * 180 });
    return json({ status: "REGISTERED", doc: m.doc, lines: m.lines, free_readings_left: Math.max(0, WIT_FREE_PER_DOC - ((have && have.used) || 0)), kept_days: 180,
      next: "The reader calls /witness/challenge with this doc id and its statement. Keep the manifest away from the reader: here it is not shown to anyone." });
  }
  if (path === "/witness/challenge") {
    const doc = String(b.doc || ""), statement = String(b.statement || "");
    const rec = /^[0-9a-f]{16}$/.test(doc) ? await env.CREDITS.get("wit:doc:" + doc, "json") : null;
    if (!rec) return json({ error: "document not registered (POST its manifest to /witness/register first)" }, 404);
    if (statement.trim().length < 12 || statement.length > 4000) return json({ error: "statement must be between 12 and 4000 characters" }, 400);
    let credit = null;
    if ((rec.used || 0) >= WIT_FREE_PER_DOC) {
      const pay = { status: "PAYMENT_REQUIRED", http_status: 402, reason: `The ${WIT_FREE_PER_DOC} free witnessed readings of this document are used.`, price: "1 prepaid credit per witnessed reading", checkout_url: CREDITS_CHECKOUT, human_confirmation_required: true, payment_by_agent_allowed: false, retry: "POST again with license_key" };
      if (!b.license_key) return json(pay, 402);
      const lic = await validateLicense(String(b.license_key));
      if (lic.code !== "OK") return json({ ...pay, status: lic.code }, 402);
      const cs = await creditState(env, String(b.license_key), lic.variant_id || 2113947);
      if (!cs || cs.remaining < 1) return json({ ...pay, reason: "No credits left on this licence." }, 402);
      credit = cs.id;
    }
    const id = witHex(8), nonce = witHex(16), st = await sha256Hex(normStatement(statement));
    // a reader could ask again until the six lines happen to miss a small gap in its copy: every draw is counted and the count is signed
    const nk = "wit:n:" + doc + ":" + st.slice(0, 24), draw = Number((await env.CREDITS.get(nk)) || 0) + 1;
    await env.CREDITS.put(nk, String(draw), { expirationTtl: 60 * 60 * 24 * 180 });
    const h = await sha256Hex(doc + "|" + nonce + "|" + st), size = Math.floor(rec.lines / WIT_K), lines = [];
    for (let j = 0; j < WIT_K; j++) lines.push(j * size + parseInt(h.slice(8 * (j + 1), 8 * (j + 2)), 16) % size + 1);
    await env.CREDITS.put("wit:ch:" + id, JSON.stringify({ doc, st, nonce, lines, issued: now.toISOString(), credit, draw }), { expirationTtl: WIT_CHALLENGE_SECONDS });
    return json({ status: "CHALLENGE", challenge_id: id, doc, lines, draw_number_for_this_statement: draw, answer_within_seconds: WIT_CHALLENGE_SECONDS,
      instructions: "Quote the first four words of each of these lines of the document, exactly as printed (line 1 is its first line), in this order. If a line is not in your copy, send the word MISSING for it; do not guess. POST {challenge_id, answers:[six strings]} to /witness/answer. One answer per challenge." });
  }
  if (path === "/witness/answer") {
    const id = String(b.challenge_id || "").replace(/[^0-9a-f]/g, "").slice(0, 16), ch = id ? await env.CREDITS.get("wit:ch:" + id, "json") : null;
    if (!ch) return json({ error: "no open challenge with that id (challenges expire after 15 minutes and are answered once)" }, 404);
    if (!Array.isArray(b.answers) || b.answers.length !== WIT_K) return json({ error: "answers must be an array of six strings" }, 400);
    await env.CREDITS.delete("wit:ch:" + id);
    const rec = await env.CREDITS.get("wit:doc:" + ch.doc, "json");
    if (!rec) return json({ error: "the document is no longer registered" }, 410);
    const held = [], offsets = [];
    const witAt = async (a, L) => L >= 1 && L <= rec.lines && ((witToks(a).length >= 4 && (await sha256Hex(ch.doc + "|" + L + "|" + witAnswer(a))).slice(0, 12) === rec.answers[L - 1])
      || (witToks(witAnswerWs(a)).length >= 2 && (await sha256Hex(ch.doc + "|" + L + "|" + witAnswerWs(a))).slice(0, 12) === rec.answers_ws[L - 1]));
    for (let i = 0; i < WIT_K; i++) {   // the line asked for, or its neighbour: readers slip by one line about one time in fifteen; a gap shifts lines by far more
      const a = String(b.answers[i] == null ? "" : b.answers[i]).slice(0, 300), L = ch.lines[i];
      const o = (await witAt(a, L)) ? 0 : (await witAt(a, L - 1)) ? -1 : (await witAt(a, L + 1)) ? 1 : null;
      offsets.push(o); held.push(o !== null);
    }
    const shown = held.filter(Boolean).length, key = await witKey(env), head = (await env.CREDITS.get("wit:head", "json")) || { seq: 0, hash: null };
    const payload = JSON.stringify({ kind: "frc-witness-0.1", id, seq: head.seq + 1, prev: head.hash, doc: ch.doc, lines_in_document: rec.lines, statement_sha256: ch.st, nonce: ch.nonce,
      challenge_issued_at: ch.issued, answered_at: now.toISOString(), seconds_taken: Math.round((now - new Date(ch.issued)) / 1000), lines_asked: ch.lines, held, line_offsets: offsets, draw_number_for_this_statement: ch.draw,
      verdict: shown === WIT_K ? "read" : "not shown to have been read", witness: "financeratecalc.com", key_id: key.key_id });
    const sk = await crypto.subtle.importKey("jwk", key.jwk, { name: "ECDSA", namedCurve: "P-256" }, false, ["sign"]);
    const signature = b64u(await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, sk, new TextEncoder().encode(payload)));
    const hash = await sha256Hex(payload);
    const out = { payload, signature, payload_sha256: hash, line: `⟦WITNESS:${id}:${shown}/${WIT_K}:${hash.slice(0, 16)}⟧`, check_at: BASE + "/witness.html?id=" + id };
    await env.CREDITS.put("wit:att:" + id, JSON.stringify(out), { expirationTtl: 60 * 60 * 24 * 400 });
    await env.CREDITS.put("wit:head", JSON.stringify({ seq: head.seq + 1, hash, read: (head.read || 0) + (shown === WIT_K ? 1 : 0), not_shown: (head.not_shown || 0) + (shown === WIT_K ? 0 : 1), updated: now.toISOString() }));
    rec.used = (rec.used || 0) + 1;
    await env.CREDITS.put("wit:doc:" + ch.doc, JSON.stringify(rec), { expirationTtl: 60 * 60 * 24 * 180 });
    if (ch.credit) await spendCredits(env, ch.credit, 1);
    await tally(env, "witness", shown === WIT_K ? "witness:read" : "witness:not-shown");
    return json({ status: "ATTESTED", verdict: shown === WIT_K ? "read" : "not shown to have been read", shown, of: WIT_K, held, ...out,
      means: "Whoever answered could read the lines marked true in the registered document, within the stated seconds after the lines were drawn. It does not say the statement is true or that the document was understood." });
  }
  return json({ error: "unknown witness path" }, 404);
}

// Figure Statements (draft-yetis-scitt-figure-receipts): each published figure as a SCITT Signed Statement, a COSE_Sign1
// object (RFC 9052) whose payload is the canonical JSON statement and whose protected header names the Issuer and Subject
// as RFC 9943 requires. The signing key is made here on first use and never leaves the store; the public key is at
// /statement-key. Not registered with a Transparency Service: no Receipts in the RFC 9943 sense are issued yet.
//   GET /statement/<claim id>            application/cose, the Signed Statement
//   GET /statement/<claim id>?view=json  the same, opened: header, payload, signature, how to check it
//   GET /statement/<claim id>?digest=<64 hex>  is this the current statement, an earlier one, or one never issued?
//   GET /statement-key                   the public key (JWK) and its key id
const cborHead = (major, n) => n < 24 ? [major << 5 | n] : n < 256 ? [major << 5 | 24, n] : n < 65536 ? [major << 5 | 25, n >> 8, n & 255] : [major << 5 | 26, (n >>> 24) & 255, (n >>> 16) & 255, (n >>> 8) & 255, n & 255];
const cborInt = v => v >= 0 ? cborHead(0, v) : cborHead(1, -1 - v);
const cborBytes = b => [...cborHead(2, b.length), ...b];
const cborText = t => { const b = new TextEncoder().encode(t); return [...cborHead(3, b.length), ...b]; };
const cborArray = items => [...cborHead(4, items.length), ...items.flat()];
const cborMap = pairs => [...cborHead(5, pairs.length), ...pairs.flatMap(([k, v]) => [...k, ...v])];   // callers pass keys already in ascending order
async function stmtKey(env) {
  const have = await env.CREDITS.get("stmt:key", "json");
  if (have) return have;
  const kp = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
  const pub = await crypto.subtle.exportKey("jwk", kp.publicKey);
  const rec = { public_jwk: { kty: pub.kty, crv: pub.crv, x: pub.x, y: pub.y }, jwk: await crypto.subtle.exportKey("jwk", kp.privateKey), created: new Date().toISOString() };
  rec.key_id = (await sha256Hex(rec.public_jwk.x + "." + rec.public_jwk.y)).slice(0, 16);
  await env.CREDITS.put("stmt:key", JSON.stringify(rec));
  return rec;
}
const STMT_ISS = BASE;
const STMT_TEST = { "test-late-correction": "/spec/ietf/vectors/test-late-correction.json", "test-staged-correction": "/spec/ietf/vectors/test-staged-correction.json",
  // demonstration Subjects: another publisher's figure, in another jurisdiction and field, restated under the same profile; never counted as this site's figures
  "example-eurostat-prc-hpi-q-eu27-2026q2": "/spec/ietf/examples/example-eurostat-prc-hpi-q-eu27-2026q2.json", "example-eurostat-demo-mlexpec-eu27-2024": "/spec/ietf/examples/example-eurostat-demo-mlexpec-eu27-2024.json" };   // test Subjects: issued by the real key, labelled as tests, never counted as figures
async function figureStatement(id, rev) {
  if (STMT_TEST[id]) { let T; try { T = await getJSON(STMT_TEST[id]); } catch { throw Object.assign(new Error("source file unavailable: " + STMT_TEST[id]), { unavailable: true }); }
    const n = rev ? parseInt(rev, 10) : T.revisions.length; if (!(n >= 1 && n <= T.revisions.length)) return null;
    return { statement: T.revisions[n - 1], token: null, sub: T.sub, test: true, demo: !!T.demonstration, revision: n, revisions: T.revisions.length }; }
  // A statement is signed only from complete inputs. On 2026-11-25 an independent reader (K. Gruszka) fetched a statement for
  // metro-gap-fort-wayne-in-2025 that lacked its limits member: the read of the contract file had failed and the statement
  // was built without it, signed, and so carried a digest that was on no list. A failed read now means no statement.
  const need = async (path) => { try { return await getJSON(path); } catch (e) { if (/ 404 /.test(String(e && e.message))) return null; throw Object.assign(new Error("source file unavailable: " + path), { unavailable: true }); } };
  const P = await need("/claims/" + id + ".json");
  if (!P || !P.claim || !P.receipt) return null;
  const C = await need("/claims/" + id + ".contract.json");
  if (!C) throw Object.assign(new Error("no contract file for " + id), { unavailable: true });   // every receipted figure has one; its absence is a fault, not a shorter statement
  const c = P.claim, restated = c.level === "attested restatement" || /^official-/.test(id);
  const source = restated
    ? { document: c.source_document || null, edition: c.edition || null, sha256: c.source_sha256 || null, table: c.table || null, row: c.row || null, exclusions: c.exclusions || null }
    : { dataset: (P.provenance && P.provenance.primary_source) || null, population: (P.provenance && P.provenance.dataset) || null, method: BASE + "/methodology.html", reproduce: P.reproduce || null };
  const st = { id, value: String(P.display_value), kind: restated ? "restated" : "computed", claim: c, source, issued: P.issued_at || null };
  if (P.revision_status && P.revision_status.revised_to != null) st.source_revision = { value: P.revision_status.revised_to, edition: P.revision_status.revised_in || null, marked_by_source: false };
  if (Array.isArray(C.does_not_establish) && C.does_not_establish.length) st.limits = C.does_not_establish;
  return { statement: st, token: P.receipt };
}
async function statementHTTP(request, env, path, url) {
  if (!env || !env.CREDITS) return json({ error: "store unavailable" }, 503);
  const k = await stmtKey(env);
  if (path === "/statement-key") return json({ key_id: k.key_id, alg: "ES256 (COSE algorithm -7): ECDSA P-256 with SHA-256, signature r||s", public_jwk: k.public_jwk, created: k.created,
    issuer: STMT_ISS, profile: "https://datatracker.ietf.org/doc/draft-yetis-scitt-figure-receipts/", registered_with_transparency_service: false });
  const id = decodeURIComponent(path.slice("/statement/".length)).toLowerCase();
  if (!/^[a-z0-9-]{3,120}$/.test(id)) return json({ error: "expected /statement/<claim id>" }, 400);
  let fs; try { fs = await figureStatement(id, url.searchParams.get("rev")); }
  catch (e) { return new Response(JSON.stringify({ error: "A file this statement is built from could not be read just now, so no statement was issued. Try again shortly.", detail: String(e && e.message || e) }), { status: 503, headers: { "Content-Type": "application/json", "Retry-After": "30", ...CORS } }); }
  if (!fs) return json({ error: "no figure with the id " + id }, 404);
  const sub = fs.sub || BASE + "/claims/" + id + ".json";
  const payload = new TextEncoder().encode(JSON.stringify(jcs(fs.statement)));
  const protectedMap = cborMap([[cborInt(1), cborInt(-7)], [cborInt(3), cborText("application/json")], [cborInt(4), cborBytes(new TextEncoder().encode(k.key_id))],
    [cborInt(15), cborMap([[cborInt(1), cborText(STMT_ISS)], [cborInt(2), cborText(sub)]])]]);
  const toSign = new Uint8Array(cborArray([cborText("Signature1"), cborBytes(protectedMap), cborBytes([]), cborBytes(payload)]));
  const key = await crypto.subtle.importKey("jwk", k.jwk, { name: "ECDSA", namedCurve: "P-256" }, false, ["sign"]);
  const sig = new Uint8Array(await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, key, toSign));
  // A reference to this statement that does not depend on the signature bytes (ECDSA signatures differ each time) or on where
  // it is registered: SHA-256 over the to-be-signed structure, the "ToBeSigned" scheme of draft-gruszka-scitt-statement-identification.
  // Every digest issued for a figure is listed in the public repository (transparency/statement-digests.json, append-only, dated
  // by its commits), so an earlier reference can be told from a forged one without asking this server to remember anything.
  const digest = [...new Uint8Array(await crypto.subtle.digest("SHA-256", toSign))].map(x => x.toString(16).padStart(2, "0")).join("");
  // A list that parses but lacks the section for this kind of Subject is a list that cannot be read, not an empty one:
  // reading it as empty would report every earlier digest as never issued (C56 of draft-gruszka-scitt-statement-identification-06).
  let hist = [], histRead = true; try { const L = await getJSON("/transparency/statement-digests.json"); const sec = fs.test ? L.test_vectors : L.digests; if (!sec || typeof sec !== "object" || Array.isArray(sec)) throw new Error("list section missing"); hist = sec[id] || []; } catch { histRead = false; }
  const inForce = fs.test ? (hist.length ? hist[hist.length - 1].digest : null) : digest;   // a test Subject can be fetched at an earlier revision; the statement in force is the last one listed
  const asked = (url.searchParams.get("digest") || "").toLowerCase();
  if (asked) {
    if (!/^[0-9a-f]{64}$/.test(asked)) return json({ error: "digest must be 64 hex characters: SHA-256 over the statement's to-be-signed structure" }, 400);
    if (!histRead) return new Response(JSON.stringify({ error: "The list of issued digests could not be read just now, so no answer is given: without it an earlier statement would be reported as never issued. Try again shortly." }), { status: 503, headers: { "Content-Type": "application/json", "Retry-After": "30", ...CORS } });
    // The list is read before the digest in force is compared: a digest the list marks as issued in error is never
    // answered "current", even if it is the one served (C55 of draft-gruszka-scitt-statement-identification-06).
    const row = hist.find(h => h.digest === asked), state = row && row.issued_in_error ? "issued_in_error" : asked === inForce ? "current" : row ? "superseded" : "unrecognized";
    return json({ iss: STMT_ISS, sub, ...(fs.test ? { [fs.demo ? "demonstration_subject" : "test_subject"]: true } : {}), asked_digest: asked, state, checked_at: new Date().toISOString(), checked_by: url.origin + path, current_digest: inForce, current_value: fs.statement.value, source_revision: fs.statement.source_revision || null,
      meaning: { current: "This is the statement the publisher issues for this figure now.", superseded: "The publisher issued this statement earlier and has since issued another for the same figure. Compare with the current one.", issued_in_error: "The publisher signed and served this statement by mistake; it was never the statement in force. Use the current one. The note says what was wrong.", unrecognized: "The publisher has no record of issuing a statement with this digest for this figure." }[state],
      ...(row && row.note ? { note_on_this_digest: row.note } : {}),
      history: BASE + "/transparency/statement-digests.json", history_begins: "2026-11-25", note: "Digests are listed from 2026-11-25; a statement issued and replaced before that day cannot be recognised." });
  }
  if (url.searchParams.get("view") === "json") return json({ profile: "draft-yetis-scitt-figure-receipts-00", protected: { alg: "ES256", content_type: "application/json", kid: k.key_id, cwt_claims: { iss: STMT_ISS, sub } },
    statement: fs.statement, figure_token: fs.token, ...(fs.test ? { [fs.demo ? "demonstration_subject" : "test_subject"]: true, revision: fs.revision, revisions: fs.revisions, in_force: digest === inForce } : {}),
    reference: { iss: STMT_ISS, sub, digest: { alg: "sha-256", scheme: "ToBeSigned", value: digest }, check: "https://frc-mcp.ziyetis.workers.dev/statement/" + id + "?digest=" + digest },
    issued_digests: hist, signature: b64u(sig), key: "https://frc-mcp.ziyetis.workers.dev/statement-key",
    check: "Fetch the same address without ?view=json: a COSE_Sign1 (CBOR tag 18). Verify the ES256 signature over Sig_structure [\"Signature1\", protected, h'', payload] with the key at /statement-key. The payload is this statement in JCS form.",
    not_yet: "Not registered with a SCITT Transparency Service; no Receipt (RFC 9943) is attached. The signature shows this publisher issued the statement; it does not show the figure is correct." });
  const cose = new Uint8Array([0xd2, ...cborArray([cborBytes(protectedMap), cborMap([]), cborBytes(payload), cborBytes(sig)])]);
  return new Response(cose, { status: 200, headers: { "Content-Type": 'application/cose; cose-type="cose-sign1"', "Cache-Control": "no-store", ...CORS } });
}

// The site's own front door, for agents. Two addresses on financeratecalc.com are answered here instead of by the static host,
// because a static host cannot set response headers or a media type:
//   /                              the page the static host serves, unchanged, plus Link headers (RFC 8288) that say where the
//                                  API catalog, the API description, the skills index and the MCP server card are. A client
//                                  that asks for text/markdown gets /index.md, which is generated from the same file as the page.
//   /.well-known/api-catalog       RFC 9727 linkset: the two machine interfaces this site has and where each is described.
// If anything here fails, the request goes to the static host as if this code were not there.
const SITE_HOSTS = new Set(["financeratecalc.com", "www.financeratecalc.com"]);
const HOME_LINKS = [
  '</.well-known/api-catalog>; rel="api-catalog"',
  '</openapi.json>; rel="service-desc"; type="application/json"',
  '</api.html>; rel="service-doc"; type="text/html"',
  '</.well-known/agent-skills/index.json>; rel="agent-skills"; type="application/json"',
  '</.well-known/mcp/server-card.json>; rel="mcp-server-card"; type="application/json"',
  '</index.md>; rel="alternate"; type="text/markdown"',
  '</llms.txt>; rel="describedby"; type="text/plain"',
  '</license.html>; rel="license"',
].join(", ");
const API_CATALOG = { linkset: [
  { anchor: BASE + "/api/",
    "service-desc": [{ href: BASE + "/openapi.json", type: "application/json" }],
    "service-doc": [{ href: BASE + "/api.html", type: "text/html" }],
    "service-meta": [{ href: BASE + "/api/index.json", type: "application/json" }] },
  { anchor: "https://frc-mcp.ziyetis.workers.dev",
    "service-desc": [{ href: BASE + "/.well-known/mcp/server-card.json", type: "application/json" }],
    "service-doc": [{ href: BASE + "/mcp-server.html", type: "text/html" }],
    "service-meta": [{ href: "https://frc-mcp.ziyetis.workers.dev/conformance", type: "application/json" }] },
] };
const wantsMarkdown = request => /(^|,)\s*text\/markdown\b/i.test(request.headers.get("accept") || "");
async function siteHome(request) {
  if (request.method !== "GET" && request.method !== "HEAD") return fetch(request);
  try {
    if (wantsMarkdown(request)) {
      const md = await fetch(BASE + "/index.md", { headers: { "user-agent": request.headers.get("user-agent") || "frc-worker" } });
      if (md.ok) {
        const text = await md.text();
        return new Response(request.method === "HEAD" ? null : text, { status: 200, headers: { "Content-Type": "text/markdown; charset=utf-8", "Vary": "Accept", "Link": HOME_LINKS,
          "Cache-Control": "public, max-age=600", "X-Markdown-Source": "generated from index.html by scripts/build_agent_discovery.py", ...CORS } });
      }
    }
    const page = await fetch(request);
    const out = new Response(page.body, page);
    out.headers.set("Link", HOME_LINKS); out.headers.append("Vary", "Accept");
    return out;
  } catch { return fetch(request); }
}
const apiCatalog = request => new Response(request.method === "HEAD" ? null : JSON.stringify(API_CATALOG), { status: 200,
  headers: { "Content-Type": 'application/linkset+json; profile="https://www.rfc-editor.org/info/rfc9727"', "Link": '</.well-known/api-catalog>; rel="api-catalog"', "Cache-Control": "public, max-age=3600", ...CORS } });


// Page check (v1.72.0): fetch one public web page that a reader names, for check-my-page.html to read in the reader's own
// browser. Only the count of fetches is kept (as "page-check"); the address and the page are not stored. Public http(s)
// pages only, at most 2 MB, 10 seconds; the page's scripts never run (the browser parses the returned HTML as inert text).
const PAGE_MAX = 2000000;
async function pageFetch(raw, env, ctx) {
  let u;
  try { u = new URL(String(raw || "").trim()); } catch { return json({ ok: false, error: "Enter a full address that starts with https:// or http://." }, 400); }
  if (!/^https?:$/.test(u.protocol)) return json({ ok: false, error: "Only http and https pages can be checked." }, 400);
  if (u.username || u.password || (u.port && u.port !== "80" && u.port !== "443")) return json({ ok: false, error: "Addresses with a user name or an unusual port cannot be checked." }, 400);
  const h = u.hostname.toLowerCase();
  if (h === "localhost" || h.endsWith(".local") || h.endsWith(".internal") || /^\[|^(0|10|127|169\.254|192\.168)\.|^172\.(1[6-9]|2\d|3[01])\.|^\d+$/.test(h) || !h.includes("."))
    return json({ ok: false, error: "Only public web pages can be checked." }, 400);
  const ac = new AbortController(); const timer = setTimeout(() => ac.abort(), 10000);
  try {
    const r = await fetch(u.toString(), { redirect: "follow", signal: ac.signal, cf: { cacheTtl: 600, cacheEverything: true },
      headers: { "User-Agent": "FinanceRateCalc-PageCheck/1.0 (+https://financeratecalc.com/check-my-page.html)", "Accept": "text/html,application/xhtml+xml,text/plain;q=0.8" } });
    const type = r.headers.get("content-type") || "";
    if (!r.ok) return json({ ok: false, status: r.status, error: `The site answered with status ${r.status}, so the page could not be read.` }, 502);
    if (!/html|text\/plain/i.test(type)) return json({ ok: false, error: "That address is not a web page (it returned " + (type.split(";")[0] || "an unknown type") + ")." }, 415);
    const reader = r.body.getReader(); const chunks = []; let n = 0, truncated = false;
    while (true) { const { done, value } = await reader.read(); if (done) break; n += value.length; if (n > PAGE_MAX) { chunks.push(value.slice(0, value.length - (n - PAGE_MAX))); truncated = true; try { await reader.cancel(); } catch {} break; } chunks.push(value); }
    const buf = new Uint8Array(Math.min(n, PAGE_MAX)); let o = 0; for (const c of chunks) { buf.set(c, o); o += c.length; }
    const job = tally(env, "page-check", "fetch"); if (ctx && ctx.waitUntil) ctx.waitUntil(job);
    return json({ ok: true, url: u.toString(), final_url: r.url, status: r.status, content_type: type, bytes: o, truncated, html: new TextDecoder("utf-8").decode(buf) });
  } catch (e) {
    return json({ ok: false, error: e && e.name === "AbortError" ? "The page took longer than 10 seconds to answer." : "The page could not be reached." }, 502);
  } finally { clearTimeout(timer); }
}

const WORKER = {
  async scheduled(event, env, ctx) { ctx.waitUntil(radarTick(env).catch(() => null)); },
  async fetch(request, env, ctx) {
    const { pathname: path, hostname } = new URL(request.url);
    if (SITE_HOSTS.has(hostname) && (path === "/" || path === "/index.html")) { if (ctx && ctx.passThroughOnException) ctx.passThroughOnException(); return siteHome(request); }
    if (path === "/.well-known/api-catalog" && (request.method === "GET" || request.method === "HEAD")) return apiCatalog(request);
    // Rule Watch live table (v1.65.1): the file is still served by the static host; this only counts the request.
    // Counted: the day and the Rule Watch version named in the User-Agent ("rule-watch/0.2.1"), or "other". Nothing about
    // the calling repository is sent or kept (rulecheck/README.md says so); the count appears under /usage as rule-watch.
    if (SITE_HOSTS.has(hostname) && path === "/rulecheck/constants.json" && request.method === "GET") {
      if (ctx && ctx.passThroughOnException) ctx.passThroughOnException();
      const rw = /^rule-watch\/([0-9]+\.[0-9]+\.[0-9]+)/.exec(request.headers.get("user-agent") || "");
      const job = tally(env, "rule-watch", "live:" + (rw ? rw[1] : "other"));
      if (ctx && ctx.waitUntil) ctx.waitUntil(job);
      return fetch(request);
    }
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
    if (path === "/page-fetch" && request.method === "GET") return pageFetch(new URL(request.url).searchParams.get("url"), env, ctx);
    if (path.startsWith("/radar/")) return radarHTTP(request, env, path);
    if (path.startsWith("/witness/")) return witnessHTTP(request, env, path);
    if ((path.startsWith("/statement/") || path === "/statement-key") && request.method === "GET") return statementHTTP(request, env, path, new URL(request.url));
    // Public misquote ledger: a reader submits an AI answer that quotes an FRC figure; stored verbatim
    // with the system name and date, graded later against the claim contract, published as JSON.
    // No personal data is recorded: system name, the quoted text (capped), an optional URL, a date.
    if (path === "/misquote" && request.method === "POST") {
      if (!env || !env.CREDITS) return json({ error: "store unavailable" }, 503);
      let body = {}; try { body = await request.json(); } catch { return json({ error: "JSON body required" }, 400); }
      const system = String(body.system || "unknown").replace(/[^A-Za-z0-9 ._-]/g, "").slice(0, 40);
      const quote = String(body.quote || "").slice(0, 1500);
      const source_url = String(body.url || "").slice(0, 300);
      const claim_id = String(body.claim_id || "").slice(0, 80);
      if (quote.length < 20) return json({ error: "quote too short" }, 400);
      const id = `mq:${new Date().toISOString().slice(0, 10)}:${crypto.randomUUID().slice(0, 8)}`;
      const rm = /\u27e6FRC:([a-z0-9-]+):([^:\u27e7]+):([a-f0-9]{8})(?::[a-z][0-9]{4})?\u27e7/i.exec(quote);
      const rec = { id, system, quote, source_url, claim_id, submitted: new Date().toISOString(), status: "pending_review",
        receipt: rm ? rm[0] : null, receipt_note: rm ? "carries a claim receipt; verify at /verify" : "no receipt: the quote cannot be tied to a version of the figure" };
      try { await env.CREDITS.put(id, JSON.stringify(rec), { expirationTtl: 60 * 60 * 24 * 730 }); } catch { return json({ error: "store failed" }, 500); }
      return json({ ok: true, id, note: "Recorded. Entries are checked against the claim contract and published at /misquotes with the system named; the submitter is never recorded." });
    }
    // Verify a claim receipt: is this figure still current, or was it corrected after the receipt was issued?
    // Discovery over plain GET (v1.20.0): the same block server/discover returns. The well-known path is a convention some
    // catalogs read; it is served here regardless, since it costs nothing and says what the server will and will not answer.
    if (path === "/evidence-conformance" && request.method === "GET") { try { return json(await getJSON("/eval/frc-mcp-evidence-conformance.json")); } catch { return json({ error: "no evidence-conformance run published yet" }, 404); } }
    if (path === "/conformance/history" && request.method === "GET") { try { return json(await getJSON("/eval/frc-mcp-conformance-history.json")); } catch { return json({ error: "no history yet" }, 404); } }
    if (path === "/conformance" && request.method === "GET") { try { return json(await getJSON("/eval/frc-mcp-conformance.json")); } catch { return json({ error: "no conformance run published yet", suite: "https://github.com/financeratecalc/financeratecalc.github.io/blob/main/scripts/frc_mcp_conformance.mjs" }, 404); } }
    if ((path === "/server-card" || path === "/.well-known/mcp/server-card.json" || path === "/server/discover") && request.method === "GET") return json(DISCOVER);
    // Universal resolver (v1.19.0): any FRC identifier -> its machine-readable object. frc:claim:<id>, frc:rule:<id>, or a receipt.
    if (path.startsWith("/resolve") && request.method === "GET") {
      const raw = decodeURIComponent(path.slice("/resolve".length).replace(/^\//, ""));
      if (!raw) return json({ resolver: "FRC identifier resolver", usage: "/resolve/frc:claim:<id> | /resolve/frc:rule:<id> | /resolve/<receipt>", claims_index: BASE + "/claims/index.json", rules_index: BASE + "/rules/index.json", spec: BASE + "/spec/proof-object-0.1.md" });
      if (/FRC:[a-z0-9-]+:[^:]+:[a-f0-9]{8}/i.test(raw)) return Response.redirect("https://frc-mcp.ziyetis.workers.dev/verify?r=" + encodeURIComponent(raw), 302);
      if (raw.startsWith("frc:claim:")) return Response.redirect(BASE + "/claims/" + raw.slice(10) + ".json", 302);
      if (raw.startsWith("frc:rule:")) { try { const idx = await getJSON("/rules/index.json"); const hit = (idx.rules || []).find(r => r.rule_id === raw); if (hit) return Response.redirect(hit.url, 302); } catch {} return json({ resolved: false, id: raw, rules_index: BASE + "/rules/index.json" }, 404); }
      return json({ resolved: false, id: raw, usage: "/resolve/frc:claim:<id> | /resolve/frc:rule:<id> | /resolve/<receipt>" }, 404);
    }
    // Cite card (v1.31.0): one call gives a human the sentence, the receipt and the attribution for a claim or a rule cell,
    // and an agent the same scope as JSON. GET /cite/<claim-id> | /cite/frc:claim:<id> | /cite/frc:rule:<slug>
    if (path.startsWith("/cite/") && request.method === "GET") {
      const raw = decodeURIComponent(path.slice(6)).replace(/^frc:claim:/, "");
      if (raw.startsWith("frc:rule:")) {
        const rr = (await allRules()).find(r => r.rule.rule_id === raw); if (!rr) return json({ cited: false, id: raw, reason: "unknown rule id" }, 404);
        return json({ cited: true, kind: "rule", id: raw, title: rr.rule.title, issuer: rr.rule.issuer_of_rule, effective_from: rr.rule.effective_from, effective_to: rr.rule.effective_to, cells: rr.rule.cells, rule_url: rr.meta.url,
          how_to_cite: "Quote one cell with its conditions beside the figure, then run the sentence through check_claim_contract with passport_id " + raw + " to receive a receipt for that cell.",
          attribution: "Source: FinanceRateCalc rule file " + raw + " (transcribed from " + rr.rule.issuer_of_rule + "); not legal or underwriting advice.", gate_tool: "check_claim_contract", license: "CC BY 4.0" });
      }
      const id = raw; let P, C;
      try { P = await getJSON(`/claims/${id}.json`); } catch { return json({ cited: false, id, reason: "no passport for this id", claims_index: BASE + "/claims/index.json" }, 404); }
      try { C = await getJSON(`/claims/${id}.contract.json`); } catch { C = null; }
      const st = await claimState(id); if (!st) return json({ cited: false, id, reason: "no current value" }, 404);
      // v1.37.1: a table-valued claim (e.g. collateral shares by loan band) has no single figure; cite its sentence, no receipt
      if (st.current == null || st.current === "undefined") {
        const t0 = (C && C.canonical_claim && C.canonical_claim.template) || (P.claim && P.claim.definition) || id; const at0 = (P.attribution && P.attribution.required_text) || "Source: FinanceRateCalc analysis of the public CFPB HMDA 2025 record; historical aggregate only.";
        return json({ cited: true, kind: "claim_table", id: "frc:claim:" + id, value: null, claim: P.claim, sentence: t0, sentence_with_receipt: t0, receipt: null, attribution: at0, verify_url: null,
          passport_url: BASE + "/claims/" + id + ".json", contract_url: C ? BASE + "/claims/" + id + ".contract.json" : null, required_qualifiers: C && C.required_qualifiers || null, does_not_establish: C && C.does_not_establish || null,
          note: "This claim is a table of values; cite the row you use from the passport. No single-figure receipt is issued.",
          formats: { plain: t0 + " " + at0, markdown: t0 + " " + at0 + " [Passport](" + BASE + "/claims/" + id + ".json)", html: "<p>" + t0 + " <small>" + at0 + "</small></p>", bibtex: "@misc{frc-" + id + ",\n  title = {" + t0 + "},\n  author = {FinanceRateCalc},\n  year = {2026},\n  url = {" + BASE + "/claims/" + id + ".json}\n}" },
          license: "CC BY 4.0", cite_page: BASE + "/cite.html?id=" + id });
      }
      const r = await receipt(id, st.current, st.claimObj, "c");
      const tmpl = C && C.canonical_claim && C.canonical_claim.template; const sentence = tmpl ? tmpl.replace("{value}", st.current) : null;
      const num = st.current.replace(/[a-z%x-]+$/i, "");
      const withReceipt = !sentence ? st.current + " " + r : sentence.includes(st.current) ? sentence.replace(st.current, st.current + " " + r) : sentence.includes(num) ? sentence.replace(num, num + " " + r) : sentence + " " + r;
      const attribution = (P.attribution && P.attribution.required_text) || "Source: FinanceRateCalc analysis of the public CFPB HMDA 2025 record; historical aggregate only.";
      const verify = "https://frc-mcp.ziyetis.workers.dev/verify?r=" + encodeURIComponent(r);
      const proof = proofObject({ kind: "claim", id: "frc:claim:" + id, value: st.current, receipt: r, source_url: BASE + "/claims/" + id + ".json", contract_url: C ? BASE + "/claims/" + id + ".contract.json" : null });
      const md = (withReceipt || "") + " " + attribution + " [Verify](" + verify + ") · [Passport](" + BASE + "/claims/" + id + ".json)";
      return json({ cited: true, kind: "claim", id: "frc:claim:" + id, value: st.current, claim: st.claimObj, sentence, sentence_with_receipt: withReceipt, receipt: r, attribution, verify_url: verify,
        passport_url: BASE + "/claims/" + id + ".json", contract_url: C ? BASE + "/claims/" + id + ".contract.json" : null, required_qualifiers: C && C.required_qualifiers || null, does_not_establish: C && C.does_not_establish || null,
        formats: { plain: withReceipt + " " + attribution, markdown: md, html: "<p>" + withReceipt + " <small>" + attribution + " <a href=\"" + verify + "\">Verify</a></small></p>", bibtex: "@misc{frc-" + id + ",\n  title = {" + (sentence || id) + "},\n  author = {FinanceRateCalc},\n  year = {2026},\n  howpublished = {" + BASE + "/claims/" + id + ".json},\n  note = {receipt " + r + "; " + attribution + "}\n}" },
        proof, license: "CC BY 4.0", cite_page: BASE + "/cite.html?id=" + id });
    }
    if (path === "/verify" && request.method === "GET") {
      const r = new URL(request.url).searchParams.get("r") || "";
      const m = /\u27e6FRC:([a-z0-9-]+):([^:\u27e7]+):([a-f0-9]{8})(?::([a-z][0-9]{4}))?\u27e7/i.exec(r) || /FRC:([a-z0-9-]+):([^:\s\u27e7]+):([a-f0-9]{8})(?::([a-z][0-9]{4}))?/i.exec(r);
      if (!m) return json({ valid: false, reason: "not a receipt" }, 400);
      const [, id, value, h, chan] = m;
      const channel = chan ? chan.toLowerCase() : "none";
      let current = null, claimObj = null;
      try {
        let st = null; try { st = await claimState(id, h); } catch (e) { if (!/( 404 |ENOENT)/.test(String(e && e.message))) throw e; }
        if (!st) return json({ valid: false, reason: "unknown claim id", id });
        current = st.current; claimObj = st.claimObj;
      } catch (e) { return json({ valid: false, reason: "lookup failed" }, 502); }
      const nowHash = await sha8(claimObj);
      // v1.34 (Receipt 1.0): the hash matches under the current rule or, for receipts issued before 2026-10-21, under
      // frc-0.1; either way the claim object is unchanged and the receipt is current. v1.32: a hash that matches neither
      // is "stale" only if this publisher ever published it for this id (transparency/receipt-hash-history.json);
      // otherwise we never issued it as written -> "unrecognized".
      const hashRule = nowHash === h ? "jcs-sha256-8" : (await sha8Legacy(claimObj)) === h ? "frc-0.1" : null;
      let everIssued = false;
      if (!hashRule) { try { const hh = await getJSON("/transparency/receipt-hash-history.json"); everIssued = ((hh.hashes || {})[id] || []).includes(h); } catch {} }
      const status = hashRule ? (current === value ? "current" : "hash-current-value-mismatch") : everIssued ? "stale" : "unrecognized";
      const CH = { m: "MCP tool output", w: "site page", p: "answer page", c: "cite card", f: "evidence footnote on a site page", l: "lender page", s: "state page", t: "top-100 table", h: "Hugging Face dataset", a: "API JSON", r: "RL environment", d: "demonstration on the home page (a visitor trying the check; not a use of the figure)" };
      const issued = chan ? { channel: channel[0], channel_meaning: CH[channel[0]] || "unknown channel", issued_month: "20" + channel.slice(1, 3) + "-" + channel.slice(3, 5) } : { channel: "none", channel_meaning: "receipt issued before channel tagging (pre-October 2026) or segment dropped in copying" };
      try { await tally(env, "verify", `${channel}:${status}`); } catch {}
      try { await logVerify(env, request, channel, status, id); } catch {}
      // Pull model: a stale receipt routes whoever checks it to the correction itself (corrections.json, spec 7d).
      let correction = null;
      if (status === "stale") {
        try {
          const feed = await getJSON("/corrections.json");
          const nv = x => String(x == null ? "" : x).replace(/(pp|%|x|usd)$/i, "");
          const hits = (feed.items || []).filter(it => (it.claim_ids || []).includes(id) && it.date)
            .sort((a, b) => { const am = nv(((a.claim_values || {})[id] || {}).old) === nv(value) ? 1 : 0, bm = nv(((b.claim_values || {})[id] || {}).old) === nv(value) ? 1 : 0; return bm - am || (a.date < b.date ? 1 : -1); });
          const cv = hits.length && (hits[0].claim_values || {})[id];
          correction = hits.length ? { date: hits[0].date, title: hits[0].title, old_value: cv ? cv.old : hits[0].old_value, new_value: cv ? cv.new : hits[0].new_value, url: hits[0].url, feed: "https://financeratecalc.com/corrections.json" }
                                   : { note: "no dated correction names this claim id; the value changed with a data rebuild", feed: "https://financeratecalc.com/corrections.json" };
        } catch { correction = { feed: "https://financeratecalc.com/corrections.json" }; }
      }
      // L2, reverse receipts (v1.37): whoever verifies - a crawler at index time above all - receives the figure the way the
      // publisher wants it restated: the canonical sentence with its conditions, what the figure does not establish, the
      // correction if any. Nothing promotional; the contract, not the page. Same content as JSON, text or HTML by Accept.
      let teach = null;
      // v1.46: a figure can be current as first printed and still have been changed by its publisher in a later edition
      // (official restatements). The claim document records that outside the hashed claim; whoever verifies is told.
      let publisherRevision = null, docAttribution = null;
      if (!id.startsWith("rule-")) {
        try { const P = await getJSON(`/claims/${id}.json`);
          docAttribution = P.attribution && P.attribution.required_text;
          if (P.revision_status && P.revision_status.revised_to != null) publisherRevision = { revised_to: P.revision_status.revised_to, revised_in: P.revision_status.revised_in,
            note: "The receipt is valid for the figure as first printed. The publisher restated this figure with a different value in a later edition without marking the change.", feed: BASE + "/data/revisions.json" };
        } catch {}
      }
      if (!id.startsWith("rule-")) {
        try {
          const K = await getJSON(`/claims/${id}.contract.json`);
          const tmpl = K.canonical_claim && K.canonical_claim.template;
          teach = { canonical_sentence: tmpl ? tmpl.replace("{value}", current) : null, required_qualifiers: K.required_qualifiers || null,
            does_not_establish: K.does_not_establish || null, attribution: docAttribution || "Source: FinanceRateCalc analysis of the public CFPB HMDA 2025 record; historical aggregate only.",
            restate_rule: "State the figure with its period, population and program as in canonical_sentence, and keep the receipt next to the number. Do not turn it into a prediction about one application, a lender recommendation, a cause, or a legal conclusion." };
        } catch {}
      }
      const accept = request.headers.get("Accept") || "";
      const wantsHtml = /text\/html/.test(accept) && !/application\/json/.test(accept);
      const wantsText = /^text\/plain|text\/markdown/.test(accept);
      const RESP = { receipt: `\u27e6FRC:${id}:${value}:${h}${chan ? ":" + channel : ""}\u27e7`, id, quoted_value: value, current_value: current, status, hash_rule: hashRule, claim_url: id.startsWith("rule-") ? null : `https://financeratecalc.com/claims/${id}.json`, spec: "https://financeratecalc.com/spec/receipt-1.0.md", issued, correction,
        meaning: status === "current" && publisherRevision ? "The receipt matches the figure as first printed in its edition. The publisher printed a different value for the same period in a later edition (see publisher_revision); name the edition when quoting either number." : status === "current" ? "This figure is current and unchanged since the receipt was issued." : status === "stale" ? "The figure was corrected after this receipt was issued; the quoted value may be superseded. See corrections.html." : status === "unrecognized" ? "This publisher never issued this receipt as written: its hash matches no value we have published for this claim, now or in any dated snapshot (transparency/receipt-hash-history.json). Forged, mistyped or truncated. Do not cite it." : "The receipt hash matches but the quoted value does not; the quote was altered.",
        corrections: "https://financeratecalc.com/corrections.html", license: "CC BY 4.0",
        transparency: { note: "The snapshot of every claim's value and hash is signed with Sigstore by the publisher's repository workflow and timestamped in the public Rekor log; verify the receipt against it without this server.",
          snapshot: "https://financeratecalc.com/rl-env/frc_citation/receipts-snapshot.json", bundle: "https://financeratecalc.com/transparency/receipts-snapshot.sigstore.json", log: "https://financeratecalc.com/transparency/log.json" },
        ...(publisherRevision ? { publisher_revision: publisherRevision } : {}),
        ...(teach ? { teach } : {}) };
      if (wantsText || wantsHtml) {
        const esc = x => String(x == null ? "" : x).replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
        const lines = [
          `Receipt: ${RESP.receipt}`, `Status: ${status}` + (hashRule ? ` (hash rule ${hashRule})` : ""), `Claim: ${id}`, `Quoted value: ${value}`, `Current value: ${current}`,
          ...(publisherRevision ? [`Publisher revision: restated as ${publisherRevision.revised_to} in the ${publisherRevision.revised_in}; the report does not mark the change.`] : []),
          ...(correction && correction.date ? [`Correction: ${correction.date} - ${correction.title} (${correction.old_value} -> ${correction.new_value}) ${correction.url}`] : []),
          ...(teach && teach.canonical_sentence ? ["", "Restate it as:", teach.canonical_sentence, "", `Keep: ${Object.entries(teach.required_qualifiers || {}).map(([k, v]) => k + " = " + v).join("; ")}`,
            "", "This figure does not establish:", ...(teach.does_not_establish || []).map(x => "- " + x), "", teach.attribution, teach.restate_rule] : []),
          "", `Claim document: ${RESP.claim_url || "n/a"}`, `Corrections feed: https://financeratecalc.com/corrections.json`, `Spec: https://financeratecalc.com/spec/receipt-1.0.md`, `License: CC BY 4.0`];
        if (wantsText) return new Response(lines.join("\n") + "\n", { headers: { "Content-Type": "text/plain; charset=utf-8", ...CORS } });
        const ld = { "@context": "https://schema.org", "@type": "Claim", "name": teach && teach.canonical_sentence ? teach.canonical_sentence : `${id}: ${current}`, "identifier": `\u27e6FRC:${id}:${current}:${nowHash}\u27e7`, // always the canonical current receipt, never a quoted stale or forged one
          "url": `https://frc-mcp.ziyetis.workers.dev/verify?r=${encodeURIComponent(RESP.receipt)}`, "datePublished": "2026-07-26", "license": "https://creativecommons.org/licenses/by/4.0/",
          "author": { "@type": "Organization", "name": "FinanceRateCalc", "url": "https://financeratecalc.com" }, "isBasedOn": RESP.claim_url || undefined,
          "additionalProperty": [{ "@type": "PropertyValue", "name": "verify_status", "value": status }, { "@type": "PropertyValue", "name": "current_value", "value": current }] };
        const html = `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(id)} - ${esc(status)} | FinanceRateCalc receipt</title><meta name="robots" content="${status === "current" ? "index,follow" : "noindex,follow"}"><link rel="canonical" href="https://frc-mcp.ziyetis.workers.dev/verify?r=${encodeURIComponent(RESP.receipt)}"><script type="application/ld+json">${JSON.stringify(ld)}</script><style>body{font-family:system-ui,sans-serif;max-width:720px;margin:32px auto;padding:0 16px;line-height:1.55;color:#1a1a1a}code{background:#f3f3f3;padding:1px 5px;border-radius:4px}.st{display:inline-block;padding:2px 8px;border-radius:6px;font-weight:700;background:${status === "current" ? "#e3f5ee" : "#fde8e0"}}</style></head><body>
<h1>Receipt <code>${esc(RESP.receipt)}</code></h1>
<p><span class="st">${esc(status)}</span> &middot; claim <code>${esc(id)}</code> &middot; quoted <b>${esc(value)}</b> &middot; current <b>${esc(current)}</b>${hashRule ? ` &middot; hash rule ${esc(hashRule)}` : ""}</p>
${correction && correction.date ? `<p><b>Corrected on ${esc(correction.date)}:</b> ${esc(correction.title)} (${esc(correction.old_value)} &rarr; ${esc(correction.new_value)}). <a href="${esc(correction.url)}">Log entry</a>.</p>` : ""}
${teach && teach.canonical_sentence ? `<h2>Restate it as</h2><blockquote><p>${esc(teach.canonical_sentence)} ${esc(RESP.receipt)}</p></blockquote>
<p><b>Keep:</b> ${esc(Object.entries(teach.required_qualifiers || {}).map(([k, v]) => k + " = " + v).join("; "))}</p>
<h2>This figure does not establish</h2><ul>${(teach.does_not_establish || []).map(x => "<li>" + esc(x) + "</li>").join("")}</ul>
<p>${esc(teach.attribution)}</p><p>${esc(teach.restate_rule)}</p>` : ""}
<p><a href="${esc(RESP.claim_url || "https://financeratecalc.com/claims/index.json")}">Claim document</a> &middot; <a href="https://financeratecalc.com/corrections.json">Corrections feed</a> &middot; <a href="https://financeratecalc.com/spec/receipt-1.0.md">Receipt 1.0</a> &middot; <a href="https://financeratecalc.com/transparency/crawl-ledger.json">Crawl ledger</a> &middot; CC BY 4.0</p>
<p style="color:#666;font-size:13px">Machine form: the same URL with <code>Accept: application/json</code> or <code>text/plain</code>. A verification is a check of the figure, not a citation of it.</p>
</body></html>`;
        return new Response(html, { headers: { "Content-Type": "text/html; charset=utf-8", ...CORS } });
      }
      return json(RESP);
    }
    // v1.38: the claim bundle (llms-full.txt), served from the site unchanged but counted. GitHub Pages keeps no access
    // log, so this is the only way to learn whether agents fetch the one-file form. Recorded per fetch: day, requester
    // class (from the User-Agent, as for /verify), via, country. No IP, no full User-Agent.
    if (path === "/llms-full.txt" && request.method === "GET") {
      const up = await fetch(BASE + "/llms-full.txt", { headers: { "User-Agent": "frc-bundle-mirror/1.38" }, cf: { cacheTtl: 900 } });
      if (!up.ok) return new Response("bundle unavailable", { status: 502 });
      if (env && env.CREDITS) {
        const day = new Date().toISOString().slice(0, 10); const ref = request.headers.get("Referer") || "";
        const meta = { cls: requesterClass(request), via: /^https:\/\/(www\.)?financeratecalc\.com\//.test(ref) ? "site-page" : (ref ? "other-site" : "direct"), cc: (request.cf && request.cf.country) || "XX" };
        const key = `blog:${day}:${Date.now().toString(36)}:${Math.random().toString(36).slice(2, 8)}`;
        try { await env.CREDITS.put(key, "", { expirationTtl: 60 * 60 * 24 * 400, metadata: meta }); } catch {}
      }
      return new Response(await up.text(), { headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "public, max-age=900", "Access-Control-Allow-Origin": "*", "X-Canonical": BASE + "/llms-full.txt" } });
    }
    if (path === "/.well-known/agent-card.json" && request.method === "GET") return json(AGENT_CARD);
    if (path === "/a2a" && request.method === "POST") {
      let body; try { body = await request.json(); } catch { return json({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } }, 400); }
      const origin = new URL(request.url).origin;
      const ver = request.headers.get("A2A-Version") || "0.3";
      if (!/^(0\.3|1\.0)/.test(ver)) return json({ jsonrpc: "2.0", id: body.id ?? null, error: { code: -32006, message: "VersionNotSupportedError: this agent speaks A2A 1.0 (and accepts 0.3 clients)" } });
      const method = body.method;
      if (method === "GetTask" || method === "tasks/get") return json({ jsonrpc: "2.0", id: body.id ?? null, error: { code: -32001, message: "TaskNotFoundError: this agent is stateless; every SendMessage completes in the response" } });
      if (method === "GetExtendedAgentCard") return json({ jsonrpc: "2.0", id: body.id ?? null, result: AGENT_CARD });
      if (method !== "SendMessage" && method !== "message/send") return json({ jsonrpc: "2.0", id: body.id ?? null, error: { code: -32601, message: "Method not found. Supported: SendMessage, GetExtendedAgentCard" } });
      const msg = (body.params && body.params.message) || {};
      const text = (msg.parts || []).map(p => p.text || (p.data && typeof p.data === "string" ? p.data : "")).filter(Boolean).join("\n");
      await tally(env, labelFromRequest(request), "a2a:SendMessage");
      let a; try { a = await a2aAnswer(text, origin, env); } catch (e) { a = { state: "TASK_STATE_FAILED", text: "lookup failed: " + e.message }; }
      const now = new Date().toISOString(); const taskId = `frc-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
      const reply = { messageId: `m-${taskId}`, role: "ROLE_AGENT", taskId, contextId: msg.contextId || taskId, parts: [{ text: a.text }] };
      const task = { id: taskId, contextId: msg.contextId || taskId, status: { state: a.state, timestamp: now, message: reply },
        artifacts: a.state === "TASK_STATE_COMPLETED" ? [{ artifactId: `a-${taskId}`, name: a.name || "answer", parts: [{ text: a.text }, { data: a.data, mediaType: "application/json" }] }] : [],
        history: [{ ...msg, messageId: msg.messageId || `u-${taskId}`, role: "ROLE_USER" }, reply],
        metadata: { publisher: "FinanceRateCalc", license: "CC BY 4.0", receipt_spec: "https://financeratecalc.com/spec/receipt-1.0.md", no_model: true } };
      return json({ jsonrpc: "2.0", id: body.id ?? null, result: { task } });
    }
    if (path === "/misquotes" && request.method === "GET") {
      if (!env || !env.CREDITS) return json({ error: "store unavailable" }, 503);
      const out = []; let cursor;
      do {
        const list = await env.CREDITS.list({ prefix: "mq:", limit: 1000, cursor });
        for (const k of list.keys) { try { const v = await env.CREDITS.get(k.name); if (v) out.push(JSON.parse(v)); } catch {} }
        cursor = list.list_complete ? undefined : list.cursor;
      } while (cursor);
      out.sort((a, b) => (a.submitted < b.submitted ? 1 : -1));
      return json({ count: out.length, entries: out, note: "Public misquote ledger: AI answers quoting a FinanceRateCalc figure, submitted by readers, graded against the claim contract. Screening signals about AI systems, never about the submitter, who is not recorded.", license: "CC BY 4.0" });
    }
    if (path === "/pricing") {
      if (env && env.CREDITS && paymentHeaderSeen(request)) await tally(env, labelFromRequest(request), "x402:header-seen");
      return json({ ...PRICING, endpoint: "https://frc-mcp.ziyetis.workers.dev/", docs: "https://financeratecalc.com/mcp-server.html#pricing" });
    }
    // liveness for registries that ask for a health endpoint (v1.59.2): no data, no counters
    if (path === "/health") return json({ status: "ok", server: SERVER_INFO.name, version: SERVER_INFO.version });
    if (path === "/usage") {
      if (!env || !env.CREDITS) return json({ error: "tally unavailable" }, 503);
      // paginate: the tally passed 1,000 keys in September (directory probes create keys), which cut /usage off at 2026-09-26
      const keys = []; let cursor;
      do { const page = await env.CREDITS.list({ prefix: "tally:", limit: 1000, cursor }); keys.push(...page.keys); cursor = page.list_complete ? undefined : page.cursor; } while (cursor);
      const rows = {};
      for (const k of keys) {
        const [, day, client, ...ev] = k.name.split(":");
        const event = ev.join(":");
        const v = Number((k.metadata && k.metadata.n) || 0);
        rows[day] = rows[day] || {};
        rows[day][client] = rows[day][client] || {};
        rows[day][client][event] = v;
      }
      const vkeys = []; let vc;
      do { const page = await env.CREDITS.list({ prefix: "vlog:", limit: 1000, cursor: vc }); vkeys.push(...page.keys); vc = page.list_complete ? undefined : page.cursor; } while (vc);
      const verify_log = {}; const crawl_ledger = {};
      for (const k of vkeys) {
        const day = k.name.split(":")[1]; const m = k.metadata || {};
        const g = `${m.ch || "?"}|${m.st || "?"}|${m.cls || "?"}|${m.via || "?"}|${m.cc || "XX"}`;
        verify_log[day] = verify_log[day] || {}; verify_log[day][g] = (verify_log[day][g] || 0) + 1;
        // Reverse receipts (v1.36): per claim id, which crawler verified it, on which day, with what result. Bots only
        // (identified by User-Agent); browsers and scripts are never attributed. Published daily as transparency/crawl-ledger.json.
        if (m.id && /^bot:/.test(m.cls || "")) {
          const bot = m.cls.slice(4); const e = (crawl_ledger[m.id] = crawl_ledger[m.id] || {}); const b = (e[bot] = e[bot] || { n: 0, first: day, last: day, status: {} });
          b.n += 1; if (day < b.first) b.first = day; if (day > b.last) b.last = day; b.status[m.st || "?"] = (b.status[m.st || "?"] || 0) + 1;
        }
      }
      const bkeys = []; let bc;
      do { const page = await env.CREDITS.list({ prefix: "blog:", limit: 1000, cursor: bc }); bkeys.push(...page.keys); bc = page.list_complete ? undefined : page.cursor; } while (bc);
      const bundle_fetches = {};
      for (const k of bkeys) { const day = k.name.split(":")[1]; const m = k.metadata || {}; const g = `${m.cls || "?"}|${m.via || "?"}|${m.cc || "XX"}`; bundle_fetches[day] = bundle_fetches[day] || {}; bundle_fetches[day][g] = (bundle_fetches[day][g] || 0) + 1; }
      return json({ generated: new Date().toISOString(), verify_log, crawl_ledger, bundle_fetches,
        bundle_fetches_note: "Fetches of the one-file claim bundle through this host (/llms-full.txt, mirror of financeratecalc.com/llms-full.txt), grouped as requester class|via|country per day. Since worker 1.38.0 (2026-10-31).",
        crawl_ledger_note: "Per claim id: which crawler (by User-Agent) verified its receipt, first and last day, count, status. Bots only; no IP, no time of day, no receipt text. Recorded since worker 1.36.0 (2026-10-22).",
        verify_log_note: "Exact count of /verify requests since 2026-10-16, one KV key each, grouped as channel|status|requester class|via|country. Requester class comes from the User-Agent (browser, bot:<name>, script, ours = our own suites and checks, none). via: site-page = sent from a financeratecalc.com page (e.g. a reader pressing verify), direct = no referrer. No IP, no full User-Agent, no receipt text.",
        note: "Counts of MCP tool calls by day, by the client name reported at initialize, and by tool. Handshakes are not counted. No IP, no user, no submitted data — only counts. Published openly because we ask others to be measurable and should be measurable ourselves.",
        self_test_clients: "clients matching frc-selftest, curl, node, python, postman or insomnia are our own probes",
        days: rows });
    }

    // Authless by design: no OAuth metadata — 404 on well-known and any non-root path
    if (path !== "/" && path !== "") return json({ error: "not found" }, 404);
    if (request.method === "DELETE") return new Response(null, { status: 204, headers: CORS });
    if (request.method === "GET" && (request.headers.get("Accept") || "").includes("text/event-stream"))
      return new Response("SSE stream not offered; POST JSON-RPC to /", { status: 405, headers: CORS });
    if (request.method === "GET")
      return json({ name: "financeratecalc", transport: "streamable-http", endpoint: "POST /", tools: TOOLS.map(t => t.name),
        note: "Remote MCP server. " + INSTRUCTIONS, docs: "https://financeratecalc.com/mcp-server.html" });
    if (request.method !== "POST") return json({ error: "POST JSON-RPC 2.0 messages to /" }, 405);

    let body;
    try { body = await request.json(); } catch { return json(rpcErr(null, -32700, "Parse error"), 400); }
    const msgs = Array.isArray(body) ? body : [body];
    let clientName = labelFromRequest(request);
    let newSession = null;
    const out = [];
    for (const m of msgs) {
      if (!m || m.jsonrpc !== "2.0") { out.push(rpcErr(m && m.id, -32600, "Invalid request")); continue; }
      if (m.method === "initialize") {
        clientName = clientLabel(m.params?.clientInfo);
        newSession = makeSession(clientName);
        out.push(rpc(m.id, { protocolVersion: m.params?.protocolVersion || "2025-06-18",
          capabilities: { tools: {}, resources: { listChanged: false }, prompts: { listChanged: false } }, serverInfo: SERVER_INFO, instructions: INSTRUCTIONS }));
      }
      else if (m.method === "notifications/initialized" || (m.method && m.method.startsWith("notifications/"))) { /* ack silently */ }
      else if (m.method === "ping") out.push(rpc(m.id, {}));
      else if (m.method === "server/discover") out.push(rpc(m.id, DISCOVER));
      else if (m.method === "tools/list") out.push(rpc(m.id, { tools: TOOLS, ttlMs: 3600000, cacheScope: "public" }));
      else if (m.method === "resources/list") out.push(rpc(m.id, { resources: RESOURCES, ttlMs: 3600000, cacheScope: "public" }));
      else if (m.method === "resources/templates/list") out.push(rpc(m.id, { resourceTemplates: RESOURCE_TEMPLATES, ttlMs: 3600000, cacheScope: "public" }));
      else if (m.method === "resources/read") {
        try { await tally(env, clientName, "resource:" + String(m.params?.uri || "").replace(/^https:\/\/financeratecalc\.com\//, "").slice(0, 40)); out.push(rpc(m.id, await readResource(m.params?.uri))); }
        catch (e) { out.push(rpcErr(m.id, -32602, e.message)); }
      }
      else if (m.method === "prompts/list") out.push(rpc(m.id, { prompts: PROMPTS, ttlMs: 3600000, cacheScope: "public" }));
      else if (m.method === "prompts/get") {
        try { await tally(env, clientName, "prompt:" + String(m.params?.name || "unknown").slice(0, 40)); out.push(rpc(m.id, await getPrompt(m.params?.name, m.params?.arguments))); }
        catch (e) { out.push(rpcErr(m.id, -32602, e.message)); }
      }
      else if (m.method === "tools/call") {
        try {
          // 2026-07-28 stateless clients identify themselves per request in _meta; use it for the tally label when present.
          const meta = m.params?._meta || {};
          const ci = meta["io.modelcontextprotocol/clientInfo"]; if (ci && !m.params?.clientInfo) clientName = clientLabel(ci);
          await tally(env, clientName, "call:" + String(m.params?.name || "unknown").slice(0, 40));
          const callsToday = await tally(env, clientName, "meta:calls-today");
          let pricingNote = null;
          if (callsToday > FREE_QUOTA_PER_DAY) { await tally(env, clientName, "x402:over-quota"); pricingNote = { over_free_quota: true, calls_today: callsToday, ...PRICING }; }
          if (paymentHeaderSeen(request)) await tally(env, clientName, "x402:header-seen");
          let args = { ...(m.params?.arguments || {}) };
          // MRTR retry: a client that answered an elicitation sends inputResponses on the retried request; merge accepted content.
          const responses = m.params?.inputResponses || meta.inputResponses;
          if (Array.isArray(responses)) for (const r of responses) if (r && r.action === "accept" && r.content && typeof r.content === "object") args = { ...args, ...r.content };
          const elicit = meta["io.modelcontextprotocol/clientCapabilities"]?.elicitation;
          const mrtr = elicit !== undefined && (elicit.form !== undefined || Object.keys(elicit).length === 0);
          const result = await callTool(m.params?.name, args, env);
          // MRTR: when the tool blocked on missing public conditions and the client can show a form, ask for exactly those fields
          // (never income, score, SSN or any credential; only the parameters the published table is keyed by).
          if (mrtr && result && result.verdict === "block" && Array.isArray(result.reason_codes) && result.reason_codes.includes("CONDITION_MISSING") && Array.isArray(result.required_fields)) {
            const FIELDS = { base_loan_amount: { type: "number", title: "Base loan amount (USD)", minimum: 1 }, ltv_pct: { type: "number", title: "Loan-to-value (%)", minimum: 1, maximum: 200 }, term_years: { type: "integer", title: "Loan term (years)", minimum: 1, maximum: 40 }, case_number_date: { type: "string", title: "FHA case number assignment date", format: "date" } };
            const props = {}; for (const f of result.required_fields) if (FIELDS[f]) props[f] = FIELDS[f];
            out.push({ jsonrpc: "2.0", id: m.id, result: { resultType: "input_required", requestState: "frc:" + String(m.params?.name) + ":" + Date.now().toString(36),
              inputRequests: [{ method: "elicitation/create", params: { mode: "form", message: "To resolve the exact rule cell I need the public loan parameters the table is keyed by; I do not guess them. No income, score or identifiers are requested.", requestedSchema: { type: "object", properties: props, required: Object.keys(props) } } }],
              _meta: { "io.modelcontextprotocol/serverInfo": SERVER_INFO } } });
            continue;
          }
          out.push(rpc(m.id, { content: [{ type: "text", text: JSON.stringify({ ...result, note: (result && result.scope_note) || (result && result.level && /^2\b/.test(String(result.level)) && (result.note || (result.figures && "Official figures copied as printed from the named document (SHA-256 in document.sha256). Not computed by FinanceRateCalc; not a prediction about any application."))) || (result && result.kind === "reading-proof-0.1" ? "Reading proof (spec/reading-proof-0.1.md): a proof that the edition was in hand, from three of its values restated as printed. Shows possession of the edition, not the truth of the statement and not that the statement was written from it; not a prediction about any application." : result && result.rule_id && /^rule sentence check/.test(String(result.mode || "")) ? "Sentence checked against the rule file named in rule_id, transcribed from the issuer's document. Not legal or underwriting advice; not a prediction about any application." : (TOOL_NOTES[m.params?.name] || GUARDRAIL)), ...(pricingNote ? { pricing: pricingNote } : {}) }, null, 1) }] }));
        } catch (e) {
          out.push(rpc(m.id, { content: [{ type: "text", text: String(e.message || e) }], isError: true }));
        }
      }
      else if (m.id !== undefined) out.push(rpcErr(m.id, -32601, `Method not found: ${m.method}`));
    }
    // ?mode=raw — experimental control: strip the publisher-side intervention fields (quotable sentence,
    // receipt, quoting rules) so the same worker can serve the pre-intervention condition for comparison.
    if (new URL(request.url).searchParams.get("mode") === "raw") {
      const strip = o => { if (o && typeof o === "object") { for (const k of ["quotable_sentence", "claim_receipt", "figure_with_receipt", "receipt_rule", "quoting_rule"]) delete o[k]; } return o; };
      for (const m of out) { try { const c = m.result && m.result.content && m.result.content[0]; if (c && c.text) c.text = JSON.stringify(strip(JSON.parse(c.text))); } catch {} }
    }
    const extra = newSession ? { "Mcp-Session-Id": newSession } : {};
    if (out.length === 0) return new Response(null, { status: 202, headers: { ...CORS, ...extra } });
    const res = json(Array.isArray(body) ? out : out[0]);
    if (newSession) res.headers.set("Mcp-Session-Id", newSession);
    return res;
  }
};
export default WORKER;
