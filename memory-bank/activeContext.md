# Current work
The user wants to handcode high-value backend work and leave extraction and validation to Codex (DEC-003, DEC-004). Start [session 1](../docs/LEARNING_ROADMAP.md#your-first-three-sessions) with data/json/examples.json and a schema sketch. Use FastAPI, React and PostgreSQL for learning (DEC-005, DEC-006).

The separate [2027 career roadmap](../docs/CAREER_ROADMAP_2027.md) starts 4 January with active internship applications. Aim for a February demo with fictional students, lighter March and April exam weeks and a May portfolio release. Application development has yet to start.

All 16 historical CAP exports in data/extracted passed the independent PDF audit (DEC-001, DEC-002). See tests/README.md for fields, commands and limitations.

DEC-007 closes historical data preparation with [v2](../data/json/README.md). The 16 manifest paths contain 217,720 observations including 75 holds. One more is in restricted quarantine. The complete split is 215,410 VALID, 2,235 WARNING and 76 HELD. All 10 tests passed. Read the [independent review](../data/json/QUALITY_REVIEW.md) before interpreting scores. Never import quality indexes. Exclude holds and default-deny warnings for calculations. Catalogue, mapping and eligibility approval remain separate. No database or application work was started.
