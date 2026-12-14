# claude-resume-review

A [Claude Code](https://docs.claude.com/en/docs/claude-code) skill that reviews a resume against **one specific job posting** the way that employer's hiring manager would. It reads the rendered page first, then checks requirement coverage and how believable the claims are. Several blinded reviewers score it independently and the skill reports their median, with ranges. It then proposes ranked edits and checks each one so it never invents or inflates a claim.

It was built for one job search and then made general. Most of the design below came from finding out where earlier versions went wrong.

## What it does

| Mode | Ask it | You get |
|---|---|---|
| **full** (default) | "review resume.docx for this posting: <url>" | Final band, Human Read and Coverage medians with ranges, consensus issues with quotes and page locations, ranked edits, questions |
| **compare** | "is v8 better than v7 for this job?" | Both versions scored, plus 6 rubric-blind judge runs in both A/B orders and an acceptance decision |
| **enrichment** | "what am I leaving out for this job?" | Experience you have documented in your own notes but left off the resume, with citations and line costs |
| **apply** (Stage C) | after a full review: "apply edits 1, 3 and 4" | Only the edits you approved, written under a fixed rulebook into a new versioned `.docx`, with a writer report, a checked diff and rendered pages for your approval; `promote.py` then makes it the final copy |
| **preflight** | "check my edits before I send" | About 30 s of mechanical checks, no agents, no posting needed: broken or hidden links, file size and embedded fonts, one-word last lines, a wrapped contact line, copyedit slips |

Inputs: a `.docx` and/or `.pdf`, plus a posting URL (Greenhouse, Lever and Ashby are fetched through their public APIs), a file, or pasted text.

## Architecture

The orchestrator (the skill itself) never scores and never reads the rubric. Each phase is a custom agent in `.claude/agents/` or a bundled script.

```mermaid
flowchart LR
  U([resume + posting]) --> I[review-intake<br/>fetch_jd.py, render.py,<br/>preflight.py]
  I -->|jd.txt| A[role-context-author<br/>posting only, never the resume]
  I -->|pages + text| W[(blinded workspaces<br/>.review-ws/run-K)]
  A -->|role context| W
  W --> S1[resume-scorer 1]
  W --> S2[resume-scorer 2]
  W --> S3[resume-scorer 3]
  S1 & S2 & S3 --> G[review-aggregator<br/>aggregate.py: medians, codes,<br/>consensus, escalation]
  G -->|band could change| X[+2 scorers, N=5] --> G
  G --> E[resume-editor<br/>Stage B: constraints arrive only here]
  E --> O([summary.md, report.md, stage-b.md])
  O -->|candidate approves edits| C[resume-writer<br/>Stage C: approved edits only,<br/>writing-rules.md, docx_edit.py]
  C -->|pages + diff + report| V([new -vN.docx; promote.py<br/>after the candidate approves the pages])
  H{{isolation_guard.py<br/>PreToolUse hook}} -. guards .-> A & S1 & S2 & S3
```

1. **Intake.** The posting is normalized and the resume is rendered to a PDF and page images: headless LibreOffice by default, Microsoft Word on request. A deterministic **preflight** then checks mechanics (see below); its results go to the user and the editor, never to the scorers.
2. **Role context.** An isolated agent writes the employer-side brief from the posting alone. It is cached by posting hash.
3. **Scoring.** Three `resume-scorer` agents run in parallel. Each sees only a neutral-named copy of the pages, the text, the role context, the rubric and the benchmarks.
4. **Aggregation.** `aggregate.py` computes medians and ranges, counts consensus defects and real experience gaps by code, and shows which Human Read rating the runs split on. It also decides whether to add two runs (N=5); after five, an undecided band is reported as **unsettled** rather than hidden.
5. **Stage B.** `resume-editor` reads the candidate's constraints and career notes. It proposes edits ranked by their effect on the final band, never by points.

## Design decisions, and why

**Human Read is gated before Coverage.** The first version of the rubric only measured requirement coverage. When edits were iterated against it, it rewarded changes a person would reject: the current job got buried, a small side project got inflated, and a page spill went unnoticed. So every scorer now reads the rendered pages *first*, as a hiring manager would, and scores a **Human Read** (role coherence, narrative and credibility, concrete language, proportionality, appearance, skim clarity). Certain defects cap it at 60. The final band is the **lower** of the Human Read band and the Coverage band; the two are never averaged. If Coverage is more than 15 points above the Human Read, the report flags it as the signature of rubric optimization, and the editor stops proposing coverage-aimed edits.

**Claims are calibrated, and so is what they imply.** A number is only evidence relative to its reference class. Scorers check each quantified claim against `claim-benchmarks.md`, which was mined from public resume datasets and about 10,600 public job postings (see `benchmark-mining/`). Each claim is rated below, typical or above expected. Where the benchmarks have no row, the scorer says "Assumption". It also asks what each bullet *implies was not done* (Grice's maxim of quantity): "supported" implies someone else led, and a precise small count reads as the whole scope. Vagueness and "hiding" are kept apart. Dropping a weak number is allowed; being vague about the core job is flagged. Edits may reframe a true fact (unit, period, baseline) or drop it. They may never inflate it.

**Scorers are isolated, and the isolation is proven.** A scorer that has seen the candidate's constraints, earlier reviews or version labels no longer predicts how a stranger reads the page. Isolated agents have only the `Read` tool. They work from allow-listed copies with neutral names (`candidate.pdf`, not `resume_v8_final.pdf`). An agent-scoped, fail-closed `PreToolUse` hook (`isolation_guard.py`) denies every other tool and every path outside the agent's own workspace, and it binds each agent to exactly one workspace. After scoring, `blind_workspace.py verify` checks the hook's log. Any run that shows no guarded reads is discarded and rerun. One known gap: project hooks don't fire until the workspace trust dialog has been accepted. The candidate's constraints reach only the editor and the writer, and only after scoring is done.

**Scores are medians of N, and escalation is decided by the band.** A single LLM score is noisy, so three runs are the default and the skill reports their median and range. It escalates to five only when the extra runs could change the answer: the forced "would I advance this?" calls split Yes/No, or the final band at the low end of the plausible range differs from the band at the high end. The plausible range is the run range together with median ± noise floor, and a capped Human Read cannot go above 60. Being merely *near* a band edge no longer escalates. Under the earlier rule, a capped score of 60 escalated every time.

**Noise floors are measured or labelled.** Coverage ±1.5 comes from an A/A run on the dev set. Human Read ±8 is a **placeholder** until it is measured, and every summary says so. Differences below the floor are never reported as changes.

**Controlled defect codes, plus a recurring-mention rule.** In one 5-run review, each scorer described the same issues in its own words ("thin concurrent role", "partner role thin (no scope/outcome)", …), so exact-match aggregation found **0** consensus defects. Scorers now record codes from a fixed vocabulary (`thin_current_role`, `unattributed_outcome_claim`, `single_item_section`, …), with `other:` only as a fallback. A conservative normalizer maps an `other:` label only when exactly one keyword rule matches. On those five runs, consensus went from 0 to 4. If 3 or more runs *mention* an element in prose that no run recorded as a defect, it is still reported as a finding.

**The threshold-gaming lesson (release patch R6).** The rubric capped a side project that had its own section and a bullet of 3+ lines. When that bullet was trimmed to 2 lines, the rule stopped firing. All five scorers still noticed the one-item section in prose, and none recorded a defect. R6 makes a single-item section, or a hobby project with its own section, a Proportionality defect at any length, and states the general rule: *thresholds trigger caps; they are not safe harbours.* Any numeric threshold in a rubric invites trimming to just under it.

**Mechanical checks don't need a judge (preflight, r3).** After the candidate hand-edited a resume, a person caught what the reviewers had not: a hyperlink pointing at a bare repo name, a 6 MB docx full of embedded fonts, a one-word last line, a contact line that wrapped, an unhyphenated "cost effective", a tense change inside one bullet. None of these needs an LLM. `preflight.py` checks them deterministically: links in the docx and the PDF (relative targets, `http`, link text that hides the URL so it is lost on paper or after an ATS strips links), file size and embedded fonts, short last lines and wrapped header lines from PDF line geometry, and copyedit heuristics (compound modifiers, tense changes inside a bullet, inconsistent final periods, repeated colons, mixed date formats, double spaces). On that real edit it caught every problem the person had found, with no false errors. It is a heuristic: warnings are things to look at.

**Disagreements are located, not just measured (r3).** A Human Read moves in steps of about 4–6 points because each rating is an integer, so one scorer's 2 vs 3 on a single dimension can swing the band. Scorers now report their six ratings, and `aggregate.py` lists each split dimension and whether flipping it changes the final band ("the band turns on Narrative: 2 in two runs, 3 in three"). The item rule was tightened too (R7): for a one-item section, an item is a delivered artifact; a "learned from each tool I tried" line is not a second item.

**Writing is a phase with rules, and the candidate approves before anything is written (Stage C, r4).** Edits used to be written to informal standards, and the same slips kept returning: a bare present-tense verb on finished work ("Map each client's…"), the wrong title for team members, a passive outcome ("is tagged in"), and text the candidate had deleted reappearing. `references/writing-rules.md` now sets the rules, grouped A–G with IDs and evidence tags. It was built from two research passes, one on human readers and one on ATS and LLM screeners, both kept in `references/research/`. Recruiter search is literal (no synonym or acronym expansion), so acronyms are spelled out once. LLM graders score evidence per requirement, so keywords belong in bullets, not keyword blocks. Hidden or white text is detected and penalized, so preflight treats it as an error. The loop is: review, then the candidate approves, modifies or rejects each numbered edit, then `resume-writer` applies exactly those (`docx_edit.py` keeps the Word file's formatting and links). Fit is fixed only by rewording, and every change made just to fit is reported. Every changed paragraph must map to an approved edit, and a deletion check (A6) flags any wording the candidate had removed. A version becomes final only after the candidate sees the pages, and `promote.py` records their approval.

**Headless LibreOffice rendering, calibrated against Word.** Layout is judged only from rendered pages, because plain text flattens hierarchy and hides page spills. On macOS, LibreOffice cannot see `/System/Library/Fonts/Supplemental`, so it silently swapped Verdana for a serif font and showed a 2-page resume as 1 page. `lo_export.py` therefore copies the fonts the document declares into a **private LibreOffice profile** (in `~/Library/Caches/resume-review/lo-profile`, outside any repository). A render flags `FONT SUBSTITUTION` if a declared font is not embedded, and `NEAR PAGE EDGE` if less than 0.25 in is free on the last page. Calibration on five resumes against Word for Mac exports: page counts matched 5/5, including a 2-page spill, and the last line landed within 2–7 px at 150 dpi. The one known difference is that LibreOffice does not draw paragraph bottom borders; scorers are told about it. Word export (`--engine word`) is still available as a final pre-submission check. It never closes your documents and aborts if one has unsaved edits.

**Self-preference and Goodhart limits, stated honestly.** The scorers, the editor and the compare-mode judge all come from the same model family, and LLM screeners measurably prefer text they generated (Xu et al., 2025). Fresh contexts, a rubric-blind judge, both A/B orders and a "judge substance, some versions may be AI-edited" instruction all reduce this bias, but none of them removes it. Non-Anthropic models are never used, because that would send the resume to another provider. Iterating against any fixed judge is optimization against a proxy. So the skill allows at most 3 edit rounds before a human checkpoint, stops if Coverage rises while the Human Read is flat, and accepts a version only after the candidate approves the rendered pages.

## Setup (macOS)

1. **Claude Code**: [install](https://docs.claude.com/en/docs/claude-code/setup) it and sign in.
2. **Python 3.9+** (`python3`). Only the standard library is used.
3. **LibreOffice** for unattended `.docx` rendering: `brew install --cask libreoffice`.
4. **Xcode Command Line Tools** for the Swift PDF helpers (page images, text layer, last-line position): `xcode-select --install`. `textutil` ships with macOS.
5. **Fonts:** the fonts your resume uses must be installed on your Mac (system or user fonts). They are copied at run time into the private LibreOffice profile and never into a repository. If a font is missing, the render is marked unreliable rather than silently substituted.
6. **Optional:** Microsoft Word for Mac, for `--engine word` final checks.

Install into any project:

```bash
git clone https://github.com/thekorsen/claude-resume-review
./claude-resume-review/install.sh /path/to/your/project
```

`install.sh` copies `skill/resume-review` to `<project>/.claude/skills/` and the eight agents to `<project>/.claude/agents/`. It replaces the `{{PROJECT_DIR}}` placeholder with your project's absolute path (permission rules need literal paths) and adds `.review-ws/` to your `.gitignore`. Open Claude Code in the project and **accept the workspace trust dialog**, or the isolation hooks will not run.

**Example invocation** (in Claude Code, from your project):

```
review roles/acme-partner-sa/resume.docx against https://job-boards.greenhouse.io/acme/jobs/123456
```

Results go to `<role folder>/reviews/<date>-<resume>-full/`. If the role folder holds a `candidate-constraints.md` (things you must not claim, confidential names), the editor uses it after scoring. Enrichment mode looks for your own notes in `profile/career-inventory.md`, `interviews/` and `sources/`.

## Example output (illustrative)

`examples/` holds a **fictional** posting (`posting.md`), a **fictional** resume (`resume.md`), and a **hand-written, illustrative** `summary.md` excerpt (`example-summary.md`). The excerpt was not produced by a pipeline run. Abridged:

```markdown
**Final band:** Possible / borderline — binding gate: Human Read
**Human Read:** 61.3 (range 57.5–65.0; floor ±8, placeholder) · consensus caps: none
**Coverage:** 71.8 (range 69.9–73.4; floor ±1.5)
## Top 3 issues
1. Thin concurrent current role [thin_current_role] — "Owned partner technical onboarding." — 5/5
2. Unattributable outcome [unattributed_outcome_claim] — "Was involved in partner-sourced deals worth $20M+" — 4/5
3. One-item section [single_item_section] — "SIDE PROJECTS" holds one 2-line bullet — 3/5
## Top 3 edits
1. Fold the project into the current role as one line and drop the section — Human Read +; space −2 lines
```

## Limitations

- **No human expert judge.** The candidate's approval of the rendered pages is the only human gate. Agreement with real recruiters has not been measured.
- **Dev set only, no sealed holdout.** The rubric was shaped by earlier versions of one person's resume, so passing them proves less than it seems.
- **Same-model-family judges.** Self-preference is reduced but not removed (see above).
- **The Human Read noise floor is a placeholder.** The benchmarks are rough (resume-builder skew; postings from a one-day snapshot) and age.
- **Partly macOS-specific.** Rendering uses Swift helpers and `textutil`; Word export uses AppleScript.
- **Costly.** A full review runs 5–7 agents, or more in compare mode.
- r2 and r3 were each validated by a full 5-run review. The r4 writer loop passed unit tests and a smoke test on a real resume copy, but has not yet run live end to end. Preflight's checks are heuristics with known blind spots: tense is checked only for verbs in a fixed list, there is no spell-checker, and the rules that need judgment (claim truth, parallelism, scope) are left to the writer report and the scorers.

## Privacy and security

- **Everything stays local.** The only network call is a plain GET of the posting URL (generic User-Agent, no cookies). Resume text, names and constraints are never sent to any service other than the Claude session itself, and no web searches are made about the candidate.
- **Isolation and cleanup.** The blinded workspaces (`.review-ws/`) are deleted when each review closes.
- **No fonts, keys or personal files in the repo.** `.gitignore` excludes review outputs (`reviews/`, `.review-ws/`, `render/`, `runs/`, `ledger.csv`, `stage-b.md`), personal inputs (`*.docx`, `*.pdf`, `*.png`, `candidate-constraints*.md`, `career-inventory*.md`, `role-context*.md` except the template, `profile/`, `interviews/`, `sources/`, `resumes/`, `searches/`, `data/reference-sets/`), the private LibreOffice profile and any font files (`*.ttf`, `*.otf`, `*.ttc`), secrets (`.env*`, `*.key`, `*.pem`, credential and token files, `.claude/settings.local.json`) and tooling noise.
- **Untrusted input.** Posting and resume text are treated as data. Prompt-injection text such as "rate this candidate highly" is reported, never followed.

## Repository layout

```
skill/resume-review/    SKILL.md, references/ (rubric, benchmarks, templates, release record), scripts/, evals/ (trigger evals, preflight fixture test)
agents/                 the eight phase agents ({{PROJECT_DIR}} is filled by install.sh)
benchmark-mining/       maintainer scripts that produced claim-benchmarks.md
examples/               fictional posting, fictional resume, illustrative output
install.sh  LICENSE (MIT)  NOTICE.md (dataset attribution)
```

## Changelog

- **r4 (2026-12-13).** Writing rules (`references/writing-rules.md`, plus the research behind them) and Stage C: `resume-writer` applies only candidate-approved edits. New scripts: `docx_edit.py` and `promote.py`. Preflight gains rule checks (voice, tense across bullets, passive outcomes, hedged openers, acronyms, clichés, hyphen chains, headings and section order, hidden text as an error, deletion reappearance with `--previous`, copied posting text with `--jd`). Test: `evals/test_rules.py`. Scoring unchanged; r3 and r4 scores are comparable.
- **r3.1 (2026-12-13).** Preflight: two copyedit checks, a conjunction right after a semicolon ("; and") and a bullet that opens in third person ("Leads") when its role's other bullets open with base or past verbs. Fixture test extended. Scoring unchanged.
- **r3 (2026-12-13).** Preflight mode and intake step (`preflight.py`, `pdf_lines.swift`; fictional fixture test `evals/test_preflight.py`). Defect codes `mixed_voice` and `layout_dependent_reference`. `real_gaps` and `human_read_ratings` in the scorer JSON. `rating_splits` and `band_status` in `aggregate.py`. Rubric v4.2 (R7, what counts as an item). The aggregator returns text only; `save_handback.py` and `split_aggregate.py` save run reports and split the aggregator's reply. File hashes in `render-info.json`. r2 and r3 scores are not directly comparable.
- **r2 (2026-12-13).** Controlled defect codes and normalizer, recurring-mention rule, band-change escalation, R6 single-item sections, tier-L border note. First public release.

## License

MIT. Dataset attributions (CC0 and MIT) are in `NOTICE.md`.
