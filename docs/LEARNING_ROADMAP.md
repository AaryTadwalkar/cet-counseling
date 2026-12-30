# Build the CET counselling platform by hand

A working guide for going from your Python extractors to a student reading a list that a counsellor has reviewed and published.

**Start by writing one small program that explains a cutoff.** Then build the matching rules in plain Python. You already have enough data to learn grouping, exact comparisons and testing before you spend time setting up a web framework.

[First three sessions](#your-first-three-sessions) · [Worked exercise](#the-92-percentile-exercise) · [Build checklist](#build-checklist) · [How to ask for help](#how-to-ask-for-help) · [Finish line](#finish-line)

## How to divide the work

Write the first example of each new skill yourself. Once you can explain it, change it and test it, let Codex repeat the pattern. Keep decisions that affect a student's list in your hands and get the counselling rules confirmed by the counsellor.

| Area | Handcode yourself | Ask Codex to help with | Why spend your time here? |
|---|---|---|---|
| PDF extraction | Trace one MH cell and one AI row. Add one regression test. | Investigate layout outliers, batch runs and independent reconciliation. | You learn how to trust a source without rebuilding two working readers. |
| Python and data | Write the two input adapters, define field types and preserve source references. | Generate extra malformed examples after you define valid input. | A wrong conversion can quietly change every later result. |
| Matching | Write the eligibility checks, interval, grouping, ordering and reasons for exclusion. Write the expected answers first. | Review for counterexamples, challenge your assumptions and profile slow paths. | This is the central engineering problem of the project. |
| Database | Draw relationships, choose keys and constraints, write a join and one transaction. | Review the model, generate repetitive migrations and create disposable test data. | You learn what the database must guarantee when two requests overlap. |
| Web application | Build your first complete form, request handler, validation, save, reload and error state. | Repeat established form patterns, style components and add browser tests. | You see how data moves through the whole application. |
| Identity and permissions | Write the access rules, integrate the framework checks and test who can see each record. | Pair on OTP integration, session configuration, staff verification and failure tests. | You must understand the boundaries even when a library enforces them. |
| Drafts and publication | Implement editing, stale checks, versioning and the conditions for publishing. | Review transaction boundaries, simulate simultaneous updates and interrupted saves. | This protects a student's last approved order. |
| Deployment and maintenance | Run a deployment and a restore yourself. Explain the configuration and recovery steps. | Prepare build scripts, CI, deployment templates, monitoring and load-test scripts. | Understanding a recovery is worth more than typing every configuration file. |

### What to reuse instead of writing from scratch

- **Use maintained libraries** for PDF decoding, exact decimal arithmetic, database drivers, web sessions, cryptographic primitives, email delivery and accessible drag-and-drop. Learn their inputs, outputs and failure modes. Implement move-up and move-down yourself before adding drag support.
- **Use generation for repetition** such as migration boilerplate, fixture factories, repeated markup and test permutations. Read the generated changes and run a failure case before keeping them.
- **Keep human judgement in the loop.** A counsellor decides which exam routes, seat contexts and historical mappings are valid. The owner approves access and privacy arrangements. Codex can organise the evidence and unanswered questions.

## Your first three sessions

The session lengths are suggestions. Stop early if you can demonstrate the exit check. If you already know a topic, do the check first and skip the practice.

### Session 1 · Explain one real export · 45–60 minutes

**Deliverable:** a small read-only script of your own, suggested path `scripts/inspect_cutoffs.py`. Use the current Python environment. Leave the original PDFs and JSON untouched.

1. Read [the MH extractor](../experiments/pdf_extraction.py) from `process_page` to `context`. Follow one rank and percentile through [the shared reader](../experiments/cutoff_common.py). Sketch which values come from the filename, heading, column and cell.
2. Load [the 2026 Round IV MH export](../data/extracted/2026ENGG_CAP4_MH_CutOff.json). Use `json.load` with `parse_float=Decimal`. Keep the choice code as a string.
3. Count observations, distinct `course_id` values and distinct physical pages. Group all observations for one code and print the category, stage, rank, percentile and source page.
4. Count rows whose numeric percentile lies in the closed interval 90–94. For this exercise only, ignore category and student eligibility. Call the result a row count.
5. Predict what happens if you use a dictionary with one value per choice code. Try it on a copy and explain which evidence disappears.

<details>
<summary>Check your result after your first attempt</summary>

| Check | Expected result |
|---|---:|
| Observations | 14,764 |
| Distinct choice codes | 2,241 |
| Distinct physical pages | 1,275 |
| Rows from 90 through 94 inclusive, before any other filter | 994 |

The first record is Civil Engineering, choice `0100219110`, stage `I`, category `GOPENS`, rank 32,404, percentile 92.3369677, page 1. The same choice also has a `GVJS` observation of 90.4512103. A single-value dictionary loses evidence. The 994 rows tell you nothing yet about how many choices belong on one student's list.

</details>

**Exit check.** Explain why a choice, an observation and a student's ordered list entry need different identities. If you can do that, move on.

### Session 2 · Give both layouts a common shape · 60–90 minutes

**Deliverable:** two small conversion functions and tests. Use a handful of rows before processing a whole file. Decide the names and types yourself.

| Concept | MH JSON | All India JSON |
|---|---|---|
| Choice and college | `course_id`, `college_id` | `choice_code`, `institute_code` |
| Merit | `rank`, `percentile` | `merit_number`, `merit_score`, `merit_exam` |
| Seat evidence | `seat_allocation`, `category`, `stage`, `home_university` | `allotment_type`, `seat_type` |
| Provenance | `year`, `round`, `seat_pool`, `source_file`, `page_number` | Same fields plus `serial_no` |

Keep the score's meaning and any unavailable information explicit. An AI score does not automatically become an MH percentile. The MH export does not supply an exam field. Preserve source-specific evidence and flags when you convert a row.

Write these tests yourself before asking for more cases.

- [ ] A choice such as `0303337293LK` survives a round trip with its leading zero and both suffix letters.
- [ ] Serial 448 on page 32 of [2025 Round II AI](../data/extracted/2025ENGG_CAP2_AI_CutOff.json) retains two missing merit values. A separate synthetic score of zero remains zero.
- [ ] A source row can be traced after grouping. Match [review.csv](../tests/review.csv) by source filename and **one-based original array position** before sorting. The JSON array index for row 448 is 447.
- [ ] A flagged observation remains available for review and cannot enter automatic matching while unresolved.

**Exit check.** Explain why the same rank or the same course name cannot safely join these datasets. Show a test that fails when you remove the exam or seat distinction.

### Session 3 · Make the first draft on paper, then in Python · 60–90 minutes

**Deliverable:** a deterministic function that takes a synthetic profile, target catalogue, historical evidence and explicit comparison rules. Return ordered choices with supporting observations and reasons for skipped choices. Keep file reads, SQL and screens outside this function.

Start with the exercise below. Write the expected order by hand. Build one rule at a time and deliberately break a boundary comparison to see your test fail.

## The 92-percentile exercise

These codes and examples are fictional. The mock catalogue contains every option below. Assume one selected historical year and round, and comparable evidence unless marked otherwise. The student has percentile **92**, prefers **Computer Engineering** before **IT**, prefers **College B** over A and chooses **branch first**. College D is explicitly excluded.

| Code | College | Branch | Historical evidence |
|---|---|---|---|
| `00101` | A | Computer Engineering | 94.0000000 |
| `00102` | A | IT | 90.0000000 |
| `00201` | B | Computer Engineering | 92.3000000 and 91.8000000 in two applicable contexts |
| `00201K` | B | Computer Engineering variant | 94.0000001 |
| `00301` | C | IT | 89.9999999 |
| `00401` | D | Computer Engineering | 92.0000000 |
| `00501` | E | IT | No history |
| `00601` | F | IT | 92.0000000 from an incompatible exam |
| `00701` | G | Mechanical Engineering | 92.0000000 |

<details>
<summary>Reveal the expected draft and follow-up challenges</summary>

**Expected order** is `00201`, `00101`, `00102`. Three choices retain four observations. The first two choices share a branch so the preferred college wins. The endpoints qualify. Rounding before comparison would incorrectly add two more choices.

Give separate explanations for outside range, hard exclusion, missing history, incompatible exam and unselected branch. Keep `00201K` independently available for manual addition.

Now change one input per test.

1. Remove the preference for B and use choice code as the final tie-breaker. The two Computer Engineering choices reverse.
2. Remove the history for B. A's two choices remain. A preference cannot eliminate other colleges.
3. Try percentiles 1 and 99. The respective intervals are 0–3 and 97–100.
4. Shuffle the input rows. The result and supporting evidence should remain equivalent.
5. Make the seat context unresolved. Generation should explain the blocker. A valid search with no matches should give a different result.

</details>

**Exit check.** Walk someone through the result without opening the code. If you can explain each inclusion and exclusion, you are ready to persist it.

## Build checklist

The repository currently contains Python extraction and audit tools. The application stack is open. For a solo build, my suggested starting point is **Python, Django with server-rendered templates, and PostgreSQL**. That keeps your matching work reusable and gives you one application in which to learn requests, forms, SQL and transactions. Choose another stack if learning that stack is a primary goal. The exercises and acceptance checks still apply.

### 1. Establish a reviewed data import · WF-06, NFR-06

- [ ] Draw a current catalogue choice, a historical observation, a mapping between them and a dataset version. Show how one choice can have many observations. Model a current option with no history.
- [ ] Import one file into a disposable database. Write a join that returns every current choice, including those with no evidence. Run the same import twice and prove that rows do not multiply.
- [ ] Expand to all 16 exports. Check the file hashes and counts in [validation.json](../tests/validation.json). Keep the 497 review flags attached to the correct source revision. A failed or incomplete import must leave the previous reviewed version usable.

**Ask Codex** to review your keys, suggest indexes from measured queries and automate reconciliation. **Done when** you can explain why a missing mapping, a blank score and an out-of-range result take different paths.

**Real-data dependency.** The audit covers 217,721 historical observations. Current options, variant mappings and comparable seat rules still need review. Use a synthetic catalogue to keep building while those decisions are open. The proposed first cohort is Maharashtra engineering through MHT-CET PCM. Confirm it with the counsellor before real use.

### 2. Build one private case end to end · FR-05, FR-06, FR-10–12

- [ ] Sketch the actions available to a visitor, student A, student B and the counsellor. Write down the expected result of each request before building screens.
- [ ] With fictional users and framework authentication in local tests, build one save-and-resume form. Start with exam, percentile and branch. Follow the request from form to validation to database and back.
- [ ] Open that case as the counsellor. Show the missing inputs, then complete the test profile and run your matching function. Show the exact reference year, round and evidence for one choice.

**Ask Codex** for project setup and a review of your access checks. **Done when** a student can save partial work, a counsellor can generate privately and another student cannot read the case. Completing a profile never generates a list.

### 3. Make the draft safe to edit and publish · FR-09, FR-13–15

- [ ] Handcode add, remove, move up, move down and renumber. Search the target catalogue by code, college or branch. Allow a valid manual addition outside the interval and require confirmation for a hard restriction.
- [ ] Preserve edits on reload. Preview regeneration and let the counsellor cancel. Record the data and profile versions used for the draft.
- [ ] Publish a fixed copy in one database transaction. Reject empty, duplicate, invalid, stale or unresolved lists. Save the actor, timestamp, cycle, round and version.

**Ask Codex** to simulate two tabs, repeated clicks and a failed write. **Done when** this sequence passes in an integration test.

| Counsellor action | Student sees |
|---|---|
| Save the first private draft | Waiting message and phone contact |
| Publish version 1 | Exact version 1 order |
| Change a private draft or receive a revised profile | Version 1. The counsellor sees any review warning. |
| Attempt a stale or interrupted publication | Complete version 1 |
| Review and publish version 2, then retry the same request | One version 2 with the reviewed order |

### 4. Complete the six screens and login · FR-01–11, NFR-01–05, NFR-08

- [ ] Build Home, email login, student dashboard, Fill Profile, student register and the counsellor case editor. Reuse your first form pattern. Separate profile completion from readiness to generate.
- [ ] Use one maintained timeline and resource register on Home and the dashboard. Keep personal outcomes separate. Add conditional checklist items and preserve existing answers that still apply.
- [ ] Pair on application-issued email OTP, delivery failures, sign-out, separately provisioned staff access and staff second-factor verification. Use the project's [security acceptance tests](../data/Design/03-non-functional-requirements-v3.md). Gmail SMTP is a proposed sender.
- [ ] Verify student A cannot read B's records or any private draft through a direct request. Test expired and replaced codes, retries, revocation and failed delivery. A failed sign-in must create no case.
- [ ] Test the profile and published codes at 360 px. Complete the editor using only the keyboard.

**Ask Codex** to extend repeated fields, draft browser tests and review private responses. **Done when** you can demonstrate every screen under its intended role and show a denied request for each private boundary.

### 5. Rehearse the pilot · NFR-07–11

- [ ] Compare the editor with the counsellor's manual process on at least three anonymised past cases. Record time, missed choices, unwanted inclusions and manual changes. Investigate unexplained omissions.
- [ ] With synthetic data, run the proposed load test and an isolated backup restore. Verify saved drafts, published order, data versions and access after restoration.
- [ ] Complete the [owner, counsellor, developer and operator checks](../data/Design/04-constraints-and-assumptions-v3.md) before real cases. Include the contact and support path, privacy and consent decisions, retention, source updates, official links and recovery.

**Ask Codex** to automate the load test and summarise failures. **Done when** the team can reproduce the checks and the responsible people have approved the actual supported scope.

## How to ask for help

Use the smallest request that gets you moving. A useful default is 20–30 minutes of focused debugging. If you are learning something, keep going. If you are repeating the same failed attempt, change tactics.

| Situation | Prompt you can paste |
|---|---|
| Starting a feature | “Read the relevant requirement. Ask me to propose inputs, outputs and three failure cases. Give no implementation yet.” |
| Stuck on logic | “Here is my smallest failing example, expected result and actual result. Give me one hint and a question. Leave my files untouched.” |
| First attempt works | “Review this against FR-12. Find a counterexample and explain the consequence. Let me write the fix.” |
| Repetitive work | “I built and tested one field end to end. Follow that pattern for the remaining fields. Keep my validation rules unchanged and show the diff.” |
| Risky change | “Review my publication transaction for stale writes, double clicks and partial saves. Add failing tests only. Explain what each test proves.” |
| Checking understanding | “Quiz me on why this implementation works. Change one requirement and ask me to predict which tests will fail.” |

For each session, leave four lines in your own notes.

> **Built** — the smallest feature that now works.  
> **Learned** — one decision I can explain without looking.  
> **Verified** — the test I ran and the failure it catches.  
> **Next** — the next small change I can make independently.

## Finish line

**Learning milestone:** demonstrate the fictional 92-percentile case from profile save through publication and private revision. Explain the SQL, permission checks, matching rules and transaction. Change one rule, predict the effect and update the test yourself.

**Pilot milestone:** complete the reviewed-data, privacy, access, recovery and counsellor checks above. Keep prediction, public cutoff search, student list editing, uploads, payments and official CAP submission outside this release.

Use the [functional requirements](../data/Design/02-functional-requirements-v3.md) for product behaviour, [workflows](../data/Design/05-workflows-v3.md) for screen transitions and the [audit guide](../tests/README.md) for data details. This roadmap suggests a learning order. The project requirements remain authoritative.
