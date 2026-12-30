# Historical cutoff import · DEC-001, DEC-002, DEC-004 and DEC-007

```mermaid
flowchart TD
    MH[MH PDFs] --> M[Read grids and continuation rows]
    M --> S[Staged MH arrays]
    AI[AI PDFs] --> A[Read serial rows and exam scores]
    S -->|Year and exact choice code| N[Check full course titles]
    A --> N
    N --> T[Staged AI arrays]
    MH --> P[Independent PDFium text positions]
    AI --> P
    S --> V[Compare every field and fixture count]
    T --> V
    P --> V
    V -->|Mismatch| F[Stop and retain previous exports]
    V -->|Pass| E[File hashes and review CSV]
    E --> R[Check hashes when replacing exports]
    R --> B[Classify every original position and preserve flags]
    O[Official final lists and institute reports] --> W[Offline review evidence]
    W --> B
    B --> Q{Reliable cutoff choice?}
    Q -->|Yes| J[16 reports including attributed holds]
    Q -->|No| H[Restricted quarantine with both code references]
    J --> X[Derive indexes and summary without adding observations]
    H --> X
    X --> L[Publish v2 manifest with 16 primary paths]
    L --> C[Verify schema, provenance, flags, partition and replay]
```

Staging and replacement are operator steps. The validation script writes evidence after a successful audit. It does not approve a catalogue for counselling.
