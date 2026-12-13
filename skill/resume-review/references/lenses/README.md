# Lenses

A lens is an optional, employer-specific module (`<company>.md`). The orchestrator picks it when the posting's company matches a file name here, and says which lens it used ("lens acme"), or "none".

**A lens may** change Coverage dimension weights and row mapping, add direct ratings with anchors, replace Pass 1 checks, and define a separate rating for written answers (rubric §6).
**A lens may never** change the Human Read, the gate, the caps, Pass 3b and its integrity guard, the two-stage rule or the integrity rules.

**Adding one:**
1. Draft `<company>.md` from `_template.md`, using only tiered, cited public statements ([P] the employer's own pages, [S] credible secondary, [A] anecdotal).
2. Lenses are about employers, never candidates: no candidate facts, ever.
3. The candidate reads it.
4. Save it here and record its hash in `../RELEASE.md`. Until a planted-defect set passes with the lens on, the summary must say "lens <x> (uncalibrated)".

| Lens | Lab source | Calibration status |
|---|---|---|
| _(none shipped)_ | Write your own from `_template.md`, from the employer's public statements only | uncalibrated until the planted-defect set passes with it |
