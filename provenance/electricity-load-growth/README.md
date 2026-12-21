# Load growth and household electricity prices

Registered 2026-12-21, before the file was fetched and before any run. The definition is the docstring of `scripts/electricity_load_growth.py` at the commit that added this file:

```
Where businesses' electricity use grew fastest, did households' price rise faster? A reading of EIA's monthly state file.

Definition, fixed before this reading was run and before the file was fetched. Known when it was written: nothing from the
file. Known from reading: published work disagrees on whether load growth raises household prices; PJM's capacity price rose
steeply for the delivery year that began in June 2025.

  source    U.S. Energy Information Administration, form EIA-861M, file sales_revenue.xlsx (monthly sales and revenue by
            state and sector). One download, the site's User-Agent with a contact address, no key.
  states    the 48 contiguous states and the District of Columbia (Alaska and Hawaii are separate grids and are left out).
  measures  residential price = residential revenue divided by residential sales over a twelve-month span, cents per kWh.
            Commercial sales = megawatt-hours sold to the commercial sector over the same span (data centers are mostly in it).
  Q1 spans  base: calendar 2022. Latest: the most recent twelve complete months in the file.
  Q1        per state: percent change of commercial sales and of the residential price, base to latest. "High-growth": the
            ten states with the largest percent rise of commercial sales. Figures: the median residential price change of
            the ten and of the other 39; and the Spearman rank correlation over all 49.
  Q2 spans  before: June 2024 to May 2025. After: June 2025 to May 2026 (if the file ends earlier, the months of June 2025
            onward that it has, against the same calendar months a year before).
  Q2        "PJM states": DC, DE, MD, NJ, OH, PA, VA, WV, the states wholly or mostly inside PJM (the list is this
            definition's; states partly in PJM count as others). Figures: the median percent change of the residential
            price, before to after, in the eight and in the other 41.

Expectations written before the run, each reported either way:
  E1  the median residential price change of the ten high-growth states is not more than 2.0 percentage points above that
      of the other states.
  E2  the rank correlation in Q1 is below +0.25.
  E3  in Q2 the median change in the PJM states is at least 3.0 percentage points above that of the other states.

What it cannot establish: a cause. States differ in fuel, weather, wildfire and storm costs and in how utilities recover
them; commercial sales rise for reasons other than data centers, and some data centers are billed as industrial. A state
average hides differences between utilities.

    python3 scripts/electricity_load_growth.py --fetch data/external/state-electricity.json
    python3 scripts/electricity_load_growth.py --tabulate data/external/state-electricity.json data/electricity-load-growth.json
    python3 scripts/electricity_load_growth.py --selftest
```

## Result of the first run (2026-12-21), written after it

A first run on the same day fetched the file and stopped before reading any figure: the field names sit on the row beside the header and the parser did not look there. The parser was changed; the definition was not.

`data/electricity-load-growth.json`: sheet "Monthly-States", 49 states, base calendar 2022, latest October 2025 to September 2026.

**E1 held.** Median change of the household price: +20.10% in the ten states where commercial sales grew most (Nebraska, Oregon, Wyoming, Ohio, North Dakota, Arizona, Virginia, Oklahoma, Georgia, Utah), +19.09% in the other 39. Difference +1.01 points.

**E2 held.** Rank correlation over the 49 states: -0.219.

**E3 held.** June 2025 to May 2026 against the twelve months before: +12.18% at the median in the eight PJM states, +6.22% in the other 41. Difference +5.96 points. By state: District of Columbia +27.19%, New Jersey +18.82%, Pennsylvania +13.03%, Maryland +12.69%, Ohio +11.66%, Virginia +10.49%, Delaware +5.58%, West Virginia +0.95%.

Not part of the expectations. The largest household price rises since 2022 are the District of Columbia (+73.82%), Maryland (+46.72%), New Jersey (+42.46%), Washington (+39.18%), Oregon (+35.76%) and Ohio (+33.81%); in the first three, commercial sales changed by -2.2%, +0.7% and -0.3%. The District of Columbia figure is large enough that it should be read against the utility's own tariff history before it is quoted alone; that was not done.

Page: `household-electricity-prices-and-load-growth.html`, built by `scripts/build_electricity_load_page.py`.
