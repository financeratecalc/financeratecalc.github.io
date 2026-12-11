# Addendum 1 (2026-12-11, after the first run)

The definition lists the description among the fields kept for each row. The first run kept it only once per code, setting and
modifiers (in "charges"), not on each payer row, so rows that share a code, payer, plan and setting but come from different
hospital lines (for example a facility line and a contrast line) could not be told apart. The builder now keeps the
hospital's description on every row (field 10, "description"). Nothing else changes; the second run replaces the first run's files.
