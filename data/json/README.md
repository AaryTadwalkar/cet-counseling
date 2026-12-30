# CAP engineering cutoffs · Historical data contract v2

Start with [examples.json](examples.json), [the report schema](cutoffs.schema.json) and [the quality investigation](QUALITY_REVIEW.md). The two examples contain actual choices, including a blank AI merit, unknown university, multiple warnings and a score disagreement.

**Import exactly the 16 reports in [manifest.json](manifest.json) under `files[].path`.** Resolve relative to this folder. Verify version 2, file hashes and counts first. Do not walk the folder for JSON. The 217,720 primary observations include 75 attributed holds. [Quarantine](quality/quarantine.json) preserves the one unresolved assignment separately. Treat that record as restricted audit evidence.

| Partition | VALID | WARNING | HELD | Total |
|---|---:|---:|---:|---:|
| 16 reports | 215,410 | 2,235 | 75 | 217,720 |
| Quarantine | 0 | 0 | 1 | 1 |
| All original observations | 215,410 | 2,235 | 76 | 217,721 |

The manifest uses `original = observations + quarantined = sum(quality_status)` at every level. `observations` counts primary rows. `quarantined` is already included in HELD. The `by_year`, `by_round` and individual file entries are alternative views of the same counts. Flag counts overlap. [Warnings](quality/warnings.json) and [holds](quality/held.json) are derived location indexes without scores. [Summary](quality/summary.json), examples, tests and indexes must never be appended to the reports. Hashes for these support files are separate from the primary file list.

## Reading a report

| Level | Interpretation |
|---|---|
| Report | `schema_version`, academic start `year`, CAP `round`, `seat_pool` (MH or AI), `source_file` with its original revision and `choices[]`. The pool identifies the source document. |
| Choice | Exact text `choice_code` including leading zeros and every suffix, `institute_code`, `institute_name`, `course_name`, `cutoffs[]`. A choice may have many observations. |
| MH choice | `status` and nullable `home_university`. Retain “Autonomous Institute” where published. The 297 unknowns remain null. |
| Cutoff | `source_row` is the one-based position in the [audit array](../extracted) with the same basename. `page_number` is the physical PDF page. Use the source revision and row for identity. Preserve every occurrence, even repeated contexts. |
| Merit | `rank` is a positive integer and `score` is an exact seven-place string. Parse with Decimal. Only a blank printed AI cell permits two nulls. All 36 printed zeros remain `"0.0000000"`. Do not infer a missing score from rank. |
| MH cutoff | Keep `category`, `stage` and `seat_allocation` separate. Stage and CAP round differ. MH does not specify a merit exam per cell. |
| AI cutoff | Preserve `serial_no`, `merit_exam`, `allotment_type` and `seat_type`. Printed labels can conflict with other evidence. |
| Enrichment | `*_printed` preserves shortened text. `*_source` cites supporting file and page. University citations include the matched code. A university citation means the original field was blank. `allotment_source` references a separate institute publication and its own choice code. It cannot override the cutoff. |

Each cutoff has `quality_status`. VALID omits `quality_flags`. WARNING and HELD require a nonempty, unique list of codes. Check every flag. The quarantine entry has a null choice, the original inferred header under `audit_inference` and the same observation fields under `cutoff`. Validate it with `#/$defs/quarantine` in the schema.

## Rules for consumers

- **VALID** permits ordinary historical display. Before considering any calculation, establish the current catalogue mapping and the applicable year, round, exam, list, score definition, category, seat, stage and candidature. No quality state alone grants eligibility.
- **WARNING** permits clearly labelled historical evidence with source context. Exclude it from automatic calculations by default. Require an explicit reviewed decision for the specific use and all its flags. When the UI cannot show the caveat, omit that observation.
- **HELD** is restricted to audit and review. Exclude from ordinary student queries, summaries, cutoffs, rankings and recommendations, even if a number exists. Never fall back to a held value. Unknown states or unsupported schema versions must fail closed.

| Flag | What the reviewer must establish |
|---|---|
| RANK_SCORE_CONFLICT_WITHIN_REPORT, RANK_SCORE_CONFLICT_ACROSS_ROUNDS | Which official list and score basis apply. Never join or compare on rank alone. |
| MULTIPLE_FINAL_MERIT_MATCHES | The pair occurs on both lists. Establish the relevant list independently. |
| DIPLOMA_MERIT_MATCH | Show the printed label with a score-basis warning. Do not use a diploma mark as an exam percentile. |
| UNKNOWN_HOME_UNIVERSITY | Display “unknown”. No home/other-university eligibility inference. |
| REPEATED_SEAT_EXAM_CONTEXT | Show both serials and scores. Resolve the merit context before selecting or aggregating. |
| CROSS_POOL_ALLOTMENT | Display the actual allocation. Verify the candidate route before treating it as comparable. |
| INFERRED_COURSE_MAPPING | Keep the source warning and confirm attribution against the cited allotment and target choice variant. |
| NO_FINAL_MERIT_MATCH, ALLOTMENT_SCORE_DISAGREEMENT | All 62 unmatched pairs also contradict institute allotments. Keep the original cutoff held. No substitution. |
| MISSING_PRINTED_MERIT | No numerical evidence. Preserve the reported seat and null pair under HELD. |
| ALLOTMENT_CHOICE_VARIANT | The inferred grouping conflicts with a separate allotment code. Keep in quarantine. |

The original PDFs and audit arrays remain unchanged. See [reproduction steps](../../tests/README.md) for the generator, schema tests and optional external verification.
