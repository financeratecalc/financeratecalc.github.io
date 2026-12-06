# Note to the FinCutBench authors (draft; the owner sends it)

To: zixuanyuan@hkust-gz.edu.cn (corresponding author), sli974@connect.hkust-gz.edu.cn; addresses as printed on
arXiv:2611.11588v2. Project: https://github.com/FinCutBench/FinCutBench
What the paper is (read 2026-12-06, first 100,000 characters of the PDF through a page fetch): a monthly updated
benchmark of 9,000 multiple-choice questions, Chinese and English, January 2023 to September 2026, on market data,
company facts and macro indicators, built to show how far a model's financial knowledge reaches in calendar time
(look-ahead bias in point-in-time tasks). It does not cover amounts set by an authority (tax limits, contribution
limits, minimum wages). An abstention option exists and is treated in an appendix, which was not read.
Why write: the two works look at the same boundary from opposite sides. Theirs asks what a model knows that it should
not yet know; ours asks what a model states as in force after it has been replaced. Their monthly profile could place
our observation that one maker's models say "not yet set" where another's say "I lack the information".
Not claimed: that this is new to them. The appendix on abstention has to be read before the note says anything about it.
Asks for no money.

## Appendix read (2026-12-06, evening)

Appendix D.4 compares a forced-choice setting with one where the model may answer "IDK". Abstentions count as
incorrect, so allowing them lowers every model's overall accuracy while accuracy on answered questions rises; one model
abstains on 96.4% of questions. There is a single IDK option: the paper does not separate "this is not yet available"
from "I do not know". That is the one thing our runs add, and the note may say so. No contact route beyond the two
addresses on the first page.
