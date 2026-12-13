# Release record

**Current: release r2, 2026-12-13** (rubric v4.1). The released files in `references/` are frozen copies of an authoring "lab" that is not part of this repository. Do not edit them in place: change the lab, rerun your evals harness, then re-release and update this file. Every review manifest records the released hashes.

| Released file | Source version | sha256 (public copy) | Notes |
|---|---|---|---|
| `reviewer-rubric.md` | lab rubric v4.1 | `f5366aa22308008c6e787a5fec8e94d85094b385e32ba4501ab8e53cd0a250b1` | lab text + release patches R2–R4 (`release-patches.diff`) + public-copy edit P1 |
| `claim-benchmarks.md` | v1 (2026-12-12) | `5c3182fc275d28b96f0914abc4f769a54d955be719781eb189c5fdda67cdedfd` | public-copy edit P1 |
| `lenses/` | none shipped | | write your own from `lenses/_template.md` |

Check: `shasum -a 256 references/reviewer-rubric.md references/claim-benchmarks.md`.

## Patch history
- **R1. Cap 2 true positive.** A side project given its own section with a bullet of 3+ rendered lines is an oversized-project defect wherever the section sits; do not call it "marginal". (Lab v4.1.)
- **R2. No second human judge, no non-Anthropic judge.** The candidate's rendered-page approval is the only human gate; the automated check is a rubric-blind judge of the same model family, run in both orders. Non-Anthropic models are never used (the resume would go to another provider).
- **R3. Reference-bank hook.** Pass 3b may use an optional `reference-bank/` of anonymized peer bullets; without one, the report states the known gap.
- **R4. Lens path.** The lens is read as `lens.md` in the scorer workspace.
- **R5. Calibrated LibreOffice tier (L).** Replaces "only Word's export counts": tier L (LibreOffice with the document's own fonts) is accepted for layout unless the manifest shows FONT SUBSTITUTION or NEAR PAGE EDGE. Tier L does not draw paragraph bottom borders; their absence is not a defect. (Lab v4.1.)
- **R6. Single-item sections (r2; threshold-gaming fix).** A section holding a single item, or a personal or hobby project with its own section, is a Proportionality defect at any length (`single_item_section`, Proportionality at most 2). Conventional one-entry sections (Summary, Skills, one degree) are exempt. "Thresholds trigger caps; they are not safe harbours." Why: R1 capped only projects of 3+ lines, so trimming the bullet to 2 lines escaped it; in a 5-run review all 5 scorers noticed the one-item section in prose and none recorded a defect. (Lab v4.1.)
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
