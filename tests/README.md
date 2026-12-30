# CAP cutoff audit

**Backend developers should use [data/json](../data/json/README.md).** The 16 arrays in [data/extracted](../data/extracted) preserve the PDF audit evidence before exclusions. They passed a field-by-field comparison with the supplied PDFs. Use [validation.json](validation.json) to check their hashes. [The legacy AI sample](../data/legacy/2026_CAP4_AI_sample.json) is outside the dataset.

| Academic year | Round | MH cells | AI rows | Blank AI merits |
| --- | --- | ---: | ---: | ---: |
| 2025–26 | I | 34,433 | 1,927 | 0 |
| 2025–26 | II | 33,463 | 1,748 | 10 |
| 2025–26 | III | 17,983 | 1,452 | 0 |
| 2025–26 | IV | 13,745 | 1,353 | 3 |
| 2026–27 | I | 36,059 | 2,004 | 0 |
| 2026–27 | II | 34,391 | 1,753 | 0 |
| 2026–27 | III | 19,839 | 1,472 | 0 |
| 2026–27 | IV | 14,764 | 1,335 | 0 |
| Total | | **204,677** | **13,044** | **13** |

The audit covered 12,421 physical pages and 41,944 logical tables. It counts extra columns on 18 spill pages as part of their parent tables. Of 217,721 rows, 217,708 carry a numeric rank and score, including 36 printed zero scores.

## Before using the data

[review.csv](review.csv) locates 497 rows by PDF, physical page and one-based JSON array position. Keep these rows separate from automatic matching until the relevant context is resolved. Import choice codes as text when opening the CSV. The review flags are separate from the exported observations.

| Rows | What to check |
| ---: | --- |
| 458 | A merit number has different scores in the same PDF. Check which merit list applies. A rank alone cannot identify a cutoff. |
| 13 | The All India merit cell is blank in the original. Both merit fields are null. Example — 2025 Round II, page 32, serial 448. |
| 10 | Five AI combinations of choice, exam, allotment and seat have two different printed results each. For example, 2026 Round IV page 52 prints 11.5237873 and 64.6700000 for choice 0530319110. Keep both until clarified. |
| 10 | The MH report explicitly describes seats allotted to All India candidates. Check the applicable merit list. |
| 6 | 2025 MH Round II page 1399 repeats the college and prints a State Level table without a course. The preceding page lists Mechanical Engineering, 0676961210. These six records carry `inferred_course: true`. |

The comparison establishes fidelity to the supplied files. A source can omit information or use different merit lists. Confirm comparability and the current catalogue before using historical observations for recommendations.

## Field decisions

- Both layouts include `year` (start of the academic year), `round`, `seat_pool` (source report), `source_file` (including revision), and one-based `page_number`. The seat pool identifies the PDF. Allocation fields describe the actual seat. Preserve all codes as strings.
- MH retains `college_id`, `college_name`, `course_id` (choice code), `course_name`, `status`, `home_university`, `seat_allocation`, `stage`, `category`, `rank` and `percentile`. Status and home university are now separate. The latter is null for 51,813 observations where it was absent from the printed status. No exam was guessed for MH. Empty intersections produce no record.
- AI retains `serial_no`, `merit_number`, `merit_score`, `choice_code`, `institute_code`, `institute_name`, `course_name`, `merit_exam`, `allotment_type` and `seat_type`. The redundant combined `all_india_merit` string was removed. Interpret scores with their printed exam labels.
- 777 AI titles were clipped in the PDF. Only exact prefixes with one consistent same-year MH title for that exact choice code were expanded. These also include `course_name_printed` and `course_name_source` with the MH file and page.
- JSON scores are numeric. Parse with `json.load(file, parse_float=Decimal)` for exact comparisons. The audit checks equality to printed decimals, including values whose trailing zeros disappear in JSON.

## Repeat the checks

Run from the project root using Python 3.11 with pdfplumber 0.11.11 and pypdfium2 5.16.1.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_regressions.py -v
.\.venv\Scripts\python.exe -B tests/test_cutoffs.py
```

The first command runs six focused regressions against real pages and malformed inputs. The second reads every source and export, then regenerates the two evidence files. Use `-m unittest discover -s tests` for the regressions, full PDF comparison and backend partition checks without rewriting reports.

## Historical release v2

Use Python 3.11, the PDF dependencies above and jsonschema 4.25.1. From the project root run the following commands to rebuild the derived package and run the complete suite.

```powershell
.\.venv\Scripts\python.exe -B scripts/build_cutoffs.py
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

The [release tests](test_backend_json.py) independently recompute flags, verify every source locator and enrichment, validate the reports, examples and quarantine against the schema and compare a temporary rebuild byte for byte. The 497 single-report review rows remain in the audit. Final holds are now decided by the [v2 policy](../data/json/README.md). The [investigation](../data/json/QUALITY_REVIEW.md) reconciles all 1,814 previous holds and documents the evidence for the 76 current ones.

### Optional external verification

Routine builds are offline. [merit_sources.json](merit_sources.json) lists the eight public final merit PDFs by official basename, URL and SHA-256, as well as the 16 audit hashes. The [sparse comparison](merit_review.csv) records one row per source locator for numeric review cases. It excludes ordinary single matches unless flagged. A blank list column means no exact rank and score pair on that list. The PCB filename denotes the Schedule IV list, including some PCM scores.

For an independent replay, use temporary local copies of those eight files and a separate Python environment with PyMuPDF 2.3. Run `python tests/review_merits.py PATH_TO_LISTS --output PATH_TO_EMPTY_REVIEW_FOLDER`. Compare both outputs with the two checked-in files before accepting a revision. The reader uses coordinates specific to these publications. Keep candidate data out of the project.

[allotment_review.csv](allotment_review.csv) contains only the 62 disagreements and six page-break checks. For each row open the [2025 institute report](https://fe2025.mahacet.org/StaticPages/frmInstituteWiseAllotmentList) for the specified institute and round. The URL is `https://fe2025.mahacet.org/CAP-{roman}/{file}`. Verify its hash, go to the physical page, and check the programme, seat, rank and score together. A TFWS allotment can have a separate code. Confirm the alternative score against the listed merit page. The CSV records corroboration only. Never replace cutoff values with these numbers. Retain a new review snapshot if any official revision changes.

For a fresh extraction use a separate empty staging directory. Extract MH first so AI can resolve titles. The commands leave the current exports in place.

```powershell
.\.venv\Scripts\python.exe -B experiments/pdf_extraction.py --output tmp/candidate
.\.venv\Scripts\python.exe -B experiments/ai_pdf_extraction.py --output tmp/candidate
.\.venv\Scripts\python.exe -B tests/test_cutoffs.py --exports tmp/candidate --reports tmp/evidence
```

The audit uses PDFium drawing positions and text order independently of pdfplumber grid detection. It checks headings, physical page and table coverage, AI serial continuity, codes, dimensions, titles, ranks and exact scores. The expected counts and coordinates describe these 16 fixtures. Review changed templates or revisions before updating the checks.
