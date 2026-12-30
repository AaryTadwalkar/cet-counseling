# Historical cutoff import · DEC-001 and DEC-002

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
```

Staging and replacement are operator steps. The validation script writes evidence after a successful audit. It does not approve a catalogue for counselling.
