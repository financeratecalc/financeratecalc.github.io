# Addendum 3 (2026-12-11, after the second read: an error in the Addendum 2 NPI rule)

The Addendum 2 rule kept NPPES records sharing any distinctive word with the location name. City names that are part of a
location name ("Brooklyn", "Austin", "Beaumont", "Oak Lawn") counted as distinctive words, so hospitals of other systems in the
same city were kept (for example a different Austin hospital for the Austin location). This was found after the run, by reading
the names of the NPIs on the matched facility rows.

Correction, applied in the comparison and not by re-reading the file: a kept NPI counts for a location only if the shared word
is not part of the location's city name. Rows matched only through NPIs that fail this test are dropped from the NPI column and
listed. The second read itself (data/insurer-rates/uhc-choice-plus-npi.json) is not changed.
