"""Shared CAP file handling for the two command-line importers.

Parse filename provenance once, check printed scores, release each pdfplumber
page after use and replace a JSON array only after the full file succeeds.
Each row remains traceable when combined with rows from other rounds.
"""
import argparse
import json
import re
from decimal import Decimal
from pathlib import Path
from tempfile import NamedTemporaryFile

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "RAW"
OUTPUT = ROOT / "data" / "extracted"


def source(path: Path) -> dict:
    """Decode one local filename for both importers, retaining the revision.

    The older Maharashtra files omit the pool marker. Reject unknown naming
    patterns so an unrecognised source cannot silently enter the wrong pool.
    """
    match = re.fullmatch(r"(\d{4})ENGG_CAP([1-4])(?:_(MH|AI))?_CutOff(?:_V\d+)?\.pdf", path.name)
    if not match:
        raise ValueError(f"Unexpected source name {path.name}")
    year, number, pool = match.groups()
    return dict(year=int(year), round=int(number), seat_pool=pool or "MH", source_file=path.name)


def score_pair(text: str) -> tuple[int, float]:
    """Parse a complete rank and bracketed decimal from either layout.

    Keep JSON numbers compatible with the original exports. Check their
    serialized decimal value before returning so no digits can be rounded away.
    A missing score fails and a printed zero remains zero.
    """
    match = re.fullmatch(r"\s*(\d+)\s+\((\d+\.\d+)\)\s*", text)
    if not match or int(match[1]) < 1:
        raise ValueError(f"Malformed cutoff {text!r}")
    score = Decimal(match[2])
    if not 0 <= score <= 100 or Decimal(str(float(score))) != score:
        raise ValueError(f"Invalid or lossy score {text!r}")
    return int(match[1]), float(score)


def extract(path: Path, pool: str, parse_page, max_pages: int | None = None) -> list[dict]:
    """Drive either page parser, enriching its rows with physical page and source.

    Pass only small context between pages. Close page caches eagerly for long
    MH reports and fail with source location if a page yields no evidence.
    """
    meta = source(path)
    if meta["seat_pool"] != pool:
        raise ValueError(f"Expected {pool} PDF, got {path.name}")
    rows, state = [], {}
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages[:max_pages]:
            try:
                result = parse_page(page, state)
                if not result:
                    raise ValueError("No cutoffs")
                rows.extend({**meta, "page_number": page.page_number, **row} for row in result)
            except Exception as exc:
                raise ValueError(f"{path.name} page {page.page_number}: {exc}") from exc
            finally:
                page.close()
    if not rows:
        raise ValueError(f"No data in {path}")
    return rows


def export_name(path: Path) -> str:
    """Name a CLI export using year, CAP round and explicit report pool.

    Source names vary across years. The complete original filename, including
    the revision, stays inside the data while both readers use one JSON name.
    """
    meta = source(path)
    return f"{meta['year']}_CAP{meta['round']}_{meta['seat_pool']}.json"


def save_to_json(records: list[dict], output_path: Path) -> None:
    """Stage the CLI's complete UTF-8 array beside its destination.

    Indent fields for inspection. Rename only after closing the
    temporary file, leaving existing exports intact on serialization errors.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = NamedTemporaryFile("w", dir=output_path.parent, encoding="utf8", newline="\n", delete=False)
    try:
        with tmp:
            json.dump(records, tmp, ensure_ascii=False, allow_nan=False, indent=2)
            tmp.write("\n")
        Path(tmp.name).replace(output_path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def run(pool: str, importer, finalize=None) -> None:
    """Run an importer as a script on named PDFs or its complete local pool.

    Select the output directory with --output so tests can stage candidate
    files. An optional finalizer can reconcile labels with staged evidence
    before writing. Print the observed count for each successful array.
    """
    parser = argparse.ArgumentParser(description=f"Extract {pool} CAP cutoffs")
    parser.add_argument("pdfs", nargs="*", type=Path)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    paths = args.pdfs or [p for p in sorted(RAW.glob("*.pdf")) if source(p)["seat_pool"] == pool]
    if not paths:
        parser.error(f"No {pool} PDFs in {RAW}")
    if len({export_name(p) for p in paths}) != len(paths):
        parser.error("Select only one revision of each year, round and pool")
    for path in paths:
        rows = importer(path)
        if finalize:
            finalize(rows, args.output)
        save_to_json(rows, args.output / export_name(path))
        print(path.name, len(rows), flush=True)
