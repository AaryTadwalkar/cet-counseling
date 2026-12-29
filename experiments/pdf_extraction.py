import json
import logging
import re
from pathlib import Path
from typing import Any
import pdfplumber

# Configure logging for production visibility
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# Pre-compiled regex patterns for better performance
COLLEGE_PATTERN = re.compile(r"^\d{5}\s+-\s+")
COURSE_PATTERN = re.compile(r"^\d{10}[A-Z]?\s+-\s+")


def extract_college_metadata(lines: list[dict[str, Any]], page_number: int) -> tuple[str, str]:
    """Extracts the single college ID and name from the page lines."""
    college_headings = [
        line["text"] for line in lines if COLLEGE_PATTERN.match(line["text"])
    ]
    if len(college_headings) != 1:
        raise ValueError(
            f"Page {page_number}: Expected 1 college heading, found {len(college_headings)}"
        )
    college_id, college_name = college_headings[0].split(" - ", 1)
    return college_id.strip(), college_name.strip()


def find_course_headings(lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Finds all course heading line objects on the page."""
    return [line for line in lines if COURSE_PATTERN.match(line["text"])]


def match_table_to_course(
    table_top: float, course_headings: list[dict[str, Any]], page_number: int
) -> dict[str, Any]:
    """Finds the closest course heading located vertically above a given table."""
    preceding_courses = [
        line for line in course_headings if line["bottom"] <= table_top
    ]
    if not preceding_courses:
        raise ValueError(f"Page {page_number}: No preceding course heading found for table")
    
    # Return the heading with the largest 'top' value (closest to the table)
    return max(preceding_courses, key=lambda line: line["top"])


def extract_context_metadata(
    lines: list[dict[str, Any]],
    course_bottom: float,
    table_top: float,
    page_number: int,
) -> tuple[str, str]:
    """Extracts course status and seat allocation text between the heading and table."""
    context_lines = [
        line["text"].strip()
        for line in lines
        if course_bottom <= line["top"] and line["bottom"] <= table_top
    ]
    
    if not context_lines:
        raise ValueError(f"Page {page_number}: Missing context lines above table")

    status = next((text for text in context_lines if text.startswith("Status:")), None)
    if status is None:
        raise ValueError(f"Page {page_number}: Missing 'Status:' line above table")

    seat_allocation = context_lines[-1]
    return status, seat_allocation


def parse_table_records(
    table: pdfplumber.table.Table,
    college_id: str,
    college_name: str,
    course_id: str,
    course_name: str,
    status: str,
    seat_allocation: str,
    page_number: int,
) -> list[dict[str, Any]]:
    """Extracts and normalizes all cutoff cells from a single table."""
    table_data = table.extract()
    if not table_data or len(table_data) < 2:
        raise ValueError(f"Page {page_number}: Empty or malformed table for course {course_id}")

    headers = [h.strip() if h else "" for h in table_data[0]]
    rows = table_data[1:]
    records = []

    for row in rows:
        if len(row) != len(headers):
            raise ValueError(f"Page {page_number}: Header and row length mismatch")

        stage = row[0].strip() if row[0] else ""
        for i in range(1, len(row)):
            category = headers[i]
            cutoff = row[i]

            if not cutoff or not cutoff.strip():
                continue

            parts = cutoff.strip().splitlines()
            if len(parts) != 2:
                raise ValueError(f"Page {page_number}: Unexpected cutoff format: '{cutoff}'")

            rank = int(parts[0].strip())
            percentile = float(parts[1].strip().strip("()"))

            records.append(
                {
                    "college_id": college_id,
                    "college_name": college_name,
                    "course_id": course_id,
                    "course_name": course_name,
                    "status": status,
                    "seat_allocation": seat_allocation,
                    "stage": stage,
                    "category": category,
                    "rank": rank,
                    "percentile": percentile,
                    "page_number": page_number,
                }
            )
    return records


def process_page(page: pdfplumber.page.Page) -> list[dict[str, Any]]:
    """Orchestrates extraction for a single PDF page."""
    lines = page.extract_text_lines()
    tables = page.find_tables()
    page_num = page.page_number

    if not tables:
        logger.warning(f"Page {page_num}: No tables found. Skipping.")
        return []

    college_id, college_name = extract_college_metadata(lines, page_num)
    course_headings = find_course_headings(lines)
    page_records = []

    for table in tables:
        table_top = table.bbox[1]
        course_heading = match_table_to_course(table_top, course_headings, page_num)
        
        course_id, course_name = [
            part.strip() for part in course_heading["text"].split(" - ", 1)
        ]
        if not course_id.startswith(college_id):
            raise ValueError(
                f"Page {page_num}: Course code {course_id} does not match college {college_id}"
            )

        status, seat_allocation = extract_context_metadata(
            lines, course_heading["bottom"], table_top, page_num
        )

        table_records = parse_table_records(
            table=table,
            college_id=college_id,
            college_name=college_name,
            course_id=course_id,
            course_name=course_name,
            status=status,
            seat_allocation=seat_allocation,
            page_number=page_num,
        )
        page_records.extend(table_records)

    return page_records


def extract_pdf_cutoffs(pdf_path: Path, max_pages: int | None = None) -> list[dict[str, Any]]:
    """Processes the PDF file and returns all normalized cutoff records."""
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found at: {pdf_path}")

    all_records = []
    with pdfplumber.open(pdf_path) as pdf:
        pages_to_process = pdf.pages[:max_pages] if max_pages else pdf.pages
        logger.info(f"Processing {len(pages_to_process)} pages from {pdf_path.name}...")

        for page in pages_to_process:
            try:
                records = process_page(page)
                all_records.extend(records)
            except Exception as e:
                logger.error(f"Failed to process Page {page.page_number}: {e}")
                raise

    return all_records


def save_to_json(records: list[dict[str, Any]], output_path: Path) -> None:
    """Saves records to a JSON file, ensuring parent directories exist."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=4, ensure_ascii=False)
    logger.info(f"Successfully saved {len(records)} records to {output_path}")


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent
    pdf_path = root_dir / "data" / "RAW" / "2026ENGG_CAP4_MH_CutOff.pdf"
    output_path = root_dir / "data" / "extracted" / "2026ENGG_CAP4_MH_CutOff.json"

    # Set max_pages=None to process the entire PDF
    records = extract_pdf_cutoffs(pdf_path)

    if records:
        logger.info(f"Sample record: {records[0]}")
        save_to_json(records, output_path)
    else:
        logger.warning("No records extracted.")


if __name__ == "__main__":
    main()
