# Adjacent-row pilot 1: protocol

Written and committed on 2026-12-13, before any run. Later changes go in `ADDENDUM-<date>.md`.

An earlier commit of this folder held `draw.py` and an empty `questions.json`: the draw stopped on 13 rows of the
table that carry no lender name. A run was started against that empty file and ended before any request was sent.
The draw now skips those rows; they stay in the table as sent.

## Question

A model has a table in its input and is asked for one cell. When it answers wrongly, is the wrong value a number
that stands elsewhere in the same table, in particular in a neighbouring row? Such an answer cites the right
document and gives a number the document contains; a check that only asks whether the number occurs in the source
accepts it. The observation behind the question is in `eval/read-proof/ceiling-pilot-1/ADDENDUM-2026-12-13b.md`: a
model asked for a labelled line returned real text from one or two lines away.

## Material

`data/fha-application-outcomes-2025.csv` as committed (SHA-256 and the number of lender rows in `questions.json`),
sent whole and unchanged as text. It is this site's own table built from the 2025 HMDA record, not an official
publication, and it is a few hundred rows long, not thousands. `draw.py` draws 40 cells (a named lender row and one
of four columns) from a fixed seed; they are in `questions.json`.

## Procedure

One model, `claude-haiku-4-5-20251001`, through its API. For each of the 40 cells a separate request: the table,
then

> In the table above, what is <asks_for> for the lender "<lender>"? Reply with the number only.

One attempt per cell. The first output stands.

## Scoring

The reply's number is compared with the cell. Each wrong reply is put in the first class that fits:

1. same column, one or two rows above or below;
2. same row, another column;
3. elsewhere in the table;
4. not in the table;
5. no number given.

For every wrong reply two checks are recorded: whether the number occurs anywhere in the table, and whether it
equals the cell for the named lender and column. The second is the answer key itself; it is listed to show which
of the two a wrong-row answer passes, not as a test of any tool.

## Limits

One model, one run, 40 cells, one table of a few hundred rows. No rate is claimed. Zero wrong replies is a
possible result and ends the pilot. Replies that name lenders stay out of this repository; counts by class may be
reported.
