# 04 · Constraints and assumptions
**Maharashtra engineering counselling · v3 · 28 December 2026**

This version replaces the earlier release split and backlog. The aim is to reduce the time spent finding colleges and branches while preserving the family conversation and the counsellor's judgement.

[Functional requirements](02-functional-requirements-v3.md) · [Quality and tests](03-non-functional-requirements-v3.md) · [Workflows](05-workflows-v3.md)

## Agreed product boundaries

- The public site explains the service and the admission process. It offers direct official links and an email login. Keep the public guide usable even when email delivery is unavailable.
- The application generates and verifies OTPs. Gmail SMTP is the preferred starting point for mail delivery. Allow another sender if delivery tests fail. SMTP credentials stay on the server.
- Students fill their profile and questionnaire, follow the timeline, track documents and view their own published list. They request changes by phone. Only the counsellor generates, edits, orders and publishes preferences.
- The default draft includes all matching college–branch choices within two percentile points on either side, inclusive. The counsellor may add or remove choices and reorder them freely before publication.
- There is no standalone cutoff search. The private editor needs an internal catalogue lookup to add choices and a verified cutoff dataset to find initial matches. Official links alone cannot generate a draft.
- The service is advisory. The family remains responsible for official actions and deadlines. Never collect official login credentials, submit option forms, promise allotment or certify eligibility.
- The v2 invitation and payment gate, student generation, shared draft editing, AI assistant, document uploads and automatic notice monitoring are outside this release. No separate institutional ratings or placement comparisons.

## Working assumptions for the pilot

These decisions are provisional. Confirm them before treating the corresponding behaviour as final.

| ID | Proposed default | Who confirms and why |
|---|---|---|
| A-01 | Combine Home and the publicity landing page. Use one student dashboard with a separate Fill Profile page | Owner confirms navigation and public contact details |
| A-02 | Anyone can verify an email and start a student case. Staff privileges are provisioned separately. A verified email identifies one student per cycle | Owner decides whether only enrolled families should receive counselling and how to handle siblings sharing an email |
| A-03 | Begin with first-year Maharashtra engineering through MHT-CET PCM, one counsellor and 50–100 students | Counsellor confirms the supported cohort. Keep JEE, All India and other unvalidated comparisons separate |
| A-04 | The maintainer checks official updates manually and the counsellor records individual milestones when known. “Live” means the latest saved state on refresh | Owner assigns an updater and backup during CAP. No integration with a student's official account is assumed |
| A-05 | Ask separately for exam, percentile, optional merit number and its list type. The brief's word “meter” is ambiguous | Counsellor confirms whether this means merit number or a different field. Do not make an ambiguous answer mandatory |
| A-06 | Treat preferred colleges and locations as ordering hints. Only an explicit restriction removes an otherwise matching choice. Review overrides by phone | Counsellor tests a preferred-city case and a firm exclusion |
| A-07 | Use one explicitly selected historical year and round per generation with reviewed, applicable seat contexts | Counsellor identifies the reference round and which observations to compare. Avoid combining unlike seat categories, stages or score types |
| A-08 | Keep a separate working list for each student, admission cycle and target CAP round. A published version remains visible during private revision | Counsellor confirms whether a later round should start from a copy or a fresh generation |
| A-09 | Students may update their questionnaire after submission. Material changes flag the counsellor's work for review | Counsellor confirms which input changes require a call and rechecking the draft |
| A-10 | Retain the earlier ₹2,000–3,000 figure only as a planning estimate | Owner confirms the period and checks hosting, email, backups and recovery costs before committing |

## Rules for historical data

A current choice code identifies a specific institute, programme and variant. A cutoff is a historical observation for a particular year, exam route, round, seat allocation, category and stage. Several observations may support one choice. Preserve the evidence, then display that choice once.

Use approved mappings between historical records and the target catalogue. A renamed branch, changed code, unsupported route or missing observation needs review. Distinguish an option with no recorded cutoff from one outside the range. A raw cutoff PDF alone cannot establish that a branch is currently offered.

The existing three-page extraction and its 40 records are a regression sample. The sample cannot establish statewide coverage. Use a validated current catalogue before publishing real advice. The 2026–27 sources below support historical comparison only when relevant. Never infer a future cycle's deadlines or choice codes from them.

## Official links for the resource section

Use one maintained link register for both public and signed-in views. Record display label, year, route, round, URL, last check and owner. The engineering portal lists the following 2026–27 resources. Recheck each destination before publishing it and when the cycle changes.

| Resource | Destination | Review note |
|---|---|---|
| Maharashtra State CET Cell | [CET Cell](https://cetcell.mahacet.org/) | Confirm root URL in a browser before launch |
| Engineering admissions, schedule and notices | [2026–27 engineering portal](https://fe2026.mahacet.org/StaticPages/HomePage) | Use Important Dates, Notifications and Downloads on this portal if deep links redirect |
| Official admission instructions | [2026–27 information brochure](https://cappublicdocs2026.blob.core.windows.net/documents/PublicPages/Information_Brochure_UG_PG_2026_27_dt_2_7_2026_DHG_1_Display.pdf) | Check for amendments |
| Round I seat matrix | [Institute and category matrix](https://cappublicdocs2026.blob.core.windows.net/documents/2026_fe_seatmatrix_V1.pdf) | Direct target listed on portal, opening still needs confirmation |
| Maharashtra cutoff PDFs | [CAP I](https://cappublicdocs2026.blob.core.windows.net/documents/2026ENGG_CAP1_MH_CutOff_V1.pdf) · [CAP II](https://cappublicdocs2026.blob.core.windows.net/documents/2026ENGG_CAP2_MH_CutOff.pdf) · [CAP III](https://cappublicdocs2026.blob.core.windows.net/documents/2026ENGG_CAP3_MH_CutOff.pdf) · [CAP IV](https://cappublicdocs2026.blob.core.windows.net/documents/2026ENGG_CAP4_MH_CutOff.pdf) | All four listed on portal. Confirm direct access to III and IV before launch |

If a resource is unavailable, keep the appropriate cycle portal visible and label the missing resource. A historical document must never appear as a current deadline notice.

## Before accepting live cases

- [ ] **Counsellor** confirms the question set, comparison rules, checklist and admissions guide, then checks the generated choices against anonymised manual cases.
- [ ] **Developer** reconciles dataset coverage and tests wrong-student access, draft privacy, publish retries, out-of-range manual additions and retention of order.
- [ ] **Owner** confirms access policy, contact number, privacy and consent arrangements, retention period, email fallback and source-update responsibility.
- [ ] **Operator** checks official links, rehearses a schedule correction, verifies backup restoration and records the current dataset version.
- [ ] **Owner and counsellor** approve the supported cycle and routes before making the service available to students.
