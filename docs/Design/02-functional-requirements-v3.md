# 02 · Functional requirements
**Maharashtra engineering counselling · v3 · 28 December 2026**

This document replaces the v2 release plan. The first release helps the counsellor find relevant college–branch choices quickly, review them with the family by phone and publish a student-specific list. Students supply the facts and preferences. The counsellor controls the order and every change to the list.

[Quality and tests](03-non-functional-requirements-v3.md) · [Decisions and assumptions](04-constraints-and-assumptions-v3.md) · [Workflows](05-workflows-v3.md)

## Pages and permissions

| Screen | Who uses it | Primary actions |
|---|---|---|
| Home / landing page | Students, parents, teachers and other visitors | Understand the service, follow the admissions process, open official resources, call or log in |
| Email login | Returning and first-time users | Request a code, verify it, resend if needed and sign out from the account menu |
| Student dashboard | Signed-in student | See the current CAP stage and personal progress, resume the profile, track documents and read the published list |
| Fill Profile | Signed-in student | Save, resume and correct answers to the questionnaire |
| Student register | Counsellor | Find a student, see what is missing and open the case |
| Student case and list editor | Counsellor | Review answers, generate a draft, add or remove choices, reorder, preview and publish |

Home and landing are one public page. The timeline, checklist, list and links are sections of existing screens. Parents and teachers use public information without a separate account role.

## Public information and login

| ID | Required behaviour |
|---|---|
| FR-01 | The homepage explains who the counselling service helps, how the counsellor works with families, what students receive and how to call. Show a prominent **Login** action and identify the service as independent of the CET Cell. |
| FR-02 | Show the complete, cycle-specific admission guide on Home and the student dashboard. Cover registration, application and document verification, merit lists and grievance period, option filling, each announced CAP round, allotment, acceptance or further participation, institute reporting and remaining-seat procedures where applicable. Explain the next action and link to the official instructions for each step. |
| FR-03 | Display upcoming, current and completed stages, dates when confirmed, source and last update. A designated maintainer updates the shared schedule after checking official notices. Changes appear on both screens on refresh. Keep unconfirmed dates visibly pending. |
| FR-04 | Provide direct official links for the CET Cell, engineering admissions portal, schedule, notices, brochure, seat matrix, round-wise cutoff PDFs and allotment or reporting instructions. Label year, round and seat pool where relevant. Keep these available without login. There is no public or student cutoff search. |
| FR-05 | The application generates and verifies an email OTP. Gmail SMTP is the proposed delivery channel. Successful verification creates or resumes one student account for that email. Failed requests do not create a case. Only a pre-authorised staff identity may open the counsellor workspace. Provide retry, resend, sign-out and support paths. |

## Student profile and dashboard

**FR-06 · Fill Profile.** Show the action at first login and keep it accessible. Save partial answers, indicate what remains and let the student resume. Use conditional questions so that irrelevant fields never block completion.

| Section | Collect | Completion rule |
|---|---|---|
| Identity and contact | Name, verified email, phone for counselling, home city or district | Require contact details for a follow-up call |
| Admission details | Target academic cycle, exam and route, percentile, relevant merit number and list type if available | A supported route and valid percentile are required for automatic generation. Keep unknown rank distinct from zero |
| Seat context | Applicable candidature, category, home university, relevant seat preferences or claims, and supporting document readiness | Ask follow-ups only when needed. Allow “unsure” and flag unresolved inputs that affect matching |
| Branch preferences | Selected branches in preferred order or explicit “any branch” | Require at least one branch or the explicit unrestricted choice |
| College and location | Preferred colleges, cities, relocation constraints and any firm exclusions | Distinguish preferences from exclusions. Allow no preference. Resolve contradictory answers before generation |
| Discussion | Branch-first or college-first preference and a short optional note for the call | Use for review and initial ordering. The counsellor decides final order |

**FR-07 · Personal progress.** Show the shared CAP timeline and a separate “Your next step” panel. Derive profile progress from saved answers. Show “Complete your profile”, “Awaiting counsellor review” or “View published list” as appropriate. A published list stays accessible during revision. Show individual admission milestones only if explicitly recorded by the counsellor, with the update date. Unknown outcomes remain unknown.

**FR-08 · Personalised checklist.** Show common documents plus conditional items based on the student's answers and the current cycle's reviewed instructions. Explain why each additional item appears. Students may mark readiness as pending, ready or unsure. Preserve unchanged items when answers change. Refer uncertain cases to the counsellor. No uploads or official verification.

**FR-09 · Published list.** Before first publication, show a waiting message and contact action. Afterwards, show only the student's own latest published order for the relevant cycle and round, with positions, college, branch, exact choice code, publication date and version. Include **Call counsellor for changes**. Students cannot generate, inspect drafts, add, delete, reorder or publish. Editing questionnaire answers never rewrites a list.

## Counsellor workspace

**FR-10 · Student register.** After first verified student login, show one case per student and cycle, including students who have entered no answers. Show name or email, last login, profile status, missing generation inputs and list status. Search by name, email or phone. Filter by completion and publication status. Opening a case shows the saved answers, checklist, contact number and next action.

**FR-11 · Generation readiness.** Separate incomplete profiles from fields that actually block matching. Show the missing field names and why they matter next to **Generate draft**. Require a reviewed comparison dataset, current option catalogue, target round, selected branches and usable student and seat context. Identify unresolved cases for a phone call. Optional questions and pending documents alone do not block matching.

**FR-12 · Generate draft.** Only the counsellor can run the following procedure for a selected student.

1. Show the student, target cycle and round, historical reference year and round, comparable seat context and default percentile interval. Never silently substitute another dataset.
2. Use the inclusive interval from max(0, percentile − 2) to min(100, percentile + 2). At 92, include both 90 and 94. Use exact stored values before display rounding.
3. Start with the full supported catalogue. Include every current choice code for a selected branch with at least one comparable historical cutoff inside the interval, subject to explicit hard exclusions. Preferred colleges and cities influence order only. Preserve distinct branch variants and show the exact official choice code.
4. Show each choice once even when several cutoff observations match. Retain the matching year, round, pool, category, stage, score and source page for counsellor review. Mark missing or incomparable history separately. Never treat blanks as zero or label a match as guaranteed admission.
5. Start with the declared branch or college order, then the secondary preference and finally choice code to break ties. Display counts and permit review even when no choices match. Do not widen the interval silently.

**FR-13 · Edit privately.** Let the counsellor find any valid option in the target catalogue by college, branch or choice code from within the editor. Show all branch variants for a selected college. Allow manual additions outside the interval or preferred branches, including options with no comparable history. Highlight conflicts with stated restrictions for discussion. Require explicit confirmation before overriding a restriction. Remove individual entries, reorder by drag-and-drop or up/down arrows, renumber and save. Prevent duplicate choice codes. A new generation must not silently overwrite manual work.

**FR-14 · Preview and publish.** Show the intended student, cycle, round, list size and exact order. On explicit **Publish**, save a fixed, read-only version for that student. Reject empty lists, duplicate or invalid codes, unresolved conflicts and stale drafts. A later edit creates a private revision. The previous publication stays visible until the next successful Publish. Preserve who published each version and when.

**FR-15 · Revised inputs.** A material change to the profile, catalogue or reference data flags affected drafts for review. Show which inputs changed. Keep the published order unchanged until the counsellor reviews and republishes. A phone call remains the channel for list changes. The platform never submits choices to CAP.

## Scope boundary

The release excludes student-generated drafts, collaborative list editing, independent cutoff exploration, admissions predictions, AI chat, document uploads, automatic portal tracking, payment processing and official form submission. The internal cutoff importer supports FR-12. It does not require a public search page or a separate administration portal.
