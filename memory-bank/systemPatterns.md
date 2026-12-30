# System patterns
DEC-001 keeps historical evidence separate by year, round, source pool and physical page. Use exact choice codes including suffixes. Compare scores only within reviewed exam and seat contexts. See WF-06 in data/Design.

DEC-002 uses full MH exports before AI title completion. Preserve printed blanks and flags for inferred metadata. Parse score numbers as decimals for matching. See [the import workflow](diagrams/cutoffs.md).

DEC-004 separates complete PDF evidence from the historical import. Only files named in data/json/manifest.json are input to a future backend. Preserve source revision and row, group by exact choice within the report, and read seven-place scores as decimals. DEC-005 is a proposed stack, not deployed infrastructure.

DEC-006 adopts the stack for learning. Use fictional cases to demonstrate profile saving, draft editing and publication before pilot review. Keep the real-student release checks in force.
