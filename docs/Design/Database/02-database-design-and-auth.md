---
title: "DB-02 · CET database schema and implementation guide"
tags: [cet-counselling, postgresql, database-design, fastapi]
status: review
---
# DB-02 · CET database schema and implementation guide

[[01-database-requirements|DB-01 · Requirements and access patterns]]

**Start with the first three tables.** Build a saved student profile that a counsellor can reopen after a restart. The remaining sections are a design to review as each feature comes up. This is a PostgreSQL data dictionary, not an applied migration.

## Why a case and a result are different

Imagine Meera verifies her email in 2027. She has a phone number and a preferred city but no result yet. Your father needs to find her in his register today. Next week she adds CET and JEE results. Next year she returns with a new score.

| Moment | Accounts | Cases | Results | What changed |
|---|---:|---:|---:|---|
| First login for the 2027 cycle | 1 | 1 | 0 | A case exists even with an empty questionnaire. |
| CET result arrives | 1 | 1 | 1 | Insert a result for the existing case. |
| JEE result arrives | 1 | 1 | 2 | Keep CET unchanged. |
| CAP rounds 1 and 2 | 1 | 1 | 2 | Two round-specific lists can reference the same case. |
| She returns for 2028 | 1 | 2 | 2 | Create a new case. Both results still belong to 2027. |

**Account** answers “Who logged in?” **Case** answers “Which year's counselling work are we doing?” **Result** answers “Which score and rank are we considering?” A case is the yearly student profile. If the word case feels unfamiliar, rename the table to `student_admissions` consistently. Do not create both.

| users.id (shortened) | student_cases.id | Year | exam_results.id | Exam | Score | Rank |
|---|---:|---:|---:|---|---:|---:|
| U1 | 41 | 2027 | 71 | MHT_CET_PCM | 92.0000000 | unknown |
| U1 | 41 | 2027 | 72 | JEE_MAIN | 86.2500000 | 18200 |
| U1 | 42 | 2028 | — | — | — | — |

This is a joined view of fictional data. The final line is what a LEFT JOIN returns for a case with no result. Do not insert a placeholder exam row. A single-exam, single-year form could store one score on the profile. Separate rows here let a second exam coexist and keep historical lists attached to the correct cycle. Supporting storage for an exam does not approve it for automatic matching.

## How to read the schema

- Each numbered section has a horizontal schema like your Obsidian draft, then a field dictionary. Read the first row as column names and the second as types and key markers. Wide tables scroll horizontally.
- PK = primary key. FK = foreign key. UQ = unique. Optional means SQL NULL is allowed. Multiple PK markers in one table form **one composite key**. All unqualified references point into the private `app` schema.
- Surrogate bigint IDs are generated identities. Timestamps use timestamptz. The service updates updated_at on writes. Use a transaction for a multi-row change. Prevent accidental deletion of referenced history with restrictive FKs. Explicitly plan retention and account deletion before collecting real profiles.
- A checking rule involving other rows, the active actor or a workflow needs service logic or a database trigger. A plain single-row CHECK cannot enforce it. Proposed indexes are candidates to test with real queries. PK and UQ already create indexes.
- Proposed scope is one engineering admission cycle per starting year. Years and rounds are data. Avoid separate CAP1, CAP2 or yearly tables. Supabase owns auth.users and auth.sessions. Do not recreate either. Its UUID is the account link when using the same database.

## Table directory
- **Accounts and intake** — [[#1 · users|users]], [[#2 · student_cases|student_cases]], [[#3 · exam_results|exam_results]], [[#4 · student_preferences|student_preferences]]
- **Catalogue and selections** — [[#5 · cities|cities]], [[#6 · preferred_cities|preferred_cities]], [[#7 · colleges|colleges]], [[#8 · preferred_colleges|preferred_colleges]], [[#9 · branches|branches]], [[#10 · preferred_branches|preferred_branches]], [[#11 · course_offerings|course_offerings]]
- **Historical evidence** — [[#12 · source_reports|source_reports]], [[#13 · historical_cutoffs|historical_cutoffs]]
- **Drafts, publications and matching** — [[#14 · preference_lists|preference_lists]], [[#15 · list_versions|list_versions]], [[#16 · list_items|list_items]], [[#17 · item_evidence|item_evidence]], [[#18 · offering_mappings|offering_mappings]]
- **Checklist, schedule and audit** — [[#19 · document_rules|document_rules]], [[#20 · document_readiness|document_readiness]], [[#21 · official_resources|official_resources]], [[#22 · admission_stages|admission_stages]], [[#23 · student_milestones|student_milestones]], [[#24 · audit_events|audit_events]]


## Relationship map

Read `||` as exactly one, `o|` as zero or one, and `o{` as zero or many. Repeated names in different diagrams refer to the same table. The diagrams are generated from the foreign keys below. For example, a case has zero or one preference summary because case_id is unique there.

### Accounts and intake

```mermaid
erDiagram
    auth_users ||--o{ auth_sessions : starts
    auth_users ||--o| users : id
    users ||--o{ student_cases : user_id
    student_cases ||--o{ exam_results : case_id
    student_cases ||--o| student_preferences : case_id
```

### Catalogue and selections

```mermaid
erDiagram
    student_preferences ||--o{ preferred_cities : preference_id
    cities ||--o{ preferred_cities : city_id
    cities |o--o{ colleges : city_id
    student_preferences ||--o{ preferred_colleges : preference_id
    colleges ||--o{ preferred_colleges : college_id
    student_preferences ||--o{ preferred_branches : preference_id
    branches ||--o{ preferred_branches : branch_id
    colleges ||--o{ course_offerings : college_id
    branches ||--o{ course_offerings : branch_id
    cities |o--o{ course_offerings : campus_city_id
```

### Historical evidence

```mermaid
erDiagram
    source_reports ||--o{ historical_cutoffs : report_id
    course_offerings ||--o{ historical_cutoffs : offering_id
```

### Drafts, publications and matching

```mermaid
erDiagram
    student_cases ||--o{ preference_lists : case_id
    preference_lists ||--o{ list_versions : list_id
    users ||--o{ list_versions : author_id
    source_reports |o--o{ list_versions : reference_report_id
    exam_results |o--o{ list_versions : result_id
    users |o--o{ list_versions : published_by
    list_versions ||--o{ list_items : version_id
    course_offerings ||--o{ list_items : offering_id
    users |o--o{ list_items : override_by
    list_items ||--o{ item_evidence : item_id
    historical_cutoffs ||--o{ item_evidence : cutoff_id
    course_offerings ||--o{ offering_mappings : historical_id
    course_offerings ||--o{ offering_mappings : target_id
    users |o--o{ offering_mappings : reviewed_by
```

### Checklist, schedule and audit

```mermaid
erDiagram
    student_cases ||--o{ document_readiness : case_id
    document_rules ||--o{ document_readiness : rule_id
    users ||--o{ official_resources : maintainer_id
    official_resources |o--o{ admission_stages : resource_id
    student_cases ||--o{ student_milestones : case_id
    admission_stages ||--o{ student_milestones : stage_id
    users ||--o{ student_milestones : recorded_by
    users |o--o{ audit_events : actor_id
    student_cases |o--o{ audit_events : case_id
```



## A · Accounts and student intake

### 1 · users

**One row.** One application account for an authenticated student or staff member.

**Why separate it?** Keep sign-in credentials, verified email and sessions with Supabase. Store the role once. Never copy it to every case.

| id | name | phone | role | active | created_at |
| --- | --- | --- | --- | --- | --- |
| uuid PK FK | text  | text  | text  | boolean  | timestamptz  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `id` | uuid | No | — | PK FK → auth.users.id | Shared PK with the verified Supabase account |
| `name` | text | Yes | — | — | Full name, may be absent on first login |
| `phone` | text | Yes | — | — | Counselling contact, preserve country prefix |
| `role` | text | No | STUDENT | — | STUDENT or ADMIN |
| `active` | boolean | No | true | — | Check on protected requests |
| `created_at` | timestamptz | No | now() | — | Account provision time |

**Rules and queries.** Only trusted provisioning can grant ADMIN. Both staff operators get distinct identities. Keep verified email authoritative in Auth. For the staff register, use a restricted backend lookup for the email and last login, including accounts with no name.

### 2 · student_cases

**One row.** One student's counselling profile in one academic cycle, across all target CAP rounds.

**Why separate it?** Cycle-specific answers change independently of the user's identity. Reusing one case across rounds avoids copying the profile into each draft.

| id | user_id | admission_year | home_location | category | candidature_type | home_university | seat_claims | profile_revision | updated_at |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bigint PK | uuid FK | smallint  | text  | text  | text  | text  | jsonb  | integer  | timestamptz  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `id` | bigint | No | identity | PK | Generated row identifier |
| `user_id` | uuid | No | — | FK → users.id | Owner of the case |
| `admission_year` | smallint | No | — | — | Starting year, e.g. 2027 |
| `home_location` | text | Yes | — | — | Home city or district as supplied, distinct from desired locations |
| `category` | text | Yes | — | — | Reported category, allow unresolved answers |
| `candidature_type` | text | Yes | — | — | Route context used to assess eligibility |
| `home_university` | text | Yes | — | — | Student's declared university context |
| `seat_claims` | jsonb | No | {} | — | Conditional questionnaire answers by claim code, including unsure |
| `profile_revision` | integer | No | 1 | — | Positive revision used to detect stale drafts |
| `updated_at` | timestamptz | No | now() | — | Last case change |

**Rules and queries.** UQ(user_id, admission_year). Only student accounts own cases. Create or resume after verified login for a known cycle. Bump profile_revision for material result, preference or case changes in the same transaction. Derive completeness from answers. Index admission_year for the register if useful.

### 3 · exam_results

**One row.** One result entry for a case, exam and declared merit context.

**Why separate it?** A student can have CET and JEE scores without adding exam-specific columns or duplicating the profile. A rank belongs to its merit context.

| id | case_id | exam_type | score | score_type | merit_rank | merit_list_type | updated_at |
| --- | --- | --- | --- | --- | --- | --- | --- |
| bigint PK | bigint FK | text  | numeric(12,7)  | text  | integer  | text  | timestamptz  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `id` | bigint | No | identity | PK | Generated row identifier |
| `case_id` | bigint | No | — | FK → student_cases.id | Which cycle owns this result |
| `exam_type` | text | No | — | — | E.g. MHT_CET_PCM or JEE_MAIN |
| `score` | numeric(12,7) | Yes | — | — | Exact reported number, never default to zero |
| `score_type` | text | No | — | — | PERCENTILE or MARKS, keep scales distinct |
| `merit_rank` | integer | Yes | — | — | Positive when known |
| `merit_list_type` | text | Yes | — | — | Exact list or route when known |
| `updated_at` | timestamptz | No | now() | — | Last correction |

**Rules and queries.** Index case_id. A known rank must be positive. Require its list type before comparing ranks. Percentiles range from 0 to 100. A result can be incomplete during intake. If a single result has several independent ranks, separate those ranks into child rows in a later migration. Never assume a rank is globally unique.

### 4 · student_preferences

**One row.** One saved set of questionnaire preferences per case.

**Why separate it?** The student's input may change while a publication stays fixed. The preference summary stores the ordering rules once. Related tables hold selections.

| id | case_id | priority_mode | city_mode | any_branch | relocation_notes | call_note |
| --- | --- | --- | --- | --- | --- | --- |
| bigint PK | bigint FK UQ | text  | text  | boolean  | text  | text  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `id` | bigint | No | identity | PK | Generated row identifier |
| `case_id` | bigint | No | — | FK UQ → student_cases.id | One summary per case |
| `priority_mode` | text | Yes | — | — | BRANCH_FIRST or COLLEGE_FIRST |
| `city_mode` | text | Yes | — | — | ANY, PREFER or ONLY |
| `any_branch` | boolean | Yes | — | — | Explicit willingness to consider any branch |
| `relocation_notes` | text | Yes | — | — | Additional constraints for discussion, not automatic rules |
| `call_note` | text | Yes | — | — | Student's optional discussion note |

**Rules and queries.** UQ(case_id). Check contradictions before generation. When any_branch is true no selected branches are needed. When false require at least one. NULL means unanswered. Clarify the priority of location with the counsellor.

## B · Catalogue and selections

### 5 · cities

**One row.** One reviewed geographic location.

**Why separate it?** Many students and institutes can refer to Pune. Correcting a location label once keeps the register and catalogue aligned.

| id | name | district | state |
| --- | --- | --- | --- |
| bigint PK | text  | text  | text  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `id` | bigint | No | identity | PK | Generated row identifier |
| `name` | text | No | — | — | Canonical city name |
| `district` | text | No | — | — | Administrative district |
| `state` | text | No | — | — | State name |

**Rules and queries.** UQ(state, district, name) after standardizing spelling. Agree whether Pune and Pimpri-Chinchwad should be grouped for search. Keep canonical locations distinct.

### 6 · preferred_cities

**One row.** One city selected in one preference summary.

**Why separate it?** The position belongs to the student's selection. Pune can be first for one person and third for another.

| preference_id | city_id | position |
| --- | --- | --- |
| bigint PK FK | bigint PK FK | integer  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `preference_id` | bigint | No | — | PK FK → student_preferences.id | Parent summary |
| `city_id` | bigint | No | — | PK FK → cities.id | Selected location |
| `position` | integer | No | — | — | Order starting at 1 |

**Rules and queries.** UQ(preference_id, position). Position must be positive. ONLY requires at least one location before generation. PREFER affects ordering. With ANY, remove active city selections.

### 7 · colleges

**One row.** One institutional identity in our supported directory.

**Why separate it?** Share the institute across branches and years. Store the foreign key for location instead of repeating city names in each offering.

| id | institute_code | official_name | city_id |
| --- | --- | --- | --- |
| bigint PK | text  | text  | bigint FK |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `id` | bigint | No | identity | PK | Generated row identifier |
| `institute_code` | text | No | — | — | Preserve leading zeros |
| `official_name` | text | No | — | — | Current reviewed name |
| `city_id` | bigint | Yes | — | FK → cities.id | Default campus city when verified |

**Rules and queries.** Verify institute code stability before imposing global uniqueness. Index institute_code. Require a verified campus city for a hard city match. If an institute has multiple campuses use an offering-level location override.

### 8 · preferred_colleges

**One row.** One ranked college or firm exclusion for one case's preferences.

**Why separate it?** The composite key prevents the same college being both preferred and excluded. No comma-separated college names on the profile.

| preference_id | college_id | selection_kind | position |
| --- | --- | --- | --- |
| bigint PK FK | bigint PK FK | text  | integer  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `preference_id` | bigint | No | — | PK FK → student_preferences.id | Parent summary |
| `college_id` | bigint | No | — | PK FK → colleges.id | Selected institute |
| `selection_kind` | text | No | — | — | PREFER or EXCLUDE |
| `position` | integer | Yes | — | — | Positive preference order when applicable |

**Rules and queries.** UQ(preference_id, position) for ranked entries. Require a positive position for PREFER and NULL for EXCLUDE. An exclusion removes automatic matches. A manual override requires confirmation.

### 9 · branches

**One row.** One reviewed academic programme identity.

**Why separate it?** Multiple colleges may teach the same programme. A branch has no universal college, choice code or cutoff.

| id | canonical_name | short_label |
| --- | --- | --- |
| bigint PK | text  | text  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `id` | bigint | No | identity | PK | Generated row identifier |
| `canonical_name` | text | No | — | — | Programme name for search and grouping |
| `short_label` | text | Yes | — | — | Display abbreviation, never a unique identifier |

**Rules and queries.** Keep the exact source labels in the versioned input. Review aliases before linking them. Similar titles alone cannot establish equivalence.

### 10 · preferred_branches

**One row.** One ordered branch selection within one student's preference summary.

**Why separate it?** The many-to-many link stores priority without copying programme names or adding branch_1, branch_2 columns.

| preference_id | branch_id | position |
| --- | --- | --- |
| bigint PK FK | bigint PK FK | integer  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `preference_id` | bigint | No | — | PK FK → student_preferences.id | Parent summary |
| `branch_id` | bigint | No | — | PK FK → branches.id | Selected programme |
| `position` | integer | No | — | — | Order starting at 1 |

**Rules and queries.** UQ(preference_id, position). Require a positive position. Save reorders atomically and check the any_branch answer.

### 11 · course_offerings

**One row.** One institute, programme and official choice variant in a specific year's catalogue revision.

**Why separate it?** College and programme names belong in their own tables. This relationship holds what changes by year, campus or variant.

| id | college_id | branch_id | campus_city_id | academic_year | catalogue_revision | choice_code | variant | catalogue_status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bigint PK | bigint FK | bigint FK | bigint FK | smallint  | text  | text  | text  | text  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `id` | bigint | No | identity | PK | Generated row identifier |
| `college_id` | bigint | No | — | FK → colleges.id | Offering institution |
| `branch_id` | bigint | No | — | FK → branches.id | Reviewed programme |
| `campus_city_id` | bigint | Yes | — | FK → cities.id | Override for a different campus |
| `academic_year` | smallint | No | — | — | Catalogue start year |
| `catalogue_revision` | text | No | — | — | Version identifier for the reviewed catalogue |
| `choice_code` | text | No | — | — | Exact official string, including suffixes |
| `variant` | text | Yes | — | — | Official variant when verified |
| `catalogue_status` | text | No | — | — | HISTORICAL, CURRENT_APPROVED or INACTIVE |

**Rules and queries.** UQ(academic_year, catalogue_revision, choice_code) within this engineering catalogue. Check the institute and year against the source. A historical entry alone cannot establish current availability. Search by college_id and academic_year for the manual editor.

## C · Historical evidence

### 12 · source_reports

**One row.** One revision of a historical PDF report in a dataset release.

**Why separate it?** The year, pooled seat context, round and hash apply to many observations. Store them once per report.

| id | dataset_revision | schema_version | academic_year | cap_round | seat_pool | source_file | pdf_hash | json_hash | approval_status | imported_at |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bigint PK | text  | integer  | smallint  | smallint  | text  | text  | text  | text  | text  | timestamptz  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `id` | bigint | No | identity | PK | Generated row identifier |
| `dataset_revision` | text | No | — | — | Immutable release ID, such as manifest digest |
| `schema_version` | integer | No | — | — | JSON contract version, currently 2 |
| `academic_year` | smallint | No | — | — | Historical start year |
| `cap_round` | smallint | No | — | — | Published reference round |
| `seat_pool` | text | No | — | — | MH or AI |
| `source_file` | text | No | — | — | Original PDF filename |
| `pdf_hash` | text | No | — | — | SHA-256 digest of original bytes |
| `json_hash` | text | No | — | — | SHA-256 digest of input report |
| `approval_status` | text | No | — | — | STAGED, APPROVED or RETIRED |
| `imported_at` | timestamptz | No | now() | — | Ingestion timestamp |

**Rules and queries.** UQ(dataset_revision, academic_year, cap_round, seat_pool) assuming one report per combination in a release. Require positive rounds. Preserve previous revisions. Activate a reviewed release only after reconciliation.

### 13 · historical_cutoffs

**One row.** One observed cutoff at one original source position.

**Why separate it?** A choice can have many categories, stages and scores. Keeping each source observation avoids overwriting evidence and eliminates per-round tables.

| id | report_id | offering_id | source_row | page_number | serial_no | rank | score | category | stage | seat_allocation | merit_exam | allotment_type | seat_type | quality_status | quality_flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bigint PK | bigint FK | bigint FK | integer  | integer  | integer  | integer  | numeric(10,7)  | text  | text  | text  | text  | text  | text  | text  | text[]  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `id` | bigint | No | identity | PK | Generated row identifier |
| `report_id` | bigint | No | — | FK → source_reports.id | Report revision |
| `offering_id` | bigint | No | — | FK → course_offerings.id | Corresponding historical offering |
| `source_row` | integer | No | — | — | Positive audit array position |
| `page_number` | integer | No | — | — | Positive physical PDF page |
| `serial_no` | integer | Yes | — | — | AI printed serial when present |
| `rank` | integer | Yes | — | — | Original merit rank, including missing values on held rows |
| `score` | numeric(10,7) | Yes | — | — | Exact printed decimal, 0 through 100 for these v2 files |
| `category` | text | Yes | — | — | MH category code such as GOPENS |
| `stage` | text | Yes | — | — | MH allocation stage, independent of CAP round |
| `seat_allocation` | text | Yes | — | — | MH published allocation context |
| `merit_exam` | text | Yes | — | — | AI examination label exactly as printed |
| `allotment_type` | text | Yes | — | — | AI allotment context such as MH to AI |
| `seat_type` | text | Yes | — | — | AI seat code |
| `quality_status` | text | No | — | — | VALID, WARNING or HELD |
| `quality_flags` | text[] | No | {} | — | Distinct reason codes, empty for unflagged rows |

**Rules and queries.** UQ(report_id, source_row). Check report and offering years match. Validate pool-specific fields during import. A present rank is positive. Require exact numeric merit for ordinary use. Flagged rows require reasons. Test indexes (report_id, offering_id) and (report_id, score) against actual match queries.

## D · Drafts, publications and matching

### 14 · preference_lists

**One row.** One working list identity for a student case and target round.

**Why separate it?** The case provides the student and admission cycle. Multiple versions share that same owner and target round.

| id | case_id | target_round | created_at |
| --- | --- | --- | --- |
| bigint PK | bigint FK | smallint  | timestamptz  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `id` | bigint | No | identity | PK | Generated row identifier |
| `case_id` | bigint | No | — | FK → student_cases.id | List owner and cycle |
| `target_round` | smallint | No | — | — | CAP round the family is preparing for |
| `created_at` | timestamptz | No | now() | — | First creation |

**Rules and queries.** UQ(case_id, target_round). A target round is positive. It may differ from the historical round selected for comparison.

### 15 · list_versions

**One row.** One private draft or one immutable publication for a list.

**Why separate it?** A separate version prevents autosave from changing the student's published list. Revision numbers handle editing while publication numbers identify released copies.

| id | list_id | author_id | state | edit_revision | profile_revision | catalogue_revision | reference_report_id | result_id | generation_context | saved_at | publication_no | published_by | published_at | publish_request_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bigint PK | bigint FK | uuid FK | text  | integer  | integer  | text  | bigint FK | bigint FK | jsonb  | timestamptz  | integer  | uuid FK | timestamptz  | uuid UQ |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `id` | bigint | No | identity | PK | Generated row identifier |
| `list_id` | bigint | No | — | FK → preference_lists.id | Target list |
| `author_id` | uuid | No | — | FK → users.id | Staff creator |
| `state` | text | No | — | — | DRAFT, PUBLISHED or ARCHIVED_DRAFT |
| `edit_revision` | integer | No | 1 | — | Increment after successful edits |
| `profile_revision` | integer | No | — | — | Case revision reviewed |
| `catalogue_revision` | text | No | — | — | Reviewed target catalogue version |
| `reference_report_id` | bigint | Yes | — | FK → source_reports.id | Selected reference, nullable for a manual draft |
| `result_id` | bigint | Yes | — | FK → exam_results.id | Result used for generation, must belong to the same case |
| `generation_context` | jsonb | No | {} | — | Fixed comparison inputs, interval, policies and source versions |
| `saved_at` | timestamptz | No | now() | — | Last committed save |
| `publication_no` | integer | Yes | — | — | Positive when published |
| `published_by` | uuid | Yes | — | FK → users.id | Staff member who published |
| `published_at` | timestamptz | Yes | — | — | Publication time |
| `publish_request_id` | uuid | Yes | — | UQ | Idempotency key for a publication attempt |

**Rules and queries.** UQ(list_id, publication_no) for publications. Partial unique index on list_id where state is DRAFT. Require publication fields together only for PUBLISHED. Compare edit_revision on each save. Publish a fixed copy of draft and items once per publish_request_id. Reject stale inputs and unresolved overrides.

### 16 · list_items

**One row.** One ordered choice in a specific list version.

**Why separate it?** Order belongs to the version. Copying published labels is intentional so future college renames cannot alter the family's saved list.

| id | version_id | offering_id | position | origin | override_by | override_reason | choice_code_snapshot | college_snapshot | branch_snapshot |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bigint PK | bigint FK | bigint FK | integer  | text  | uuid FK | text  | text  | text  | text  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `id` | bigint | No | identity | PK | Generated row identifier |
| `version_id` | bigint | No | — | FK → list_versions.id | Parent draft or publication |
| `offering_id` | bigint | No | — | FK → course_offerings.id | Current approved target offering |
| `position` | integer | No | — | — | One-based position |
| `origin` | text | No | — | — | GENERATED or MANUAL |
| `override_by` | uuid | Yes | — | FK → users.id | Staff confirmation of a restriction override |
| `override_reason` | text | Yes | — | — | Explanation for the override |
| `choice_code_snapshot` | text | Yes | — | — | Published exact choice code |
| `college_snapshot` | text | Yes | — | — | Published institute name |
| `branch_snapshot` | text | Yes | — | — | Published branch and variant label |

**Rules and queries.** UQ(version_id, position) and UQ(version_id, offering_id). Enforce unique exact codes within the selected catalogue. Positive consecutive positions at commit. Require snapshot fields on publication. Save each completed reorder in one transaction, using deferred position uniqueness if needed.

### 17 · item_evidence

**One row.** One connection between a draft or published item and a historical observation.

**Why separate it?** One displayed option may have several matching cutoffs. One cutoff can support many students without copying score data.

| item_id | cutoff_id |
| --- | --- |
| bigint PK FK | bigint PK FK |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `item_id` | bigint | No | — | PK FK → list_items.id | Choice shown once |
| `cutoff_id` | bigint | No | — | PK FK → historical_cutoffs.id | Supporting observation |

**Rules and queries.** Allow no evidence for a manual choice. Validate that the observation comes from the selected report and an approved mapping. Preserve links when publishing. Do not expose staff-only evidence to students.

### 18 · offering_mappings

**One row.** One reviewed connection from a historical offering to a current option.

**Why separate it?** A renamed branch or changed choice code can be mapped once for all students. Do not infer equivalence solely from similar names.

| historical_id | target_id | decision | reviewed_by | reviewed_at | basis |
| --- | --- | --- | --- | --- | --- |
| bigint PK FK | bigint PK FK | text  | uuid FK | timestamptz  | text  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `historical_id` | bigint | No | — | PK FK → course_offerings.id | Source option |
| `target_id` | bigint | No | — | PK FK → course_offerings.id | Destination option |
| `decision` | text | No | — | — | PENDING, APPROVED or REJECTED |
| `reviewed_by` | uuid | Yes | — | FK → users.id | Staff reviewer |
| `reviewed_at` | timestamptz | Yes | — | — | Time of decision |
| `basis` | text | No | — | — | Evidence or explanation |

**Rules and queries.** UQ(historical_id, target_id). Reject self-links. Automatic generation requires APPROVED mapping and comparable evidence. Track decisions in the audit log. If the whole mapping is curated as a versioned input file, this table can wait.

## E · Checklist, schedule and audit

### 19 · document_rules

**One row.** One document requirement for one cycle.

**Why separate it?** Shared document descriptions and applicability rules live once. Reuse them when computing individual checklists.

| id | admission_year | document_code | label | rule_key | explanation | source_url |
| --- | --- | --- | --- | --- | --- | --- |
| bigint PK | smallint  | text  | text  | text  | text  | text  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `id` | bigint | No | identity | PK | Generated row identifier |
| `admission_year` | smallint | No | — | — | Cycle |
| `document_code` | text | No | — | — | Stable checklist key |
| `label` | text | No | — | — | Display name |
| `rule_key` | text | No | — | — | Named applicability rule |
| `explanation` | text | No | — | — | Reason to show students |
| `source_url` | text | No | — | — | Official reference |

**Rules and queries.** UQ(admission_year, document_code). Use reviewed rule identifiers implemented in application code. Never execute stored expressions. Preserve stable codes when wording changes.

### 20 · document_readiness

**One row.** One student's answer for one checklist item.

**Why separate it?** Store only the response. Derive applicable items from shared rules and saved answers. No document file or scan is needed.

| case_id | rule_id | readiness | updated_at |
| --- | --- | --- | --- |
| bigint PK FK | bigint PK FK | text  | timestamptz  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `case_id` | bigint | No | — | PK FK → student_cases.id | Personal case |
| `rule_id` | bigint | No | — | PK FK → document_rules.id | Relevant requirement |
| `readiness` | text | No | — | — | PENDING, READY or UNSURE |
| `updated_at` | timestamptz | No | now() | — | Last response |

**Rules and queries.** Require matching years. Preserve unchanged answers on recalculation. Unanswered items appear pending. This is self-reported readiness only.

### 21 · official_resources

**One row.** One official notice, guide or link for a cycle.

**Why separate it?** One reviewed URL can serve the homepage and dashboard. Avoid copying it per student.

| id | admission_year | title | kind | url | cap_round | seat_pool | checked_at | maintainer_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bigint PK | smallint  | text  | text  | text  | smallint  | text  | timestamptz  | uuid FK |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `id` | bigint | No | identity | PK | Generated row identifier |
| `admission_year` | smallint | No | — | — | Cycle |
| `title` | text | No | — | — | Link label |
| `kind` | text | No | — | — | Notice, schedule, brochure, cutoff or other reviewed kind |
| `url` | text | No | — | — | Official HTTPS destination |
| `cap_round` | smallint | Yes | — | — | When applicable |
| `seat_pool` | text | Yes | — | — | When applicable |
| `checked_at` | timestamptz | Yes | — | — | Last verification |
| `maintainer_id` | uuid | No | — | FK → users.id | Reviewer or owner |

**Rules and queries.** Keep prior editions labelled. Validate public links and record the last review. A resource can apply to the entire cycle.

### 22 · admission_stages

**One row.** One shared step in the cycle's published guide.

**Why separate it?** A schedule correction updates one shared entry. Derive timing from confirmed dates instead of copying a stage status onto every case.

| id | admission_year | stage_code | label | position | starts_on | ends_on | next_action | resource_id | updated_at |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bigint PK | smallint  | text  | text  | integer  | date  | date  | text  | bigint FK | timestamptz  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `id` | bigint | No | identity | PK | Generated row identifier |
| `admission_year` | smallint | No | — | — | Cycle |
| `stage_code` | text | No | — | — | Stable stage key including round where relevant |
| `label` | text | No | — | — | Stage name |
| `position` | integer | No | — | — | Display order |
| `starts_on` | date | Yes | — | — | Confirmed start |
| `ends_on` | date | Yes | — | — | Confirmed end |
| `next_action` | text | No | — | — | Guidance for families |
| `resource_id` | bigint | Yes | — | FK → official_resources.id | Reviewed source |
| `updated_at` | timestamptz | No | now() | — | Last correction |

**Rules and queries.** UQ(admission_year, stage_code). Keep unconfirmed dates null. End must follow or equal start. Interpret dates in India time. Never infer personal progress from the calendar.

### 23 · student_milestones

**One row.** One recorded personal outcome at one shared stage.

**Why separate it?** Only actual outcomes get a row. Students share the same calendar without duplicating it.

| case_id | stage_id | outcome | recorded_by | recorded_at |
| --- | --- | --- | --- | --- |
| bigint PK FK | bigint PK FK | text  | uuid FK | timestamptz  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `case_id` | bigint | No | — | PK FK → student_cases.id | Student case |
| `stage_id` | bigint | No | — | PK FK → admission_stages.id | Shared step |
| `outcome` | text | No | — | — | Recorded personal state |
| `recorded_by` | uuid | No | — | FK → users.id | Authorised staff |
| `recorded_at` | timestamptz | No | now() | — | Last confirmation |

**Rules and queries.** Require the stage year to match the case. Missing means unknown. Record corrections in the audit log.

### 24 · audit_events

**One row.** One access-sensitive event or operation outcome.

**Why separate it?** A small append-only event log preserves who did what without repeating a whole questionnaire or exported CSV.

| id | actor_id | case_id | action | target_ref | outcome | occurred_at |
| --- | --- | --- | --- | --- | --- | --- |
| bigint PK | uuid FK | bigint FK | text  | text  | text  | timestamptz  |

| Field | PostgreSQL type | Null? | Default | Key or reference | Meaning |
|---|---|---|---|---|---|
| `id` | bigint | No | identity | PK | Generated row identifier |
| `actor_id` | uuid | Yes | — | FK → users.id | Null for system operations or unauthenticated failures |
| `case_id` | bigint | Yes | — | FK → student_cases.id | Affected case when applicable |
| `action` | text | No | — | — | Login, import, export, edit, publish or other controlled event |
| `target_ref` | text | Yes | — | — | Non-sensitive reference to version, report or resource |
| `outcome` | text | No | — | — | SUCCESS, DENIED or FAILED |
| `occurred_at` | timestamptz | No | now() | — | Event time |

**Rules and queries.** Limit access and retention. Index (case_id, occurred_at) if useful. Keep tokens, OTPs, raw answers and contact details out of event data. Log successful publication with the transaction. Log failures separately after rollback.

## F · Learn normalization from one mistake

Imagine storing a student's name, ranked city and city name in every selection row. For one student with three selections, correcting their name requires updating three rows. A partially successful correction leaves conflicting names.

A **functional dependency** tells us what determines a value under our business rules.

| Dependency | Consequence |
|---|---|
| user_id → account name | Keep the name on the account. |
| city_id → city name | Store one canonical location. |
| (preference_id, city_id) → position | Position belongs to the relationship. Pune may be first for one student and third for another. |
| (report_id, source_row) → printed observation | Trace an observation through its source. A rank alone cannot determine the score across merit lists. |

**Practice.** In the junction table, a city name would depend on just part of the composite key. Moving that fact to cities removes a partial dependency, a practical example of second normal form. Storing city name alongside city_id in colleges would also create a transitive dependency through city_id. Third normal form helps avoid that repetition. A fixed publication may deliberately copy display names for historical accuracy.

## G · After review, build the student register

**First milestone.** Your father can find a student who has signed in but has no answers, open their case, and see both results once the student adds them. Use fictional data in a private local environment. Keep live student data out until access controls are tested.

### Session 1 · Build the smallest working database

1. Confirm one student per account per cycle, whether students may have multiple exam results, and the pilot support scope. Allow an unsupported result to be recorded without using it in matching.
2. Use a development Supabase project with two test students or a disposable local PostgreSQL setup. For a local SQL exercise use a supplied UUID as the users primary key, leaving the auth.users FK for the integrated environment. Never edit Supabase's managed auth tables by hand.
3. Write the three table definitions for users, student_cases and exam_results in a scratch database. Then make one reviewed Alembic migration the source of truth in a clean dev database. Avoid creating the same tables twice.
4. Seed Meera's example and one other student. Attempt to insert a second Meera case for 2027. The unique constraint should reject it. Add a 2028 case successfully.
5. Run this query. Change LEFT JOIN to INNER JOIN and explain which person disappears.

```sql
SELECT c.id AS case_id, u.name, c.admission_year,
       COUNT(e.id) AS recorded_results
FROM app.student_cases AS c
JOIN app.users AS u ON u.id = c.user_id
LEFT JOIN app.exam_results AS e ON e.case_id = c.id
WHERE c.admission_year = 2028
GROUP BY c.id, u.name, c.admission_year
ORDER BY u.name, c.id;
```

Meera's 2028 case should appear with zero results. COUNT(e.id) counts actual matches. COUNT(*) would count the placeholder row too. This is why the register starts from cases.

### Session 2 · Wire the first feature through FastAPI and React

- GET /me/case?year=2027 loads the signed-in student's profile and all results for that year.
- PATCH /me/case updates only allowed questionnaire fields with the expected profile revision. Omitted fields stay unchanged. POST /me/case/results adds a result for the selected case after the same ownership check. Return the new revision after either write.
- GET /admin/students?year=2027 returns one row per case with a result count. Keep staff-only details out of student responses. Use local test identities only in isolated tests until real verification is connected.
- Build one minimal form and register view. Restart FastAPI and refresh both views. Verify partial answers persist, another student cannot read or edit them and a stale edit cannot overwrite newer work.

### Build order after that

| Milestone | Deliverable | Acceptance check |
|---|---|---|
| Preferences and catalogue | Load a few reviewed colleges and branches, save ordered preferences | Prefer Pune retains alternatives. Only Pune excludes unverified or outside locations from generation. |
| Import and evidence | Import one v2 report twice, then reconcile all reports | No double counting. Trace one score to the original page. Preserve quality states. |
| Counsellor draft | For a 92 percentile case, match approved, comparable history from 90 through 94 inclusive | Show each approved current option once, retain all supporting rows and allow manual addition. |
| Edit and publish | Autosave order, review overrides, publish a fixed version | A stale tab cannot overwrite work. Failed republish leaves the last complete list visible. |
| Pilot | Add checklist, schedule, official links, scoped CSV export and audit events | Test a backup restore and three anonymised cases with the counsellor before launch. |

**Defer until needed.** CSV is a filtered read. Profile completion is computed. The import manifest remains in the versioned archive. None needs a dedicated table yet. Revisit these choices if business rules change.

## Appendix · Authentication, authorization and email delivery

Authentication establishes identity. A session lets that identity persist across requests. Authorization checks whether that identity may perform this action on this particular resource.

```mermaid
sequenceDiagram
    participant R as React
    participant S as Supabase Auth
    participant G as Google SMTP
    participant U as Student inbox
    participant F as FastAPI
    participant P as PostgreSQL
    R->>S: Request email OTP
    S->>G: Send login email
    G-->>U: Deliver code
    U->>R: Student enters code
    R->>S: Verify email and code
    S-->>R: Access token and refresh token
    R->>F: GET /me/profile with bearer access token
    F->>F: Verify token and extract subject
    F->>P: Check active user and fetch own case
    P-->>F: Authorized case data
    F-->>R: Return permitted profile fields
```

The email arrives in the student's inbox. The student manually transfers the code to React. Configure the OTP templates for first-time and returning users. Google SMTP delivers the message. Supabase generates and checks the OTP. This replaces the earlier proposal for application-generated login codes. Test external addresses, resends, expiry, delivery delays and provider limits before launch. A separate notification such as “Your list is published” is triggered by the application after a successful commit. Avoid emailing sensitive details.

### What you implement

1. **React** uses the Supabase client with a publishable key, requests and verifies OTPs, handles refresh and sign-out, and sends the access token to FastAPI. Keep SMTP credentials, database secrets and privileged keys off the client.
2. **FastAPI identity** uses a maintained verification library with the project's trusted signing settings. For asymmetric keys use the project JWKS. Verify signature, expected algorithm, issuer, audience and expiration. Use the verified subject (`sub`) to find the app account. Reject invalid or expired tokens with 401. Never trust an ID or role supplied by the form.
3. **FastAPI permissions** checks active status, application role and resource ownership on every protected request. The Supabase JWT role “authenticated” does not mean ADMIN. Require staff MFA at assurance level aal2 for the staff workspace. Use two named staff identities only if both operators need access.
4. **PostgreSQL** uses a restricted runtime role, separate from schema migrations. Keep app tables outside exposed schemas. Disable the Data API when unused. If exposing tables directly, restrict grants and implement and test Row Level Security policies. A direct SQLAlchemy connection does not automatically inherit the browser user's JWT identity.
5. **Revocation** requires a decision. A signed access token can remain valid after logout until it expires. For immediate session removal, check trusted active session state on protected requests through a narrowly scoped backend mechanism. Test replay after logout. Check account suspension separately.

### First ownership check

After authentication, the server binds the verified subject and requested cycle. The example assumes an active student account has already been checked.

```sql
SELECT id, admission_year, category, home_university
FROM app.student_cases
WHERE user_id = :verified_user_id
  AND admission_year = :cycle;
```

The placeholders illustrate SQLAlchemy bound parameters. Use the same ownership restriction for writes. A student-facing list query must also filter by target round and published state before selecting the latest version.

| Test | Expected result |
|---|---|
| Missing or expired token | 401 |
| Student A reads own case | Only A's permitted fields |
| A changes an object ID to B's | No data disclosed. Return 404 for an inaccessible case. |
| A attempts to publish | 403 |
| Admin without completed MFA | Deny privileged operation |
| Verified admin publishes a reviewed draft | Publish once and record the actor |
| A requests a list during private revision | Previous published order remains visible |

## Official references

- [Supabase email OTP](https://supabase.com/docs/guides/auth/auth-email-passwordless) and [custom SMTP](https://supabase.com/docs/guides/auth/auth-smtp)
- [Google app password requirements](https://support.google.com/accounts/answer/185833)
- [Supabase sessions](https://supabase.com/docs/guides/auth/sessions), [JWT verification](https://supabase.com/docs/guides/auth/jwts) and [MFA](https://supabase.com/docs/guides/auth/auth-mfa)
- [Application profiles and auth.users](https://supabase.com/docs/guides/auth/managing-user-data), [Data API security](https://supabase.com/docs/guides/api/securing-your-api) and [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security)
- [OWASP authorization guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)

