# Notices and attribution

The code and documents in this repository are MIT-licensed (see `LICENSE`). No dataset is redistributed here: the repository contains only aggregate statistics derived from the datasets below (quartiles and medians in `skill/resume-review/references/claim-benchmarks.md`) and the scripts that compute them.

| Dataset | License | Used for |
|---|---|---|
| LiveCareer resumes, Hugging Face [`opensporks/resumes`](https://huggingface.co/datasets/opensporks/resumes) (originally the Kaggle "Resume Dataset") | CC0 1.0 | claim-magnitude distributions (`benchmark-mining/mine.py`) |
| Resume Atlas, Hugging Face [`ahmedheakl/resume-atlas`](https://huggingface.co/datasets/ahmedheakl/resume-atlas); Heakl et al. 2024, [arXiv:2406.18125](https://arxiv.org/abs/2406.18125) | MIT | count distributions (`benchmark-mining/mine.py`) |
| Djinni candidate profiles (English), Hugging Face [`lang-uk/recruitment-dataset-candidate-profiles-english`](https://huggingface.co/datasets/lang-uk/recruitment-dataset-candidate-profiles-english); [UNLP 2024 paper](https://aclanthology.org/2024.unlp-1.2.pdf) | MIT | optional reference-bank mining (`benchmark-mining/djinni_claims.py`) |

**Job postings.** Posting figures (years asked, travel, scope counts) were computed from a one-day snapshot of public Greenhouse, Ashby and Lever job-board APIs. Postings are not redistributed; individual postings are cited by URL in `claim-benchmarks.md` §7.

**Research and practitioner sources** are cited by link in `reviewer-rubric.md` (Sources) and `claim-benchmarks.md` §5 and §7. Quotations are short and attributed.

**Fonts.** No font files are included or downloaded. The LibreOffice renderer copies fonts the user already has installed into a private cache outside the repository at run time (see README, "Privacy and security").

**Trademarks.** Claude and Claude Code are trademarks of Anthropic. Microsoft Word, LibreOffice and other product names belong to their owners; this project is not affiliated with or endorsed by any of them.
