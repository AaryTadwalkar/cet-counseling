# Decision index
- DEC-001 · Verify historical cutoff exports
- DEC-002 · Retain published values and label uncertain context
- DEC-003 · Learning and division of work
- DEC-004 · Finish data preparation before backend exercises
- DEC-005 · Recommended FastAPI, React and PostgreSQL learning path
- DEC-006 · Use CET as the first full-stack learning project
- DEC-007 · Preserve historical evidence with observation-level review

## DEC-001 · Verify historical cutoff exports
- **Context** — The user requested a field audit and repeatable checks for all 16 files. The examples assume a single round and omit provenance.
- **Decision** — Agent kept the two source layouts, reconciled each exported observation against independent PDF text positions and staged results before replacing exports.
- **Alternatives** — Row totals alone miss switched categories, wrong context and truncated text. Guessing names from similar branches risks changing choice variants.
- **Reasoning** — The PDFs contain wrapped headings, horizontal table continuations and clipped labels. WF-06 requires source evidence.
- **Implementation** — Use pdfplumber in experiments, PDFium in tests and source-specific JSON in data/extracted.
- **Trade-offs** — Two readers increase runtime. Source fidelity cannot certify the accuracy of the publisher's underlying data.
- **Status** — Implemented.

## DEC-002 · Retain published values and label uncertain context
- **Context** — The originals contain 13 blank AI merits, 777 shortened AI titles, 18 horizontal spill sheets and one MH page without a course.
- **Decision** — Agent retained null merits, verified full titles by matching a unique same-year MH title and exact code, and kept printed names and citations when expanded. Flagged page 1399 of 2025 MH II as inferred. Kept repeat observations.
- **Alternatives** — Dropping rows would break serial coverage. Zero substitution, choosing one cutoff per code or carrying a course without evidence could mislead matching.
- **Reasoning** — Exact printed values and physical page numbers preserve traceability. The report distinguishes source ambiguity from extraction failure.
- **Implementation** — Both parsers use experiments/cutoff_common.py. AI reads MH exports for completion. tests/source_reader.py and tests/test_cutoffs.py independently compare every JSON field and generate hashes and review locators. See diagrams/cutoffs.md.
- **Trade-offs** — Complete MH imports precede enriched AI imports. Source-specific fixtures need review when layouts change. Consumers must handle nullable merits, split MH status and removed redundant AI merit text.
- **Status** — Implemented.

## DEC-003 · Learning and division of work
- **Context** — The user wants to handcode parts of the project and use assistance selectively to save time.
- **Decision** — The guide recommends writing the first implementation of core rules and tests personally, using Codex for feedback, repetitive work and failure testing. Adjust to each task the user requests.
- **Alternatives** — Generating the entire application would skip desired practice. Reimplementing mature libraries would consume time better spent on the counselling workflow.
- **Reasoning** — The existing exports provide concrete checks for learning data modelling and matching before web integration.
- **Implementation** — docs/LEARNING_ROADMAP.md provides exercises, suggested work ownership and exit checks. No framework selection or application change follows from the guide.
- **Trade-offs** — The learner spends longer on first implementations and gains practice explaining and changing them.
- **Status** — Implemented for the guide. The suggested build order and stack remain proposals.

## DEC-004 · Finish data preparation before backend exercises
- **Context** — The user wants labelled, readable MH and AI files and wants Codex to handle data quality rather than assign extraction homework.
- **Decision** — Keep complete, indented source observations separate from grouped backend imports. Use explicit year, round and pool names. Retain questionable observations outside the import with their reasons. Preserve decimal scores, provenance and independently traceable enrichments.
- **Alternatives** — An in-place cleanup alone would obscure evidence. Substituting zeroes or guessed exam labels could change matches.
- **Reasoning** — Separating the two views supports NFR-06 and gives the learner one clean entry point for schema design.
- **Implementation** — data/extracted and tests cover the PDF-faithful view. scripts/build_cutoffs.py prepares data/json. Same-year, same-pool conflicting ranks are held conservatively even when the observations might come from different merit lists.
- **Trade-offs** — The import is smaller than the source corpus and deliberately conservative. Catalogue mapping and eligibility decisions remain separate.
- **Status** — Implemented. Supersedes the initial extraction exercises in DEC-003. The separate hold partition is superseded by DEC-007.

## DEC-005 · Recommended FastAPI, React and PostgreSQL learning path
- **Context** — The user requested a comparison with a Node/Express backend and a roadmap starting at backend design.
- **Decision** — Recommend one FastAPI application, PostgreSQL and React with TypeScript. This replaces the earlier Django suggestion in the guide.
- **Alternatives** — Express with TypeScript is viable if a shared frontend/backend language is a priority. Django templates do not exercise the requested React and API boundary.
- **Reasoning** — Retain Python for matching and data integration. Relational constraints and transactions suit versioned publication.
- **Implementation** — Update docs/LEARNING_ROADMAP.md. No application scaffolding or packages installed.
- **Trade-offs** — Two application languages and an API contract to maintain. Actual latency and reliability require pilot tests.
- **Status** — Proposed by the agent. Superseded for the learning plan by DEC-006. Production approval remains open.

## DEC-006 · Use CET as the first full-stack learning project
- **Context** — Semester six starts on 4 January. Internships may open before March exams.
- **Decision** — The user chose CET to learn FastAPI, React and PostgreSQL. The agent recommends a February demo with fictional cases and a portfolio release after exams.
- **Alternatives** — Starting Express alongside FastAPI reduces time for the first complete workflow. Waiting for pilot approval delays interview practice.
- **Reasoning** — One working workflow connects database constraints, API behaviour and the UI while leaving time for active applications and DSA.
- **Implementation** — docs/CAREER_ROADMAP_2027.md and its Word copy schedule the work. docs/LEARNING_ROADMAP.md remains the CET implementation guide.
- **Trade-offs** — A portfolio demo can show engineering work while eligibility, privacy and real-student pilot approvals remain open.
- **Status** — Accepted for the learning stack. Dates are planning targets. The application remains unbuilt.

## DEC-007 · Preserve historical evidence with observation-level review
- **Context** — The user requested independent verification before historical ingestion. V1 withheld complete rows on ambiguous rank or metadata alone.
- **Decision** — Use the requested VALID, WARNING and HELD states. The agent kept attributed holds under the published choice, isolated one unsupported grouping and made warning and hold reports derived indexes.
- **Alternatives** — Rank deduplication loses legitimate results. Substituting allotment scores erases printed contradictions. Treating every old hold as a warning misses critical conflicts.
- **Reasoning** — Eight official final lists explain 596 of 616 collision groups. Institute evidence contradicts 62 scores and distinguishes the TFWS variant on a headingless page. See [the evidence](../data/json/QUALITY_REVIEW.md).
- **Implementation** — scripts/build_cutoffs.py uses the audited arrays and offline review snapshots. data/json contains v2 schema, reports, manifest and indexes. tests/test_backend_json.py verifies coverage, states, citations, schema and rebuild.
- **Trade-offs** — A new revision needs reviewed evidence. Historical ingestion must preserve the state and deny holds and unapproved warnings in calculations. Exact list matches cannot authorize eligibility.
- **Status** — Implemented for the historical release. Supersedes the separate-holds policy in DEC-004.
