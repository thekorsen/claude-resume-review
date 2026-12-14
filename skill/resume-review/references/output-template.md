# Output template (aggregator and orchestrator)

All files go in `<role folder>/reviews/<YYYY-MM-DD>-<resume-stem>-<mode>[-k]/`.

## summary.md (what the user sees; about one screen)

```markdown
# Resume review: <resume file> → <role>, <company>  (<mode>, N=<runs>)

**Final band:** <median band> — binding gate: <Human Read | Coverage | forced call> · <settled | **unsettled**: <unsettled_reasons>; band turns on <dimension(s) with changes_band, ratings by run>>
**Human Read:** <median> (range <min>–<max>; floor ±8, placeholder) · consensus caps: <list | none>
**Forced calls:** <e.g. Yes, Yes, No> → majority <x>
**Coverage:** <median> (range <min>–<max>; floor ±1.5) · base Coverage <median> (lens runs)
**Gap:** Coverage − Human Read = <x> <"> 15: rubric-optimization signature" if applicable>
**Render:** tier <L|W|P|X|T>, <n> page(s), producer <…> <NOT ASSESSED lines, stated plainly>
**Claim calibration:** <reference bank used (family, n) | "Known gap: no comparative reference set; magnitudes judged from claim-benchmarks.md and stated assumptions.">
**Isolation:** <guard verified for author + run-1..N | which runs were discarded and why>
**Preflight:** <errors/warnings count from preflight.json, e.g. "1 error (relative link), 2 warnings" | "clean"> (mechanical checks; not scored)
**Warnings:** <manifest warnings, JD injection flags, unreleased lab changes, benchmarks age>

## Top 3 issues (consensus or confirmed recurring mention)
1. <issue> [<defect code>] — "<quote>" (p1, <where>) — <runs that recorded it, e.g. 3/3 | "recurring mention 3/5, recorded by 0">

## Real experience gaps (consensus; not fixable by editing, never capped)
- <code> (k/N) — <one-line quote>

## Top 3 edits (full mode; from stage-b.md)
1. <edit> — Human Read effect <…>; space <…>; <TRADE-OFF: candidate decides>

## Questions (up to 3)

## Single-run notes (not consensus; did not affect the headline)

Files: report.md · stage-b.md · runs/ · render/pages/
```

## report.md

1. A cross-run table: run, Human Read, caps, forced call, Coverage, final band, defects. Below it, the rating-split table from `rating_splits` (dimension, ratings by run, whether the split changes the band) and `band_status`.
2. Consensus findings (by defect code), real gaps, recurring mentions, then single-run findings. List any label merges the aggregator made by hand.
3. The **median run's** full report, verbatim (the run whose Human Read is closest to the median). The aggregator writes the line `{{MEDIAN_RUN}}`; `split_aggregate.py` substitutes the run file.

## manifest.json (written by the orchestrator at the end)

`{date, mode, release, model: "session default" or pinned per phase, runs, band_status, preflight summary, rubric/benchmarks/lens sha256 (from RELEASE.md), role_context sha256, jd sha256, render manifest, reference_bank: path|null, guard verify result, writing_rules sha256}`

After Stage C, add `stage_c: {approved_edits, source, output, writer_report, preflight summary, diff_unmapped: 0, candidate_approval: "<quote>"|null, promoted: bool}`.

## Scorer summary block

Defined in `.claude/agents/resume-scorer.md`; parsed by `scripts/aggregate.py` (last ```json block of each run).

## Rules for reporting
- No number without its range. No delta smaller than the noise floor reported as a change.
- Only consensus findings (≥2 of 3, ≥3 of 5) drive caps in the headline. A recurring mention (≥3 runs mention it in prose) is reported as a finding but never applies a cap.
- State NOT ASSESSED items plainly (render tier X/T).
- Nothing is published or shared; no artifacts or docs are created from a review.
