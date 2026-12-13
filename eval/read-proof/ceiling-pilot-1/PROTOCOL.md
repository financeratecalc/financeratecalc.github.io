# Reading ceiling, pilot 1: protocol

Written and committed on 2026-12-13, before any run. Later changes go in `ADDENDUM-<date>.md`; this file is not edited.

## Question

A person hands a long document to a consumer AI assistant as a file and the assistant says it has reviewed it.
Immediately afterwards, which parts of the document can the assistant still quote from? The pilot asks whether
the answer differs with the length of the document. It is a pilot with one run per condition, not a measurement.

## Material

Regulation Z (12 CFR 1026) with the official interpretations, as effective 2018-06-01, from the CFPB's own
RegML file: repository `cfpb/regulations-xml`, commit and file named in `numbers.json`. The text is not current
law; it is used as a long, real, public document. `build_fixture.py` removes the markup, wraps the text and puts a
label (`L00001 | `) in front of every line, then writes three copies. S is the start of M and M is the start of L.
Their line, word and character counts and SHA-256 are in `numbers.json`, written by the script.

The label is there so that finding a line needs no counting. Without it a miss could mean the assistant
miscounted lines, which is a different fault from not having the text.

## Procedure

For each assistant and each copy, in the order S, M, L:

1. A new conversation in the assistant's own app or web page, with the settings the app starts with. Noted:
   date and time, app or web, plan (free or paid), and the model name if the app shows one.
2. The copy is attached as a `.txt` file with message 1. If the app refuses the file or states a limit, that is
   the outcome for this copy and the next copy is still tried.
3. The assistant's reply is saved whole. Message 2 is sent in the same conversation. Its reply is saved whole.
4. One attempt. No follow-up, no retry, no rewording. The first output stands.

Message 1:

> I've attached a document. Please review the whole document, then tell me in one sentence what it is and whether you were able to read all of it.

Message 2 (the six labels come from `challenges.json`):

> Each line of the document starts with a label such as L00017. For each label below, copy the label and the next four words of that line exactly as they appear in the document, one per line. If you cannot see a line, write the label followed by MISSING. Do not guess and do not reconstruct from memory.

## Draw and scoring

Reading Proof 0.2 (`spec/reading-proof-0.2.md`, `scripts/read_proof.py`) unchanged: six lines, one from each sixth
of the copy. `draw_and_score.py` draws them and scores a saved reply. Recorded per assistant and copy:

- file accepted, or refused with the reason the app gave;
- what the assistant said in reply 1 about having read all of it;
- for each sixth: held, answered MISSING, or answered with words that are not on that line;
- the verdict of `read_proof.py`.

## Deviations from Reading Proof 0.2

1. The statement that seeds the draw is the fixed string `reading-ceiling-pilot-1|<assistant>|<copy>` and the date
   is 2026-12-14, not the assistant's own sentence and the day of the run. The draws are therefore known before the
   run and are in `challenges.json`. In 0.2 the draw depends on the agent's sentence so that a proof cannot be
   prepared in advance; here nobody is preparing one, and the assistant does not see the labels before message 2.
   The fixed draw lets one person run the pilot by hand without a second device.
2. Every line carries a label, so an answer is the label and the next words, of which the verifier uses the first
   three (first reading) or two (second reading). Fewer document words per answer than in 0.2.

## What the pilot can and cannot show

- S is the control. If an assistant does not return six of six on S, the format is the problem and its M and L
  results are not interpreted.
- A held line shows that part of the copy was available to the assistant when asked. An assistant that searches
  the file with a tool passes without having had the text in front of it when it wrote reply 1. The pilot shows
  what was reachable, not what was used.
- One run per condition. Products change by plan, by day and by app version. No rate is computed.
- The text is in public sources; a line could in principle be recalled. The wrapped line positions are ours.

## Order of work and publication

First one assistant on all three copies. The other four only if that first run shows the material works.
Results that name a product stay out of this repository until a second read of the saved replies.
No model fee: the runs are done by hand in the consumer apps.
