# Claim Benchmarks: Typical Magnitudes for Resume Claims

Reference file for `resume-reviewer.md` (v4), Pass 3b (claim calibration). Version 1, 2026-12-12. General-purpose: no candidate-specific content. Re-check sources if this file is more than about a year old.

It answers one question for the reviewer: **when a resume states a number, what range would an experienced reader of resumes for this kind of role expect?** It has three kinds of evidence, each labelled:

- **[Post]** Figures stated in real job postings (what employers say the job's scope is).
- **[Res]** Distributions mined from public resume datasets (what candidates typically write).
- **[Prac]** Practitioner or vendor benchmarks (industry surveys, recruiter guidance). Treat vendor figures with caution.

**Confidence:** **High** = several independent sources agree; **Medium** = one solid source or several weaker ones; **Low** = thin, inferred, or one posting.

---

## 1. How the reviewer uses this file

1. **Build the reference class first:** role family (tables below), seniority (from the official title and years), company size and segment (enterprise vs. SMB/commercial; a startup vs. a global firm), and claim type (team size, accounts, partners, users, attendees, events, %, $ and so on).
2. **Look up the closest row.** State the expected range and cite it as `claim-benchmarks §<section>, <source tag>`.
3. **Rate** the claim: **below expected** (under the lower bound / roughly below the 25th percentile of what resumes show), **typical** (inside the range), **above expected** (above the upper bound). Above-expected claims need plausibility for tenure and title, not applause.
4. **Fall back to a stated assumption** when no row fits, the row is Low confidence and the claim is decisive, or the context differs sharply (e.g. a very large or very small employer, a non-US market, an internal-only audience). Write: "Assumption: for <reference class>, a reader would expect roughly <range>, because <reason>." Never present an assumption as a benchmark.
5. **Scale by denominator and segment.** Ranges flip with segment: 20 enterprise accounts is typical for a high-touch CSM; 20 accounts for a commercial or digital CSM is small. Ten attendees is small for a webinar and normal for a hands-on executive workshop. Always ask "per what, over what period, at what size?"
6. **Absence is not evidence.** Most postings do not state scope figures at all (Section 4). A missing benchmark is not a reason to call a claim typical.

**Reading the [Res] numbers.** They describe numbers candidates *chose to write*. People usually omit small numbers, so these distributions skew high. That is the right reference for this check: they approximate what a resume reader is used to seeing. A claim below the [Res] lower quartile will usually read as small to a reader, even if it is normal for the job.

---

## 2. Benchmarks by role family

Ranges are "typical" (roughly the middle half) unless stated. Figures are per person unless stated.

### 2.1 Partner and alliance managers (incl. partner development, channel, GSI alliances)

| Claim type | Typical range | Source | Confidence |
|---|---|---|---|
| Active partners managed (mid-level, one partner type) | **10–30**; 10–20 for one type at mid-level; 25–40 in larger corporate programs; strategic/GSI alliance roles **1–5 deep relationships** | [Prac] Rework partnerships-manager guide; [Post] Anthropic Partnerships Enablement Specialist ("readiness plan for 3-5 regional priority partners") | Medium (practitioner); Low for GSI-only roles |
| Partners in a channel/reseller program (a portfolio, not deep) | 50–150+ | [Post, via search summary] senior partner manager posting (~150 partners); [Res] resume mentions of partners: median 35, IQR 14–65 (n=31, LiveCareer) | Low |
| Years of experience asked | Median 8, IQR 5–10 (max stated per posting) | [Post] mined corpus, n=242 postings, 33 companies | Medium (title filter includes some non-partner "partner" roles) |
| Partner-sourced / influenced pipeline or revenue | Rarely stated in postings; senior GSI roles cite practices of **$500M–$1B+** and "tens of thousands of trained practitioners" (top of market) | [Post] Anthropic Senior Partner Account Manager, GSI Alliances; Braze Senior Partner Account Director ("$1B+ revenue-generating organization") | Low (no mid-market figures found) |
| Travel | Up to 25–40% typical for partner-facing technical roles | [Post, via search summaries] Databricks partner SA postings (30–40%), Amazon Sr. Partner SA (≥30%), Snowflake Partner SE (25–50% by region); [Post] mined corpus partner titles median 25% | Medium |
| Quota | Often "quota carrying" without a figure; alliance titles often have joint-plan or influenced-pipeline goals instead of a personal quota | [Prac] Rework; Forecastable; [Post] Level AI Partnership Manager | Medium |

**Reading notes.** A partner count is only meaningful with the depth of relationship: "3 GSI alliances" can be senior work; "3 resellers" is small. For partner-to-account alignment work, the natural units are partners × accounts (or opportunities) per quarter or year, not a lifetime total.

### 2.2 Partner solutions architects / partner sales engineers

| Claim type | Typical range | Source | Confidence |
|---|---|---|---|
| Enablement sessions, workshops, hackathons | Postings name them as core duties but **never give counts** | [Post] Databricks, Snowflake, Matillion partner SA postings (via search summaries) | — (use assumption) |
| Assumption for enablement cadence | Several sessions per month while active in a program; a year of a partner-SA role usually implies dozens of sessions, not a handful | Reviewer assumption from duty lists above; [Res] resume event counts median 20, IQR 5–50 (n=68) | Low |
| Attendees per session | Webinar average ~216 (2024) to 239 (2025); hands-on workshops typically 10–40 | [Prac] ON24 benchmarks (vendor); [Res] attendees median ~90–100, IQR ~25–375/500 (n=212 LiveCareer; n=839 Atlas) | Medium (webinar); Low (workshop assumption) |
| Partners covered | 3–5 priority partners (deep) up to 10–20 (regional) | [Post] Anthropic Partnerships Enablement Specialist; [Prac] Rework | Low |
| Years asked | 5+ in technical customer- or partner-facing roles | [Post] an AI-lab partner-facing applied AI architect posting | Medium |
| Travel | 25–50% | see 2.1 | Medium |

### 2.3 Customer success managers, TAMs and account managers

| Claim type | Typical range | Source | Confidence |
|---|---|---|---|
| Accounts per CSM, **high-touch / enterprise** | **~20** (avg 22); postings 8–30 (8–12 strategic; 12–20; 20–25; 25–30) | [Prac] Gainsight benchmark (US enterprise customers >$100M ARR); [Post] Ramp Strategic AM 8–12, Pure Storage 12–20, Contentstack 20–25, Contentful 25–30, Samsara team members 8–20 | High |
| Accounts per CSM, **mid-touch / enterprise mid-market** | ~50 (avg 49); postings 50–70 | [Prac] Gainsight; [Post] Criteria Corp 50–70, Ramp Enterprise AM 60–70 | High |
| Accounts per CSM, **low-touch / commercial / digital** | ~125–500 (avg 144); digital books 100–350+ | [Prac] Gainsight; [Post] MongoDB Commercial AM ~125, Ramp Commercial 150–500, Samsara Digital CSM 100+/350+ | High |
| ARR per CSM | Median ~$1.4M, top quartile ~$4.2M; postings $2.5M–$5M+ | [Prac] Gainsight (17,034 CSMs); Tunguz ($2–5M); [Post] Criteria ~$2.5M, Contentstack $5M+ | High |
| Accounts on resumes | Median 35, IQR 10–200 (all); account/CS titles median ~24, IQR 9–41 (n=8, thin) | [Res] LiveCareer | Low |
| Retention claims | Gross retention 95%+ cited as a "proven track record" bar for enterprise | [Post] Criteria Corp | Low |
| Team size (CS managers) | 5–10 CSMs; 5–8 AMs | [Post] Anthropic Manager, Customer Success; Ramp AM managers | Medium |

### 2.4 Solutions engineers, sales engineers, solutions architects (pre-sales)

| Claim type | Typical range | Source | Confidence |
|---|---|---|---|
| AEs supported per SE | Most common 2–3 AEs (31% of respondents), next 4–6 (24%); enterprise ~1–2, mid-market ~3–6 | [Prac] NAASE 2025 SE report (via search summary, not read directly); GoConsensus; Vivun (vendor, 4.6:1) | Medium |
| Named accounts as main technical voice (enterprise SA) | 1–5 large accounts; up to ~9 | [Post] Databricks Solutions Architect postings ("1-5 clients", "up to 9 clients") | Medium |
| Account size handled | > $1M ARR accounts for senior enterprise SAs; $5M+ ARR for field-engineering managers | [Post] Databricks SA, Sr. SA, Field Engineering manager postings | Medium |
| Years asked | Median 5, IQR 5–7 | [Post] mined corpus, n=425, 31 companies | High |
| Travel | Median 30%, IQR 25–36% | [Post] mined corpus, 172 postings, 19 companies (e.g. Snowflake SE ~30%, 30–40% LATAM, ~40% META) | High |
| Revenue supported (resumes, sales/biz-dev titles) | $ figures median ~$2.4M, IQR ~$0.33M–$10M | [Res] LiveCareer | Low |

### 2.5 Applied AI architects, AI solutions architects, forward-deployed engineers

| Claim type | Typical range | Source | Confidence |
|---|---|---|---|
| Years asked | Median 6, IQR 5–8 (max stated per posting); "5+ years in technical customer-facing/partner-facing roles" | [Post] mined corpus, n=186, 22 companies; one AI-lab partnerships posting | High |
| Travel | Median 50%, IQR 25–50% (FDE-heavy); OpenAI FDE 25–50% | [Post] mined corpus (Palantir, Databricks, Snowflake, OpenAI dominate) | Medium |
| Team led (senior FDE / AI pod lead) | 2–4 engineers (sometimes 2–6) | [Post] Snowflake Senior FDE, Applied AI (two postings) | Medium |
| Accounts / deployments at once | "multiple deployments"; strategic customers few at a time (assumption: 1–5 concurrent) | [Post] OpenAI FDE postings (qualitative); assumption from 2.4 | Low |
| Users of a built system | Resumes: median ~275–400 users, IQR ~100–1,000 (IT/software titles skew higher) | [Res] LiveCareer n=85; Atlas n=363 | Low |

**Reading notes.** For AI-building claims the reader's question is maturity, not counts: production vs. prototype, real users vs. the builder alone, evaluation evidence. A user count under ~10, or "a prototype", reads as a demo. If that is the truth, scope it qualitatively ("pilot with one team") rather than inflating it.

### 2.6 Technical leads and engineering managers

| Claim type | Typical range | Source | Confidence |
|---|---|---|---|
| Engineers led, line manager / TLM | **5–10** (6–8 most common); TLMs and player-coaches 3–6 | [Post] Snowflake EM/TLM ~5–8, Zscaler 6–8, Cloudflare 6+, MongoDB 8–10, Stripe 5+, Ramp TL ~6, Samsara 6–10, Codal 4–5 (search summary); [Prac] Larson, *An Elegant Puzzle* (6–8; under 4 = TLM) | High |
| Senior manager / manager of managers | 10–20+ engineers; 4–6 managers | [Post] Twilio Sr. Manager 10+, Databricks Sr. EM ~12–20; [Prac] Larson | Medium |
| Team size on resumes | Software/IT titles: median 9–10, IQR 5–20/25; all resumes median 15, IQR 7–30/38 | [Res] Atlas n=339 software, n=249 IT; LiveCareer n=746 | Medium |
| Years asked | Median 8, IQR 5–10 | [Post] mined corpus, n=159, 23 companies | Medium |
| Projects on resumes | Software median 10, IQR 5–48 | [Res] Atlas n=247 | Low |

---

## 3. Benchmarks by claim type (all resumes)

From the LiveCareer dataset (n = 2,475 unique resumes) unless marked Atlas (n = 11,529 unique, counts only). Quartiles of the numbers people wrote, one value per distinct mention.

| Claim type | n mentions | Q1 | Median | Q3 | Share of resumes with ≥1 | Notes |
|---|---|---|---|---|---|---|
| Team size led/managed | 746 (Atlas 2,730) | 7 (7) | 15 (15) | 38 (30) | 19% | Engineering titles median 8; sales 18 |
| Accounts | 122 | 10 | 35 | 200 | 3% | Sales/biz-dev median 30, IQR 10–70 |
| Clients / customers | 144 | 20 | 54 | 200 | 5% | |
| Partners / resellers / vendors | 31 (Atlas 167) | 14 (20) | 35 (60) | 65 | 1% | Thin; Atlas upper tail unreliable |
| Users supported / served | 85 (Atlas 363) | 100 (80) | 275 (400) | 1,000 | 3% | |
| Attendees / participants / trainees | 212 (Atlas 839) | 27 (25) | 100 (89) | 376 (504) | 6% | |
| Sessions / workshops / events / webinars | 68 (Atlas 387) | 5 (10) | 20 (30) | 50 (100) | 2% | Mixes lifetime and per-period counts |
| Projects | 87 (Atlas 886) | 5 (6) | 25 (16) | 186 (100) | 3% | |
| Sites / locations / countries | 268 | 7 | 21 | 81 | 7% | |
| % increase (growth, revenue, productivity) | 816 | 20% | 40% | 90% | 15% | Sales median 40%, IQR 20–100% |
| % reduction (cost, time, errors) | 371 | 13% | 30% | 50% | 8% | |
| % of quota / goal attained | 26 | 90% | 100% | 119% | 1% | Sales titles median 125% |
| $ revenue / quota / pipeline / deal | 751 | $0.55M | $5M | $45M | 13% | Sales titles median $2.4M (IQR $0.33M–$10M) |
| $ savings | 263 | $0.14M | $1M | $3.2M | 5% | IT titles median $250K |
| $ budget managed | 265 | $0.5M | $4.6M | $55M | 6% | |

**What this says about readers' expectations.** Most resumes quantify little: under a fifth contain a team size, and only 1–6% state accounts, partners, users, attendees or events. So **a specific count is itself salient**, and a reader compares it to the few counts they have seen, which skew large. A "% improvement" under ~15–20% or a $ figure under ~$100K sits in the bottom quartile of what resumes show and will read as small unless the baseline is given.

---

## 4. What postings do and don't say

From 10,599 public postings fetched on 2026-12-12 from the Greenhouse, Ashby and Lever job-board APIs of 40+ technology companies (including Anthropic, OpenAI, Databricks, Snowflake, MongoDB, Datadog, Cloudflare, Elastic, Stripe, Ramp, Samsara, Okta, Pure Storage, Twilio, Zscaler, GitLab). Titles were filtered into five families: partner/alliance 416, SE/SA 770, CS/TAM/AM 321, applied AI/FDE 375, tech lead/EM 246.

- **Years and travel are stated often**; scope counts rarely. Under 5% of CS/AM postings state an account count; about 1% of partner postings state a partner count; no partner-SA posting found states an enablement-session count.
- **Engineering-manager postings** state team size more often (about 20 statements across 9 companies), and these cluster at 5–10.
- **Implication for the reviewer:** for partner and enablement claims the "expected range" will usually be an assumption. Say so; do not borrow a CS or SE figure without labelling the substitution.

---

## 5. Recruiter and research guidance behind the calibration pass

| Point | What it supports | Source | Evidence type |
|---|---|---|---|
| Evaluators **average** rather than add: a mildly favourable item added to strong ones lowers the overall judgment (the "presenter's paradox") | A small number next to strong evidence can weaken the bullet; dropping or rescoping it can raise the impression | Weaver, Garcia & Schwarz (2012), *J. Consumer Research* 39(3) | Peer-reviewed, 7 experiments (not resume-specific) |
| **Hedges and faint praise lower ratings** of applicants ("doubt raisers"); irrelevant information did not | Flag hedge words ("helped", "supported", "potential") where they aren't needed | Madera, Hebl, Dial, Martin & Valian (2019), *J. Business and Psychology* 34(3) | Peer-reviewed; recommendation letters, not resumes |
| **Scalar implicature** (Grice's maxim of quantity): choosing a weaker term implies the stronger one isn't true ("some" → "not all") | The implicature check: a narrow, precise description implies the wider work wasn't done | Standard pragmatics (Wikipedia "Implicature", "Scalar implicature"; UCL lecture notes) | Linguistics theory; application to resumes is the reviewer's inference |
| "A bullet with no number might read as a hidden weak spot, but a bullet with a suspiciously round number reads as invented"; quantify scope or throughput when results aren't available; give before and after | Vagueness detector; reframes (scope, rate, baseline) | Hiration | Practitioner |
| Numbers need context: "$50K saved" is trivial at a Fortune 500 company; use before/after | Denominator and baseline reframes | Fast Company (via search summary) | Practitioner |
| Small increases can read better as percentages (10 → 12 subscribers = 20%) | Unit or denominator reframe, with the integrity caveat that tiny bases make percentages look inflated | The Muse / UMKC careers (via search summary; pages not readable) | Practitioner |
| Modest numbers still convey scope ("team of seven" shows responsibility) | Small numbers are fine when they define scope rather than claim impact | Monster; Ask a Manager reader comment (via search summary) | Practitioner |
| Vanity or inflated metrics backfire; remove a number you can't explain | Integrity guard; don't inflate | Brian de Haaff, Aha! blog | Practitioner (CEO) |
| Explain with real numbers "to help the hiring manager gauge the size and scale of your work" | Magnitude check | CIO.com, quoting a CTO (via search summary) | Practitioner |

No study was found that measures how hiring managers react to small versus vague numbers on resumes specifically. The calibration pass rests on the general findings above plus practitioner consensus.

---

## 6. Datasets used, and their limits

**LiveCareer resume dataset** (Hugging Face `opensporks/resumes`, CC0; originally the Kaggle "Resume Dataset" scraped from livecareer.com). 2,484 rows, 2,475 unique, 24 category labels.
- *Biases:* resume-builder examples, many not real applicants, US-centric, mostly non-technical categories (chef, aviation, advocate…). Builder templates encourage big round numbers. Target families are thin: 16 partner/channel titles, 22 account/CS titles, 2 SE/SA titles. Role-family results for these are Low confidence; the all-resume claim-type distributions are more stable.

**Resume Atlas** (Hugging Face `ahmedheakl/resume-atlas`, MIT; Heakl et al. 2024, arXiv 2406.18125). 13,389 rows, 11,529 unique, 43 categories including software and data-science roles.
- *Biases:* the text is lowercased with stop words and symbols removed, so % and $ claims cannot be mined, and some numbers merge (e.g. dates), which corrupts upper tails. Use medians and lower quartiles only. Probably overlaps LiveCareer.

**Mining method.** Regular expressions over each resume: number + claim noun ("12 accounts", "team of 8", "$2.5M in revenue", "increased … 30%"), years and implausible values excluded, team-size claims required a leadership verb nearby, one value per distinct mention. Role families came from category labels plus title keywords. Treat results as rough (±1 quartile).

**Postings corpus.** See Section 4. Family filters are title keyword matches, so "partner" includes some HR "business partner" roles. Travel figures are dominated by a few companies per family. Postings are a snapshot of one day.

---

## 7. Sources

**Postings (fetched 2026-12-12; mined from public job-board APIs unless noted)**
- Greenhouse Job Board API: https://boards-api.greenhouse.io/v1/boards/{company}/jobs?content=true ; Ashby: https://api.ashbyhq.com/posting-api/job-board/{org} ; Lever: https://api.lever.co/v0/postings/{company}?mode=json
- Anthropic, Partnerships Enablement Specialist, Japan: https://job-boards.greenhouse.io/anthropic/jobs/5458159008
- Anthropic, Senior Partner Account Manager, GSI Alliances: https://job-boards.greenhouse.io/anthropic/jobs/5082402008
- Anthropic, Manager, Customer Success: https://job-boards.greenhouse.io/anthropic/jobs/5497209008 ; Manager, Customer Success – Cyber: https://job-boards.greenhouse.io/anthropic/jobs/5421541008
- Braze, Senior Partner Account Director, AWS: https://job-boards.greenhouse.io/braze/jobs/8145903
- Contentful, Senior CSM: https://job-boards.greenhouse.io/contentful/jobs/8385618
- Contentstack, Sr. CSM: https://www.builtinaustin.com/job/sr-customer-success-manager/10968015
- Criteria Corp, Enterprise CSM (removed Jul 2026): https://www.builtinla.com/job/enterprise-customer-success-manager/9832097
- MongoDB, Commercial Account Manager: https://www.mongodb.com/careers/job/?gh_jid=8464509
- Pure Storage, Lifecycle Value Manager: https://job-boards.greenhouse.io/purestorage/jobs/8337663
- Samsara, Sr. Manager Enterprise CS: https://www.samsara.com/company/careers/roles/7702368?gh_jid=7702368 ; Digital CSM: https://www.samsara.com/company/careers/roles/8306612?gh_jid=8306612
- Ramp, Account Manager (Strategic): https://jobs.ashbyhq.com/ramp/40295bb5-3b56-4544-b7fb-5c1b20383525 ; (Enterprise): https://jobs.ashbyhq.com/ramp/f5cf4790-0b77-47be-b332-02ca6ec755fd ; (Commercial): https://jobs.ashbyhq.com/ramp/b9568fb8-a47e-4738-87fb-a6d88c3a505f
- Databricks, Solutions Architect: https://databricks.com/company/careers/open-positions/job?gh_jid=6356702002 ; Retail SA: https://databricks.com/company/careers/open-positions/job?gh_jid=6049142002 ; Manufacturing SA: https://databricks.com/company/careers/open-positions/job?gh_jid=8661758002
- Snowflake, Senior FDE, Applied AI: https://jobs.ashbyhq.com/snowflake/fe41fd7e-56ad-4bdc-b13f-20adb2542171 ; https://jobs.ashbyhq.com/snowflake/12455179-f3ff-4739-b8c0-c21f3c116b87 ; EM/TLM Runtime: https://jobs.ashbyhq.com/snowflake/819f71d8-ee5f-429b-948d-46669a760edb ; Solution Engineer: https://jobs.ashbyhq.com/snowflake/ac537112-ca39-4f5e-8165-a70e7c782f63
- OpenAI, Forward Deployed Software Engineer: https://jobs.ashbyhq.com/openai/00207abc-49b7-465c-a219-f7c1140f8047 ; FDE Singapore: https://jobs.ashbyhq.com/openai/4c078f82-93b9-427c-8fd8-95de198884b4
- Engineering managers: Zscaler https://job-boards.greenhouse.io/zscaler/jobs/5242477007 ; MongoDB https://www.mongodb.com/careers/job/?gh_jid=8163002 ; Cloudflare https://boards.greenhouse.io/cloudflare/jobs/8402154 ; Stripe https://stripe.com/jobs/search?gh_jid=8165515 ; Ramp Tech Lead https://jobs.ashbyhq.com/ramp/3c43dea1-3cd7-45ab-96f1-4054cfa875ff ; Samsara https://www.samsara.com/company/careers/roles/8387002?gh_jid=8387002 ; Twilio https://job-boards.greenhouse.io/twilio/jobs/8406767
- Level AI, Partnership Manager: https://www.teamblind.com/jobs/308828487
- Partner SA travel (search summaries; some pages since removed): Databricks partner SA listings https://www.databricks.com/company/careers/-field-engineering---indirect/sr-isv--partner-solutions-architect-8439172002 ; Amazon Sr. Partner SA https://www.amazon.jobs/en/jobs/2607201/sr-partner-solution-architect-data-genai-technology-partners-coe
- Tech lead postings via search summary: Codal; Remote.com (https://jobsfordevelopers.com/jobs/engineering-team-leader-at-remote-com-may-20-2026-e05c64)

**Practitioner and vendor benchmarks**
- Gainsight, What is the right CSM to customer ratio? (2022): https://www.gainsight.com/blog/gainsight-horizon-ai-labs-what-is-the-right-csm-to-customer-ratio/
- Tomasz Tunguz, How much ARR can a CSM manage: https://www.tomtunguz.com/how-much-arr-can-a-csm-manage/
- ChurnZero, CSM coverage ratio: https://churnzero.com/blog/customer-success-manager-coverage-ratio-arr/
- NAASE 2025 sales-engineering report (PDF; figures via search summary): https://files.sales-engineering.org/hubfs/NAASE_reports/naase_2025_report_10.pdf
- Vivun, SE staffing ratios: https://vivun.com/blog/optimizing-staffing-ratios ; GoConsensus: https://goconsensus.com/blog/salespeople-to-sales-engineer-ratio-trends ; Alexander Group: https://www.alexandergroup.com/insights/sales-engineers-enable-higher-sales-per-rep/
- Rework, Partnerships Manager job description guide: https://resources.rework.com/libraries/job-description-templates/partnerships-manager
- Forecastable, What does a partner manager do: https://forecastable.com/what-does-a-partner-manager-do/
- Will Larson, Sizing engineering teams: https://lethain.com/sizing-engineering-teams/ ; First Round excerpt: https://review.firstround.com/how-to-size-and-assess-teams-from-an-eng-lead-at-stripe-uber-and-digg/
- ON24 webinar benchmarks: https://www.on24.com/resources/asset/webinar-benchmarks-report ; https://www.on24.com/blog/key-takeaways-from-the-webinar-benchmarks-report/

**Research and recruiter guidance on quantification and implicature**
- Weaver, Garcia & Schwarz, The Presenter's Paradox (JCR 2012): https://vtechworks.lib.vt.edu/items/84531f8d-a6bb-42a2-837f-b36dd36baf90 ; DOI 10.1086/664497
- Madera et al., Raising Doubt in Letters of Recommendation for Academia (JBP 2019): https://link.springer.com/article/10.1007/s10869-018-9541-1
- Implicature and scalar implicature: https://en.wikipedia.org/wiki/Implicature ; https://en.wikipedia.org/wiki/Scalar_implicature ; https://ucl.ac.uk/~ucjtudo/teaching/ICU2024/ICU-SI.pdf
- Hiration, quantify achievements without numbers: https://www.hiration.com/blog/quantify-resume-achievements-without-numbers/
- Aha! (Brian de Haaff), What data to include on a resume: https://www.aha.io/blog/what-data-to-include-on-a-resume
- Monster, using numbers on a resume: https://www.monster.com/career-advice/resume/how-to-use-numbers-on-your-resume
- The Muse, quantify bullets when you don't work with numbers: https://www.themuse.com/advice/how-to-quantify-your-resume-bullets-when-you-dont-work-with-numbers
- Ask a Manager, accomplishments without easy measures: https://askamanager.org/2013/06/how-to-list-accomplishments-on-your-resume-when-your-job-doesnt-have-easy-measures.html
- Fast Company, using data on a resume: https://www.fastcompany.com/90872538/how-to-use-data-to-maximize-your-resumes-impact
- CIO.com, project management resume tips: https://www.cio.com/article/304361/5-project-management-resume-tips.html

**Datasets**
- LiveCareer resumes (CC0): https://huggingface.co/datasets/opensporks/resumes
- Resume Atlas (MIT): https://huggingface.co/datasets/ahmedheakl/resume-atlas ; paper https://arxiv.org/abs/2406.18125
