# Benchmark mining (maintainer tools)

These scripts produced the numbers in `skill/resume-review/references/claim-benchmarks.md`: what magnitudes (team size, accounts, partners, users, attendees, %, $) resumes and job postings typically state, by role family. They are research scripts, kept terse; they are **not** installed with the skill. Downloaded datasets and outputs stay out of git (see `.gitignore`).

| Script | Input | Output |
|---|---|---|
| `peek.py <csv>...` | dataset CSVs | row counts and category labels |
| `mine.py <livecareer.csv> <atlas.csv>` | LiveCareer (`opensporks/resumes`, CC0) and Resume Atlas (`ahmedheakl/resume-atlas`, MIT) CSV exports | JSON quartiles of claim magnitudes per role family (stdout) |
| `fetch_postings.py <dir> gh:<board> ashby:<org> lever:<co> ...` | public job-board APIs | one JSON snapshot per board |
| `postings.py <dir> <examples.json>` | the snapshot dir | counts by family and claim type; example snippets |
| `postings2.py <dir> <claim,types> postings.py` | snapshot dir | de-boilerplated snippets per claim type (reuses `postings.py` definitions) |
| `travel.py <dir> postings.py` | snapshot dir | travel % and years-of-experience quartiles per family |
| `grep_fam.py <dir> <regex> postings.py <families> <max>` | snapshot dir | ad-hoc phrase search within families |
| `djinni_claims.py <dir> <family>` | `p_<family>_*.json` pages from the Hugging Face datasets-server `/filter` API for `lang-uk/recruitment-dataset-candidate-profiles-english` (MIT) | numeric claim lines from real, anonymized profiles, for an optional reference bank |

Method and limits (resume-builder skew, lowercased Atlas text, title-keyword family filters, one-day posting snapshot) are in `claim-benchmarks.md` §4 and §6. Treat results as rough (±1 quartile). A reference bank built from `djinni_claims.py` must keep short, de-identified bullet excerpts only, with a README stating source, license, date, filters and n; never put candidate text in one.
