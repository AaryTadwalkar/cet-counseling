# 05 · User flows and business workflows
**Maharashtra engineering counselling · v3 · 28 December 2026 · Obsidian**

[Functional requirements](02-functional-requirements-v3.md) · [Quality and tests](03-non-functional-requirements-v3.md) · [Decisions and assumptions](04-constraints-and-assumptions-v3.md)

The student supplies information. The counsellor searches, orders and publishes. The family discusses revisions by phone. These workflows describe the proposed release.

## WF-01 · Visit and sign in
*FR-01 to FR-05*

```mermaid
flowchart TD
    A[Open Home] --> B[Read service details and admission steps]
    B --> C[Open official resources or call counsellor]
    B --> D[Select Login and enter email]
    D --> E[Server generates OTP and sends email]
    E --> N[Enter code]
    N --> F{Code valid and unused?}
    F -->|No| G{Retry available?}
    G -->|Valid challenge| N
    G -->|Request resend within limits| E
    G -->|Limit reached| O[Wait or contact support]
    F -->|Yes| H{Authorised staff identity?}
    H -->|No| I[Create or resume student case]
    I --> J[Student dashboard]
    H -->|Yes| K[Complete staff verification]
    K -->|Verified| L[Student register]
    K -->|Failed| M[Keep access blocked]
```

A first verified login creates a student entry even if the questionnaire is untouched. A returning student resumes the same cycle's case. Wrong codes, expired challenges and delivery failures never grant access. Support can help with delivery but cannot bypass verification.

## WF-02 · Fill Profile and assemble the checklist
*FR-06 to FR-11*

```mermaid
flowchart TD
    A[Student dashboard] --> B[Fill Profile or resume]
    B --> C[Contact details and exam information]
    C --> D[Seat context and document questions]
    D --> E[Branches, colleges, locations and exclusions]
    E --> F[Save answers and recalculate checklist]
    F --> G{Required answers complete?}
    G -->|No| H[Show missing fields to student and counsellor]
    H --> B
    G -->|Yes| I[Show awaiting review or existing publication]
    F --> J[Show common and personal documents]
    J --> K[Student marks readiness]
```

Students can save at any step. A blank percentile remains unknown. Completing the form makes relevant answers available to the counsellor. It never runs generation. A relevant change after drafting flags the case for review and keeps any existing published order intact.

## WF-03 · Keep the timeline accurate
*FR-02 to FR-04, FR-07 and FR-08*

| Event | Public Home | Student dashboard |
|---|---|---|
| Maintainer confirms an official update | Show current stage, affected dates, source and updated time | Show the same verified schedule alongside personal progress |
| CAP Round II ends | Mark CAP Round II completed | Mark the shared round completed. Leave individual submission, allotment and reporting unknown unless separately recorded |
| A student finishes the profile | No change | Show the next personal action and refresh applicable documents |
| Counsellor records a personal milestone | No change | Update only that student's case with the date |
| An official date is corrected | Replace the affected date and identify the revision | Display the correction without changing list order or personal outcomes |

Use the official portal for authoritative actions. If a schedule is unconfirmed, show the pending state and the source link. Do not infer admission or successful reporting from a calendar date.

## WF-04 · Generate a private working list
*FR-10 to FR-13*

```mermaid
flowchart TD
    A[Open student register] --> B[Select student and inspect answers]
    B --> C{Ready to generate?}
    C -->|No| D[Show missing answers or unsupported data]
    D --> E[Call family or resolve source issue]
    E --> B
    C -->|Yes| F[Confirm target round and historical comparison]
    F --> G[Counsellor selects Generate draft]
    G --> H[Match selected branches and comparable cutoffs]
    H --> I[Group observations by current choice code]
    I --> J{Any matching choices?}
    J -->|Yes| K[Order choices and show supporting data]
    J -->|No| L[Explain gaps and offer manual additions]
    K --> M[Private editor]
    L --> M
```

If the student already has a working draft, preview the proposed result first. Cancel preserves the current edits. Explicit replacement saves a new private revision and leaves any publication untouched.

### Worked example for the counsellor

A student at **92 percentile** selects Computer Engineering and Information Technology. The suggested interval is **90 through 94**, including both endpoints. These examples are fictional and assume comparable data for the selected reference round.

| Candidate | Historical percentile | Draft result |
|---|---:|---|
| College A · Computer Engineering | 94.0000000 | Include at the upper boundary |
| College A · Information Technology | 90.0000000 | Include as a separate choice code |
| College B · Computer Engineering | 92.3000000 and 91.8000000 | Include the choice once and keep both observations |
| College C · Information Technology | 89.9999999 | Outside the default interval. Counsellor may add it manually |
| College D · Mechanical Engineering | 92.0000000 | Branch was not selected. Discuss before adding |
| College E · Computer Engineering | Missing | Flag the missing history. Allow manual addition if currently offered |

The first draft contains three distinct choices. The counsellor can open College C in the editor, confirm its current choice code, add it and move it into position. The student's published view has not changed.

## WF-05 · Review, publish and make phone-requested changes
*FR-09 and FR-13 to FR-15*

```mermaid
flowchart TD
    A[Private draft] --> B[Add or remove choices]
    B --> C[Reorder by dragging or using arrows]
    C --> D[Save and preview exact student view]
    D --> E{Correct student, round and valid order?}
    E -->|No| A
    E -->|Yes| F[Counsellor selects Publish]
    F --> G{Save succeeds?}
    G -->|No| H[Keep previous publication or waiting screen]
    H --> D
    G -->|Yes| I[Student sees a read-only published list]
    I --> J{Change requested by phone?}
    J -->|Yes| K[Counsellor starts private revision]
    K --> A
    J -->|No| L[Family follows official CAP instructions]
```

| Counsellor action | What the student can see |
|---|---|
| Generate and save the first draft | Waiting message and phone contact |
| Publish version 1 | Version 1 with exact order, codes and publication time |
| Edit or regenerate privately | Version 1 remains visible |
| Publish fails or a stale edit is rejected | Version 1 remains visible |
| Publish version 2 successfully | Version 2 replaces version 1 for that cycle and round |

Before publishing, recheck that the profile and catalogue have not changed since review. Keep older versions available to the counsellor for recovery. Publishing has no effect on the official CAP portal.

## WF-06 · Prepare data and maintain official links
*FR-03, FR-04 and FR-12*

1. The maintainer records the target catalogue, historical reference year and round, seat context, official URLs and source revisions.
2. Import source files into a separate working area. Check pages, choice codes, non-empty cells, representative values and coverage against the originals.
3. On failure, retain the previous approved data under its original label. Resolve affected cases before enabling a comparison. A three-page test export is never a live dataset.
4. On approval, make the reviewed version available to the editor. Flag affected drafts if a correction arrives. Do not change published lists automatically.
5. Check public links independently of data imports. Update labels, dates and URLs in the shared register and confirm that Home and the dashboard show the same information.
