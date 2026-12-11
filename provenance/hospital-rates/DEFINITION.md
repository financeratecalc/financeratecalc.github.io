# Posted hospital rates for common services: definition (registered before the first run)

Registered 2026-12-11. Changes after the first run go in ADDENDUM files beside this one; this text is not edited.

## What is built

For each hospital file read, the payer-specific negotiated charges that hospitals must post under 45 CFR 180.50, for a fixed
list of common service codes (CODES in scripts/hospital_rates.py). Output: one JSON file per hospital location under
data/hospital-rates/, and data/hospital-rates/index.json listing them.

## Which files

The same 40 health-system websites as the price file probe (scripts/hospital_probe.py DOMAINS). For each: /cms-hpt.txt, the
first two locations it lists, files of at most 450 MB. A file listed twice under two locations is read once. A file that cannot
be fetched or parsed is listed in index.json with the reason; nothing is filled in for it.

## What is kept for each row

Code and code type (CPT, HCPCS, MS-DRG, APR-DRG; any of code|1..code|n), description, setting, modifiers, payer name, plan
name, negotiated dollar amount, whether a percentage or algorithm is posted instead or as well, methodology, and for each code
and setting the gross charge and discounted cash price. Values are copied as posted; nothing is computed, averaged or inferred.
A row with no dollar amount is kept with the percentage or algorithm flag so the reader sees that the rate exists but is not a
dollar figure.

## What the page does with it

A patient picks the hospital, the service code, the plan and the setting shown on their explanation of benefits (EOB), and
types the allowed amount on the EOB. The page shows every posted row that matches and the difference between the EOB amount
and each posted dollar figure. It does not say the bill is wrong. Reasons a correct claim can differ from the posted rate:
modifiers, more than one unit, a packaged or bundled payment, a different plan or product than the one picked, a contract
change after the file date, an outlier or stop-loss term. The page drafts a question to the plan that asks which rate was
applied and why it differs from the posted one; it does not draft a dispute claim.

## Internal consistency

Rows where the posted 10th percentile exceeds the median, or the median exceeds the 90th percentile, are counted per file.
These counts are not published with hospital names. A hospital is told privately, through the contact it lists in cms-hpt.txt,
after the rows are read a second time by separate code (--verify).

## Not done

No ranking of hospitals, payers or plans. No statement that a hospital or plan breaks a rule. No individual price prediction.
