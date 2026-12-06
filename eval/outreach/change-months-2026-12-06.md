# On which day do the amounts we hold change? (counted 2026-12-06 from our own files)

- Federal amounts in rules/expiring.json: 35 rows, 31 change, all 31 on 2027-01-01.
- State minimum wage, 16 states, rules/us-states/min-wage-history.json: 49 changes from 2025 through 2027; 48 on a
  1 January, 1 inside a year (Michigan, 21 February 2025, after a court ruling and a new law).
- rules/world-change-calendar.json, 6 entries: 4 on 2027-01-01 (US, DE, NL, FR yearly); France also changed on
  2026-12-01; the United Kingdom changes in April 2027.
- Known and outside our files: Alaska, Oregon and the District of Columbia change their minimum wage on 1 July.

Reading: the yearly test belongs in the first weeks of January, as planned. The changes that fall on another day are
few, and each one is a place where "the rate for the year" has two answers (Michigan 2025: $10.56 until 20 February,
$12.48 after). A calendar-year label on an amount is wrong for those; the history file carries dates, not years.
Not counted: any state outside the sixteen, any city or county rate.
