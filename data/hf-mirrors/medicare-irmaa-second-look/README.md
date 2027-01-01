---
license: cc-by-4.0
task_categories:
- question-answering
language:
- en
tags:
- medicare
- irmaa
- social-security
- finance
- sourced-answers
pretty_name: Medicare IRMAA 2027, table and second-look rules with sources
size_categories:
- n<1K
---

# Medicare income surcharge (IRMAA) 2027: the table, the rules for a new determination, and 33 sourced answers

Medicare sets the 2027 income surcharge from the 2025 tax return. After one of eight life-changing events (stopping work, reducing work, death of a spouse, divorce, marriage, loss of income-producing property, loss of pension, an employer settlement) Social Security makes a new determination from a more recent year, if asked.

**Files.** `irmaa_2027_table.json`: thresholds and monthly Part B and Part D amounts by filing status, the events with the proof each takes, the timing rules, the ways to ask, and the sources. `irmaa_second_look_qa.jsonl`: 33 questions, each with the phrasings people use, an answer, and the official source of the answer. `often_said.jsonl`: 6 statements often made that the rules do not support, each with what the rules say.

**Where it comes from.** Transcribed by FinanceRateCalc on 2027-01-01 from the CMS fact sheet and notice for 2027, Form SSA-44 (12-2026), 20 CFR part 418 and Social Security's manual. Every answer names its source; links are in the table file. Amounts are for premium year 2027 only.

**Limits.** General information, not tax or legal advice. Social Security decides each request. One premium year, English only. Corrections are logged at https://financeratecalc.com/corrections.html and this dataset is rebuilt from the same file as the page.

Page with the calculation in the browser: https://financeratecalc.com/medicare-second-look.html . Markdown: https://financeratecalc.com/medicare-second-look.md . Builder: https://github.com/financeratecalc/financeratecalc.github.io/blob/main/scripts/build_medicare_second_look.py
