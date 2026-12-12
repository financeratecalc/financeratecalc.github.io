# Addendum 1 (2026-12-12, same day, before any reader result was recorded): our own figures

The first version checked only the official amounts in `extension/table.js`. The page now also finds the paragraphs that
link to financeratecalc.com, name FinanceRateCalc, carry an FRC receipt, or hold one of our receipted figures with its
subject (or a value we corrected), and runs each through the Check an answer engine, copied from `check-answer.html` at
build time: current value or corrected value, dropped qualifiers (FHA, the year), and sentence patterns the record cannot
support (individual prediction, lender recommendation, cause, legal conclusion, all-mortgage scope).

Known limit, stated here rather than fixed silently: a sentence that drops "FHA" (for example "22.1% of mortgage
applications") is not matched to our FHA figure by that engine, so it is shown as "not ours"; its prediction or
all-mortgage wording is still flagged. Nothing else in the first definition changes.
