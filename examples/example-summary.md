# ILLUSTRATIVE OUTPUT — hand-written, not produced by a pipeline run

This excerpt shows the *shape* of `summary.md` for the fictional resume and posting in this folder. Numbers are plausible but invented; a real run produces them from 3–5 isolated scorers.

```markdown
# Resume review: resume.docx → Partner Solutions Architect, Lumenfold Analytics  (full, N=5)

**Final band:** Possible / borderline — binding gate: Human Read
**Human Read:** 61.3 (range 57.5–65.0; floor ±8, placeholder) · consensus caps: none
**Forced calls:** Yes, Yes, No, Yes, Yes → majority Yes
**Coverage:** 71.8 (range 69.9–73.4; floor ±1.5)
**Gap:** Coverage − Human Read = 10.5 (under 15: no rubric-optimization signature)
**Render:** tier L (LibreOffice, document fonts embedded), 1 page, 0.6 in free on the last page
**Claim calibration:** Known gap: no comparative reference set; magnitudes judged from claim-benchmarks.md and stated assumptions.
**Isolation:** guard verified for author + run-1..5; 0 denied attempts
**Escalated:** N=3 → 5. Human Read 53.8–69.0 spans the 65 limit, so the final band could be
Possible or Competitive.

## Top 3 issues (consensus or confirmed recurring mention)
1. Thin concurrent current role [thin_current_role] — "Owned partner technical onboarding." (p1, second Brightwater heading) — 5/5
2. Unattributable outcome [unattributed_outcome_claim] — "Was involved in partner-sourced deals worth $20M+" (p1, Brightwater bullet 3): a reader cannot tell what Jordan did — 4/5
3. One-item section [single_item_section] — "SIDE PROJECTS" holds one 2-line bullet and splits Experience — recorded 3/5 (under r1 rules this was mentioned in prose by 4/5 runs and recorded by none)

## Top 3 edits (from stage-b.md)
1. Fold the agent project into the Brightwater role as one line ("Built an LLM agent that drafts enablement plans…") and drop the section — Human Read + (Proportionality 2→3); space −2 lines
2. Add a cue to the concurrent headings ("Partner Program Lead (concurrent with SE role)") and one scope line for it — "If true, add: onboarded [N] SI partners in [period]" — Human Read + (Role coherence)
3. Replace "Was involved in" with what Jordan did on those deals, or drop the $ figure — needs candidate confirmation

## Questions (up to 3)
1. How many SI partners did the onboarding program cover, and over what period?

## Single-run notes (not consensus; did not affect the headline)
- Mixed date styles "September 2019" vs "Mar 2023" [date_format_inconsistency] — 2/5
- Headline echoes the posting's wording [posting_echo] — recorded 2/5, mentioned in prose 3/5 → reported as a recurring mention in report.md
```

What the excerpt is meant to show:
- **Medians with ranges, never bare numbers**, and the Human Read floor labelled as a placeholder.
- **The gate:** Coverage is fine (71.8, Competitive), but the page reads as Possible, and the final band takes the lower one.
- **Controlled defect codes** make consensus countable across runs; prose-only observations still surface through the recurring-mention rule.
- **Edits are ranked by effect on the final band**, and anything new is "If true, add…" with placeholders, never invented.
