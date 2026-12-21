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
