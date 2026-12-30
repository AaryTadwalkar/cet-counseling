"""Build a historical backend dataset from independently audited CAP exports.

Verify the PDF and extraction hashes, index same-year evidence, then group
attributable observations by exact choice code. Preserve the original location
of every value. Emit 16 import documents, a manifest, examples and non-importable quality indexes.
"""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "extracted"
FINAL = ROOT / "data" / "json"


def digest(path):
    """Return a file's SHA-256 for source checks and the final manifest.

    Read the actual bytes in binary mode so even formatting changes invalidate
    references to an earlier audited export.
    """
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, value):
    """Serialize one staged document for build, preserving readable field order.

    Create parents on demand, reject non-finite numbers and use UTF-8 with LF.
    Each successful call leaves a complete, indented JSON file.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf8", newline="\n") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def read_inputs(year, checks, flags):
    """Load one year's eight verified files for build, keeping row order.

    Validate the report, both file hashes, year, round and pool. A missing or
    stale audit stops the build before any destination file can be replaced.
    """
    inputs = {}
    for number in range(1, 5):
        for pool in ("MH", "AI"):
            path = SOURCE / f"{year}_CAP{number}_{pool}.json"
            rows = json.loads(path.read_text(encoding="utf8"), parse_float=Decimal)
            pdf = rows[0]["source_file"]
            check = checks[pdf]
            if (digest(path) != check["json_sha256"] or len(rows) != check["rows"]
                    or digest(ROOT / "data" / "RAW" / pdf) != check["pdf_sha256"]
                    or len(flags[pdf]) != check["review_rows"]
                    or any((r["year"], r["round"], r["seat_pool"], r["source_file"])
                           != (year, number, pool, pdf) for r in rows)):
                raise ValueError(f"Audit mismatch for {path.name}")
            inputs[path.name] = rows
    return inputs


def references(inputs):
    """Collect same-year evidence for the grouping pass in build.

    Index university values by choice and by institute, both with matching
    status. Preserve a source page for each distinct value. Record every score
    for each rank within a report pool, with its round. Numeric collisions
    trigger review even across distinct printed exam labels.
    """
    names, universities, scores = defaultdict(dict), defaultdict(dict), defaultdict(set)
    for rows in inputs.values():
        for r in rows:
            ref = {"file": r["source_file"], "page": r["page_number"]}
            code = r.get("college_id", r.get("institute_code"))
            names[code].setdefault(r.get("college_name", r.get("institute_name")), ref)
            if r.get("home_university") and not r.get("inferred_course"):
                for key in (r["course_id"], code):
                    universities[key, r["status"]].setdefault(r["home_university"], ref)
            rank = r.get("rank", r.get("merit_number"))
            if rank is not None:
                scores[r["seat_pool"], rank].add((r["round"], r.get("percentile", r.get("merit_score"))))
    return names, universities, {key: values for key, values in scores.items() if len({s for _, s in values}) > 1}


def choice_fields(row, names, universities):
    """Create one choice header and return any unresolved metadata issue.

    Expand only exact institute-name prefixes with one consistent longest
    same-year spelling. Prefer a university printed for the exact choice,
    then a unique same-status institute reference. Never borrow a future year.
    """
    code = row.get("college_id", row.get("institute_code"))
    title = row.get("college_name", row.get("institute_name"))
    choice = row.get("course_id", row.get("choice_code"))
    longest = max(names[code], key=len)
    if not all(longest.startswith(name) for name in names[code]):
        raise ValueError(f"Inconsistent institute names for {code}")
    fields = dict(choice_code=choice, institute_code=code, institute_name=longest,
                  course_name=row["course_name"])
    if longest != title:
        fields.update(institute_name_printed=title, institute_name_source=names[code][longest])
    if "course_name_printed" in row:
        fields.update(course_name_printed=row["course_name_printed"],
                      course_name_source=row["course_name_source"])
    if row["seat_pool"] == "MH":
        fields.update(status=row["status"], home_university=row["home_university"])
        if not row["home_university"]:
            for key in (choice, code):
                options = universities[key, row["status"]]
                if options:
                    break
            if len(options) != 1:
                return fields, "UNKNOWN_HOME_UNIVERSITY"
            university, ref = next(iter(options.items()))
            fields.update(home_university=university, home_university_source=dict(ref, matched_code=key))
    return fields, None


# Legacy single-report signals remain independently reproducible by the PDF audit.
REASONS = {
    "same rank with different scores": "RANK_SCORE_CONFLICT_WITHIN_REPORT",
    "blank printed merit": "MISSING_PRINTED_MERIT",
    "repeated seat and exam context": "REPEATED_SEAT_EXAM_CONTEXT",
    "MH seat allocated to All India candidate": "CROSS_POOL_ALLOTMENT",
    "course inferred from preceding page": "INFERRED_COURSE_MAPPING",
}
BLOCKING = {"MISSING_PRINTED_MERIT", "ALLOTMENT_CHOICE_VARIANT", "ALLOTMENT_SCORE_DISAGREEMENT"}


def merit_evidence(checks):
    """Read the sparse official-list comparison once for build.

    Bind the review to the exact audited arrays and CSV bytes. Index only
    the rows needing inspection by PDF and original position. Unreviewed
    source revisions fail here rather than inheriting stale decisions.
    """
    folder = ROOT / "tests"
    path = folder / "merit_review.csv"
    sources = json.loads((folder / "merit_sources.json").read_bytes())
    if (digest(path) != sources["review_sha256"] or
            sorted(sources["audit_sha256"].values()) != sorted(c["json_sha256"] for c in checks.values())):
        raise ValueError("Refresh merit evidence for these audit files")
    with path.open(encoding="utf8") as stream:
        evidence = {(r["source"], int(r["source_row"])): r for r in csv.DictReader(stream)}
    with (folder / "allotment_review.csv").open(encoding="utf8") as stream:
        for ref in csv.DictReader(stream):
            record = evidence[ref["source"], int(ref["source_row"])]
            if "allotment" in record or any(record[k] != ref[k] for k in ("rank", "score")):
                raise ValueError("Duplicate or stale institute comparison")
            record["allotment"] = ref
    return evidence


def classify(row, item, reasons, conflicts, evidence):
    """Attach all applicable review flags to one cutoff in group.

    Compare different scores at the same numerical rank, never changes in
    cutoff rank. Check the two final-list columns independently. A match is
    evidence only. Check missing pairs and inferred headings against reviewed
    institute allotments. Return True only for an unsafe choice assignment.
    """
    rank, score = item["rank"], item["score"]
    pairs = conflicts.get((row["seat_pool"], rank), ())
    if any(rd != row["round"] and value != Decimal(score) for rd, value in pairs):
        reasons.add("RANK_SCORE_CONFLICT_ACROSS_ROUNDS")
    if row.get("allotment_type") in ("MH to AI", "MI to AI"):
        reasons.add("CROSS_POOL_ALLOTMENT")
    if evidence:
        if (int(evidence["rank"]), evidence["score"]) != (rank, score):
            raise ValueError(f"Stale merit comparison {evidence}")
        exams = [evidence[key] for key in ("pcm_exam", "schedule_iv_exam") if evidence[key]]
        if not exams:
            reasons.add("NO_FINAL_MERIT_MATCH")
        if len(exams) > 1:
            reasons.add("MULTIPLE_FINAL_MERIT_MATCHES")
        if "Diploma" in exams:
            reasons.add("DIPLOMA_MERIT_MATCH")
    elif pairs:
        raise ValueError("Missing final-list check for a rank collision")
    if any(rd == row["round"] and value != Decimal(score) for rd, value in pairs):
        reasons.add("RANK_SCORE_CONFLICT_WITHIN_REPORT")
    if row.get("inferred_course") or "NO_FINAL_MERIT_MATCH" in reasons:
        ref = (evidence or {}).get("allotment")
        if not ref or ref["seat"] != ("MI-MH" if row["category"] == "MI" else row["category"]):
            raise ValueError("Unreviewed allotment or mismatched seat")
        if ref["allotment_score"] != score:
            reasons.add("ALLOTMENT_SCORE_DISAGREEMENT")
        # A printed cutoff header remains authoritative for grouping. Only
        # an inferred header can leave the cutoff choice unresolved.
        if row.get("inferred_course") and ref["choice_code"] != row["course_id"]:
            reasons.add("ALLOTMENT_CHOICE_VARIANT")
        item["allotment_source"] = dict(file=ref["file"], page=int(ref["page"]), choice_code=ref["choice_code"])
    item["quality_status"] = "HELD" if reasons & BLOCKING else "WARNING" if reasons else "VALID"
    if reasons:
        item["quality_flags"] = sorted(reasons)
    return "ALLOTMENT_CHOICE_VARIANT" in reasons


def group(rows, refs, flags, evidence, quarantine):
    """Build one report and isolate only the unresolved choice variant.

    Preserve one-based source identity, pool-specific details and exact
    seven-place strings. Allow only printed AI blanks as paired nulls.
    Keep attributed holds in their choice. Quarantine stores the raw
    inference separately from the corroborating allotment evidence.
    """
    names, universities, conflicts = refs
    meta = {k: rows[0][k] for k in ("year", "round", "seat_pool", "source_file")}
    choices = {}
    for pos, r in enumerate(rows, 1):
        rank = r.get("rank", r.get("merit_number"))
        score = r.get("percentile", r.get("merit_score"))
        reasons = {REASONS[label] for label in flags.get(pos, [])}
        blank = "MISSING_PRINTED_MERIT" in reasons
        if blank:
            if r["seat_pool"] != "AI" or rank is not None or score is not None:
                raise ValueError(f"Unexpected merit blank in {meta} row {pos}")
        elif not rank or score is None or not 0 <= score <= 100 or Decimal(f"{score:.7f}") != score:
            raise ValueError(f"Invalid merit in {meta} row {pos}")
        detail = ("category", "stage", "seat_allocation") if r["seat_pool"] == "MH" else (
            "serial_no", "merit_exam", "allotment_type", "seat_type")
        item = dict(source_row=pos, page_number=r["page_number"], rank=rank,
                    score=None if blank else f"{score:.7f}")
        item.update({k: r[k] for k in detail})
        header, issue = choice_fields(r, names, universities)
        if issue:
            reasons.add(issue)
        if classify(r, item, reasons, conflicts, evidence.get((r["source_file"], pos))):
            quarantine.append(dict(**meta, choice_code=None, audit_inference=header, cutoff=item))
            continue
        code = header["choice_code"]
        if code not in choices:
            choices[code] = dict(header, cutoffs=[])
        elif any(choices[code].get(k) != v for k, v in header.items()):
            raise ValueError(f"Conflicting choice {code}")
        choices[code]["cutoffs"].append(item)
    return dict(schema_version=2, **meta, choices=list(choices.values()))


def summarize(doc, isolated, indexes):
    """Derive per-report counts and non-importable pointers for build.

    Visit the primary and quarantine partitions exactly once. Count HELD
    across both and record the quarantine subset explicitly. Multiple reasons
    increment several flag counts but only one state. Never copy scores into
    the review indexes.
    """
    primary = [(c["choice_code"], item) for c in doc["choices"] for item in c["cutoffs"]]
    states, flags = Counter(VALID=0, WARNING=0, HELD=0), Counter()
    for code, item in primary + [(None, entry["cutoff"]) for entry in isolated]:
        status = item["quality_status"]
        states[status] += 1
        if status != "VALID":
            flags.update(item["quality_flags"])
            indexes[status].append(dict(source_file=doc["source_file"], choice_code=code,
                                        location="primary" if code else "quarantine",
                                        **{k: item[k] for k in ("source_row", "page_number",
                                                                "quality_status", "quality_flags")}))
    return dict(original=states.total(), observations=len(primary), quarantined=len(isolated),
                quality_status=states, quality_flags=flags)


def aggregate(entries):
    """Combine disjoint report summaries for build by year, round or release.

    Sum partition sizes separately from state and flag counters. Return
    ordinary JSON-ready totals including zero state counts.
    """
    result = {key: sum(e[key] for e in entries) for key in ("original", "observations", "quarantined")}
    for key in ("quality_status", "quality_flags"):
        counts = Counter()
        for entry in entries:
            counts.update(entry[key])
        result[key] = counts
    return result


def build(destination):
    """Publish a reproducible set from the local audit for CLI use.

    Stage all files together, count each input exactly once and publish the
    manifest last. Readers can reject an interrupted update by comparing hashes.
    A changed source or inconsistent review file stops before publication.
    """
    checks = {c["source"]: c for c in json.loads((ROOT / "tests/validation.json").read_text())}
    flags = defaultdict(dict)
    with (ROOT / "tests/review.csv").open(encoding="utf8") as stream:
        for r in csv.DictReader(stream):
            flags[r["source"]][int(r["row_1based"])] = r["reason"].split(" | ")
    if (len(checks) != 16 or {p.name for p in (ROOT / "data/RAW").glob("*.pdf")} != checks.keys()
            or set(flags) - checks.keys() or len(list(SOURCE.glob("*.json"))) != 16):
        raise ValueError("Unexpected source inventory")
    evidence = merit_evidence(checks)
    quarantine, entries, examples = [], [], {}
    indexes = {"HELD": [], "WARNING": []}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp)
        for year in (2025, 2026):
            inputs = read_inputs(year, checks, flags)
            refs = references(inputs)
            for filename, rows in inputs.items():
                before = len(quarantine)
                doc = group(rows, refs, flags[rows[0]["source_file"]], evidence, quarantine)
                counts = summarize(doc, quarantine[before:], indexes)
                if counts["original"] != len(rows) or not counts["observations"]:
                    raise ValueError(f"Unreconciled {filename}")
                relative = f"{year}/{filename}"
                write(stage / relative, doc)
                check = checks[doc["source_file"]]
                entries.append(dict(path=relative, year=year, round=doc["round"], seat_pool=doc["seat_pool"],
                                    sha256=digest(stage / relative), source_file=doc["source_file"],
                                    pdf_sha256=check["pdf_sha256"], audit_sha256=check["json_sha256"],
                                    choices=len(doc["choices"]), **counts))
                if year == 2025 and doc["round"] == 2:
                    code = "0321219110" if doc["seat_pool"] == "AI" else "0303651310"
                    sample, = [c for c in doc["choices"] if c["choice_code"] == code]
                    examples[doc["seat_pool"]] = dict(doc, choices=[sample])
        totals = dict(schema_version=2, **aggregate(entries))
        totals["by_year"] = {str(y): aggregate([e for e in entries if e["year"] == y]) for y in (2025, 2026)}
        totals["by_round"] = {f"{y}_CAP{rd}": aggregate([e for e in entries if (e["year"], e["round"]) == (y, rd)])
                              for y in (2025, 2026) for rd in range(1, 5)}
        extras = {"examples.json": examples, "quality/held.json": indexes["HELD"],
                  "quality/warnings.json": indexes["WARNING"], "quality/summary.json": totals,
                  "quality/quarantine.json": quarantine}
        for path, value in extras.items():
            write(stage / path, value)
        manifest = dict(**totals, purpose="historical_cutoffs", files=entries,
                        quarantine_path="quality/quarantine.json",
                        non_import_sha256={path: digest(stage / path) for path in extras},
                        merit_evidence_sha256=digest(ROOT / "tests/merit_sources.json"),
                        allotment_evidence_sha256=digest(ROOT / "tests/allotment_review.csv"))
        write(stage / "manifest.json", manifest)
        for path in sorted(stage.rglob("*.json"), key=lambda p: p.name == "manifest.json"):
            output = destination / path.relative_to(stage)
            output.parent.mkdir(parents=True, exist_ok=True)
            path.replace(output)
    print(f"{len(entries)} files, {totals['observations']} primary, {len(quarantine)} quarantined",
          dict(totals["quality_status"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=FINAL)
    build(parser.parse_args().output)
