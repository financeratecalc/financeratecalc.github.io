# Submission drafts (2026-09-29)

## A. Prime Intellect — novel environments research program (typeform)

Answers to paste. Adjust the personal fields.

**Name / affiliation:** Ziya Yetiş, FinanceRateCalc (independent; 23 years bank credit, one-person research site).

**Environment name:** frc-citation — source-faithful citation of published statistics with deterministic rewards.

**One paragraph:** A model answers 12 questions about US FHA mortgage denials by calling a live publisher's MCP tools (the complete 2025 federal HMDA record, 1,187,606 decisions), then must restate the figure inside its published use contract and carry the figure's claim receipt `⟦FRC:<id>:<value>:<hash8>⟧` verbatim. Rewards need no judge: value match from the answer key, receipt validity by recomputing the receipt hash from the publisher's data (offline snapshot of 386 claims, identical to the live `/verify`), penalties for forged receipts and for four red lines (individual prediction, lender recommendation, misconduct claims, causal claims). The gap it trains is the one frontier models currently fail: on the Inspect reference (Claude Sonnet 4.6, 12 × 3) the figure was right in every numeric answer while full contract credit was earned in 1/36 to 11/36 answers, the receipt survived in 0/36 as prose and 23/36 with a receipt-aware client, and a receipt was forged in 2/36 even at full coverage.

**Why novel:** existing citation/fact environments grade whether the number is right; this one grades whether the sentence around the number is right and verifiable, against a machine-readable contract the publisher ships (Claim Contract 1.0, draft spec included). The reward is a real verification protocol, not a rubric.

**Status:** verifiers 0.3.1 package (`validate` 12/12, one Haiku rollout: mean 0.75, 9/9 receipts valid, 0 forged) and a legacy-API package for community-environments with `vf-eval` outputs (mean 0.75). Inspect AI reference task with nine saved runs. All CC BY 4.0.

**What we would do with compute/stipend:** (1) scale the battery from 12 to ~200 questions by templating over 386 contracted claims; (2) train a small open model on the deterministic reward and publish whether receipt-carrying and non-forgery transfer to unseen claims; (3) a second, independent grader for the judged fidelity signal.

**Links:** https://github.com/financeratecalc/financeratecalc.github.io/tree/main/rl-env · spec: /spec/claim-contract-1.0-draft.md · runs: /eval/runs · https://financeratecalc.com/verdict-automated.html

## B. Prime Intellect Hub — DONE 2026-10-02

Published as `financeratecalc/frc-citation`: https://app.primeintellect.ai/dashboard/environments/financeratecalc/frc-citation. The PR route is closed upstream (pull requests disabled); the fork branch `financeratecalc/community-environments:frc-citation` holds the same package. Research-program form (A) submitted 2026-10-02. Inspect Register issue: https://github.com/UKGovernmentBEIS/inspect_evals/issues/2613.

## B (old). Pull request to PrimeIntellect-ai/prime-environments

Branch content: `rl-env/community/frc_citation/` copied to `environments/frc_citation/` (pyproject, module, README, questions.json, receipts-snapshot.json, outputs/). Title: "frc-citation: source-faithful citation of published statistics, deterministic rewards". Body: the paragraph above plus the rubric table from the README and the `vf-eval` line.

Needs a fork of prime-environments under the financeratecalc account (one click on GitHub: Fork). Then the branch is pushed from here and the PR opened.

## C. Inspect Evals Register (UK AISI) — issue, not PR

Inspect Evals no longer accepts code; evals are *registered* (pinned commit of the upstream repo). Requirements met on 2026-10-01: root `pyproject.toml` with `[project]` and `inspect_ai` dependency; `@task` functions in `eval/denial_ai_fidelity.py`; `eval/__init__.py`; assets pinnable via `FRC_SITE=<raw URL at commit>`.

Steps (yours, ~5 minutes): open https://github.com/UKGovernmentBEIS/inspect_evals/issues/new?template=register-submission.yml and fill:
- **arXiv URL**: the form asks for arXiv. We have SSRN only; enter the SSRN DOI of the fifth paper once posted (or https://doi.org/10.2139/ssrn.7156938 for the benchmark paper) and say so in the notes. If arXiv is mandatory, the paper must be posted to arXiv first (cs.CY/cs.CL; needs an endorser) — tell me and I prepare the arXiv version.
- **Source URL**: `https://github.com/financeratecalc/financeratecalc.github.io/blob/<40-char commit sha>/eval/denial_ai_fidelity.py#L199` (one task per issue; start with `denial_ai_fidelity_with_source`, line of its `def`). I will give you the exact URL with the SHA.
- **Maintainers**: your GitHub username.
A bot validates and opens the PR. Then two models' `.eval` logs for a full run go to their log uploader (we have Haiku and Sonnet logs as workflow artifacts; I will download and hand them to you).

## D. Perplexity publisher program — SENT 2026-10-02

Written application to press@perplexity.ai (no public program address exists), two offers: (1) the graded ledger entries on how Perplexity restates FRC figures (2026-09-20, 2026-09-22), (2) the correction feed `corrections.json` (spec §7d). No call requested. Follow-up: one resend on 2026-10-12 if no reply, then closed. Expected money if accepted: small (revenue share is pro-rated by citations and visits); expected value: first external acceptance, API/partner-team access for the feed.

## E. Publisher outreach (free 10-figure scan) — log

| date sent | publisher | channel | framing | follow-up due | status |
|---|---|---|---|---|---|
| 2026-10-04 | LendingTree | press mailbox | their own denial studies | 2026-10-14 | sent |
| 2026-10-04 | Bankrate | PR manager | rate-survey qualifiers | 2026-10-14 | sent |
| 2026-10-04 | NerdWallet | press mailbox | methodology notes dropped | 2026-10-14 | sent |
| 2026-10-04 | Zillow Research | press mailbox | "do you measure this?" | 2026-10-14 | sent |
| 2026-10-02 | Perplexity (publisher program) | press mailbox | ledger evidence + corrections feed | 2026-10-12 | sent |

Rule: one follow-up per publisher, ten days after the first email, then closed. Replies and scan deliveries are logged here with dates; no reply text is reproduced.

## Standards and public-sector channels (written, sent by the publisher)

| Date | Where | What | Status |
|---|---|---|---|
| 2026-11-29 | U.S. Census Bureau data API MCP repository, Discussions #152 (https://github.com/uscensusbureau/us-census-bureau-data-api-mcp/discussions/152) | Outside feedback invited at the NISS-FCSM webinar: fixed-rule validation of quoted figures, receipts for revised figures, the January reset protocol | posted, no reply yet |
| 2026-11-29 | Konrad Gruszka (b7n0de; SCITT list participant), private | 19 held-out sentences written by him; raw output of the one run published at commit f0d991852 | revealed 2026-11-29: 16 of 19, all three disagreements faults of the checker; fixed in 1.60.0 after the score was published |
| 2026-11-29 | GSA-TTS fed-data-mcp-registry, pull request #15 (https://github.com/GSA-TTS/fed-data-mcp-registry/pull/15) | Catalog entry for frc-mcp as an independent, third-party server over federal data; says so in the entry and the request | open, no review yet |
| 2026-11-30 | Rates and Limits (ratesandlimits.com), an independent publisher of the same federal figures; email to hello@ratesandlimits.com | Cross-check of our 2026 tables against theirs (20 of 20 agree, eval/cross-check-ratesandlimits-2026-11-30.json); asked whether their yearly history may serve as the reference table for classifying model answers by year, and whether a sentence checker over their figures is of use; noted that their catalogue ends at 2026 for programs whose 2027 values are announced | sent 2026-11-30, no reply yet |
| 2026-11-30 | TaxMCP (taxmcp.io, Gray & Co.), a paid tax research MCP server; contact form | Offered a held-out question set on yearly figures for their next benchmark edition (commitments published first, they run it once, fixed-rule reading, everything published); asked which plan covers IRS releases and notices, and for permission to name them in the January 2027 study. Will not test the service without an answer | sent 2026-11-30, no reply yet |
| 2026-11-30 | PolicyEngine-US, issue #11324 (https://github.com/PolicyEngine/policyengine-us/issues/11324) | Cross-check of our 2026 and 2027 tables against their parameters at edf32cac (15 of 15 and 4 of 4 agree); eleven announced 2027 amounts not yet written in their files; the taxable maximum held in two files, one stopping at 2026. Record: eval/cross-check-policyengine-2026-11-30.json | open, no reply yet |
| 2026-11-30 | World Bank, AI for Data program, ai4data issue #66 (https://github.com/worldbank/ai4data/issues/66) | Four comments on the draft guide "Serving Official Statistics to AI Agents" v0.1, each with a measurement: time in force (paired probe, 0 of 22 with the date, 22 of 22 with dated tables), revised values, token survival and counterfeits (0, 1, 14 and 23 of 36), held-out evaluation. Proof-Carrying Numbers acknowledged as preceding the receipt design and cited in the -01 draft. Offered a held-out set for Data360 MCP | open, no reply yet |
| 2026-11-30 | World Bank, Proof-Carrying Numbers reference implementation, pcn issue #6 (https://github.com/worldbank/pcn/issues/6) | Run record of @pcn-js/core 0.1.3 on cases from this site's figures (interop/pcn/run-2026-11-30.json): a tag with no policy, and a tag that sets its own tolerance, mark a superseded figure verified; a currency symbol and a trailing zero defeat exact. Our claims are returned in PCN shape with an id that carries the record's digest. Offered fixture cases | open, no reply yet |
| 2026-11-30 | Lightcone Commons (lightconecommons.com/apply), late application, considered in the next round | Application for 10,000 USD over January to June 2027: the January experiment, ten second-party test sets, the scope gap, and putting the measurements into the World Bank and UN official-statistics efforts. Drafted with an assistant and says so | submitted 2026-11-30; decision expected around 2027-01-23 |
| 2026-12-01 | AIUC-1 standard, feedback form (standard.aiuc-1.com/learn/contribute) | Input on D004 and the Reliability risk taxonomy: a fixed-rule test for the taxonomy entry "Outdated facts", the three-model counts, the 1 January point for a quarterly schedule, and two questions (does the entry cover an earlier period's amount stated as current; is there a written route to offer a test method to evaluators). Method note: spec/dated-figure-reliability-test-1.md | submitted 2026-12-01; next standard release 2027-01-15 |
| 2026-12-01 | Rates and Limits (reply from Jane to the 2026-11-30 note) | They published 2027 figures for 32 programs on 2026-11-30 after our note; permission confirmed to use their yearly history as a reference table with attribution, link back and evidence fields kept; sentence checker declined for now. Our 2027 tables compared with theirs the same day: 20 of 20 agree (eval/cross-check-ratesandlimits-2027-2026-12-01.json) | replied; closed unless they write again |
| 2026-12-01 | Worthune (support@worthune.com; their contact form failed, e-mail sent instead) | Cross-check result (8 of 8 agree, eval/cross-check-worthune-2026-12-01.json), a note that their register held 2026 only for these items as read on 1 December, and notice that they are named in eval/register-freshness-2026-12-01.json with an offer to correct it | sent 2026-12-01; they state 2 to 3 business days |
| 2026-12-01 | Darren Wright (reply to the 2026-11-29 note with the 23 records) | He ran all 23 records through the reference checker at ef6be3d holding our module: each gave the state its file states (20 released, frc-n01 refused at step 3, frc-n02 and frc-n03 held at step 3). -05 will name the checker as a second implementation (a writer that issues records and does not check them) and thank us in the acknowledgements. He will answer the three questions separately this week | recorded in interop/verdict-record/README.md; waiting for his answers and for -05 |
| 2026-12-04 | IETF SCITT list (scitt@ietf.org), reply to Tiago Pinto and Shady Ismail | A third, independent reading of the cti collision vector at b39f802 (19 of 19 checks, same ToBeSigned digests), with the reader and output in interop/scitt-common-layer, and the case of a corrected official figure as an everyday example of one identifier selecting two statements | sent 2026-12-04; replies, if any, to be pasted |
| 2026-12-05 | IETF SCITT list, reply from Konrad Gruszka to Shady Ismail, Tiago Pinto and us | He thanks the three independent readings by name (ours: a third reader, 19 of 19) and points to Section 4.1 of draft-gruszka-scitt-statement-identification-05 for the digest form of a reference: unambiguous target and matching rule; a digest scheme defines hash algorithm, input bytes and encoding; missing inputs or unsupported rules cannot match; the Issuer and Subject pair groups statements without selecting one | no reply needed; our receipt's digest to be checked against 4.1 before -01 is uploaded |
| 2026-12-05 | Konrad Gruszka, private reply | Agrees that his 25 November result may be used in the -01 implementation section; advises keeping issued_in_error as a state of our list and out of the identification draft; kept the 08:27:33 bytes as fetched (2792 bytes) as a negative case and gives their ToBeSigned digest bf059ab5…ed7946 | checked: it is the digest our list marks issued_in_error for metro-gap-fort-wayne-in-2025; -01 text updated; short thanks sent 2026-12-05 16:03 local |
| 2026-12-05 | Justin Dobson, private reply to our note of the same morning | Joint test vectors still planned; he is consolidating the receipt and checking the evidence and anchoring position before anything is published, and will write again on 6 December with an update | -01 stays held; no reply needed before his update; if nothing by Monday 7 December, -01 goes up on its own |
| 2026-12-05 | Konrad Gruszka, private reply on the -01 text | Read -01 against his measurement: time window, 716 statements, 715 matches, the 2792 bytes from 08:27:33 and the digest all match his record; the issued-in-error paragraph says what he meant; asks that the reference name -06 (5 December) instead of -05 | reference changed to -06 and text rebuilt; -06 read on the datatracker: A1 is still Section 4.1, ToBeSigned still Section 5.1; its Section 7 rule on a withdrawn digest and case C55 are credited to us in the Acknowledgments |
| 2026-12-05 | GitHub Marketplace: FRC Rule Watch | Action moved to its own repository (financeratecalc/rule-watch, MIT code, CC BY 4.0 table) and published by the owner as release v0.2.1 at https://github.com/marketplace/actions/frc-rule-watch; categories Code quality and Continuous integration | listed; no users yet; live-table requests counted by day and version |
| 2026-12-05 | Justin Dobson, second private message of the day | Plans a full verification of his own Sebbi implementation from 6 December (ALLOW/CHALLENGE/BLOCK pathway, sealing, anchoring, offline verification, policy identity and freshness) and to bring joint test vectors from it; no date for vectors | -01 no longer waits on it: uploaded on Monday 7 December alone; joint vectors, if they come, are read with our own reader before our name goes on them and go into -02 |
| 2026-12-05 | GitHub issue JoelLewis/decentinvesting#2 (https://github.com/JoelLewis/decentinvesting/issues/2) | Contribution limits in src/lib/constants.ts are the 2025 figures; table of 2026 and 2027 IRS amounts with sources; one line naming FRC Rule Watch | sent by the owner; first of three issue drafts from the 5 December scan; finplan and CashFlux to follow on later days |
| 2026-12-05 | Reply to Konrad Gruszka (sent 16:03 local) | -01 now cites -06; A1 still 4.1 and ToBeSigned still 5.1; thanks for the acknowledgment and for C55 and C56; promise to run both against our list when -01 is up and send what the reader returns | owed: C55/C56 run after -01 upload |
| 2026-12-05 | Chrome Web Store: FRC Figure Check 0.1.4 (item id hpbafjckklbdceefdakcbmllkjdofilf) | Submitted for review by the owner from his own developer account (publisher FinanceRateCalc); listing in English, category Tools, privacy policy figure-check.html#privacy, no user data collected, host access limited to six assistant sites | awaiting review; Google notes host permissions may lengthen it |
