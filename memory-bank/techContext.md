# Technical context
Use the workspace Python 3.11 environment with pdfplumber for extraction and pypdfium2 for independent validation. Source files live in data/RAW. Workspace-specific workspace_rules.md was absent at initialization.

Run scripts/build_cutoffs.py after a successful audit. tests/test_backend_json.py independently checks the generated release. JSON files use LF for reproducible hashes. See data/json/README.md and the proposed application stack in docs/LEARNING_ROADMAP.md.
