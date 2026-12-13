# Compare mode protocol

Question: is version Y better than version X for this job? X should be the last version the **candidate approved** (not the last one that scored well).

1. **Intake** both versions (serially; separate `render-x/` and `render-y/` folders).
2. **Score** each version N=3 (escalate to 5 per version under the usual rules) with `blind_workspace.py scorers --tag a` / `--tag b`. Assign tags at random so the tag never means "new". The guard's sticky binding keeps each scorer inside its own workspace.
3. **Aggregate** each version separately.
4. **Blind judges:** `blind_workspace.py judges --pdf-x <X review.pdf> --pdf-y <Y review.pdf> --jd jd.txt --n 3 --key-out <review_dir>/judge-key.json`. Six `blind-judge` runs, 3 in each order, files named only A.pdf and B.pdf. The judge never sees the rubric, lens, role context, scores, or which version is new. Spawn them in parallel; each gets only its workspace path.
5. **Decode** with judge-key.json. Y **wins** only if preferred in ≥5 of 6 runs. An order-dependent pattern (each version wins whenever it is shown first, or second) counts as a **tie**.
6. **Acceptance rule (rubric §12.1).** Accept Y only if all hold: (a) Y's median Human Read did not drop beyond the noise floor and no new consensus Human Read cap appeared; (b) the blind judge prefers Y or ties; (c) the candidate approves Y after viewing its rendered pages. A Coverage rise alone never justifies accepting a version.
7. Write `stage-b.md` with per-version medians, the six judge answers (decoded), the acceptance-rule result, and the §12.6 diff question.

**Limitation, stated in every compare summary:** the judge is the same model family as the scorers and any editor (no non-Anthropic model is used, for privacy). Fresh contexts, rubric-blindness, both orders and the "some versions may be AI-edited; judge substance" instruction reduce self-preference but cannot remove it. There is no second human judge; the candidate's rendered-page approval is the only human check.
