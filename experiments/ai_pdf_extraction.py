from pathlib import Path
from typing import Any
from venv import logger
import pdfplumber
import json
ROOT = Path(__file__).resolve().parent.parent

pdf_path = ROOT / "data" / "RAW" / "2026ENGG_CAP4_AI_CutOff.pdf"

records = []
def save_to_json(records: list[dict[str, Any]], output_path: Path) -> None:
    """Saves records to a JSON file, ensuring parent directories exist."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=4, ensure_ascii=False)
    logger.info(f"Successfully saved {len(records)} records to {output_path}")
expected_header = [
    "Sr. No",
    "All India Merit",
    "Choice Code",
    "Institute Name",
    "Course Name",
    "Merit Exam",
    "Type",
    "Seat Type"
]


def clean_text(value):
    if value is None:
        return None

    return " ".join(value.split())


with pdfplumber.open(pdf_path) as pdf:

    for page in pdf.pages:

        found = False
        page_count = 0

        for table in page.find_tables():

            column_boundaries = sorted({
                x
                for cell in table.rows[0].cells
                if cell
                for x in (cell[0], cell[2])
            })

            extracted_tables = page.crop(table.bbox).extract_tables({
                "vertical_strategy": "explicit",
                "explicit_vertical_lines": column_boundaries,
                "horizontal_strategy": "lines"
            })

            for table_data in extracted_tables:

                if not table_data:
                    continue

                header = [clean_text(cell) for cell in table_data[0]]

                if header != expected_header:
                    continue

                found = True

                for row in table_data[1:]:

                    if len(row) != 8:
                        raise ValueError(
                            f"Invalid row on page {page.page_number}: {row}"
                        )

                    row = [clean_text(cell) for cell in row]

                    merit_number = int(row[1].split()[0].replace(",", ""))
                    merit_score = float(row[1].split()[1].strip("()"))

                    institute_code, institute_name = row[3].split(" - ", 1)

                    record = {
                        "serial_no": int(row[0].replace(",", "")),
                        "all_india_merit": row[1],
                        "merit_number": merit_number,
                        "merit_score": merit_score,
                        "choice_code": row[2],
                        "institute_code": institute_code,
                        "institute_name": institute_name,
                        "course_name": row[4],
                        "merit_exam": row[5],
                        "allotment_type": row[6],
                        "seat_type": row[7]
                    }

                    records.append(record)
                    page_count += 1

        if not found:
            raise ValueError(
                f"No matching table on page {page.page_number}"
            )

        print(f"Page {page.page_number}: {page_count} records extracted")


print("Total records:", len(records))

# Validate completeness for this specific PDF
assert len(records) == 1335, "Incorrect record count"

serial_numbers = [record["serial_no"] for record in records]

assert serial_numbers == list(range(1, 1336)), \
    "Missing, duplicate or out-of-order serial numbers"

print("Extraction validation passed.")

save_to_json(records, ROOT / "data" / "extracted" / "2026ENGG_CAP4_AI_CutOff.json")