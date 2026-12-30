# CAP engineering cutoffs · Backend input v1

Start with [examples.json](examples.json). It contains one real choice from each layout. [cutoffs.schema.json](cutoffs.schema.json) is the JSON Schema for **each report**. You decide the relational table design. For bulk import, read only the 16 paths in [manifest.json](manifest.json), relative to this directory. The examples, schema and quality records are outside the import.

| Starting year | CAP round | Maharashtra and minority observations | All India observations |
|---|---|---:|---:|
| 2025 | I | [34,195](2025/2025_CAP1_MH.json) | [1,927](2025/2025_CAP1_AI.json) |
| 2025 | II | [33,111](2025/2025_CAP2_MH.json) | [1,738](2025/2025_CAP2_AI.json) |
| 2025 | III | [17,782](2025/2025_CAP3_MH.json) | [1,452](2025/2025_CAP3_AI.json) |
| 2025 | IV | [13,544](2025/2025_CAP4_MH.json) | [1,342](2025/2025_CAP4_AI.json) |
| 2026 | I | [35,795](2026/2026_CAP1_MH.json) | [2,004](2026/2026_CAP1_AI.json) |
| 2026 | II | [34,157](2026/2026_CAP2_MH.json) | [1,751](2026/2026_CAP2_AI.json) |
| 2026 | III | [19,680](2026/2026_CAP3_MH.json) | [1,472](2026/2026_CAP3_AI.json) |
| 2026 | IV | [14,624](2026/2026_CAP4_MH.json) | [1,333](2026/2026_CAP4_AI.json) |
| **Total** | | **202,888** | **13,019** |

## Read the three levels

One file describes one historical report. Each choice appears once within that report. Each choice contains one or more cutoffs. For example, the first MH choice in the sample has **six** cutoffs with different categories and stages. Storing only the first or last would lose evidence.

| Level | Fields | Meaning |
|---|---|---|
| Report | `schema_version`, `year`, `round`, `seat_pool`, `source_file`, `choices[]` | Year means academic start year. Round means historical CAP round. The original PDF filename preserves revision suffixes and may omit MH in 2025. |
| Choice | `choice_code`, `institute_code`, `institute_name`, `course_name`, `cutoffs[]` | Codes are text. Keep all digits and suffixes. A code can recur across files. |
| MH choice | `status`, `home_university` | Published institute status and university context. Labels such as “Autonomous Institute” are meaningful. |
| Cutoff | `source_row`, `page_number`, `rank`, `score` | One-based audit-array position and physical PDF page, positive rank and exact decimal string with seven fractional digits. |
| MH cutoff | `category`, `stage`, `seat_allocation` | Preserve all three independently. Stage is distinct from CAP round. MH scores are merit percentiles. No exam has been invented. |
| AI cutoff | `serial_no`, `merit_exam`, `allotment_type`, `seat_type` | Serial number follows the PDF. AI scores retain their exam context. A pool label alone cannot establish comparability. |
| Optional choice evidence | `course_name_printed`, `institute_name_printed`, corresponding `*_source` objects and `home_university_source` | Present where a value was completed. References give the PDF and page. University references include the matched choice or institute code. |

**Import checks.** Decode scores with Python `Decimal` and consider PostgreSQL `NUMERIC(10,7)`. A printed zero is valid. Keep all 21 zero scores in the working files. Use the report revision and source row for traceability. Reimporting identical content should leave counts unchanged. Record the manifest version or content hash alongside the dataset used for a draft.

## What was resolved

- The [source audit](../../tests/README.md) covered 16 PDFs, 12,421 pages and 217,721 rows. All final filenames include MH or AI. The preserved PDF names are unchanged.
- All 777 clipped AI titles in the working set have full names supported by same-year MH evidence for the exact choice. For institute `02772`, 186 observations use the longer same-year label “JSPM College of Engineering, Latur”. Both printed forms remain traceable.
- Of 51,813 missing MH university labels, 51,516 had one same-year value for the same status, first by exact choice and then by institute. The import contains 51,155 of those enrichments after the other checks. These values have a separate citation because the original row omitted the field.
- All 215,907 imported observations have populated required fields. The [held records](quality/held.json) retain the remaining 1,814 observations and reasons, outside the 16 import paths. The underlying [audit arrays](../extracted) preserve all printed evidence.

| Why a row was held | Rows triggering the rule |
|---|---:|
| Same rank with differing scores within a report | 458 |
| Additional differing scores for the same rank across rounds within a year and report pool, separating printed AI exams | 1,024 |
| No unique university evidence for that year and status | 297 |
| Missing printed AI merit | 13 |
| Repeated AI choice, exam, allotment and seat combination | 10 |
| MH seat explicitly allotted to an All India candidate | 10 |
| Course inferred across a page break | 6 |

Four rows trigger two rules. A repeated rank can belong to a distinct merit list. These holds are conservative and may omit valid history. No replacement score was guessed.

## Scope

Use these files to design and test the backend. A missing choice can reflect an excluded observation or missing history. Only a separately reviewed current catalogue, approved historical mappings and applicable exam and seat rules can support real recommendations. The PDF audit verifies transcription and the release test verifies the transformation. Neither establishes current eligibility.

For maintenance, [build_cutoffs.py](../../scripts/build_cutoffs.py) rebuilds the package from the audit. [test_backend_json.py](../../tests/test_backend_json.py) traces the working and held partitions back to the audit and checks every citation. Routine backend work does not require running the PDF readers.
