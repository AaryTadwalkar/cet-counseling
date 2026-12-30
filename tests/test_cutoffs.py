"""Audit all historical CAP JSON files against the actual local PDFs.

The fixture inventory guards against omitted files and truncated tails. An
independent positional reader checks every field in order using exact decimals.
Run as a script to produce file-level evidence and a separate review CSV, or
use unittest discovery for a read-only audit of the existing exports.
"""
import argparse
import csv
import hashlib
import json
import re
import unittest
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

if __package__:
    from .source_reader import ai_page, join, mh_page, pages
else:
    from source_reader import ai_page, join, mh_page, pages

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "RAW"
EXPORTS = ROOT / "data" / "extracted"
# PDFium physical pages, then source rows/cells including printed empty AI merits.
EXPECTED = {
    (2025, "MH"): [(1566, 34433), (1516, 33463), (1359, 17983), (1234, 13745)],
    (2026, "MH"): [(1580, 36059), (1540, 34391), (1415, 19839), (1275, 14764)],
    (2025, "AI"): [(138, 1927), (125, 1748), (104, 1452), (97, 1353)],
    (2026, "AI"): [(144, 2004), (126, 1753), (106, 1472), (96, 1335)],
}


def require(ok, message):
    """Raise a diagnostic on any audit failure, including under python -O.

    Both the command and unittest entry points use this check so optimized
    execution cannot disable verification or publish a false success report.
    """
    if not ok:
        raise AssertionError(message)


def compare(actual, expected, where):
    """Check one exported object against independent evidence in validate_file.

    Include JSON types, optional fields and exact decimal values. Explain the
    first discrepancy with its physical location instead of silently coercing it.
    """
    require(type(actual) is dict and actual.keys() == expected.keys(),
            f"{where} unexpected fields or missing row: {actual}")
    for field, value in expected.items():
        other = actual[field]
        if type(other) is not type(value) or other != value:
            raise AssertionError(f"{where} {field}: expected {value!r}, got {other!r}")


def review_rows(rows, ai):
    """Flag source ambiguities for the report without erasing any observations.

    Group by the printed matching dimensions and independently by merit number.
    A repeated number may come from different merit lists. These are review
    signals, not claims of publisher error. Return reasons by JSON row index.
    """
    reasons, contexts, ranks = defaultdict(list), defaultdict(list), defaultdict(list)
    for i, row in enumerate(rows):
        if ai:
            key = tuple(row[k] for k in ("choice_code", "merit_exam", "allotment_type", "seat_type"))
            rank, score = row["merit_number"], row["merit_score"]
            if rank is None:
                reasons[i].append("blank printed merit")
        else:
            key = tuple(row[k] for k in ("course_id", "seat_allocation", "stage", "category"))
            rank, score = row["rank"], row["percentile"]
            if row.get("inferred_course"):
                reasons[i].append("course inferred from preceding page")
            if "All India" in row["seat_allocation"]:
                reasons[i].append("MH seat allocated to All India candidate")
        contexts[key].append(i)
        if rank is not None:
            ranks[rank].append((i, score))
    for group in contexts.values():
        if len(group) > 1:
            for i in group:
                reasons[i].append("repeated seat and exam context")
    for group in ranks.values():
        if len({score for _, score in group}) > 1:
            for i, _ in group:
                reasons[i].append("same rank with different scores")
    return reasons


def validate_file(path, output, year, pool, number, titles, institutes, review):
    """Compare a complete export with the PDF and accumulate source references.

    MH files are read first so printed AI prefixes can be checked against the
    earliest independently observed full title for that year and choice. Verify
    headers, coverage, serial order and every row before recording file hashes.
    """
    ai = pool == "AI"
    raw = output.read_bytes()
    rows = json.loads(raw, parse_float=Decimal)
    require(type(rows) is list, f"Expected an array in {output}")
    prior, counts = {}, Counter()
    title = "All India Seats" if ai else "Maharashtra & Minority Seats"
    roman = ("I", "II", "III", "IV")[number - 1]
    for page_no, runs in enumerate(pages(path), 1):
        where = f"{path.name} page {page_no}"
        counts["pages"] += 1
        stages = sum(text == "Stage" for _, _, text in runs)
        if ai or stages:
            heading = join([o for o in runs if o[1] > (510 if ai else 760)])
            require(title in heading and f"{year}-{(year+1)%100}" in heading
                    and re.search(rf"CAP Round -? ?{roman}\b", heading), f"{where} title: {heading}")
        if ai:
            require(f"Page {page_no} of {EXPECTED[year, pool][number-1][0]}" in join(runs),
                    f"{where} printed pagination")
            expected = list(ai_page(runs, year))
            counts["tables"] += 1
        else:
            expected, prior = mh_page(runs, year, prior)
            counts["tables"] += stages
            if not stages:
                counts["continuation_pages"] += 1
                counts["continuation_cells"] += len(expected)
            require(len(expected) == sum(bool(re.fullmatch(r"\(\d+\.\d+\)", t.strip()))
                                         for _, _, t in runs), f"{where} score coverage")
        require(expected, f"{where} empty")
        for item in expected:
            index = counts["rows"]
            require(index < len(rows), f"{where} missing row {index+1}")
            if ai:
                require(item["serial_no"] == index + 1, f"{where} serial gap")
                code = item["choice_code"]
                require(item["institute_name"] in institutes[year, item["institute_code"]],
                        f"{where} unknown institute for {code}")
                full, filename, page = titles[year, code]
                printed = item["course_name"]
                require(full.startswith(printed), f"{where} incompatible course for {code}")
                if printed != full:
                    item.update(course_name=full, course_name_printed=printed,
                                course_name_source={"file": filename, "page": page})
                    counts["expanded_titles"] += 1
                if item["merit_number"] is None:
                    counts["blank_merits"] += 1
            elif not item.get("inferred_course"):
                key = year, item["course_id"]
                first = titles.setdefault(key, (item["course_name"], path.name, page_no))
                require(first[0] == item["course_name"], f"{where} conflicting choice {key}")
                institutes[year, item["college_id"]].add(item["college_name"])
            expected_row = dict(item, year=year, round=number, seat_pool=pool,
                                source_file=path.name, page_number=page_no)
            compare(rows[index], expected_row, f"{where} row {index+1}")
            counts["rows"] += 1
    require((counts["pages"], counts["rows"]) == EXPECTED[year, pool][number-1]
            and counts["rows"] == len(rows), f"{path.name} wrong coverage {counts} vs {len(rows)}")
    flagged = review_rows(rows, ai)
    counts["review_rows"] = len(flagged)
    for i, reasons in sorted(flagged.items()):
        row = rows[i]
        review.append([path.name, row["page_number"], i+1, row.get("choice_code", row.get("course_id")),
                       row.get("merit_number", row.get("rank")), row.get("merit_score", row.get("percentile")),
                       " | ".join(reasons)])
    return dict(source=path.name, pdf_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                json_sha256=hashlib.sha256(raw).hexdigest(), **counts)


def audit(directory=EXPORTS):
    """Check all years, rounds and pools for both the CLI and regression suite.

    Require exactly the named year/round/pool exports and process MH before AI. Return report
    objects only after every document has passed so partial audits cannot pass.
    """
    sources = list(RAW.glob("*.pdf"))
    names = {f"{year}_CAP{n}_{pool}.json" for year, pool in EXPECTED for n in range(1, 5)}
    require(len(sources) == 16 and names == {p.name for p in directory.glob("*.json")},
            "Expected all 16 PDF/JSON pairs, without extras")
    titles, institutes, report, review = {}, defaultdict(set), [], []
    for year, pool in EXPECTED:
        for number in range(1, 5):
            path, = [p for p in sources if p.name.startswith(f"{year}ENGG_CAP{number}_")
                     and ("_AI_" in p.name) == (pool == "AI")]
            result = validate_file(path, directory / f"{year}_CAP{number}_{pool}.json", year, pool, number,
                                   titles, institutes, review)
            report.append(result)
            print(f"PASS {path.name} {result['pages']} pages {result['rows']} rows", flush=True)
    return report, review


class CorpusTest(unittest.TestCase):
    """Run the independent full-corpus audit under standard unittest discovery.

    This read-only test uses the checked-in PDFs and materialized JSON without
    requiring a separate test framework or modifying the validation evidence.
    """

    def test_all_outputs(self):
        """Verify all fixture pairs using audit and propagate any source mismatch.

        Invocation through unittest loads existing exports and returns success
        only if every row of every page has independently matched.
        """
        audit()


def main():
    """Run the audit directly and write reproducible evidence for reviewers.

    Accept a staged export directory and a report directory. Record file hashes,
    coverage and one-based row locators for ambiguous observations after success.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--exports", type=Path, default=EXPORTS)
    parser.add_argument("--reports", type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    report, review = audit(args.exports)
    args.reports.mkdir(exist_ok=True, parents=True)
    (args.reports / "validation.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    with (args.reports / "review.csv").open("w", encoding="utf8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["source", "page", "row_1based", "choice_code", "rank", "score", "reason"])
        writer.writerows(review)
    print(f"{len(report)} files passed, {len(review)} source rows flagged for review")


if __name__ == "__main__":
    main()
