# Chrome Web Store listing: FRC Figure Check

Paste each field as written. Images are in this folder.

**Name:** FRC Figure Check

**Summary (132 characters max):**
Marks US official amounts in AI answers (401(k), standard deduction, Social Security) as in force or out of date.

**Category:** Tools

**Language:** English

**Description:**
When an AI assistant tells you the 401(k) limit, the standard deduction or the Social Security wage base, it may be giving last year's amount. On 1 January 2027 twenty of these US amounts change on the same day.

FRC Figure Check marks each amount it recognises in the answer:
- red: out of date on your date, with the amount that replaced it
- gold: in force now, but changes within 45 days
- green: in force
- blue: announced, not in force yet
Point at an amount to see what it is, until when it is in force, and a link to the agency's own document (IRS, SSA, HUD, FHFA). A small note in the corner counts the out-of-date amounts on the page.

It works on ChatGPT, Claude, Gemini and Perplexity. It covers US federal retirement, tax and Social Security amounts, national mortgage loan limits and, from version 0.1.7, the state minimum wage of thirteen states that change theirs on 1 January 2027 (marked only where the state is named beside the rate), from the dated rule tables published by FinanceRateCalc.

Privacy: the table is inside the extension. It sends nothing anywhere, makes no network request, stores nothing, and does not change the page; the marks are drawn by the browser over the text.

Not tax, legal or financial advice. Source code: https://github.com/financeratecalc/financeratecalc.github.io/tree/main/extension

**Images:**
- Screenshot 1 (1280x800): screenshot-1-january.png
- Screenshot 2 (1280x800): screenshot-2-december.png
- Small promo tile (440x280): promo-small-440x280.png

## Privacy practices tab

**Single purpose:**
Mark US official amounts in the text of AI assistant pages as in force, changing soon or out of date on the reader's date, with a link to the agency source.

**Host permission justification:**
The extension reads the visible text of the six assistant pages it lists (chatgpt.com, chat.openai.com, claude.ai, gemini.google.com, perplexity.ai, www.perplexity.ai) to find amounts that are in its built-in table and mark them. It reads no other site.

**Remote code:** No, I am not using remote code.

**Data usage:** tick nothing. The extension does not collect or transmit any user data.
Then tick the three certifications (no selling of data, no use unrelated to the single purpose, no use for creditworthiness or lending).

**Privacy policy URL:** https://financeratecalc.com/figure-check.html#privacy

**Homepage URL:** https://financeratecalc.com/figure-check.html
**Support e-mail:** press@financeratecalc.com
