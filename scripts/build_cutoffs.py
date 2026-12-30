"""Build a historical backend dataset from independently audited CAP exports.

Verify the PDF and extraction hashes, index same-year evidence, then group
unambiguous observations by exact choice code. Preserve the original location
of every value. Emit 16 import documents, a manifest, examples and held rows.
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
    for each rank within a report pool, separating the printed AI exam labels.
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
                scores[r["seat_pool"], r.get("merit_exam"), rank].add(r.get("percentile", r.get("merit_score")))
    return names, universities, {key for key, values in scores.items() if len(values) > 1}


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
        return {}, "inconsistent institute names"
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
                return fields, "no unique same-year home university for this status"
            university, ref = next(iter(options.items()))
            fields.update(home_university=university, home_university_source=dict(ref, matched_code=key))
    return fields, None


def group(rows, refs, flags, held):
    """Partition one report into choice groups and explicitly held rows.

    Use the original one-based array position before filtering. Preserve both
    seat layouts, encode scores as exact seven-place strings and refuse to
    round. Return the import document and keep all excluded rows in held.
    """
    names, universities, conflicts = refs
    first = rows[0]
    meta = {k: first[k] for k in ("year", "round", "seat_pool", "source_file")}
    choices = {}
    for pos, r in enumerate(rows, 1):
        rank = r.get("rank", r.get("merit_number"))
        score = r.get("percentile", r.get("merit_score"))
        reasons = list(flags.get(pos, []))
        if (r["seat_pool"], r.get("merit_exam"), rank) in conflicts and "same rank with different scores" not in reasons:
            reasons.append("rank has different scores across rounds")
        header, issue = choice_fields(r, names, universities)
        if issue:
            reasons.append(issue)
        if reasons:
            held.append(dict(source_row=pos, reasons=reasons,
                             observation={k: str(v) if isinstance(v, Decimal) else v for k, v in r.items()}))
            continue
        if not rank or score is None or not 0 <= score <= 100 or Decimal(f"{score:.7f}") != score:
            raise ValueError(f"Unreviewed invalid merit in {meta} row {pos}")
        code = header["choice_code"]
        if code not in choices:
            choices[code] = dict(header, cutoffs=[])
        elif any(choices[code].get(k) != v for k, v in header.items()):
            raise ValueError(f"Conflicting choice {code}")
        detail = ("category", "stage", "seat_allocation") if r["seat_pool"] == "MH" else (
            "serial_no", "merit_exam", "allotment_type", "seat_type")
        cutoff = dict(source_row=pos, page_number=r["page_number"], rank=rank, score=f"{score:.7f}")
        cutoff.update({k: r[k] for k in detail})
        choices[code]["cutoffs"].append(cutoff)
    return dict(schema_version=1, **meta, choices=list(choices.values()))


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
    if len(checks) != 16 or {p.name for p in (ROOT / "data/RAW").glob("*.pdf")} != checks.keys():
        raise ValueError("Unexpected source inventory")
    held, entries, examples = [], [], {}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp)
        for year in (2025, 2026):
            inputs = read_inputs(year, checks, flags)
            refs = references(inputs)
            for filename, rows in inputs.items():
                before = len(held)
                doc = group(rows, refs, flags[rows[0]["source_file"]], held)
                total = sum(len(c["cutoffs"]) for c in doc["choices"])
                if total + len(held) - before != len(rows) or not total:
                    raise ValueError(f"Unreconciled {filename}")
                relative = f"{year}/{filename}"
                write(stage / relative, doc)
                check = checks[doc["source_file"]]
                entries.append(dict(path=relative, sha256=digest(stage / relative),
                                    source_file=doc["source_file"], pdf_sha256=check["pdf_sha256"],
                                    audit_sha256=check["json_sha256"], choices=len(doc["choices"]),
                                    observations=total, held=len(held) - before))
                if year == 2026 and doc["round"] == 4:
                    examples[doc["seat_pool"]] = dict(doc, choices=[doc["choices"][0]])
        summary = dict(schema_version=1, purpose="historical_cutoffs", files=entries,
                       observations=sum(e["observations"] for e in entries), held=len(held),
                       reasons=Counter(s for item in held for s in item["reasons"]))
        write(stage / "quality/held.json", held)
        write(stage / "examples.json", examples)
        summary["held_sha256"] = digest(stage / "quality/held.json")
        write(stage / "manifest.json", summary)
        for path in sorted(stage.rglob("*.json"), key=lambda p: p.name == "manifest.json"):
            output = destination / path.relative_to(stage)
            output.parent.mkdir(parents=True, exist_ok=True)
            path.replace(output)
    print(f"{len(entries)} files, {summary['observations']} observations, {len(held)} held")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=FINAL)
    build(parser.parse_args().output)
