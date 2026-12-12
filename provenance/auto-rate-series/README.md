# Car loan rates by credit score, monthly since 2016

Definition: the docstring of scripts/auto_rate_series.py, registered in the commit that added this file, before any filing was
read for the series. Changes after the first run go in ADDENDUM files here; the docstring is not edited.

Runs: push a RUN-* file here. The workflow lists every auto loan trust's earliest ABS-EE filing (trusts.json), reads them in
12 parallel shards, combines the shards into data/auto-rate-series.json (sealed with sha256), and commits both.
