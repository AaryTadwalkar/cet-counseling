"""Check the final MH and AI imports against independently audited PDF rows.

Read files directly, without the builder. Reconcile all source positions,
score digits and seat dimensions, including exclusions and attached evidence.
Run via unittest discovery to catch stale, missing or silently modified data.
"""
import csv
import hashlib
import json
import unittest
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "data/json"


def read(path):
    """Decode a contract or audit document for the release test.

    Read source numbers exactly and reject duplicate object keys before they
    can silently overwrite a value during normal JSON decoding.
    """
    def unique(pairs):
        """Check every JSON object parsed by read and return its unchanged fields.

        Comparing the pair count to the dictionary size detects repeated keys
        in headers, grouped choices, nested evidence and held observations.
        """
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError(f"Duplicate JSON key in {path}")
        return result

    return json.loads(path.read_text(encoding="utf8"), parse_float=Decimal, object_pairs_hook=unique)


class BackendJsonTest(unittest.TestCase):
    """Reconcile the import contract with verified evidence under unittest.

    Check complementary sets for held and exported records. Follow citations
    to the cited report and page instead of accepting guessed replacements.
    """

    def test_release(self):
        """Validate inventory and reconstruct each source observation exactly once.

        Check cross-round rank consistency, trace every admitted field back to
        its source, and ensure the review CSV is fully excluded. Assert the
        expected release sizes so an accidental filter cannot pass silently.
        """
        manifest = read(FINAL / "manifest.json")
        examples = read(FINAL / "examples.json")
        files = manifest["files"]
        expected = {f"{y}/{y}_CAP{n}_{p}.json" for y in (2025, 2026)
                    for n in range(1, 5) for p in ("MH", "AI")}
        self.assertEqual({f["path"] for f in files}, expected)
        self.assertEqual(len(files), 16)
        self.assertEqual({p.relative_to(FINAL).as_posix() for p in FINAL.glob("20*/*.json")}, expected)
        held = defaultdict(dict)
        holdfile = FINAL / "quality/held.json"
        self.assertEqual(hashlib.sha256(holdfile.read_bytes()).hexdigest(), manifest["held_sha256"])
        for entry in read(holdfile):
            pdf = entry["observation"]["source_file"]
            pos = entry["source_row"]
            self.assertNotIn(pos, held[pdf])
            self.assertTrue(entry["reasons"])
            held[pdf][pos] = entry
        with (ROOT / "tests/review.csv").open(encoding="utf8") as stream:
            for flag in csv.DictReader(stream):
                self.assertIn(int(flag["row_1based"]), held[flag["source"]])
        evidence, cited, ranks = set(), set(), {}
        total = 0
        for f in files:
            path = FINAL / f["path"]
            source = ROOT / "data/extracted" / path.name
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), f["sha256"])
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), f["audit_sha256"])
            doc, rows = read(path), read(source)
            pdf = doc["source_file"]
            self.assertEqual(f["source_file"], pdf)
            for key in ("year", "round", "seat_pool", "source_file"):
                self.assertEqual(doc[key], rows[0][key])
            self.assertEqual(len(doc["choices"]), f["choices"])
            self.assertEqual(len({c["choice_code"] for c in doc["choices"]}), f["choices"])
            if doc["year"] == 2026 and doc["round"] == 4:
                self.assertEqual(examples[doc["seat_pool"]], dict(doc, choices=doc["choices"][:1]))
            seen = set(held[pdf])
            self.assertEqual(len(seen), f["held"])
            for pos, entry in held[pdf].items():
                original = rows[pos - 1]
                self.assertEqual(entry["observation"], {
                    k: str(v) if isinstance(v, Decimal) else v for k, v in original.items()})
            for row in rows:
                if row["seat_pool"] == "MH" and not row.get("inferred_course"):
                    for k in ("course_id", "college_id"):
                        evidence.add((row["year"], pdf, row["page_number"], row[k],
                                      row["status"], row["home_university"]))
                    evidence.add((row["year"], pdf, row["page_number"], row["course_id"], row["course_name"]))
                evidence.add((row["year"], pdf, row["page_number"], row.get("college_id", row.get("institute_code")),
                              row.get("college_name", row.get("institute_name"))))
            for choice in doc["choices"]:
                self.assertTrue(choice["cutoffs"])
                self.check_metadata(doc, choice, cited)
                for cutoff in choice["cutoffs"]:
                    pos = cutoff["source_row"]
                    self.assertNotIn(pos, seen)
                    seen.add(pos)
                    r = rows[pos - 1]
                    self.check_cutoff(choice, cutoff, r)
                    key = (doc["year"], doc["seat_pool"], cutoff.get("merit_exam"), cutoff["rank"])
                    self.assertEqual(ranks.setdefault(key, cutoff["score"]), cutoff["score"])
            self.assertEqual(seen, set(range(1, len(rows)+1)))
            self.assertEqual(len(rows) - len(held[pdf]), f["observations"])
            total += f["observations"]
        self.assertFalse(cited - evidence, "Unverified name or home university")
        self.assertEqual((total, sum(map(len, held.values()))), (215907, 1814))
        self.assertEqual((manifest["observations"], manifest["held"]), (total, 1814))

    def check_metadata(self, doc, choice, cited):
        """Collect exact external citations for the release test to verify.

        Require nonempty field values. Bind every expanded label to its own
        choice or institute and each university to a matching status and year.
        """
        for key in ("choice_code", "institute_code", "institute_name", "course_name"):
            self.assertTrue(choice[key].strip())
        for key in ("institute_name", "course_name", "home_university"):
            ref = choice.get(key + "_source")
            if ref:
                if key == "home_university":
                    self.assertIn(ref["matched_code"], (choice["choice_code"], choice["institute_code"]))
                    context = (ref["matched_code"], choice["status"])
                else:
                    self.assertTrue(choice[key].startswith(choice[key + "_printed"]))
                    context = (choice["choice_code" if key == "course_name" else "institute_code"],)
                cited.add((doc["year"], ref["file"], ref["page"], *context, choice[key]))

    def check_cutoff(self, choice, item, r):
        """Match one flattened observation to the PDF audit in test_release.

        Check exact numeric and textual equivalence, including legitimate zeros,
        and require the correct pool-specific fields and enrichment references.
        """
        mh = r["seat_pool"] == "MH"
        self.assertEqual(choice["choice_code"], r["course_id" if mh else "choice_code"])
        self.assertEqual(choice["institute_code"], r["college_id" if mh else "institute_code"])
        self.assertEqual(choice.get("institute_name_printed", choice["institute_name"]),
                         r["college_name" if mh else "institute_name"])
        self.assertEqual(choice["course_name"], r["course_name"])
        self.assertEqual(choice.get("course_name_printed"), r.get("course_name_printed"))
        if mh:
            self.assertEqual(choice["status"], r["status"])
            self.assertTrue(choice["home_university"])
            if r["home_university"] is None:
                self.assertIn("home_university_source", choice)
            else:
                self.assertEqual(choice["home_university"], r["home_university"])
        dimensions = ("category", "stage", "seat_allocation") if mh else (
            "serial_no", "merit_exam", "allotment_type", "seat_type")
        for key in ("page_number", *dimensions):
            self.assertTrue(item[key])
            self.assertEqual(item[key], r[key])
        self.assertEqual(item["rank"], r["rank" if mh else "merit_number"])
        self.assertGreater(item["rank"], 0)
        self.assertRegex(item["score"], r"^\d{1,3}\.\d{7}$")
        self.assertEqual(Decimal(item["score"]), r["percentile" if mh else "merit_score"])


if __name__ == "__main__":
    unittest.main()
