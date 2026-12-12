# Addendum 5 (2026-12-12, after reading the PPO-00_P3 file: an analysis rule added after the run)

In the PPO file, NPI and EIN matches pull in facility rows of other hospitals listed in the same provider groups (for example
veterans' hospitals, or another hospital of the same system). For the comparison, an insurer facility row now counts for a location
only when the row's business name shares a distinctive word (Addendum 2 list, city words excluded per Addendum 3) with the location
name. This rule was set after seeing the rows, so results under it are labelled as such and the unfiltered counts stay published
beside them.
