"""Fast parser and audit regressions on selected actual CAP pages.

Exercise the production code against known irregular layouts and verify that
corruptions in JSON cause failures, even when row counts are unchanged. Run
with python -m unittest discover -s tests -p test_regressions.py.
"""
import sys
import unittest
from decimal import Decimal
from pathlib import Path

import pdfplumber

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import ai_pdf_extraction as ai
from experiments import pdf_extraction as mh
from experiments.cutoff_common import RAW, score_pair
if __package__:
    from .test_cutoffs import compare
else:
    from test_cutoffs import compare


class ExtractionTests(unittest.TestCase):
    """Protect the two parsers and independent audit using real page fixtures.

    Use pdfplumber page filtering to run only affected layouts. Hand-selected
    values catch heading, allocation, stage and missing-score regressions.
    """

    def test_choices_and_split_grids(self):
        """Read wrapped MH titles, a two-letter suffix and two spill grids.

        The second spill grid belongs to another course. Check exact associations
        and require that the same sheet without a parent cannot be imported.
        """
        with pdfplumber.open(RAW / "2025ENGG_CAP1_CutOff.pdf", pages=[282, 313, 1170, 1171]) as doc:
            suffix, wrapped, parent, extra = doc.pages
            rows = mh.process_page(suffix, {})
            self.assertEqual([r["rank"] for r in rows if r["course_id"] == "0303337293LK"], [147313])
            self.assertTrue(mh.process_page(wrapped, {})[0]["course_name"].endswith("Block Chain Technology)"))
            state = {}
            mh.process_page(parent, state)
            rows = mh.process_page(extra, state)
            self.assertEqual(len(rows), 8)
            self.assertEqual(rows[0]["category"], "PWDROBCS")
            self.assertEqual([(r["course_id"], r["rank"]) for r in rows[-2:]],
                             [("0627324510", 7686), ("0627324610", 9510)])
            with self.assertRaises(ValueError):
                mh.process_page(extra, {})

    def test_sparse_continuation(self):
        """Verify that a continuation with intervening blank rows preserves stages.

        Read both sheets with shared state and check the first and final rows.
        A shift across an empty cell or stage must fail the expected pairs.
        """
        with pdfplumber.open(RAW / "2026ENGG_CAP3_MH_CutOff.pdf", pages=[1071, 1072]) as doc:
            state = {}
            mh.process_page(doc.pages[0], state)
            rows = mh.process_page(doc.pages[1], state)
            self.assertEqual([(r["stage"], r["category"], r["rank"]) for r in rows],
                             [("I", "EWS", 50230), ("VII", "ORPHANN", 25218)])

    def test_vertical_break(self):
        """Check the headingless State Level grid with and without prior context.

        The preceding course permits a labelled inference for six cells. Without
        that page the parser must fail instead of assigning any course.
        """
        with pdfplumber.open(RAW / "2025ENGG_CAP2_CutOff.pdf", pages=[1398, 1399]) as doc:
            state = {}
            mh.process_page(doc.pages[0], state)
            rows = mh.process_page(doc.pages[1], state)
            self.assertEqual(len(rows), 6)
            self.assertTrue(all(r["inferred_course"] and r["course_id"] == "0676961210" for r in rows))
            with self.assertRaises(ValueError):
                mh.process_page(doc.pages[1], {})

    def test_ai_blank_and_sequence(self):
        """Compare adjacent AI rows for the same choice and different seat types.

        A blank merit remains a pair of nulls. The prior score cannot leak into
        the cell, and a discontinuity at the start of a page must raise.
        """
        with pdfplumber.open(RAW / "2025ENGG_CAP2_AI_CutOff.pdf", pages=[32]) as doc:
            rows = ai.process_page(doc.pages[0], {"next": 435})
            self.assertEqual(rows[-2]["merit_number"], 140796)
            self.assertEqual(rows[-1]["serial_no"], 448)
            self.assertEqual(rows[-1]["seat_type"], "MI")
            self.assertIsNone(rows[-1]["merit_number"])
            self.assertIsNone(rows[-1]["merit_score"])
            with self.assertRaises(ValueError):
                ai.process_page(doc.pages[0], {"next": 436})

    def test_clipped_ai_title(self):
        """Exercise AI title recovery with real MH evidence and a fake mismatch.

        Read the first AI page, preserve its shorter printed value, and confirm
        an incompatible title cannot replace evidence for the same choice.
        """
        rows = ai.extract_pdf_cutoffs(RAW / "2026ENGG_CAP4_AI_CutOff.pdf", max_pages=1)
        row = rows[8]
        self.assertEqual(row["choice_code"], "0110791110")
        printed = row["course_name"]
        ai.complete_names(rows, RAW.parent / "extracted")
        self.assertEqual(row["course_name_printed"], printed)
        self.assertEqual(row["course_name"],
                         "Computer Science and Engineering(Artificial Intelligence and Machine Learning)")
        self.assertTrue(row["course_name_source"]["file"].startswith("2026ENGG_CAP1_MH"))
        with self.assertRaises(ValueError):
            ai.complete_names([dict(row, course_name="Wrong branch")], RAW.parent / "extracted")

    def test_reject_corruption(self):
        """Prove malformed source cells and equal-length JSON substitutions fail.

        Keep a printed zero distinct from absence. Exercise type checks, missing
        fields, exact decimals, suffix preservation and category substitutions.
        """
        self.assertEqual(score_pair("1 (0.0000000)"), (1, 0))
        for value in ("1", "1 ()", "1 (100.0000001)", "1 (90.0) 2 (100.0)", "0 (55.0)"):
            with self.assertRaises(ValueError):
                score_pair(value)
        expected = dict(code="0303337293LK", category="EWS", score=Decimal("90.0000001"), rank=1)
        for bad in ({}, dict(expected, score=Decimal("90")), dict(expected, rank=True),
                    dict(expected, category="GOPENH"), dict(expected, code="0303337293L")):
            with self.assertRaises(AssertionError):
                compare(bad, expected, "test")


if __name__ == "__main__":
    unittest.main()
