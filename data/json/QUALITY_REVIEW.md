# Independent historical cutoff review · v1 to v2

**Decision.** Use the v2 package for historical schema planning and ingestion testing. Ingestion must retain the state and all flags. Only approved, comparable evidence can inform a student decision. See [consumer rules](README.md) and [manifest](manifest.json).

## Reconciliation

The PDFium reader independently matched every audit field on 12,421 physical pages of 16 PDFs. This checks grid placement, printed decimals, serials, blank cells and the parser's explicit inference. Agreement between readers cannot establish a missing course heading or resolve a publisher discrepancy.

| Source partition | VALID | WARNING | HELD | Total |
|---|---:|---:|---:|---:|
| Previously accepted | 215,410 | 459 | 38 | 215,907 |
| Previously held | 0 | 1,776 | 38 | 1,814 |
| All source positions | 215,410 | 2,235 | 76 | 217,721 |

The 16 v1 files and 1,814 distinct held locators covered every audit position exactly once. The checked-out held file had one extra local boolean at 2025 MH I row 163. Its committed version matched the old manifest hash. Removing only this annotation in memory reproduced the committed content. It changed no original value. The row is a v2 cross-round warning.

**1,776 old holds restored for labelled historical use.** Another 37 remain held inside their choices. One is quarantined. Thus 1,813 previously absent observations are now grouped. There are 204,676 MH and 13,044 AI observations in the 16 files. Counts in [summary](quality/summary.json) include the quarantine once. The 497 formerly accepted rows requiring review are a different set from the 497 v1 single-report review rows.

## Why equal ranks can have different scores

The [2025–26 portal](https://fe2025.mahacet.org/StaticPages/HomePage) and [2026–27 portal](https://fe2026.mahacet.org/StaticPages/HomePage) each publish separate PCM and Schedule IV (PCM or PCB) final lists for Maharashtra and All India candidature. Each also distinguishes provisional and final publications and lists additional candidature routes. The PCB filename denotes the Schedule IV list, which also contains PCM results. The [2025 brochure](https://fe2025.mahacet.org/PublicPages/Information_Brochure_UG_PG_2025_26_Final_02_07_2025.pdf?did=82533) and [2026 brochure](https://cappublicdocs2026.blob.core.windows.net/documents/PublicPages/Information_Brochure_UG_PG_2026_27_dt_2_7_2026_DHG_1_Display.pdf) discuss merit basis and tie resolution on printed pages 61–62, vacancy conversion and diploma routes on page 79, and Schedule IV from page 107. These provisions give context. A listed course, stage label or filename alone cannot identify a cell's merit list.

We read the rank, merit exam and score columns on all 60,368 pages of the [eight official final lists](../../tests/merit_sources.json). For each nonblank cutoff we checked the exact rank **and** decimal score in both lists of the same start year and report pool, with no tolerance or course-name heuristic. A numerical match corroborates a published pair. It does not identify a candidate, prove the legal route or authorize comparison. The cutoff exam label remains unchanged.

- 217,396 pairs occurred on exactly one list, 250 on both and 62 on neither. The 13 blanks were never looked up. [Review evidence](../../tests/merit_review.csv) records list pages and exam labels for exceptions and collisions. Blank list columns denote no match on that list.
- 1,490 observations share a numerical rank with a different score in 616 year/pool/rank groups. Within-report and across-round flags overlap on 151 rows. **596 groups** have every distinct pair corroborated across the two final lists. **20 groups** have at least one unresolved pair. Of the 1,490 observations, 1,468 have a final-list match and 22 have a conflicting institute score. A changed cutoff rank by itself never triggers either flag.
- No evidence establishes that a revised list, a tie-break, a defence rank or an extraction shift caused the remaining discrepancies. The supplied revision names are retained. The precise publisher-side cause and which value should govern remain unresolved.

| Cutoff evidence, physical pages | Independent check |
|---|---|
| 2025ENGG_CAP1_CutOff.pdf p. 1 and 2025ENGG_CAP2_CutOff.pdf p. 637, rank 36897 | 89.1476381 matches [PCM p. 1367](https://fe2025.mahacet.org/MeritListFiles/Final/FE2025_PCMMH_MeritList_Final.pdf#page=1367). 89.9019069 matches [Schedule IV p. 1367](https://fe2025.mahacet.org/MeritListFiles/Final/FE2025_PCBMH_MeritList_Final.pdf#page=1367). |
| 2025ENGG_CAP1_CutOff.pdf pp. 18 and 1146, rank 107036 | 64.3871019 and 67.3659780 match the respective final lists on p. 3965. The second pair occurs again in round IV. |
| 2026ENGG_CAP2_AI_CutOff.pdf p. 89, serials 1243 and 1245, rank 42814 | 67.7381531 appears in [Schedule IV p. 1280](https://cappublicdocs2026.blob.core.windows.net/meritlists/final/FE2026_PCBAI_MeritList_Final.pdf#page=1280) and 67.4572614 in [PCM p. 1281](https://cappublicdocs2026.blob.core.windows.net/meritlists/final/FE2026_PCMAI_MeritList_Final.pdf#page=1281). Both lists say JEE. Different exam spellings alone would miss this distinction. |
| 2025ENGG_CAP2_AI_CutOff.pdf p. 95 and 2025ENGG_CAP3_AI_CutOff.pdf p. 64, rank 56192 | 56.5219025 matches [Schedule IV NEET](https://fe2025.mahacet.org/MeritListFiles/Final/FE2025_PCBAI_MeritList_Final.pdf#page=2676). 54.6560737 matches [PCM JEE](https://fe2025.mahacet.org/MeritListFiles/Final/FE2025_PCMAI_MeritList_Final.pdf#page=2676). |

## Disposition of the seven old exclusions

Counts are observations and overlap. Each v1 rule excluded the whole row. V2 retains all applicable reasons and gives a critical hold priority.

| Old check and assumption | Evidence, decision and v2 impact |
|---|---|
| **Across rounds, 1,024.** One score per year, pool, printed AI exam and rank. The code pooled the year and suppressed this reason if the within-report reason existed. | The two official lists invalidate uniqueness. Compare distinct rounds explicitly and retain both flags. Include differing AI labels as a warning about comparability. 1,183 hits include 151 overlaps and eight additional AI observations. 1,164 warnings and 19 separate score holds. See rank 36897 above. |
| **Within report, 458.** Group by rank alone, even across AI exam labels. | Retain as a warning signal. Printed pairs can come from different lists, including within a page. 452 warnings and six separate score holds. See ranks 107036 and 42814. |
| **University, 297.** Missing printed value with no unique same-year, same-status evidence at choice then institute level. Assumed mandatory. | All 297 lack any such evidence and all are State Level, at institutes 03036, 03209 and 16361. Preserve null, never infer eligibility. 295 warnings and two separate score holds. Example 2025ENGG_CAP2_CutOff.pdf p. 268, choice 0303650710. The other 51,516 missing labels retain enrichment citations across both partitions. |
| **Blank AI merit, 13.** Both printed numbers absent. | Keep all as HELD under known choices. A blank cannot supply a numerical cutoff. Ten in round II and three in IV. Example 2025ENGG_CAP2_AI_CutOff.pdf p. 32, serial 448, following a different allotment for the same choice. |
| **Repeated seat context, 10.** Group by AI choice, exam, allotment and seat, or MH code, allocation, stage and category. Assumed one result. | Five AI pairs have distinct printed results, all WARNING. Each pair has one CET match and one diploma match. In 2026ENGG_CAP4_AI_CutOff.pdf p. 52, serials 726 and 727 for 0530319110 print 11.5237873 and 64.6700000. [AI PCM pp. 7080 and 7265](https://cappublicdocs2026.blob.core.windows.net/meritlists/final/FE2026_PCMAI_MeritList_Final.pdf#page=7080) identify different score bases. Preserve both. |
| **Cross-pool, 10.** Look for “All India” only in MH allocation text. Assumed incompatible with the report. | The reports describe these routes explicitly. Preserve all ten MH examples, including 2025ENGG_CAP4_CutOff.pdf p. 491, and cover AI “MH to AI” (150) and “MI to AI” (39). Example 2025ENGG_CAP4_AI_CutOff.pdf p. 1, serial 1. Of 199 hits, 186 warnings and 13 blank-merit holds. |
| **Inferred course, six.** Inherit the preceding course after a page break within an institute. | 2025ENGG_CAP2_CutOff.pdf pp. 1398–1399 has no course heading on the second page. The [institute report pp. 47–48](https://fe2025.mahacet.org/CAP-II/CAPR-II_06769.pdf#page=47) corroborates five rank, score and seat combinations under 0676961210. Keep with warnings. [Page 52](https://fe2025.mahacet.org/CAP-II/CAPR-II_06769.pdf#page=52) assigns rank 106400 to 0676961211T. The missing cutoff heading leaves the grouping ambiguous. Quarantine row 30897 with both codes and no assigned choice. |

## Additional findings that changed the release

**62 direct score disagreements.** For every pair unmatched on the corresponding final lists, we checked the [official 2025 institute allotments](https://fe2025.mahacet.org/StaticPages/frmInstituteWiseAllotmentList) by institute, round, rank, seat and programme. All 44 TFWS cases matched a separately coded TFWS variant in the allotments. All 18 MI-MH cases matched the exact choice. For every case the allotment score differs from the cutoff but agrees with a final list. The published cutoff has an explicit grouping, so retain it as HELD at that choice. Preserve all printed values and do not copy the alternative into the cutoff. Of these holds, 38 were previously unflagged.

- 2025ENGG_CAP1_CutOff.pdf p. 122, row 2942, rank 35210 prints 0.0000000. [Institute 02113 p. 6](https://fe2025.mahacet.org/CAP-I/CAPR-I_02113.pdf#page=6) and the Schedule IV list p. 1305 show 90.3969684. All 36 printed zeros survive. Their independent disagreement triggers the hold.
- 2025ENGG_CAP3_CutOff.pdf p. 839, row 9895, rank 142540 prints 51.0900880. [Institute 05433 p. 18](https://fe2025.mahacet.org/CAP-III/CAPR-III_05433.pdf#page=18) and the PCM list p. 5280 show 47.3563218. [The 68-row evidence table](../../tests/allotment_review.csv) includes all 62 disagreements and the six page-break checks, physical pages and file hashes. Only these cases received an institute-level comparison.

**37 diploma matches.** Thirty AI rows print MHT-CET despite matching a diploma entry. Seven MH rows also match diploma entries. Keep as warnings, including the five repeated contexts. The special admission route exists. The reason for each label discrepancy remains unverified.

**250 dual matches.** In 2026 AI, even identical JEE rank and score can occur on both lists. For example, 2026ENGG_CAP1_AI_CutOff.pdf p. 1, serial 11, rank 34315 and 73.5612077 match PCM p. 1025 and Schedule IV p. 1024. List assignment remains open. No inferred exam or merit-list ID has been added to any cutoff.
