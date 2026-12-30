# Historical cutoff import · DEC-001, DEC-002 and DEC-004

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
    R --> B[Group verified data by source and choice]
    B --> Q{Complete evidence and unambiguous rank?}
    Q -->|Yes| J[16 historical reports in data/json]
    Q -->|No| H[quality/held.json with reasons]
    J --> X[Check citations, values and source row coverage]
    H --> X
    X --> L[Manifest for backend development]
```

Staging and replacement are operator steps. The validation script writes evidence after a successful audit. It does not approve a catalogue for counselling.
