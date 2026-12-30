"""Read the eight-column All India CAP lists into traceable JSON records.

Use header boundaries to repair incomplete vertical rules, verify serial order
across pages, and separate merit number from exam-specific score. Preserve
printed blank merits as null pairs and keep repeated choices in distinct seats.
"""
import json
import re
from pathlib import Path

if __package__:
    from .cutoff_common import extract, run, score_pair
else:
    from cutoff_common import extract, run, score_pair

HEADER = ["Sr. No", "All India Merit", "Choice Code", "Institute Name",
          "Course Name", "Merit Exam", "Type", "Seat Type"]


def process_page(page, state: dict) -> list[dict]:
    """Read one AI grid for extract_pdf_cutoffs and advance the serial counter.

    Some last rows have broken borders. Extend the header's column lines
    through the table before reading any cell. Reject merged or malformed
    fields, distinguish printed blanks from absent cells and check page order.
    """
    table, = page.find_tables()
    boundaries = sorted({x for cell in table.rows[0].cells if cell for x in (cell[0], cell[2])})
    grid, = page.crop(table.bbox).extract_tables({
        "vertical_strategy": "explicit",
        "explicit_vertical_lines": boundaries,
        "horizontal_strategy": "lines",
    })
    if [" ".join(s.split()) for s in grid[0]] != HEADER:
        raise ValueError(f"Unexpected AI header {grid[0]}")
    records = []
    for row in grid[1:]:
        if len(row) != 8 or any(s is None or (i != 1 and not s.strip()) for i, s in enumerate(row)):
            raise ValueError(f"Missing AI field {row}")
        serial, merit, choice, institute, course, exam, kind, seat = (" ".join(s.split()) for s in row)
        number = int(serial.replace(",", ""))
        if number != state.get("next", 1):
            raise ValueError(f"Out-of-sequence serial {number}")
        state["next"] = number + 1
        code, name = institute.split(" - ", 1)
        if not re.fullmatch(r"\d{10}[A-Z]*", choice) or code != choice[:5] or not name:
            raise ValueError(f"Invalid institute or choice {institute}, {choice}")
        rank, score = score_pair(merit) if merit else (None, None)
        records.append(dict(serial_no=number, merit_number=rank, merit_score=score,
                            choice_code=choice, institute_code=code, institute_name=name,
                            course_name=course, merit_exam=exam, allotment_type=kind, seat_type=seat))
    return records


def extract_pdf_cutoffs(pdf_path: Path, max_pages: int | None = None) -> list[dict]:
    """Return the ordered AI rows for CLI or test use without import side effects.

    Start each document with a fresh serial sequence, add its provenance via
    the shared reader and optionally stop after a requested preview page count.
    """
    return extract(pdf_path, "AI", process_page, max_pages)


def complete_names(rows: list[dict], directory: Path) -> None:
    """Expand clipped AI titles in-place for the CLI using local MH evidence.

    Match only within the same year and exact choice code, including suffixes.
    Require one consistent full title and an exact prefix. Retain the printed
    text and the first matching MH file/page. Standalone AI extraction without
    MH files retains the source text and explicitly warns about clipped names.
    """
    titles = {}
    year = rows[0]["year"]
    for path in sorted(directory.glob(f"{year}ENGG_CAP*.json")):
        if "_AI_" in path.name:
            continue
        for row in json.loads(path.read_text(encoding="utf8")):
            if row["seat_pool"] != "MH" or row["year"] != year or row.get("inferred_course"):
                continue
            code, title = row["course_id"], row["course_name"]
            known = titles.setdefault(code, (title, row["source_file"], row["page_number"]))
            if known[0] != title:
                raise ValueError(f"Conflicting MH titles for {code}")
    if not titles:
        print("No matching MH exports. AI titles may be clipped in the source.")
        return
    for row in rows:
        code = row["choice_code"]
        if code not in titles:
            raise ValueError(f"Missing {year} MH reference for {code}. Extract all MH rounds first.")
        title, filename, page = titles[code]
        printed = row["course_name"]
        if not title.startswith(printed):
            raise ValueError(f"Conflicting AI and MH titles for {code}")
        if title != printed:
            row.update(course_name=title, course_name_printed=printed,
                       course_name_source={"file": filename, "page": page})


if __name__ == "__main__":
    run("AI", extract_pdf_cutoffs, complete_names)
