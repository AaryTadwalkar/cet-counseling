# 03 · Non-functional requirements
**Maharashtra engineering counselling · v3 · 28 December 2026**

These are proposed acceptance criteria for the reduced release. They describe tests to run before launch. No performance or availability result is claimed.

[Functional requirements](02-functional-requirements-v3.md) · [Decisions and assumptions](04-constraints-and-assumptions-v3.md) · [Workflows](05-workflows-v3.md)

## Release-critical controls

| ID | Quality | Acceptance test |
|---|---|---|
| NFR-01 | Role and student isolation | Exercise the API with a visitor, students A and B and the authorised counsellor. A cannot retrieve B's profile, checklist or list by changing a URL or object ID. Both students are denied all draft and list-writing operations, even with a valid session. Student responses and caches contain no private drafts, unpublished edits or counsellor-only notes. |
| NFR-02 | OTP and session security | Generate codes on the server with a cryptographically secure random generator. Bind to email, sign-in purpose and challenge. Store a protected verifier. Apply single use, expiry and limits per address and network source. Verify that a replacement invalidates the old code and concurrent attempts cannot both redeem one code. Do not disclose whether an email has an account. |
| NFR-03 | Privileged access | Provision staff access separately and require a second factor for counsellor access. Students cannot change roles. Enforce authorisation on each request. Use TLS, secure session cookies, CSRF protection where applicable, expiry, sign-out and revocation. Test revoked sessions against a previously accessible case. |
| NFR-04 | Publication integrity | Publish a fixed copy in one transaction. An interrupted publish leaves the last publication intact. A duplicate click produces one version. A stale tab cannot overwrite newer work. A student reading during publication sees either complete version with a consistent order. |
| NFR-05 | Data protection | Restrict access to case data and encrypted backups. Keep SMTP credentials and application secrets outside source control. Exclude codes, tokens, contact details and questionnaire contents from logs. Test deletion, correction and access removal. Never collect CET portal passwords or document scans. |

**Proposed OTP starting values.** Use a six-digit code, five-minute lifetime, at most five verification attempts per challenge and a 60-second resend interval. Cap sends across challenges so resending cannot bypass limits. Test late delivery, a mistyped address, a rejected SMTP request, brute-force throttling and recovery after expiry. A delayed email never authorises a bypass. Review settings after a pilot delivery test. See the [OWASP OTP guidance](https://cheatsheetseries.owasp.org/cheatsheets/Multifactor_Authentication_Cheat_Sheet.html).

## NFR-06 · Source accuracy and coverage

- Reconcile the supported catalogue and every expected source page and table before using a dataset for real cases. Compare non-empty cutoff cells with exported records. Investigate missing tables, ambiguous headings, conflicting values and unexpected layouts. A successful script exit alone does not establish completeness.
- Preserve choice codes as text, including leading zeros and suffixes. Retain exact decimal values, rank, year, round, seat pool, category, stage, source revision and page. Keep missing scores distinct from zero. Reject unsupported comparisons across exams, scores or seat contexts.
- Stage corrections separately. A failed import leaves the last reviewed dataset available with its actual scope and year. Keep an explicitly labelled sample isolated from production. Never substitute a historical code for an unverified current option.

## NFR-07 · Matching and ordering tests

Use reviewed, synthetic cases with independently expected codes. Compare all returned codes and their order against those expectations. Repeat with the same profile and data versions to verify consistent output.

| Case | Expected outcome |
|---|---|
| Percentile 92, selected branch, comparable cutoffs of 89.9999999, 90, 92, 94 and 94.0000001 | Only 90, 92 and 94 qualify by default |
| Percentiles 1 and 99 | Intervals are 0–3 and 97–100 respectively |
| One code matches multiple applicable rows | One draft row retains all matching evidence |
| Same college has two selected branches and an unselected branch | Both qualifying selected codes appear. The unselected branch remains available for manual addition |
| A preferred college and an unlisted college both match | Include both unless an explicit restriction applies |
| Incompatible exam, unresolved seat context or absent history | No automatic match from those observations. Indicate the reason to the counsellor |
| Out-of-range manual addition, removal and reorder | Saved order survives reload. Regeneration requires an explicit decision about existing edits |
| Zero matches or incomplete profile | Explain which condition occurred. No empty publication or automatic change of criteria |

**Practical pilot measure.** Have the counsellor build comparable lists for at least three anonymised past cases using the old process and the editor. Record minutes to first usable draft, missed choices, unwanted inclusions and manual additions. Investigate every unexplained omission before launch. Agree the time-saving target after measuring the baseline.

## NFR-08 · Usability and accessibility

At 360 px width, verify sign-in, profile resume, timeline, checklist, call action and full choice codes without page-wide horizontal scrolling. Label required fields, show errors next to them and preserve valid answers. Use visible keyboard focus and text labels for stage and save status. The counsellor can complete the entire editing flow without dragging. After a move, focus follows the choice and the updated position is announced.

## NFR-09 · Service targets

Test with 50–100 stored students, one counsellor and a full supported catalogue. A proposed 15-minute pilot load test uses 20 simultaneous readers, profile saves and repeated single-counsellor generation. Record the environment, error counts, timeouts and 95th-percentile response times.

| Operation | Proposed target |
|---|---|
| First usable public page on a mid-range phone over simulated 4G | Within 3 seconds |
| Dashboard or published list read | 500 ms at the 95th percentile |
| Profile or draft save | 1 second at the 95th percentile |
| Candidate generation | 5 seconds at the 95th percentile |

Measure actual OTP arrival separately from request latency. Keep existing publications readable during an official-site outage. If the sender fails, show retry and support guidance. A schedule update should appear on the next successful refresh. Show its last verified time in India Standard Time.

## NFR-10 · Operation and recovery

Log case ID, actor ID, action, time, version and outcome for sign-in events, draft changes, publish attempts and source updates. Alert the maintainer on recurring OTP failures, failed publications and import errors. Track broken official links and missed schedule reviews.

Proposed recovery targets are at most 24 hours of lost changes normally, one hour during CAP windows and service restoration within four hours. Verify cost and test an isolated restore before launch. Check student permissions, saved drafts, published order and dataset references after restoration. Confirm service availability commitments only after measuring the deployment.

## NFR-11 · Maintainability and sign-off

Keep PDF parsing, comparison logic, editing and publication independently testable. Configure years, stages, links, rounds and checklist rules without rewriting historic publications. Require regression tests for each corrected parsing edge case. Before accepting real student data, document the privacy notice, appropriate consent process for minors, retention schedule, deletion procedure and incident contact. Record the results and owner for each release check in [04](04-constraints-and-assumptions-v3.md).
