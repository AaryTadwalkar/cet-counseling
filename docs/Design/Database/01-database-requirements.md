# DB-01 · Database requirements and access patterns

**CET counselling platform · Release 1 · Review draft · 30 December 2026**

The first release helps a family share preferences, lets the counsellor prepare an ordered list during a call, and gives the student a reliable copy of the last published list. This document describes what the system must remember, retrieve and protect. Table designs, keys and SQL types come later.

Based on the v3 functional requirements, non-functional requirements, constraints and workflows, the v2 historical cutoff contract and the latest requests for autosave, city filtering, branch lookup and CSV export.

## 1. Actors and permissions

**Pilot proposal.** One counsellor, two named staff accounts, one shared staff workspace. The father runs counselling and administration. The second operator uses a separate login for authorised support and administration. Both can use the combined ADMIN role if both need full case access. Otherwise grant the second operator only the access actually needed. No shared password, inbox or session.

| Actor | May do | Boundary |
|---|---|---|
| Visitor | Read the schedule, service information and official links, request sign-in | No student data |
| STUDENT | Save own answers, update checklist readiness, read own latest publication | No drafts, private evidence, staff notes, exports or list edits |
| ADMIN | Search all pilot cases, review answers, generate, edit, publish, export approved fields and maintain shared information | Use own identity. No viewing OTPs, session tokens or impersonating students |
| Import process | Stage and reconcile the catalogue and historical reports | No student data access needed. Activation requires review |

Only explicitly provisioned staff can enter the workspace after staff verification. A verified student email never grants staff access. Enforce permissions on every operation, including exports and direct object lookups. Record who saved, exported, published or approved a change.

**Expansion.** If an outside counsellor joins, introduce a COUNSELLOR role and case assignments. Reuse existing search, case and list operations with assignment checks. Keep bulk export, staff management and dataset approval restricted by default. Add operations for assigning and reassigning cases only when needed.

## 2. What the system must remember

| Information | Required facts | Important distinctions |
|---|---|---|
| Identity and access | Verified email, account status, staff authorisation, last login, challenge expiry and attempts, session expiry and revocation | One account may return in a later cycle. A session is temporary. |
| Student case | Student, admission cycle, name, contact phone, home city or district, saved answers and revision, last change | One case per student per cycle. A first login can create a case with no answers. |
| Academic and seat context | Exam, route, percentile, optional merit rank and list type, candidature, category, home university, applicable claims and unresolved answers | A missing value differs from a printed zero. Keep score basis and merit list separate. |
| Preferences | Ordered branches or explicit any branch, ordered colleges, preferred or required cities, relocation constraints, exclusions, branch-first or college-first priority, optional call note | The student's answers guide the counsellor. The published order is a separate record. |
| Checklist and progress | Cycle-specific document rules, reason for each item, readiness, recorded personal milestones and dates | Readiness is self-reported. No scans, official credentials or inferred allotment outcomes. |
| Shared guide | Cycle, stage, confirmed dates or pending state, official link, applicable round and pool, last verification and maintainer | Public schedule changes never change a personal outcome. |
| Current catalogue | Cycle, institute and campus, verified city, branch, exact choice code and variant, availability, revision | Use the campus location for filtering. A historical cutoff alone cannot establish current availability. |
| Historical evidence | Dataset revision, source report and page, source row, printed serial where present, year, round, pool, choice, rank, exact score, seat context, quality status and flags | Preserve MH category, stage and allocation and AI exam, allotment and seat type. Retain printed values and enrichment sources. |
| Draft | Case, target round, draft revision, saved order, editor, save time, manual additions, confirmed overrides, generation inputs and supporting observations | Track profile, catalogue and reference revisions so changed inputs can be detected. |
| Publication | Case, round, version, publisher, time, fixed ordered copy of codes and display names | Keep earlier versions for staff. Later name changes must not rewrite a publication. |
| Activity history | Actor, case or dataset reference, action, time, revision and outcome | Exclude OTPs, tokens, raw questionnaire answers and personal contact details from logs. |

**Derived information.** Calculate profile progress and missing generation inputs from the answers and applicable rules. A profile can have optional blanks while still being ready for generation. Age and date of birth are outside the current questionnaire unless a specific workflow needs them.

## 3. Access patterns

An access pattern describes a question the application must answer or a change it must save. C means create, R read, U update and D delete. Frequency estimates are relative to a small pilot.

### 3.1 Sign-in and student dashboard

| ID | Actor and action | Data read or changed | Result and failure behaviour | Frequency |
|---|---|---|---|---|
| AP-01 | Student · R published list | Own case, cycle and target round, latest published version, positions ascending | Show exact codes, college, branch, date and version. Before first publication show waiting and call action. | High |
| AP-03 | Visitor · C/U request or resend OTP | Email, challenge, expiry, send limits and protected verifier | Replace prior challenge on resend. A failed request creates no case. | Per login |
| AP-04 | Sign-in service · R/C/U verify | Check challenge, attempts and expiry. Consume once, create or resume account and cycle case, record last login and start session | Repeated requests cannot create duplicate cases. Staff complete additional verification before access. | Per login |
| AP-05 | Account holder · R/U session | Validate identity, role, expiry and revocation. Revoke on sign-out | Deny expired or revoked sessions even if a page was already open. | Every protected request |
| AP-06 | Student · C/U save profile | Own cycle case, changed answers and expected revision | Allow partial saves. Preserve other sections. Flag affected drafts when material inputs change. | Frequent during setup |
| AP-07 | Student · R resume profile | Own saved answers, completion rules and recorded progress | Restore partial answers and show missing inputs. Separate shared CAP dates from personal progress. | Frequent |
| AP-08 | Student · U preferences | Ordered selections, city mode, exclusions and priority | Preserve order. Surface contradictions before generation. Leave published lists untouched. | Occasional |
| AP-09 | Student · R checklist | Own answers, current rules and prior readiness | Explain conditional items and preserve readiness for unchanged items. | Frequent |
| AP-10 | Student · U readiness | Own applicable item and pending, ready or unsure state | Save the change without marking the document officially verified. | Occasional |
| AP-11 | Public or student · R timeline | Requested cycle, stages, dates and last verification | Show shared schedule in order, with pending dates clearly labelled. | High |
| AP-12 | Public or student · R resources | Cycle, resource type, round and pool where applicable | Show official links with year and last check. | Frequent |

### 3.2 Counsellor workspace

| ID | Action | Data read or changed | Result and failure behaviour | Frequency |
|---|---|---|---|---|
| AP-13 | R register | Selected cycle, student name or email, last login, progress, missing inputs and list status | Include untouched cases. Proposed default order is latest activity first. | Frequent |
| AP-14 | R search or filter | Name, email or phone and optional completion or publication filters | Return authorised matches, including a clear empty result. | Frequent |
| AP-15 | R open case | Selected case, contact, academic details, preferences, checklist, next action and list history | Show the student and cycle prominently before editing. | Per case |
| AP-16 | R export CSV | Authorised cycle and current register filters | Export approved columns only. Record actor, time, scope and count. Handle spreadsheet formula-like text safely. | Occasional |
| AP-17 | R readiness | Profile, selected route, matching inputs, target round, catalogue and reviewed dataset availability | Explain each blocker. Optional notes and pending documents alone do not block generation. | Before generation |
| AP-18 | R historical evidence | Approved year, round, route, comparable seat context, branch and inclusive score range | Retain supporting source rows and distinguish missing, incompatible and out-of-range history. | Per generation |
| AP-02 | R/C generate draft | Ready case, preferences, approved current choices and AP-18 evidence | Create private ordered suggestions. Preview before replacing manual work. Zero matches require review. | Per case and round |
| AP-19 | R catalogue lookup | Search current college name or code, branch or exact choice code | Selecting a college shows all its offered branches and variants, including those outside automatic filters. | Frequent during calls |
| AP-20 | C/D draft choice | Draft revision, exact current code, position, conflict and override decision | Reject duplicates. Confirm overrides of explicit restrictions. Renumber and autosave. | Frequent during editing |
| AP-21 | U reorder | Draft revision, selected item and destination | Save complete order after each completed move. Reject stale edits. | Frequent during editing |
| AP-22 | R/U save or resume draft | Case, round, last saved revision, ordered items and pending changes | Resume last confirmed save. Show failed saves and allow retry. | Every completed edit |
| AP-23 | R/C publish | Intended case and round, reviewed draft revision, current inputs, ordered choices and staff identity | Publish one fixed version atomically. On failure retain the previous publication or waiting state. | Per approval |
| AP-24 | R version history | Selected case and round, publications newest first | Staff can inspect older versions. A revision begins privately. | Occasional |
| AP-27 | C/U personal milestone | Student case, milestone, date and staff identity | Update only that case. Unrecorded milestones remain unknown. | Occasional |

### 3.3 Maintenance

| ID | Actor and operation | Required behaviour |
|---|---|---|
| AP-25 | Admin · C/U schedule and links | Save confirmed dates, official source, reviewer and verification time. Both public and student views reflect the change on refresh. |
| AP-26 | Import process and admin · R/C/U datasets | Stage versioned reports, reconcile source rows and statuses, then approve activation. A failed import leaves the prior reviewed dataset active. |
| AP-28 | Admin · C/U current catalogue | Review cycle, campus city, branches, variants and historical mappings. Flag affected drafts after a material correction. Preserve publications. |

## 4. Business rules and acceptance scenarios

An invariant must remain true after every successful change. Autosave and search are behaviours. Their acceptance tests specify what must survive a crash or appear in a result.

| ID | Rule |
|---|---|
| BR-01 | A student can access only their own private information. Changing an identifier cannot expose another case. |
| BR-02 | Only authorised staff may generate, inspect, edit or publish private drafts. |
| BR-03 | An exact choice code appears at most once per list version. Different official variants remain distinct. |
| BR-04 | A published version is immutable. A change requires a private revision and a new publication. |
| BR-05 | Saving or regenerating a draft leaves the existing publication visible. |
| BR-06 | An empty, stale or invalid draft, or one with unresolved restrictions, cannot be published. |
| BR-07 | Preserve missing scores separately from printed zero. Compare exact scores before rounding. |
| BR-08 | HELD evidence cannot drive generation. WARNING evidence is excluded by default pending approval for its specific use. VALID evidence still requires comparability. |
| BR-09 | Each working list belongs to one student case, admission cycle and target CAP round. Historical reference year and round are separate inputs. |
| BR-10 | Failed publication leaves the previous version intact. A repeated click for the same publication creates only one version. |
| BR-11 | Autosave each completed edit. A confirmed save survives an application restart. Unconfirmed changes remain visibly pending or failed. |
| BR-12 | Apply the student's explicit city mode during generation. A preference affects order. A mandatory city selection filters the candidate set. |
| BR-13 | Manual college lookup returns all current branches and exact choice variants for that college. Mark conflicts and require confirmation before overriding a restriction. |
| BR-14 | Material changes to a profile, catalogue or historical reference flag affected drafts for review. No automatic republication. |
| BR-15 | Importing the same dataset twice must leave observation counts unchanged. Quality indexes cannot create extra cutoff observations. |

### Worked example A · City filtering and generation

**Proposed interpretation of BR-12.** Ask “How should we use your selected cities?” Offer three answers. Store the chosen meaning along with the cities.

| Student answer | Pune choice | Mumbai choice | Unknown campus city |
|---|---|---|---|
| No preference | Consider | Consider | Consider with missing location indicated |
| Prefer Pune | Favour in ordering | Keep eligible | No city preference boost |
| Only Pune | Consider | Exclude from automatic draft | Flag for review before inclusion |

Assume all three choices otherwise qualify. Match any city in a required city list. A required list cannot be empty. Resolve contradictory inclusions and exclusions before generation. Manual search can still show excluded options.

For a student at 92 percentile who selects Computer Engineering and IT, use comparable historical scores from 90 through 94 inclusive. Clamp the range to 0–100. A score of 89.9999999 falls outside. If two observations support one code, display that code once and keep both sources. A missing cutoff does not prove that a branch is unavailable. A current option without comparable history remains searchable.

**Proposed order.** Apply hard constraints first. Sort by the student's branch-first or college-first priority, then the secondary preference, then preferred city, then exact code. Confirm the city tie-break with the counsellor. Show which filters reduced the result count. Never silently widen the range.

### Worked example B · Autosave and two operators

1. Both operators open revision 12. The counsellor drags a choice from position 8 to 2. Dropping the item counts as one edit.
2. Show Saving while the server checks revision 12 and stores the complete new order. Show Saved only after the database confirms revision 13.
3. The second operator submits a change based on revision 12. Reject the stale change, retain their unsaved intent and offer to reload and reapply.
4. If the server restarts after confirming revision 13, reopening shows revision 13. If the response was lost, check the saved revision before retrying so a move is not applied twice.
5. If saving fails, show Unsaved and block publication until the change is saved or explicitly discarded. A browser closing before confirmation can lose pending work.

**Concept — optimistic concurrency control.** Each save carries the revision the editor saw. The database accepts the change only if that revision is still current. This also protects a single person editing in two tabs.

### Worked example C · Publication

The student sees published version 1 with 100 choices. Staff revise it to 95 choices. If publishing fails after writing 60 items, the student still sees all 100 choices from version 1. After a successful retry, the student sees all 95 items in version 2. A duplicate request cannot produce version 3.

**Concept — atomicity.** Saving the publication, its items and its visibility to the student must succeed together or leave the prior state intact. Autosave protects staff work. Publishing controls what the family sees.

## 5. Scale, reliability and import checks

| Planning input | Pilot assumption or proposed target |
|---|---|
| People | 50–100 students, one practising counsellor and one support operator |
| Load test | 20 simultaneous readers with profile saves and generation, plus a two-editor conflict test |
| Dashboard and published list | 95% of reads within 500 ms |
| Profile and draft saves | 95% within 1 second |
| Draft generation | 95% within 5 seconds |
| Historical v2 summary | 16 reports for 2025–2026, 217,720 grouped observations and one separate quarantine record |
| Quality totals across all source positions | 215,410 VALID, 2,235 WARNING, 76 HELD including the quarantined record |

These are planning targets and reported dataset totals. Measure performance after implementation. Test backup restoration separately from application restart recovery.

- Load only the report paths identified by the matching v2 manifest. Validate the schema, hashes, counts and source positions. Preserve codes as text and scores at published precision.
- Use the dataset revision, source report and source row to trace evidence. Multiple observations may share a rank, choice or exam context. Keep the printed serial when available.
- Keep the unresolved row outside assigned choices. Never import the warning and held indexes as additional observations.
- Retain the generation context for a draft. Historical data alone cannot confirm what is available for a new cycle.

## 6. Review before DB-02

The following choices affect what the database must remember. Confirm them with the counsellor before implementation.

- [ ] **Staff access.** Does the second operator need to publish and export, or only maintain the system? Two named logins are recommended either way.
- [ ] **City policy.** Confirm the three modes, priority of city in ordering and treatment of nearby campuses. Decide whether Pune includes Pimpri-Chinchwad.
- [ ] **CSV.** Proposed default columns are name, email, counselling phone, cycle, profile status and publication status. Confirm whether exam details are needed. Leave private notes out by default.
- [ ] **Student identity.** Confirm the pilot assumption of one student per verified email per cycle, including how siblings sharing an address are handled.
- [ ] **Generation scope.** Confirm supported exam routes, approved seat comparisons and reference rounds. Start with reviewed MHT-CET PCM cases if the planned pilot scope holds.
- [ ] **Next round.** Decide whether the counsellor starts fresh or explicitly copies a prior publication into a new private draft.
- [ ] **Before real student intake.** Approve the privacy notice, handling of minors, retention period, deletion workflow and who can restore backups.

**DB-02 starting point.** Take AP-23 and underline the things that must still exist after publication. Then ask which can change independently. A student's current answers can change, while the published list must remain fixed. That distinction motivates separate records for the case, working draft and publication.
