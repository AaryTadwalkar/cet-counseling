# Decision index
- DEC-001 · Verify historical cutoff exports
- DEC-002 · Retain published values and label uncertain context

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
