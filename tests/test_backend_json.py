"""Check the final MH and AI imports against independently audited PDF rows.

Read files directly, without the builder. Reconcile all source positions,
score digits and seat dimensions, including quarantine and attached evidence.
Run via unittest discovery to catch stale, missing or silently modified data.
"""
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from jsonschema import Draft202012Validator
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


def sha(path):
    """Hash raw bytes for test_release so altered files cannot reuse a manifest."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def independent_flags():
    """Build a source-position oracle for test_release without calling the generator.

    Recompute ranks across distinct reports, repeated contexts and university
    availability directly from the audit. Read external list hits only from
    the pinned review. Return sets so the test can detect lost overlaps.
    """
    flags = defaultdict(set)
    for year in (2025, 2026):
        ranks, universities, absent = defaultdict(list), defaultdict(set), []
        for path in sorted((ROOT / "data/extracted").glob(f"{year}_*.json")):
            contexts = defaultdict(list)
            for pos, r in enumerate(read(path), 1):
                key = r["source_file"], pos
                if r["seat_pool"] == "MH":
                    rank, score = r["rank"], r["percentile"]
                    context = r["course_id"], r["stage"], r["category"], r["seat_allocation"]
                    if "All India" in r["seat_allocation"]:
                        flags[key].add("CROSS_POOL_ALLOTMENT")
                    if r.get("inferred_course"):
                        flags[key].add("INFERRED_COURSE_MAPPING")
                        if r["category"] == "TFWS":
                            flags[key].add("ALLOTMENT_CHOICE_VARIANT")
                    ids = [(r[k], r["status"]) for k in ("course_id", "college_id")]
                    if not r["home_university"]:
                        absent.append((key, ids))
                    elif not r.get("inferred_course"):
                        for name in ids:
                            universities[name].add(r["home_university"])
                else:
                    rank, score = r["merit_number"], r["merit_score"]
                    context = r["choice_code"], r["merit_exam"], r["seat_type"], r["allotment_type"]
                    if rank is None:
                        flags[key].add("MISSING_PRINTED_MERIT")
                    if r["allotment_type"] != "AI to AI":
                        flags[key].add("CROSS_POOL_ALLOTMENT")
                contexts[context].append(key)
                if rank is not None:
                    ranks[r["seat_pool"], rank].append((key, score))
            for group in contexts.values():
                if len(group) > 1:
                    for key in group:
                        flags[key].add("REPEATED_SEAT_EXAM_CONTEXT")
        for key, (course, institute) in absent:
            if len(universities[course] or universities[institute]) != 1:
                flags[key].add("UNKNOWN_HOME_UNIVERSITY")
        for group in ranks.values():
            for key, score in group:
                for other, value in group:
                    if value != score:
                        suffix = "WITHIN_REPORT" if key[0] == other[0] else "ACROSS_ROUNDS"
                        flags[key].add("RANK_SCORE_CONFLICT_" + suffix)
    with (ROOT / "tests/merit_review.csv").open(encoding="utf8") as stream:
        for r in csv.DictReader(stream):
            key = r["source"], int(r["source_row"])
            hits = [r["pcm_exam"], r["schedule_iv_exam"]]
            if not any(hits):
                flags[key].add("NO_FINAL_MERIT_MATCH")
                flags[key].add("ALLOTMENT_SCORE_DISAGREEMENT")
            if all(hits):
                flags[key].add("MULTIPLE_FINAL_MERIT_MATCHES")
            if "Diploma" in hits:
                flags[key].add("DIPLOMA_MERIT_MATCH")
    return flags


class BackendJsonTest(unittest.TestCase):
    """Validate the versioned release with unittest and JSON Schema 2020-12.

    Cross-check immutable audit positions, derived indexes, coverage and
    citations separately from structural validation. No PDF extraction or
    external downloads are needed to run these tests.
    """

    def test_rebuild(self):
        """Run the offline CLI into an empty directory for a byte-level replay.

        Compare the full generated file inventory and hashes to the release.
        A second run cannot silently re-order entries or add an import path.
        """
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            subprocess.run([sys.executable, "-B", str(ROOT / "scripts/build_cutoffs.py"),
                            "--output", directory], check=True)
            target = Path(directory)
            expected = {p.relative_to(FINAL) for p in FINAL.rglob("*.json") if p.name != "cutoffs.schema.json"}
            self.assertEqual({p.relative_to(target) for p in target.rglob("*.json")}, expected)
            for relative in expected:
                self.assertEqual(sha(target / relative), sha(FINAL / relative), str(relative))

    def test_schema(self):
        """Validate every report, example and isolated record with the same definitions.

        Use the quarantine subschema for records without an assigned choice.
        Mutate sample cutoffs in memory to prove unsafe states are rejected.
        """
        schema = read(FINAL / "cutoffs.schema.json")
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        for f in read(FINAL / "manifest.json")["files"]:
            validator.validate(read(FINAL / f["path"]))
        samples = read(FINAL / "examples.json")
        for sample in samples.values():
            validator.validate(sample)
        Draft202012Validator({"$defs": schema["$defs"], "$ref": "#/$defs/quarantine"}).validate(
            read(FINAL / "quality/quarantine.json"))
        ai = samples["AI"]
        item = ai["choices"][0]["cutoffs"][-1]
        for change in ({"quality_flags": []}, {"quality_status": "WARNING"},
                       {"quality_flags": ["UNKNOWN"]}, {"score": "0.0000000"}, {"rank": 0}):
            original = item.copy()
            item.update(change)
            self.assertFalse(validator.is_valid(ai))
            item.update(original)
        item.pop("quality_flags")
        self.assertFalse(validator.is_valid(ai))

    def test_release(self):
        """Reconstruct source rows, counts and every non-importable pointer.

        Verify each one-based identity exactly once, including the quarantined
        variant. Independently compare state totals by source, year and round.
        Check examples and review-only outputs cannot add primary observations.
        """
        manifest = read(FINAL / "manifest.json")
        examples = read(FINAL / "examples.json")
        files = manifest["files"]
        expected = {f"{y}/{y}_CAP{n}_{p}.json" for y in (2025, 2026)
                    for n in range(1, 5) for p in ("MH", "AI")}
        self.assertEqual({f["path"] for f in files}, expected)
        self.assertEqual(len(files), 16)
        self.assertEqual({p.relative_to(FINAL).as_posix() for p in FINAL.glob("20*/*.json")}, expected)
        self.assertEqual(manifest["schema_version"], 2)
        for name, value in manifest["non_import_sha256"].items():
            self.assertNotIn(name, expected)
            self.assertEqual(sha(FINAL / name), value)
        self.assertEqual(sha(ROOT / "tests/merit_sources.json"), manifest["merit_evidence_sha256"])
        self.assertEqual(sha(ROOT / "tests/allotment_review.csv"), manifest["allotment_evidence_sha256"])
        with (ROOT / "tests/allotment_review.csv").open(encoding="utf8") as stream:
            self.allotments = {(r["source"], int(r["source_row"])): r for r in csv.DictReader(stream)}
        self.assertEqual(len(self.allotments), 68)
        merit = read(ROOT / "tests/merit_sources.json")
        self.assertEqual(sha(ROOT / "tests/merit_review.csv"), merit["review_sha256"])
        self.assertEqual(merit["counts"], dict(one=217396, both=250, neither=62, blank=13))
        summary = read(FINAL / "quality/summary.json")
        self.assertEqual(summary, {key: manifest[key] for key in summary})
        isolated, = read(FINAL / manifest["quarantine_path"])
        self.assertIsNone(isolated["choice_code"])
        self.assertEqual((isolated["source_file"], isolated["cutoff"]["source_row"]),
                         ("2025ENGG_CAP2_CutOff.pdf", 30897))
        flags = independent_flags()
        evidence, cited, indexes = set(), set(), defaultdict(list)
        counts, reasons = defaultdict(Counter), defaultdict(Counter)
        zeros = 0
        for f in files:
            path = FINAL / f["path"]
            source = ROOT / "data/extracted" / path.name
            self.assertEqual(sha(path), f["sha256"])
            self.assertEqual(sha(source), f["audit_sha256"])
            self.assertEqual(sha(ROOT / "data/RAW" / f["source_file"]), f["pdf_sha256"])
            self.assertEqual(merit["audit_sha256"][path.name], f["audit_sha256"])
            doc, rows = read(path), read(source)
            pdf = doc["source_file"]
            self.assertEqual(doc["schema_version"], 2)
            for key in ("year", "round", "seat_pool", "source_file"):
                self.assertEqual(doc[key], rows[0][key])
                self.assertEqual(doc[key], f[key])
                if pdf == isolated["source_file"]:
                    self.assertEqual(isolated[key], doc[key])
            self.assertEqual(len(doc["choices"]), f["choices"])
            self.assertEqual(len({c["choice_code"] for c in doc["choices"]}), f["choices"])
            if doc["year"] == 2025 and doc["round"] == 2:
                sample = examples[doc["seat_pool"]]
                self.assertIn(sample["choices"][0], doc["choices"])
                self.assertEqual(sample, dict(doc, choices=sample["choices"]))
            for row in rows:
                if row["seat_pool"] == "MH" and not row.get("inferred_course"):
                    for k in ("course_id", "college_id"):
                        evidence.add((row["year"], pdf, row["page_number"], row[k],
                                      row["status"], row["home_university"]))
                    evidence.add((row["year"], pdf, row["page_number"], row["course_id"], row["course_name"]))
                evidence.add((row["year"], pdf, row["page_number"], row.get("college_id", row.get("institute_code")),
                              row.get("college_name", row.get("institute_name"))))
            seen = set()
            groups = [(c, c["cutoffs"], "primary") for c in doc["choices"]]
            if pdf == isolated["source_file"]:
                groups.append((isolated["audit_inference"], [isolated["cutoff"]], "quarantine"))
            for choice, items, location in groups:
                self.check_metadata(doc, choice, cited)
                self.assertTrue(items)
                for item in items:
                    pos = item["source_row"]
                    self.assertNotIn(pos, seen)
                    seen.add(pos)
                    self.check_cutoff(choice, item, rows[pos - 1])
                    zeros += item["score"] == "0.0000000"
                    expected_flags = flags.pop((pdf, pos), set())
                    self.assertEqual(item.get("quality_flags", []), sorted(expected_flags))
                    blocked = (item["rank"] is None or location == "quarantine"
                               or "NO_FINAL_MERIT_MATCH" in expected_flags)
                    state = "HELD" if blocked else "WARNING" if expected_flags else "VALID"
                    self.assertEqual(item["quality_status"], state)
                    if state != "VALID":
                        indexes[state].append(dict(source_file=pdf, source_row=pos, page_number=item["page_number"],
                                                   choice_code=choice["choice_code"] if location == "primary" else None,
                                                   location=location, quality_status=state, quality_flags=sorted(expected_flags)))
                    for bucket in (pdf, str(doc["year"]), f"{doc['year']}_CAP{doc['round']}", "total"):
                        counts[bucket][state] += 1
                        counts[bucket][location] += 1
                        if expected_flags:
                            reasons[bucket].update(expected_flags)
            self.assertEqual(seen, set(range(1, len(rows) + 1)))
        self.assertFalse(flags)
        self.assertFalse(self.allotments)
        self.assertFalse(cited - evidence, "Unverified name or home university")
        self.assertEqual(zeros, 36)
        self.assertEqual(counts["total"], Counter(primary=217720, quarantine=1,
                                                  VALID=215410, WARNING=2235, HELD=76))
        for state, path in (("WARNING", "warnings"), ("HELD", "held")):
            self.assertEqual(read(FINAL / f"quality/{path}.json"), indexes[state])
        buckets = {f["source_file"]: f for f in files}
        buckets.update(manifest["by_year"])
        buckets.update(manifest["by_round"])
        buckets["total"] = manifest
        self.assertEqual(set(buckets), set(counts))
        for key, entry in buckets.items():
            stats = counts[key]
            self.assertEqual(entry["observations"], stats["primary"])
            self.assertEqual(entry["quarantined"], stats["quarantine"])
            self.assertEqual(entry["original"], stats["primary"] + stats["quarantine"])
            self.assertEqual(entry["quality_status"], {k: stats[k] for k in ("VALID", "WARNING", "HELD")})
            self.assertEqual(entry["quality_flags"], dict(reasons[key]))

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
            if choice["home_university"] is None:
                self.assertIsNone(r["home_university"])
                self.assertIn("UNKNOWN_HOME_UNIVERSITY", item["quality_flags"])
            elif r["home_university"] is None:
                self.assertIn("home_university_source", choice)
            else:
                self.assertEqual(choice["home_university"], r["home_university"])
        dimensions = ("category", "stage", "seat_allocation") if mh else (
            "serial_no", "merit_exam", "allotment_type", "seat_type")
        for key in ("page_number", *dimensions):
            self.assertTrue(item[key])
            self.assertEqual(item[key], r[key])
        self.assertEqual(item["rank"], r["rank" if mh else "merit_number"])
        self.assertEqual(choice.get("course_name_source"), r.get("course_name_source"))
        ref = self.allotments.pop((r["source_file"], item["source_row"]), None)
        if ref:
            self.assertEqual((int(ref["rank"]), ref["score"]), (item["rank"], item["score"]))
            self.assertEqual(ref["score"] == ref["allotment_score"], bool(r.get("inferred_course")))
            self.assertEqual(item["allotment_source"], dict(file=ref["file"], page=int(ref["page"]),
                                                           choice_code=ref["choice_code"]))
            self.assertEqual(ref["seat"], "MI-MH" if r["category"] == "MI" else r["category"])
        else:
            self.assertNotIn("allotment_source", item)
        if r.get("inferred_course"):
            page = 52 if r["category"] == "TFWS" else 48 if r["category"] == "ORPHAN" else 47
            code = "0676961211T" if page == 52 else "0676961210"
            self.assertEqual(item["allotment_source"], dict(file="CAPR-II_06769.pdf", page=page, choice_code=code))
        if item["rank"] is None:
            self.assertIsNone(r["merit_score"])
            self.assertIsNone(item["score"])
            self.assertEqual(item["quality_status"], "HELD")
            return
        self.assertGreater(item["rank"], 0)
        self.assertRegex(item["score"], r"^\d{1,3}\.\d{7}$")
        self.assertEqual(Decimal(item["score"]), r["percentile" if mh else "merit_score"])


if __name__ == "__main__":
    unittest.main()
