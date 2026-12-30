"""Read Maharashtra and minority CAP tables, including horizontal continuations.

Resolve institute, choice, status and allocation above each grid. Pair stage
rows with category columns and return one JSON observation per occupied cell.
A spill page inherits only an immediately preceding grid with matching row edges.
"""
import re
from pathlib import Path

if __package__:
    from .cutoff_common import extract, run, score_pair
else:
    from cutoff_common import extract, run, score_pair


def context(lines: list[dict], top: float, prior: dict | None) -> dict:
    """Resolve the heading block for one normal table in process_page.

    Find the nearest choice above the grid and join all wrapped title lines up
    to Status. Later grids can repeat only the allocation. Keep home university
    separate where printed. A trailing State Level grid can follow a page
    break after the same college's university grids. Flag that inference.
    """
    above = [line["text"].strip() for line in lines if line["bottom"] <= top]
    college, = [s for s in above if re.match(r"^\d{5} - ", s)]
    starts = [i for i, s in enumerate(above) if re.match(r"^\d{10}[A-Z]* - ", s)]
    if not starts:
        if (prior and above[-2:] == [college, "State Level"]
                and college == f"{prior['college_id']} - {prior['college_name']}"
                and prior["seat_allocation"].startswith("Other Than Home University Seats")):
            return dict(prior, seat_allocation="State Level", inferred_course=True)
        raise ValueError("No unambiguous preceding course")
    start = starts[-1]
    end = next(i for i in range(start + 1, len(above)) if above[i].startswith("Status:"))
    college_id, college_name = college.split(" - ", 1)
    code, name = " ".join(above[start:end]).split(" - ", 1)
    status, _, university = above[end].removeprefix("Status:").strip().partition(" Home University : ")
    allocation = above[-1]
    if not code.startswith(college_id) or not status or not name or not college_name:
        raise ValueError(f"Invalid metadata for {code}")
    if allocation != "State Level" and "Seats Allotted to" not in allocation:
        raise ValueError(f"Unknown allocation {allocation!r}")
    return dict(college_id=college_id, college_name=college_name, course_id=code,
                course_name=name, status=status, home_university=university or None,
                seat_allocation=allocation)


def process_page(page, previous: dict) -> list[dict]:
    """Turn pdfplumber grids into records for extract_pdf_cutoffs.

    On ordinary pages column zero contains the stages. Wide tables print
    extra columns on the next sheet without stages or headings. Match all
    horizontal row boundaries to a wide grid on the prior sheet, using every
    column of the continuation. Preserve its actual page number via extract.
    """
    lines = page.extract_text_lines(return_chars=False)
    normal = any(re.match(r"^\d{5} - ", line["text"]) for line in lines)
    rows, wide = [], {}
    tables = page.find_tables()
    if normal and len(tables) != sum("Stage" in line["text"].split() for line in lines):
        raise ValueError("Stage headings and detected grids disagree")
    for table in tables:
        header, *body = table.extract()
        edges = tuple(round(row.bbox[1], 1) for row in table.rows) + (round(table.bbox[3], 1),)
        if normal:
            meta = context(lines, table.bbox[1], previous.get("last"))
            wide["last"] = meta
            stages = [" ".join(row[0].split()) for row in body]
            if header[0] or not all(stages):
                raise ValueError("Invalid stage column")
            if table.bbox[2] > page.width - 65:
                wide[edges] = meta, stages
        else:
            if edges not in previous or table.bbox[0] >= 20:
                raise ValueError("Unmatched horizontal continuation")
            meta, stages = previous.pop(edges)
        first = 1 if normal else 0
        categories = ["".join(cell.split()) for cell in header[first:]]
        if not categories or not all(categories) or len(set(categories)) != len(categories):
            raise ValueError(f"Invalid categories {categories}")
        before = len(rows)
        for stage, row in zip(stages, body, strict=True):
            for category, cell in zip(categories, row[first:], strict=True):
                if cell is None:
                    raise ValueError("Missing grid cell")
                if cell.strip():
                    rank, percentile = score_pair(cell)
                    rows.append(dict(meta, stage=stage, category=category,
                                     rank=rank, percentile=percentile))
        if len(rows) == before:
            raise ValueError("Empty cutoff table")
    previous.clear()
    previous.update(wide)
    return rows


def extract_pdf_cutoffs(pdf_path: Path, max_pages: int | None = None) -> list[dict]:
    """Read a local MH file for the CLI and tests, optionally limiting a preview.

    The shared reader checks provenance and passes consecutive pages to the
    table parser. Return ordered observations without writing any files.
    """
    return extract(pdf_path, "MH", process_page, max_pages)


if __name__ == "__main__":
    run("MH", extract_pdf_cutoffs)
