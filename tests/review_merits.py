"""Reproduce the offline v2 merit cross-check using eight public final lists.

The optional CLI reads local official PDFs with PyMuPDF and checks numeric
rank, exam and score columns. It emits a sparse review CSV and list digests.
No candidate identifiers or personal attributes are exported. The regular
build consumes this small evidence snapshot without requiring the large PDFs.
"""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = {2025: "https://fe2025.mahacet.org/MeritListFiles/Final",
        2026: "https://cappublicdocs2026.blob.core.windows.net/meritlists/final"}


def read_list(path, pool):
    """Read one fixed final-list layout for review and validate every rank.

    PyMuPDF words give the left edge and baseline for each printed value.
    Pair the three columns by vertical position and require contiguous ranks.
    Return rank to (score, exam, physical page), rejecting layout changes.
    """
    import pymupdf

    ai = pool == "AI"
    rank_edge = 50 if "2026_PCMMH" in path.name else 80
    result = {}
    with pymupdf.open(path) as doc:
        for page_no, page in enumerate(doc, 1):
            words = page.get_text("words")
            ranks = [(y, int(s)) for x, y, _, _, s, *_ in words
                     if x < rank_edge and y > 126 and s.isdigit()]
            scores = [(y, s) for x, y, _, _, s, *_ in words
                      if (305 < x < 355 if ai else 553 < x < 595) and re.fullmatch(r"\d+\.\d+", s)]
            exams = [(y, s) for x, y, _, _, s, *_ in words if (251 < x < 304 if ai else 502 < x < 556)
                     and s in {"MHT-CET-PCM", "MHT-CET-PCB", "NEET", "JEE", "Diploma", "D.Voc."}]
            if not ranks:
                raise ValueError(f"Missing ranks in {path.name} page {page_no}")
            for (y, rank), (z, score) in zip(ranks, scores, strict=True):
                exam, = [label for line, label in exams if abs(line - y) < 1]
                if rank != len(result) + 1 or abs(y - z) >= 1:
                    raise ValueError(f"Misaligned merit list {path.name} page {page_no}")
                result[rank] = score, exam, page_no
    return result


def review(directory, output):
    """Compare the four year/pool partitions and save only review evidence.

    Called by the optional CLI with the official files under their published
    names. Check both final lists without inferring the route from the course.
    Retain hits for collisions, exceptional lists and source-review rows.
    Blank merits have no pair to look up. Output hashes bind the CSV to the
    original inputs so new revisions require a deliberate review.
    """
    with (ROOT / "tests/review.csv").open(encoding="utf8") as stream:
        review_keys = {(r["source"], int(r["row_1based"])) for r in csv.DictReader(stream)}
    sources, counts, evidence, audits = {}, Counter(), [], {}
    for year, base in BASE.items():
        for pool in ("MH", "AI"):
            lists = []
            for group in ("PCM", "PCB"):
                name = f"FE{year}_{group}{pool}_MeritList_Final.pdf"
                path = directory / name
                index = read_list(path, pool)
                sources[name] = dict(url=f"{base}/{name}", sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                     ranks=len(index), pages=index[len(index)][2])
                lists.append(index)
            pairs = defaultdict(set)
            rows = []
            for path in sorted((ROOT / "data/extracted").glob(f"{year}_CAP*_{pool}.json")):
                raw = path.read_bytes()
                audits[path.name] = hashlib.sha256(raw).hexdigest()
                for pos, r in enumerate(json.loads(raw, parse_float=Decimal), 1):
                    rank = r.get("rank", r.get("merit_number"))
                    if rank is None:
                        counts["blank"] += 1
                        continue
                    score = r.get("percentile", r.get("merit_score"))
                    pairs[rank].add(score)
                    rows.append((r["source_file"], pos, rank, score))
            for pdf, pos, rank, score in rows:
                cells = []
                for index in lists:
                    value, exam, page = index.get(rank, (None, None, None))
                    cells.extend((page, exam) if value and Decimal(value) == score else ("", ""))
                matches = int(bool(cells[0])) + int(bool(cells[2]))
                counts[("neither", "one", "both")[matches]] += 1
                if (matches != 1 or "Diploma" in cells or "D.Voc." in cells
                        or len(pairs[rank]) > 1 or (pdf, pos) in review_keys):
                    evidence.append((pdf, pos, rank, f"{score:.7f}", *cells))
    output.mkdir(parents=True, exist_ok=True)
    csv_path = output / "merit_review.csv"
    with csv_path.open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["source", "source_row", "rank", "score", "pcm_page", "pcm_exam",
                         "schedule_iv_page", "schedule_iv_exam"])
        writer.writerows(evidence)
    summary = dict(lists=sources, audit_sha256=audits, counts=counts,
                   review_sha256=hashlib.sha256(csv_path.read_bytes()).hexdigest())
    (output / "merit_sources.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8", newline="\n")
    print(counts, len(evidence), "review rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    review(args.directory, args.output)
