# Job ads below the wage floor: pilot of one data source (2026-12-06, evening). Result: this source does not carry it.

Idea tested: on 2 January, count job ads in the sixteen states whose stated hourly pay is below the new state minimum.
Source tried: the Adzuna jobs API, on its trial terms (a data-quality check; nothing stored, nothing published; no
advert text, employer or link in any output). 11 of the 25 trial calls were used, in four runs of
.github/workflows/job-ads-pilot.yml. No card was added.

What the calls showed
- where=Washington returns the Washington, D.C. area. location0=US, location1=Washington returns the state (138,290 ads).
- Pay is annualised; hourly pay appears as rate x 2080 (31,200 = $15.00, 166,400 = $80.00). So floor x 2080 is the right comparison.
- 44 to 64% of pay figures on unfiltered pages are the provider's estimates (salary_is_predicted = 1).
- Ads with no pay are stored with pay 0 and flagged as not estimated. With salary_max at the floor, 35 to 44 of the 50
  ads on a page were such zeros and the rest were estimates; not one was an ad with stated pay below the floor.
- salary_min does not remove the zeros (count 13,912 with a lower bound of $5 x 2080, the same zeros on the page).
  sort_dir is refused, so the lowest stated pay cannot be listed first.

Conclusion: the counts this API returns for "at or below the floor" (17,294 for Washington) are mostly ads with no pay
at all. A number built on them would be wrong. To use this source one would have to page through every ad of a state
and filter on our side (about 2,800 calls for Washington alone), on a paid plan, and the share of ads with stated
hourly pay near the floor looked small in what we saw. Not pursued on this source.

The question itself stays open. Sources not yet looked at: the states' own public job banks; published research data
on posted wages.
