"""Independent source reader for the 2025 and 2026 regression fixtures.

Use PDFium text drawing positions and content order, independent of pdfplumber's
line detection and table reconstruction. Decode all named fields, stage rows,
category columns and decimal pairs. Return expected observations page by page.
"""
import re
from bisect import bisect
from decimal import Decimal

import pypdfium2 as pdfium


def pages(path):
    """Yield positioned text runs for validate_file, releasing each physical page.

    The text matrix gives a stable baseline even for glyphs of different heights.
    Coordinates use PDF points from the bottom left, unlike pdfplumber's top origin.
    """
    with pdfium.PdfDocument(path) as doc:
        for page in doc:
            try:
                text = page.get_textpage()
                runs = []
                for obj in page.get_objects(filter=[pdfium.raw.FPDF_PAGEOBJ_TEXT], textpage=text):
                    matrix = obj.get_matrix()
                    runs.append((round(matrix.e, 2), round(matrix.f, 2), obj.extract()))
                yield runs
            finally:
                page.close()


def join(runs):
    """Reassemble fragments for both reference readers in drawing order.

    Keep spaces inside text objects and add a word break at a wrapped line.
    Collapse typographic padding so the result can be compared with JSON.
    """
    parts = []
    last = None
    for _, y, text in runs:
        if last is not None and abs(y - last) > 2:
            parts.append(" ")
        parts.append(text)
        last = y
    # PDFium marks a printed line-end hyphen (e.g. "Tal- Phaltan") with U+0002.
    return " ".join("".join(parts).replace("\x02", "-").split())


def ai_page(runs, year):
    """Reconstruct AI rows for validate_file from serial baselines and column bands.

    Translate the 2025 template to 2026 coordinates. Use printed serial numbers,
    not exported row counts, to locate rows. Consume all text in each column
    including wrapped names and distinguish an empty merit band from zero.
    """
    dx, dy = (6.7, -9.95) if year == 2025 else (0, 0)
    body = [(x - dx, y - dy, t) for x, y, t in runs if 100 < y - dy < 465 and t.strip()]
    levels = sorted({y for x, y, t in body if x < 85}, reverse=True)
    for level in levels:
        columns = [[] for _ in range(8)]
        for x, y, t in body:
            if -19 < y - level < 5:
                columns[bisect([85, 160, 228, 505, 619, 696, 755], x)].append((x, y, t))
        serial, pair, code, institute, course, exam, kind, seat = map(join, columns)
        college, name = institute.split(" - ", 1)
        rank = score = None
        if pair:
            rank, score = pair.split()
            rank, score = int(rank), Decimal(score.strip("()"))
        yield dict(serial_no=int(serial.replace(",", "")), merit_number=rank, merit_score=score,
                   choice_code=code, institute_code=college, institute_name=name,
                   course_name=course, merit_exam=exam, allotment_type=kind, seat_type=seat)


def grid(runs, year, carried=None):
    """Decode a single MH block for mh_page using type and position of each run.

    Group category fragments by their printed column pitch, stages by baseline,
    and pair ranks with their own bracketed scores. For horizontal spills only,
    use stage positions from the prior sheet. Return stage positions and cells.
    """
    left = 14.5 if carried else 68
    pitch = 51.25 if year == 2025 else 55.9
    headings, stages, cells = {}, {}, []
    baseline = runs[0][1]
    for x, y, text in runs:
        value = text.strip()
        if not value:
            continue
        col = int((x - left) // pitch)
        if baseline - y < 12:
            headings[col] = headings.get(col, "") + value
        elif x < left:
            if value in ("PWD", "Defence"):
                stages[min(stages, key=lambda b: abs(b - y))] += " " + value
            else:
                stages[y] = value
        elif value.isdigit():
            cells.append([x, y, col, int(value)])
        elif re.fullmatch(r"\(\d+\.\d+\)", value):
            if not cells or len(cells[-1]) != 4 or x != cells[-1][0] or not 6 < cells[-1][1] - y < 12:
                raise ValueError(f"Orphan score {value}")
            cells[-1].append(Decimal(value[1:-1]))
        else:
            raise ValueError(f"Unexpected table text {value!r}")
    result = []
    for x, y, col, rank, score in cells:
        stage, = [name for b, name in (carried or stages).items() if abs(b - y) < 3]
        result.append(dict(category=headings[col], stage=stage, rank=rank, percentile=score))
    if not result or set(headings.values()) != {row["category"] for row in result}:
        raise ValueError("Unreconciled table columns")
    return stages, result


def mh_page(runs, year, prior):
    """Reconstruct MH pages for validate_file from PDF drawing order.

    Each ordinary grid ends with the separately drawn Stage label. Read heading
    objects before that grid, retaining a course across allocations. A horizontal
    continuation has no Stage and matches by category baseline. Return observations
    and a map for resolving the next page, including the last course if needed.
    """
    stops = [i for i, (_, _, text) in enumerate(runs) if text == "Stage"]
    result, current = [], {}
    if not stops:
        start = 0
        while start < len(runs):
            baseline = runs[start][1]
            meta, stages = prior[baseline]
            end = start + 1
            while end < len(runs) and runs[end][1] >= min(stages) - 15:
                end += 1
            _, cells = grid(runs[start:end], year, stages)
            result.extend(dict(meta, **cell) for cell in cells)
            start = end
        return result, current

    start = next(i for i, (x, y, _) in enumerate(runs) if x == 18.25 and y > 735)
    end = next(i for i in range(start, stops[0]) if runs[i][0] in (17.5, 28.75))
    college, name = join(runs[start:end]).split(" - ", 1)
    start = end
    meta = None
    for stop in stops:
        section = runs[start:stop]
        alloc = next(i for i, (x, _, _) in enumerate(section) if x == 28.75)
        if alloc:
            status_at = next(i for i, (_, _, s) in enumerate(section) if s.startswith("Status:"))
            code, course = join(section[:status_at]).split(" - ", 1)
            info = join(section[status_at:alloc]).split(":", 1)[1].strip()
            fields = re.split(r"\s*Home University\s*:\s*", info)
            meta = dict(college_id=college, college_name=name, course_id=code,
                        course_name=course, status=fields[0],
                        home_university=fields[1] if len(fields) == 2 else None)
        elif meta is None:
            if college != prior["last"]["college_id"]:
                raise ValueError("Course carried between institutes")
            meta = dict(prior["last"], inferred_course=True)
        first = next(i for i in range(alloc + 1, len(section))
                     if section[i][1] < section[alloc][1] - 15)
        meta = dict(meta, seat_allocation=join(section[alloc:first]))
        stages, cells = grid(section[first:], year)
        current[section[first][1]] = meta, stages
        current["last"] = meta
        result.extend(dict(meta, **cell) for cell in cells)
        start = stop + 1
    return result, current
