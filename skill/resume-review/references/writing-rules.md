# Resume writing rules (release r4)

The rules every resume edit follows. The editor (Stage B) writes its proposed "After" text to them, and the writer (Stage C) applies approved edits under them. Each rule has an ID, an evidence tag and the places it is enforced. Research and sources: `references/research/human-reader-writing-rules.md` and `references/research/ats-ai-screening-rules.md`.

**Evidence tags.**
- **[Study]**: a peer-reviewed or primary study, or vendor documentation.
- **[Guide]**: a career center or a style manual.
- **[Conv]**: common convention, with no study behind it.
- **[Lesson]**: learned from review rounds while building this skill.

**Where a rule is enforced.**
- **W**: the writer must follow it, and the writer report says how.
- **C**: `preflight.py` checks it. Warning text starts with the rule ID.
- **R**: scorers judge it as part of the Human Read.

A rule never overrides the candidate. When a rule and a candidate decision conflict, the writer follows the candidate and notes the rule (A6).

## A. Truth and ownership
| # | Rule | Tag | Where |
|---|---|---|---|
| A1 | Every claim traces to the career inventory or to the candidate's own words. Add no new facts, metrics, titles or tools. An unknown number stays `[N]` and becomes a question for the candidate. | [Survey] | W, R |
| A2 | Name the actor. Use the active voice with the candidate as the implied subject. No passive outcomes ("is tagged in", "was increased"). When others did the acting, say who. | [Guide], [Lesson] | W, C |
| A3 | Credit matches reality. Use "co-built" or "with the team" only for work that was truly shared, and name the candidate's slice. Don't hedge ("helped") when the candidate owned the work. When they didn't own it, keep the hedge or name the exact part they did. | [Conv] | W, C (flags hedges), R |
| A4 | Label every metric's type exactly. Pipeline is not bookings, bookings are not revenue, and influenced is not sourced. Rounding a confidential figure down ("tens of millions") is fine. Never round up. | [Conv], [Lesson] | W, R |
| A5 | Titles are accurate. Official job titles never change. Other people's roles are named as they are, for example business analysts rather than PMs when that is the job. Imply no seniority that wasn't there. | [Conv], [Lesson] | W |
| A6 | Respect the candidate's decisions. Diff against the candidate's latest version. Never bring back text, numbers or sections the candidate removed, and never quietly undo their wording. If a rule seems to need it, ask the candidate. | [Lesson] | W, C (`--previous`, `--before-previous`) |

## B. Voice and tense
| # | Rule | Tag | Where |
|---|---|---|---|
| B1 | Write bullets in implied first person. No I, me, my or we, and no third-person verbs ("Leads"). | [Guide] | W, C |
| B2 | The summary has no pronouns either. Don't use he or she, the candidate's name as the subject, or a clause with no subject and a third-person verb ("At X, holds two roles"). A relative clause ("leader who holds …") is fine. | [Survey] | W, C |
| B3 | **Tense policy.** Past roles take the past tense. In a current role, completed work takes the past tense ("Architected", "Mapped") and standing duties take the present ("Lead", "co-host"). Apply the policy the same way across every bullet in the role, and inside each bullet. | [Guide], [Conv], [Lesson] | W, C |
| B4 | Open every bullet with a specific active verb. Never open with "Responsible for", "Worked on" or "Participated in". | [Guide] | W, C |

## C. Plain language and authenticity
| # | Rule | Tag | Where |
|---|---|---|---|
| C1 | Write for a smart outsider. Swap internal jargon, internal tool names and program codes for the generic term. | [Guide], [Lesson] | W, R |
| C2 | Spell out an acronym once, at first use, with the acronym in parentheses: "global systems integrators (GSIs)". Do this whenever the posting or a recruiter's search might use either form. Universal acronyms such as AI and API are exempt. | [Study-inferred] | W, C |
| C3 | No hyphen chains of three or more words ("client-partner-product"). Rewrite them as a phrase. | [Conv], [Lesson] | W, C |
| C4 | No clichés ("results-driven", "synergy", "dynamic", "best of breed") and no generic, AI-sounding filler. Every bullet carries a specific that can be checked. | [Survey] | W, C (word list), R |
| C5 | Be concise, never opaque. Cut filler first: adverbs, restated context, "in order to", and duplicate words. A technical reader must still be able to tell, from the bullet alone, what was built or done, with what method or tool, on what object, and at what scale. Keep the verb and the specific technical nouns. Never swap a precise term for a vaguer one ("field telemetry" → "analysis"), never leave a verbless noun stack ("Fuel cell DFM and R&D"), and never shorten a phrase so its technical meaning changes. Test: could an engineer in that field ask a sensible follow-up question? If a cut fails the test, cut somewhere else or drop a weaker idea. | [Lesson] | W, R |

## D. Mechanics
| # | Rule | Tag | Where |
|---|---|---|---|
| D1 | Punctuate consistently: either every bullet ends with a period or none does. | [Guide] | W, C |
| D2 | Never write "; and" or "; but". Use at most one semicolon per bullet. Splitting the bullet, or a comma plus "and", is better. | [Conv], [Lesson] | W, C |
| D3 | Keep lists inside a bullet parallel, and keep the bullets within a role parallel in form. | [Guide] | W |
| D4 | Hyphenate a compound modifier before a noun ("cost-effective evals"). Never hyphenate after an "-ly" adverb. | [Guide: Chicago] | W, C |
| D5 | Use one date format throughout. Write ranges with an en dash ("Mon YYYY – Mon YYYY" or "– Present"). | [Guide] | W, C |
| D6 | Use numerals for metrics, money and percentages. | [Mixed] | W |
| D7 | Zero typos. | [Study: NBER w30886] | W |
| D8 | One accomplishment per bullet. Never use a semicolon to join two separate accomplishments: "Stabilized the X200 sensor; trained 400 field users" becomes two bullets. A semicolon may join an action to its own result or detail ("Rebuilt the onboarding flow; support tickets fell 30%"). If two separate ideas do not both fit, cut words or drop the weaker one. Never merge them to save a line. | [Lesson] | W, C, R |

## E. Layout
| # | Rule | Tag | Where |
|---|---|---|---|
| E1 | A bullet runs to at most 2 rendered lines, and its last line is at least about 25% full. Fix fit by rewording, never by changing font, margins or spacing. Report every wording change made only for fit. | [Guide], [Lesson] | W, C |
| E2 | The contact line fits on one line and sits in the body, not in a page header or footer. | [Practitioner], [Lesson] | W, C |
| E3 | Use a single column. Don't put content in tables, text boxes, icons or images. | [Study/vendor] | C |
| E4 | Use standard section headings: Summary, Experience, Projects, Skills, Education. A qualifier is fine if the core word stays ("Earlier Experience"). | [Vendor] | W, C |
| E5 | Side projects go after Experience, under a clear label such as "Projects", and only when they are relevant. A section holds two or more delivered items. | [Conv], [Lesson] | W, C, R |
| E6 | Concurrent roles at one employer share one company line, with the titles and dates stacked under it (or a cue on each heading). Show the relationship at the headings, not only in the summary. | [Conv], [Lesson] | W, R |
| E7 | Give recent roles 3–5 bullets and older roles fewer. A side section must not outweigh a current role. | [Guide], [Lesson] | W, R |
| E8 | Show URLs as visible text, or make the domain visible elsewhere on the page. Links are absolute https. | [Practitioner], [Lesson] | W, C |

## F. Matching the posting (honest tailoring)
| # | Rule | Tag | Where |
|---|---|---|---|
| F1 | Map each requirement to evidence. Every basic qualification gets one of three treatments: true evidence (write it), adjacent evidence (frame it honestly), or none (leave it out and tell the candidate). | [Vendor] | W, R |
| F2 | Use the posting's exact nouns wherever they truthfully describe the work. Recruiter search is literal: no synonyms, and no acronym expansion. | [Vendor] | W |
| F3 | Put keywords in experience bullets that show them in use. Skills is only an index. No keyword blocks, and no term more than about 3–4 times. | [Vendor/Study] | W |
| F4 | Mirror the posting; don't echo it. Use its nouns for real work, but never copy its sentences. Never put a term in the headline or summary unless a bullet backs it. | [Vendor], [Lesson] | W, C (6+ copied words), R |
| F5 | Use the target title in the headline only when it truthfully describes the work. Past titles never change. | [Vendor] | W, R |
| F6 | Quantify scope (team, users, accounts, period) so a requirement can be checked. Don't force a metric where none exists. | [Vendor], [Guide] | W |
| F7 | State location and relocation in one plain line, and only if true. Ask the candidate first. Knockouts come from the application questions, so remind the candidate to answer those accurately. | [Vendor] | W |
| F8 | No demographic extras: no photo, birth date or marital status. | [Study] | C (images) |

## G. Integrity (hard fails)
| # | Rule | Tag | Where |
|---|---|---|---|
| G1 | Never produce hidden or white text, tiny fonts, off-page text or text addressed to an AI. Flag any of these found in a template. Preflight reports them as **errors**. | [Study] | W, C |

## Defaults for contested questions (the candidate may override any of them)
| Question | Default |
|---|---|
| Periods at the end of bullets | Yes, on every bullet. |
| Numerals under 10 | Numerals. |
| Tense mixing in a current role | Allowed under B3, applied consistently. |
| Length | 1 page for under about 10 years of experience. Two-page evidence comes from a vendor simulation and is not settled. |
| The 7-second scan | Design for the skim; write for the second read. |
| Every bullet needs a number | No. A forced metric is worse than none (A1). |

## What preflight cannot check
A1, A3 (beyond flagging hedges), A4, A5, C1, D3, D6, D7 (no spell-checker), E6, E7, F1–F3 and F5–F7 need judgment. The writer reports on them in its own words. Scorers catch some of them in the Human Read.
