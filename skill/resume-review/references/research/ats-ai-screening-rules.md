# Resume screening against a job description (2024–2026): rules for an AI resume writer

Confidence tags: **[V]** = vendor documentation, a peer-reviewed study or named primary data. **[P]** = consistent practitioner or recruiter guidance with no vendor confirmation. Research date: 13 Dec 2026.

## 1. Parsing

| # | Rule | Why | Example | Source |
|---|---|---|---|---|
| P1 | Submit .docx, or a PDF exported from a word processor (real text, not a scan). Keep the file small and use standard characters. | Greenhouse accepts doc/docx/pdf/rtf/txt. Its parse failures come from "non-standard file type", "characters that aren't recognized" or too little text. Textkernel, the parser behind iCIMS and others, says most parse failures are corrupt PDFs. [V] | Export to PDF from Word. Never "print to image". | [Greenhouse file types](https://support.greenhouse.io/hc/en-us/articles/360052218132); [Greenhouse import failures, updated 19 Aug 2026](https://support.greenhouse.io/hc/en-us/articles/200721684); [Textkernel getting started](https://developer.textkernel.com/tx-platform/v9/resume-parser/overview/getting-started/) |
| P2 | Use a single column. | Textkernel calls column layouts "a surprisingly difficult computer vision problem". After its fix, only 90% of column CVs rendered well (up from 62%). That is better than before, but still not 100%, and other parsers may be worse. [V] | Put skills in a full-width section, not a sidebar. | [Textkernel column blog, undated, ©2026](https://textkernel.com/learn-support/blog/improving-extraction-from-column-resumes) |
| P3 | Don't put content in tables, text boxes, headers/footers or images, and don't use icons in place of words. | Parsers turn the file into plain text first. Text in floating objects or page regions is often dropped or put in the wrong order. [P]. Greenhouse does not load images linked from outside the file. [V] | Write "Email: name@x.com", not an envelope icon. | Greenhouse article above; Workday/iCIMS practitioner guides ([Teal](https://www.tealhq.com/post/workday-resume)) |
| P4 | Put name, phone, email, city/region and LinkedIn in the body text at the top, not in the header. | Header regions are a known place where parsers lose text. Autofill forms (Workday) take contact fields from the parse. [P] | First body lines: Name / City, ST / phone / email / linkedin.com/in/… | Practitioner consensus; no vendor confirmation found |
| P5 | Show URLs as visible text, not hidden behind link text. | Parsers and humans reading plain text lose the hyperlink target. [P] | "github.com/user/repo", not "Portfolio". | Practitioner consensus |
| P6 | Use standard section headings: Summary, Experience, Education, Skills, Certifications. | Workday HiredScore points its evidence at parsed sections: "professional experience, education, skills, languages, certifications, and the resume summary." [V] | "Experience", not "Where I've Made an Impact". | [Workday HiredScore release notes, 5 Aug 2026](https://doc.workday.com/hiredscore/en-us/workday-hiredscore/hiredscore-release-notes/2026/august/wednesday--5th-august.html.html) |
| P7 | Write every date in one consistent month-year format, with an explicit "Present". | Parsers work out tenure from dates. Wrong dates are among the most common Workday autofill errors. [P] | "Mar 2021 – Present"; "03/2021 – 06/2024". Not "'21–now". | Workday practitioner guides (above) |
| P8 | Use common fonts and real bullet characters, not symbol-font glyphs. | Characters the parser doesn't recognize cause parse failure. [V] | Calibri or Arial, with • bullets. | Greenhouse import-failure article |

## 2. Keyword matching

| # | Rule | Why | Example | Source |
|---|---|---|---|---|
| K1 | Use the posting's exact terms wherever they are true. Don't count on synonyms being matched. | Greenhouse full-text and Boolean search is literal: AND/OR/NOT, quoted exact phrases, `*` wildcards. It documents no synonym or acronym expansion. Talent Filtering suggests keywords from the job post and supports required (AND) and preferred (OR) terms. [V] | If the posting says "partner ecosystem", use that phrase, not only "channel". | [Greenhouse Boolean search, updated 30 Nov 2026](https://support.greenhouse.io/hc/en-us/articles/202360199); [Greenhouse Talent Filtering](https://www.greenhouse.com/uk/product-features/greenhouse-talent-filtering-keyword-search) |
| K2 | Write the acronym and the full form once, then either one. | A literal search for either form needs to find it. [V, inferred from K1] | "Customer Relationship Management (CRM)" | As K1 |
| K3 | Put each key term inside an Experience bullet that shows it in use. Repeat it in Skills only as an index. | LLM graders (Workday HiredScore, Ashby) judge each requirement against evidence in resume sections. A bare skills list gives weak evidence. [V] | "Negotiated 3 co-sell agreements with AWS (alliances)", not just "Alliances" in Skills. | HiredScore notes (above); [Ashby AI review docs, created 10 Jul 2025](https://docs.ashbyhq.com/ai-assisted-application-review) |
| K4 | Don't stuff keywords. Use each term naturally, in context, with evidence. | Humans read the snippet a search returns. In a 2025 audit, some LLMs over-rewarded stuffed resumes while stronger models showed zero effect, so stuffing is unreliable and reads badly to people. [V] | Avoid a "Keywords:" block that repeats the posting. | [Fairness Is Not Enough, arXiv 2507.11548, Jul 2025](https://arxiv.org/pdf/2507.11548) |
| K5 | Mirror the target job title in the headline or summary only when it truthfully describes your work. Never change past titles. | Recruiters search on titles. Greenhouse search covers "job titles, skills, locations". Past titles are checked in background verification. [V]/[P] | Headline: "Partner Alliance Manager". The real title "Ecosystem Lead" stays under Experience. | Greenhouse Talent Filtering |

## 3. LLM-based screening

| # | Rule | Why | Example | Source |
|---|---|---|---|---|
| L1 | Give explicit evidence for each requirement. Every basic qualification in the posting should be met by at least one bullet a reader can find. | HiredScore assesses "each qualification … directly". Basic qualifications decide A/B versus C/D, and preferred ones rank within each tier. Ashby criteria return meets / does not meet / undecided, with reasoning. Missing evidence gives "undecided" or "does not meet". [V] | Posting: "5+ yrs managing partners". Bullet: "Managed 12 ISV partners, 2019–2025". | HiredScore notes; Ashby docs |
| L2 | Quantify scope (team size, revenue, number of partners or accounts, time period). | Criteria are written to be "objectively verifiable". Numbers make a requirement checkable. [V] | "$40M partner-sourced pipeline across 3 regions" | Ashby docs |
| L3 | Use clear titles, employer names and dates on every role. | Graders compute years of experience from them. Unclear tenure fails thresholds. [V] | "Senior Manager, Alliances · Acme · Jan 2020 – Present" | HiredScore notes |
| L4 | Avoid generic AI-sounding prose. Use specific, checkable detail. | In Greenhouse's Nov 2025 data, about 90% of US employers believe they rejected real candidates whose applications looked AI-generated. Its CEO calls this an "AI doom loop" of resumes that all sound alike. [V, survey] | Cut "results-driven leader passionate about synergy". | [Fortune, 18 Nov 2025](https://fortune.com/2025/11/18/hiring-job-seekers-recruiters-talent-acquisition-ai-doom-loop-application-technology/); [HR Dive](https://www.hrdive.com/news/job-candidates-ai-usage-is-obscuring-their-viability-report-finds/875232/) |
| L5 | Don't add demographic signals that aren't needed (photo, age, birth date, marital status). | LLM rankers showed name-based race and gender bias: white-associated names were preferred 85% vs 9%. Models can infer identity from other cues. [V] | Leave out the photo and DOB in US applications. | [UW, 31 Oct 2024](https://www.washington.edu/news/2024/10/31/ai-bias-resume-screening-race-gender/) (AIES 2024) |

## 4. Hidden text and prompt injection (avoid, and flag in review)

| # | Rule | Why | Source |
|---|---|---|---|
| H1 | Never produce hidden text, white or tiny fonts, off-page text, instructions addressed to an AI, or keywords copied in invisibly. The checker must flag any text a human cannot see, or any text that addresses a model. | Parsing strips formatting, so hidden text shows up in plain view for recruiters. Greenhouse found white-text messages in 1% of resumes in H1 2025. ManpowerGroup flags about 10% of AI-scanned resumes and does not advance those candidates. A Duke/hireEZ/Berkeley study (USENIX Security 2026) found injections in at least 1% of 200K resumes, up 7x from Jul 2024 to Nov 2025, and detection tools are being built for it. In Greenhouse's Nov 2025 survey, 65% of hiring managers said they had caught deceptive AI use. [V] | [Entrepreneur, citing NYT, Oct 2025](https://www.entrepreneur.com/business-news/job-seekers-try-to-pass-ai-screening-with-white-text-prompts/498109); [Duke Pratt, 22 Jul 2026](https://pratt.duke.edu/news/thwarting-prompt-injection/); [Built In](https://builtin.com/articles/hidden-ai-prompts-in-resume); [CPA Practice Advisor, 24 Nov 2025](https://www.cpapracticeadvisor.com/2025/11/24/survey-70-of-hiring-managers-say-they-trust-ai-to-make-faster-better-hiring-decisions/173845/) |
| H2 | Check user-supplied templates for leftover hidden text. | The Duke researchers note some applicants carried injections in from templates without knowing. [V] | Duke Pratt |

## 5. Knockout filters (location, work authorization, licences)

| # | Rule | Why | Example | Source |
|---|---|---|---|---|
| X1 | Knockouts come from application questions, not resume text. The agent should tell the user to answer those questions accurately. The resume can't override them. | Greenhouse Auto-Reject works only on custom Yes/No, single-select and multi-select questions. Its own examples are "license or location requirements" and a relocation "No". Auto-Reject beats Auto-Advance. 25 of 25 recruiters in Enhancv's study use compliance knockouts. Only 2 of 25 auto-reject on resume content. [V] | – | [Greenhouse Application Rules, updated 2 Mar 2026](https://support.greenhouse.io/hc/en-us/articles/203105595); [Enhancv, Nov 2025](https://enhancv.com/blog/does-ats-reject-resumes/) |
| X2 | Make location match the requisition (city/region in the header). State relocation or hybrid availability in one plain line, and only if true. | Recruiters filter and search on location, and AI criteria may include location. [V]/[P] | "Atlanta, GA · Open to relocation to Austin" or "Available hybrid 3 days/wk, NYC" | Greenhouse Talent Filtering |
| X3 | Put work authorization on the resume only when it helps and is true. Never guess it. | It is asked as a knockout question anyway. A wrong statement is a misrepresentation. [P] | "Authorized to work in the US; no sponsorship required" | Gem/Workable knockout docs (via search) |

## 6. Honest tailoring

| # | Rule | Why | Source |
|---|---|---|---|
| T1 | Tailor for every posting: the summary/headline, the order of bullets, which bullets are included, and terminology (K1). Facts, titles, dates and metrics stay fixed. | Graders weigh each requirement against evidence. Reordering puts relevant evidence first without inventing any. [V]/[P] | HiredScore, Ashby |
| T2 | Mirroring means using the posting's nouns to describe work you actually did. Echoing means copying its sentences or claiming requirements you have no evidence for. Echoing is banned. | Copied text is easy to spot, feeds the "all resumes look the same" distrust, and fails the evidence check once a human reads it. [V, survey]/[P] | Greenhouse 2025 report |
| T3 | Each requirement maps to exactly one of: true evidence (write it), adjacent evidence (frame it honestly), or none (leave it out and let the user address it in the application). | Prevents fabrication. "Undecided" is better than a false "meets" found later in interviews or references. | Ashby outcome model |

## Myths vs facts

| Myth | Fact |
|---|---|
| "ATS rejects 75% of resumes" | Traced to a 2012 sales pitch by Preptel (closed 2013), with no published method. That attribution comes from secondary sources, since no primary Preptel document was found. In Enhancv's Nov 2025 study, 23 of 25 recruiters said their ATS doesn't auto-reject on formatting or content ([IT Brief, Nov 2025](https://itbrief.co.uk/story/study-reveals-ats-rarely-auto-rejects-cvs-debunks-75-myth)). The sample is small and the vendor has an interest. |
| "The ATS scores and rejects you automatically" | In Greenhouse, auto-reject comes from question answers. AI grading (HiredScore, Ashby) ranks or labels candidates for humans, and Ashby says "no decisions are made by the AI". Opt-in AI grading is growing, so "never" is also wrong. |
| "PDFs can't be parsed" | Text PDFs are accepted and parse. Scanned, image or corrupt PDFs fail. |
| "Keyword density wins" | Search matches presence. Stronger LLMs gave stuffing zero effect (arXiv 2507.11548), and humans read the snippets. |
| "White-text keywords are a free boost" | Visible after parsing, detected at scale, and grounds for rejection (Section 4). |
| "Hidden workers: 27M rejected by ATS" | The HBS/Accenture 2021 report blames employer-configured negative filters (e.g. degree), not the software. The 27M figure comes from secondary reporting. |
| "Multi-column resumes always fail" | Some parsers have improved: Textkernel went from 62% to 90% well-rendered. Single column is still the safe choice. |

## Writing step vs reviewer/checker step

**Writer** (generation constraints): P6, P7 (heading names, date format); K1–K5 (exact terms, acronym plus full form, keywords in context, title rules); L1–L3 (a bullet per requirement, quantified, clear role lines); X2–X3 (location and relocation lines when true); T1–T3 (mapping of requirements to evidence, no echoing).

**Checker** (deterministic or lint checks on the rendered file):
- File type and size; real text present (P1).
- Single column, and no tables, text boxes, header/footer content or icon-only fields (P2–P4).
- Visible URLs (P5).
- Every date in one format (P7).
- Non-standard glyphs (P8).
- Hidden text: font colour equal to the background, size under about 6pt, off-page objects, or any phrase addressed to an AI. Hard fail (H1–H2).
- Density of any keyword above about 3–4 uses (K4).
- Sentences that overlap the posting verbatim above a threshold (T2).
- A requirement-coverage table: each basic qualification gets met / adjacent / missing, with the line cited (L1).
- Every claim traces to the source career record (T3).
- Demographic fields such as photo or DOB (L5).

**Gaps:** Lever's parsing help page would not load, and I found no public iCIMS documentation on tables or headers. The guidance on headers/footers, hyperlinks and contact placement is practitioner consensus, not vendor-documented.
