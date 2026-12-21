# The gap in dollars

Registered 2026-12-21, before any run. The definition is the docstring of `scripts/electricity_excess.py` at the commit that added this file:

```
The gap in dollars: what households in eight PJM states paid above the rest of the country's trend, from June 2025.

Definition, fixed before this reading was run. Known when it was written: data/electricity-load-growth.json and
data/electricity-utilities.json (in percent: the household price rose about 12% in eight PJM states and 6% elsewhere across
June 2025, and again more than elsewhere in summer 2026). Not known: any figure in dollars, any count of customers.

  source    U.S. Energy Information Administration, form EIA-861M, sales_revenue.xlsx, the states' monthly sheet: residential
            revenue (thousand dollars), sales (megawatt-hours) and customers. One download, no key.
  states    "PJM states": DC, DE, MD, NJ, OH, PA, VA, WV. "Others": the other 41 contiguous states.
  months    every month from June 2025 to the last month in the file.
  base      for a month up to May 2026, the same calendar month one year earlier; for a later month, two years earlier. Every
            base month therefore lies in June 2024 to May 2025, before PJM's higher capacity price took effect.
  trend     for a month: the median, over the 41 other states, of the household price that month divided by the price in its
            base month (price = revenue divided by sales).
  the gap   for a PJM state and month: (its price minus its base-month price times the trend) times its sales that month. In
            words, what its households paid above what they would have paid had the state's price moved as the median other
            state's did. Summed over months and states. Per household: the gap divided by the number of residential customers.

Expectations written before the run, each reported either way:
  E1  over the first twelve months (June 2025 to May 2026) the gap summed over the eight states lies between 1.5 and 5.0
      billion dollars. (An order-of-magnitude check made before the run from the percentages already known and a rough
      revenue of forty-odd billion dollars a year: about 2.4 billion.)
  E2  the gap over those twelve months is above zero in at least six of the eight states.

What it cannot establish: that the capacity auction, or data centers, caused the gap. It is an accounting of a difference
from a trend: other things moved prices in these states (fuel, storms, rate cases, state bill credits), and the median other
state is not a control group. A different trend (a mean, a weighted mean, a regional one) gives a different figure.

    python3 scripts/electricity_excess.py --fetch data/external/state-electricity-customers.json
    python3 scripts/electricity_excess.py --tabulate data/external/state-electricity-customers.json data/electricity-excess.json
    python3 scripts/electricity_excess.py --selftest
```

## Result of the first run (2026-12-21), written after it

`data/electricity-excess.json`: 16 months, June 2025 to September 2026; 41 other states for the trend; 22,370,004 residential customers in the eight states in the latest month.

**E1 held.** First twelve months: 2.627 billion dollars (the check made beforehand gave about 2.4).

**E2 held.** Above zero in six of the eight states over those twelve months; below zero in West Virginia (-87.6 million) and Delaware (-5.7 million).

All 16 months: 4.311 billion dollars, 12.04 dollars per household per month. By state over the 16 months: Pennsylvania 1,173.4 million, New Jersey 1,140.1, Ohio 866.5, Virginia 546.7, Maryland 540.7, District of Columbia 155.1, Delaware 14.6, West Virginia -126.4. Per household per month: District of Columbia 29.73, New Jersey 18.71, Maryland 13.63, Pennsylvania 13.17, Ohio 10.54, Virginia 9.21, Delaware 1.89, West Virginia -9.10. The four largest months are the summers: July 2026 538.5 million, August 2026 461.0, July 2025 372.8, September 2026 363.8.

Page: section "The gap in dollars" of `household-electricity-prices-and-load-growth.html`.
