# Technical context
Use the workspace Python 3.11 environment with pdfplumber for extraction and pypdfium2 for independent validation. Source files live in data/RAW. Workspace-specific workspace_rules.md was absent at initialization.

Run scripts/build_cutoffs.py after a successful audit. tests/test_backend_json.py checks the v2 release with jsonschema 4.25.1. Evidence snapshot files are pinned to LF. The optional tests/review_merits.py replay uses PyMuPDF 2.3 separately from the normal build. See tests/README.md and data/json/README.md.
