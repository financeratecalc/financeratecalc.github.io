# Saver's Match and open-enrollment checks (2026-12-06)

## Checked and NOT an error: TriNet IV open enrollment page
https://www.trinet.com/oe/trinet-iv/whats-changing says the 2027 benefits plan year health FSA maximum is $3,400.
TriNet IV's new plan year begins 2026-10-01 (https://www.trinet.com/oe/trinet-iv/benefits-strategy-solutions-period).
The health FSA limit applies to plan years beginning in a calendar year, so a plan year beginning in 2026 uses
the 2026 amount, $3,400. Correct. No note sent. Lesson: a value-only scanner would have flagged it; the plan
year's start date decides.

## Error: ADP SPARK article on Saver's Match
https://www.adp.com/spark/articles/2026/08/secure-20-update-treasury-and-irs-issue-new-guidance-on-savers-match-program.aspx
(published 2026-08-11, metadata modified 2026-11-06) says the match "phases out completely for individuals with
income of $35,000 or more". IRS table: single or married filing separately "$35,500 and above" no match; Notice
2026-48: applicable dollar amount $20,500 plus phaseout range $15,000 = $35,500. The article's own start point
($20,500) and the joint figures ($41,000, $71,000) are consistent with $35,500. Channel: SPARK "Recommend a
Topic" form (https://www.adp.com/spark/subscribe.aspx); no editorial address listed.

FRC rule file frc:rule:irs-savers-match-2027 (sha256 ae6732054f4c329fb6531185b94d95a4f035f1054f732e55051291965fe423a4)
blocks the article's sentence live with UNVERIFIED_VALUE and the $35,500 note.

### Draft note (English, for the form)

Hello,

A small correction for your article "SECURE 2.0 Update: Treasury and IRS Issue New Guidance on Saver's Match
Program". It says the match phases out completely for individuals with income of $35,000 or more. For 2027 the
IRS gives $35,500: single filers and married filing separately get no match at modified AGI of "$35,500 and
above" (https://www.irs.gov/credits-deductions/savers-match). Notice 2026-48 gives the same amount as $20,500
plus a $15,000 phaseout range. The article's other figures ($20,500, $41,000, $71,000) match the IRS.

No reply needed. I check dated official figures at financeratecalc.com, and nothing is for sale here.

Ziya Yetis
