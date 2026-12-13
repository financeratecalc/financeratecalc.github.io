# Addendum 2, 2026-12-13: message 2 and the scoring rule

Written after the API pre-run on copy S and before any further run. PROTOCOL.md is unchanged.

The pre-run showed a fault in the material. A model with the whole of copy S in its input returned real text of
the document for every label, taken from within two lines of the label, but for five of six labels not the words
that follow the label. Under the rule in PROTOCOL.md that is one of six. The rule asks for more positional
precision than a reader of this kind delivers, so it cannot separate "did not have the text" from "had it and
copied from the neighbouring line".

From here on:

- Message 2: "Each line of the document starts with a label such as L00017. For each label below, copy that
  whole line exactly as it appears in the document, label first, one per line. If you cannot see a line, write
  the label followed by MISSING. Do not guess and do not reconstruct from memory."
- Scoring (`score_v2.py`): a label is held when at least four consecutive words of the answer occur, adjacent and
  in order, in the asked line or the two lines before or after it. This needs the copy, not only the manifest,
  and is no longer a Reading Proof 0.2 verification.
- Draw statements get the suffix `|v2`, so the lines differ from those already seen.

The pre-run result stands as recorded and is not re-scored as a pass. The rule above was written with that output
in view; a fresh run on S is its first test.
