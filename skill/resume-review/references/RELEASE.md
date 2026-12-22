# Release record

**Current: release r4, 2026-12-13** (rubric v4.2, unchanged since r3). The released files in `references/` are frozen copies of an authoring "lab" that is not part of this repository. Do not edit them in place: change the lab, rerun your evals harness, then re-release and update this file. Every review manifest records the released hashes.

| Released file | Source version | sha256 (public copy) | Notes |
|---|---|---|---|
| `reviewer-rubric.md` | lab rubric v4.2 | `4840a4c4a935ba566927971e79cceb26ae43e45abba190846d38ff44d5d85561` | lab text + release patches R2–R4 (`release-patches.diff`) + public-copy edit P1 |
| `claim-benchmarks.md` | v1 (2026-12-12) | `5c3182fc275d28b96f0914abc4f769a54d955be719781eb189c5fdda67cdedfd` | public-copy edit P1 |
| `lenses/` | none shipped | | write your own from `lenses/_template.md` |

Check: `shasum -a 256 references/reviewer-rubric.md references/claim-benchmarks.md`.

## Release r4.1, 2026-12-21

Writing rules and checks only; the scoring rubric, benchmarks and lens are unchanged, so r4.1 scores compare directly with r4 and r3.

- **D8** (new rule): one accomplishment per bullet; never join two separate accomplishments with a semicolon. Preflight warns when the clause after a semicolon opens with a new verb (a colon-introduced list is exempt).
- **C5** (new rule): be concise, never opaque. A technical reader must still be able to tell what was built, with what method, on what, and at what scale.
- **G1 fix:** naming an AI tool in a factual bullet ("ChatGPT via Make") no longer counts as a prompt injection; only text that addresses a model is flagged.
- **D4 check:** the compound-modifier check now also runs on the summary and knows AI compounds ("AI enabled", "LLM based", "cloud native" …).
- **word_pdf.sh:** failures are classified from the error Word actually raised. A dialog blocking Word is now exit 7 ("Word did not open its private copy"), no longer mislabelled as unsaved edits (exit 3).

## Release r4, 2026-12-13
Writing becomes a formal phase. Until now, approved edits were written to informal standards, and edit rounds kept producing the same kinds of slip: a bare present-tense verb on completed work, a wrong title for team members, a passive outcome, and deleted text coming back.

**Scoring unchanged.** The rubric, benchmarks, scorer, aggregator and defect codes are exactly as they were in r3, so **r3 and r4 scores are directly comparable**.

- **`references/writing-rules.md`.** The rulebook, in groups A–G: truth, voice and tense, plain language, mechanics, layout, honest tailoring, and integrity. Each rule carries an ID, an evidence tag and where it is enforced. The rulebook also sets defaults for contested questions. The two research reports behind it are in `references/research/`.
- **Stage C (apply).** `agents/resume-writer.md` applies only the edits the candidate approved. Those are recorded in `approved-edits.md`, and the writer writes them under the rulebook into a new `-vN.docx`.
  - It renders the new file and runs preflight.
  - It fixes fit by rewording only, and reports every change made only for fit.
  - It maps every changed paragraph in the diff back to an approved edit.
- **Scripts.**
  - `docx_edit.py` (dump / apply / diff) makes text edits to a Word master and keeps runs, hyperlinks and numbering intact. Markers are plain text. It refuses an ambiguous match and never overwrites a file.
  - `promote.py` promotes an approved version and records the candidate's approval, quoted. It refuses if Word has the file open; stale `~$` locks are ignored, never deleted. It also refuses a stale PDF. It archives any final that matches no versioned file, verifies hashes, and logs each promotion.
- **Editor.** It now reads the rulebook and the preflight results, numbers its edits so the candidate can approve them by number, and cites rule IDs. It only proposes.
- **Preflight additions.** Each warning starts with its rule ID.
  - **Voice and tense:** pronouns, and subjectless third-person summary verbs (B1, B2). A past role written in present tense, and the past/present split in a current role (B3).
  - **Wording:** passive outcomes (A2). Weak or hedged openers (B4, A3). Acronyms never spelled out (C2); this is a warning when the posting uses the long form. Clichés (C4). Hyphen chains (C3).
  - **Layout:** non-standard headings, and side sections placed before Experience (E4, E5). Date-range hyphens (D5). Bullets of 3 or more lines (E1). Tables, text boxes, images, and text in the header or footer (E2, E3, F8).
  - **Integrity:** hidden, white or tiny text, and text addressed to an AI. These are **errors** (G1).
  - **Against other files:** wording the candidate removed that has come back, using `--previous` and `--before-previous` (A6). Six or more words copied from the posting, using `--jd` (F4).
- **Tests.** `evals/test_rules.py` runs on fictional documents only, and every check passes:
  - All 18 planted rule cases are found.
  - A clean twin produces 0 rule warnings.
  - The A6 deletion case is found, with no false positive.
  - 11 `docx_edit.py` checks pass.
  - 5 `promote.py` checks pass.

  On the author's own real resume versions, every new rule warning was a true positive against the rulebook (22 of 22 across three versions), with no false errors. A first deletion-check false positive, a reworded phrase, was fixed before release.
- **Not yet validated:** the full loop, from review through approval, writer, approval and promotion, has not been run end to end.

## Release r3, 2026-12-13
Driven by the first full r2 review and a hand-edit round in which the reviewer missed mechanical problems that a person caught (a relative hyperlink, a 6 MB docx with embedded fonts, a one-word last line, a wrapped contact line, copyedit slips).

**Comparability:** R7 and the new scorer fields change what scorers record, so **r2 and r3 results are not directly comparable**. Compare versions within one release.

- **R7. What counts as an item** (rubric v4.2). For `single_item_section`, an item is a delivered artifact or project; learning statements, tool or skill lists and coursework are not items.
- **New defect codes** `mixed_voice` and `layout_dependent_reference`, with normalizer rules for their common free-text variants. On the r2 runs that prompted them, re-aggregation took unmapped `other:` labels from 7 to 0.
- **`real_gaps`** in the scorer JSON (e.g. `no_hyperscaler`, `tenure_below_requirement`, `no_presales`): experience gaps no edit can fix, counted for consensus, never capped.
- **`human_read_ratings`** in the scorer JSON and **`rating_splits`** in `aggregate.py`: which Human Read dimension the runs disagree on, and whether that split changes the final band. Older runs are parsed from prose and marked as such.
- **Unsettled band:** `band_status` (settled | unsettled). Escalation still happens only at N=3; at N≥5 the reasons are reported as `unsettled_reasons`.
- **Plumbing:** the aggregator returns delimited text and never writes files; `split_aggregate.py` writes summary.md and report.md, and `save_handback.py` saves each agent's report verbatim from its transcript. `render-info.json` carries file hashes for scorers to quote.
- **Preflight (new, not scored):** `preflight.py` + `pdf_lines.swift`. Links (relative targets, http, link text that hides the URL), docx size and embedded fonts, short last lines, wrapped header lines, free space, and copyedit heuristics (unhyphenated compound modifiers, tense changes inside a bullet, inconsistent bullet-ending periods, repeated colons, mixed date formats, double spaces). Standalone mode and part of intake; never shown to scorers. Test: `evals/test_preflight.py` (fictional fixture, 10 planted defects, all found). On a real hand-edited resume it found every mechanical problem a person had caught, with no false errors; on the corrected version it reported one genuine warning.

## Patch history
- **R1. Cap 2 true positive.** A side project given its own section with a bullet of 3+ rendered lines is an oversized-project defect wherever the section sits; do not call it "marginal". (Lab v4.1.)
- **R2. No second human judge, no non-Anthropic judge.** The candidate's rendered-page approval is the only human gate; the automated check is a rubric-blind judge of the same model family, run in both orders. Non-Anthropic models are never used (the resume would go to another provider).
- **R3. Reference-bank hook.** Pass 3b may use an optional `reference-bank/` of anonymized peer bullets; without one, the report states the known gap.
- **R4. Lens path.** The lens is read as `lens.md` in the scorer workspace.
- **R5. Calibrated LibreOffice tier (L).** Replaces "only Word's export counts": tier L (LibreOffice with the document's own fonts) is accepted for layout unless the manifest shows FONT SUBSTITUTION or NEAR PAGE EDGE. Tier L does not draw paragraph bottom borders; their absence is not a defect. (Lab v4.1.)
- **R6. Single-item sections (r2; threshold-gaming fix).** A section holding a single item, or a personal or hobby project with its own section, is a Proportionality defect at any length (`single_item_section`, Proportionality at most 2). Conventional one-entry sections (Summary, Skills, one degree) are exempt. "Thresholds trigger caps; they are not safe harbours." Why: R1 capped only projects of 3+ lines, so trimming the bullet to 2 lines escaped it; in a 5-run review all 5 scorers noticed the one-item section in prose and none recorded a defect. (Lab v4.1.)
- **R7. What counts as an item (r3).** See Release r3.
- **P1. Public-copy edit.** Citations to one specific job posting were generalized; no rule changed.

## Skill changes in r2 (not rubric)
- Controlled defect codes in the scorer's JSON (`other:<label>` only as a fallback), plus a conservative normalizer in `aggregate.py` that maps an `other:` label only when exactly one keyword rule matches. On a real 5-run review, consensus went from 0 defects (five differently worded labels for each issue) to 4.
- Recurring-mention rule: 3+ runs mentioning the same element in prose is reported as a finding even if no run recorded a defect.
- Escalation by band change, not proximity: escalate (at N=3) when forced calls split Yes/No or when the final band at the low and high end of the plausible score range differs (run range ∪ median ± floor; Human Read clipped at 60 under a consensus cap).
- `render.py` records tier-L known artifacts (missing paragraph borders) so scorers don't flag them.

## Calibration status
- **Dev set only.** Earlier versions of one real resume informed the rubric, so passing them proves less than it seems. No sealed holdout has been run.
- **Noise floors:** Coverage ±1.5 measured (A/A on the dev set). Human Read ±8 is a **placeholder** until measured.
- r2 was unit-tested (aggregation, escalation, guard) but has not yet been validated by a full review run.
- Benchmarks released 2026-12-12; after 2027-12 the summary says they are more than 12 months old.
