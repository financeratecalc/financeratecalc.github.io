# Household electricity prices by utility across June 2025

Registered 2026-12-21, before any run. Before registration the layout of the file and the names of its respondents in six states were printed (`scripts/peek_eia_utility_file.py`); no figure was read. The definition is the docstring of `scripts/electricity_utilities.py` at the commit that added this file:

```
Same state, different grid, different kind of utility: household electricity prices across June 2025, utility by utility.

Definition, fixed before this reading was run. Known when it was written: data/electricity-load-growth.json (by state: the
household price rose 12.2% at the median in eight PJM states and 6.2% elsewhere across June 2025); news reports of May 2025
that both grid operators serving Illinois (PJM in the north, MISO in the centre and south) set much higher capacity prices
from 1 June 2025 and that the announced summer increase was larger for Ameren Illinois than for Commonwealth Edison; and the
layout of EIA's file by respondent with the names of the utilities in six states (no figure was read). Not known: any
utility's sales, revenue or price.

  source    U.S. Energy Information Administration, form EIA-861M, sales to ultimate customers by respondent
            (sales_ult_cust_2024.xlsx, sales_ult_cust_2025.xlsx, sales_ult_cust_2026.xlsx), sheet of the states. One download
            each, the site's User-Agent with a contact address, no key.
  price     residential revenue divided by residential sales over a span, cents per kWh. This is bundled service: in states
            with retail choice it covers the households that buy their supply through the utility.
  spans     before: June 2024 to May 2025. After: June 2025 to May 2026. A utility needs all 24 months.
  QA        Illinois, a retail-choice state on two grids: Commonwealth Edison Co (PJM) and Ameren Illinois Company (MISO).
            Percent change of the price for each.
  QB        utilities that own their plants and sit inside PJM, against utilities of the same kind in the same state outside
            it. Indiana: Indiana Michigan Power Co against Duke Energy Indiana, Northern Indiana Pub Serv Co, AES Indiana,
            Southern Indiana Gas & Elec Co. Kentucky: Kentucky Power Co and Duke Energy Kentucky against Kentucky Utilities Co
            and Louisville Gas & Electric Co. North Carolina: Virginia Electric & Power Co against Duke Energy Carolinas and
            Duke Energy Progress. Michigan: Indiana Michigan Power Co against Consumers Energy Co and DTE Electric Company.
            Per state: the percent change of the price of each side (revenue and sales summed over the side's utilities), and
            the difference, PJM side minus the other.
  QC        reported without an expectation: the six Ohio distribution utilities (retail choice, all in PJM).
  QD        from data/external/state-electricity.json (by state): the household price of June to September 2026 against June
            to September 2025, median percent change in the eight PJM states of scripts/electricity_load_growth.py and in the
            other 41. PJM's capacity price rose again from 1 June 2026, by about a fifth.
  which utility is on which grid is this definition's own statement, from general knowledge of the grids' footprints.

Expectations written before the run, each reported either way:
  EA  both Illinois utilities' prices rise by at least 8%, and Ameren Illinois's rise is the larger.
  EB  in at least three of the four states of QB the difference lies between -5 and +5 points (a utility that owns its plants
      does not pass an auction price through, so being inside PJM makes no difference of its own).
  ED  in QD the PJM states' median change is at least 1.5 points above the others'.

What it cannot establish: a cause. Utilities differ in fuel, storms and rate cases; a year-on-year change of a utility's
price moves with weather and with its own tariff calendar. The households on bundled service in a retail-choice state are
not all households.

    python3 scripts/electricity_utilities.py --fetch data/external/utility-electricity.json
    python3 scripts/electricity_utilities.py --tabulate data/external/utility-electricity.json data/external/state-electricity.json data/electricity-utilities.json
    python3 scripts/electricity_utilities.py --selftest
```

## A change of plan recorded with this registration

The first idea was to use Illinois as a test of PJM against a grid without a price rise: the north of the state is in PJM, the rest in MISO. Reading before registration showed that MISO's capacity price for summer 2025 also rose steeply (reports of May 2025 gave $666.50 per megawatt-day against about $30 the summer before) and that the announced increase was larger for Ameren Illinois than for Commonwealth Edison. Illinois therefore cannot separate PJM from not-PJM, and the reading asks a different question of it: whether both prices moved on the same date. The separation is sought instead among utilities that own their plants (QB).

## Forecasts registered 2026-12-21, before the dates they concern

1. Delivery year from June 2026: when the state file covers June 2026 to May 2027, the median percent change of the household price against June 2025 to May 2026 will be at least 1.5 points higher in the eight PJM states than in the other 41. (PJM's capacity price rose from $269.92 to $329.17 per megawatt-day.)
2. Delivery year from June 2027: when the state file covers June 2027 to May 2028, the same difference against the year before will lie between -3 and +3 points. (The price for that year, $333.44, is 1.3% above the year before: this page's reading predicts no further gap from the auction alone.)

Both will be read from EIA's file as it then stands and reported either way.

## Result of the first run (2026-12-21), written after it

`data/electricity-utilities.json`: all 23 utilities found in the three files, each with all 24 months.

**EA did not hold as written.** Both Illinois prices rose more than 8% (Commonwealth Edison +17.87%, 15.86 to 18.70 cents; Ameren Illinois +10.30%, 15.42 to 17.01 cents), but the larger rise was Commonwealth Edison's, not Ameren's. The expectation had been drawn from the announced summer increases; over twelve months the order is the other way.

**EB did not hold as written.** The two sides were within five points in two of four states (Kentucky +1.95, North Carolina -4.27). In Indiana and Michigan the PJM side rose less by 9.50 and 11.81 points (Indiana Michigan Power +4.11% in Indiana and -5.40% in Michigan, against +13.61% and +6.41% for the utilities outside PJM). In none of the four states did the PJM side rise more than two points above the other. The expectation of "no difference" was wrong in its form; the thing it was meant to test, that a plant-owning utility inside PJM carries no premium, is not contradicted.

**ED held.** June to September 2026 against June to September 2025: +9.65% at the median in the eight PJM states, +4.77% in the other 41; difference +4.88. By state: Virginia +10.86%, Ohio +10.49%, Pennsylvania +10.04%, District of Columbia +9.96%, Maryland +9.34%, Delaware +8.60%, West Virginia +1.64%, New Jersey +1.23%.

QC, no expectation. Ohio: Dayton Power & Light +21.15%, Duke Energy Ohio +14.73%, Ohio Power +9.71%, Ohio Edison +9.06%, Toledo Edison +8.69%, Cleveland Electric Illuminating +6.62%.

Page: section "Utility by utility" of `household-electricity-prices-and-load-growth.html`.
