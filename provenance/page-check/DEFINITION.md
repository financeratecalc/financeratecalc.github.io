# Check my page — definition (registered 2026-12-12, before the tool was published)

What it does: a reader enters the address of one public web page. The FRC worker (`/page-fetch`, frc-mcp 1.72.0)
fetches that page once and returns its HTML; the reader's own browser parses it as inert text (scripts never run) and
looks for the official US amounts in `extension/table.js`, the same table and the same rules as the FRC Figure Check
extension (`judge`, `blockText` and the amount patterns are copied from `extension/content.js` when the page is built,
so the two cannot drift apart).

An amount is reported only when a word about its subject is in the same paragraph or table row (and, for a state
rate, the state's name). Each finding is one of: out of date, changes within 45 days, in force, announced not yet in
force, or an old year's amount labelled with its year. The date used is the reader's own date.

What it does not do: it does not judge any sentence other than these amounts, does not say a publisher "violates"
anything, does not rank sites, and does not store the address or the page. The worker counts fetches (one number a
day, "page-check") and nothing else. Pages behind a sign-in, very large pages (over 2 MB) and pages built only by
script after loading are not readable; the page says so instead of reporting "nothing found".

Limits stated on the page: a page with no finding is not certified correct; only the amounts in the table are looked
at. The first published version of this definition stands; changes go in ADDENDUM files.
