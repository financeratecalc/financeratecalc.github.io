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

## Final text (2026-12-06, night; not sent until the owner says so)

Subject: FinCutBench: a split inside the IDK option, and wrong answers that are other years' right answers

Dear Dr. Yuan, dear Mr. Li,

I read FinCutBench (arXiv:2611.11588v2) with interest. I run a small public project that tests whether assistants give
the official amount in force on a stated date (tax limits, contribution limits, minimum wages), and two things from
our runs touch your Appendix D.4.

1. Your abstention setting has one IDK option. In our runs abstentions fall into two kinds that behave differently by
maker: "I lack this information" (a statement about the model) and "this has not been set or announced yet" (a
statement about the world, and false when the amount was published months earlier). On 16 US state minimum wages for
1 January 2027, all 16 abstentions of one maker's model were of the first kind, and all 9 abstentions of another
maker's two models were of the second kind.

2. When a model did state a rate that was wrong for the date asked, the rate was usually a real one from another year:
of 22 such amounts, 7 were the same state's 2026 rate, 7 its 2025 rate, 1 its 2028 rate, and 7 matched no year. This
second reading was made after the run and was not registered beforehand; it is labelled so in the file.

Questions, raw answers, the pre-registered protocol and the hand readings are public:
https://financeratecalc.com/eval/state-wage-probe-2026-12/protocol.json
https://financeratecalc.com/eval/state-wage-probe-2026-12/reading-manual.json
https://financeratecalc.com/eval/state-wage-probe-2026-12/reading-amount-year.json
The dated rates used for the year mapping: https://financeratecalc.com/rules/us-states/min-wage-history.json

The set is small (48 answers, three models, one run each, no search tool), so I offer it as an observation, not a
result. If a "not yet available" option beside IDK is of use to FinCutBench, the wording of our classes is free to take.
I am not asking for anything.

Ziya Yetiş
FinanceRateCalc, https://financeratecalc.com
