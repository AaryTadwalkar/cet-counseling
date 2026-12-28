from pathlib import Path
import pdfplumber
import re
import json

ROOT = Path(__file__).resolve().parent.parent
pdf_path = ROOT / "data" / "2026ENGG_CAP4_MH_CutOff.pdf"

college_pattern = r"^\d{5}\s+-\s+"
course_pattern = r"^\d{10}\s+-\s+"

records_cap_4_26 = []


with pdfplumber.open(pdf_path) as pdf:

    for page in pdf.pages[:3]:

        lines = page.extract_text_lines()
        tables = page.find_tables()

        # 1. Extract college metadata once per page

        college_headings = [
            line["text"]
            for line in lines
            if re.match(college_pattern, line["text"])
        ]

        if len(college_headings) != 1:
            raise ValueError(
                f"Page {page.page_number}: Expected one college heading"
            )

        college_id, college_name = college_headings[0].split(" - ", 1)

        # 2. Identify all course headings on the page

        course_headings = [
            line
            for line in lines
            if re.match(course_pattern, line["text"])
        ]

        # 3. Process each table independently

        for table in tables:

            table_top = table.bbox[1]

            preceding_courses = [
                line
                for line in course_headings
                if line["bottom"] <= table_top
            ]

            if not preceding_courses:
                raise ValueError(
                    f"Page {page.page_number}: No preceding course heading"
                )

            course_heading = max(
                preceding_courses,
                key=lambda line: line["top"]
            )

            course_id, course_name = course_heading["text"].split(" - ", 1)

            if not course_id.startswith(college_id):
                raise ValueError("Course and college code mismatch")

            # 4. Extract text between course heading and table

            context_lines = [
                line["text"]
                for line in lines
                if course_heading["bottom"] <= line["top"]
                and line["bottom"] <= table_top
            ]

            status = None

            for text in context_lines:

                if text.startswith("Status:"):
                    status = text
                    break

            if status is None:
                raise ValueError(
                    f"Page {page.page_number}: Missing course status"
                )

            seat_allocation = context_lines[-1]

            # 5. Extract table contents

            table_data = table.extract()

            if not table_data:
                raise ValueError("Empty table")

            headers = table_data[0]
            rows = table_data[1:]

            # 6. Normalize cutoff records

            for row in rows:

                if len(row) != len(headers):
                    raise ValueError("Header and row length mismatch")

                stage = row[0]

                for i in range(1, len(row)):

                    category = headers[i]
                    cutoff = row[i]

                    if not cutoff or not cutoff.strip():
                        continue

                    parts = cutoff.splitlines()

                    if len(parts) != 2:
                        raise ValueError(
                            f"Unexpected cutoff format: {cutoff}"
                        )

                    rank = int(parts[0].strip())
                    percentile = parts[1].strip().strip("()")

                    # 7. Create and store the record

                    record = {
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
                        "page_number": page.page_number
                    }

                    records_cap_4_26.append(record)


print("First record:")
print(records_cap_4_26[0])

print("Total records:", len(records_cap_4_26))

output_path = ROOT / "data" / "cap4_2026_cutoffs.json"

with open(output_path, "w", encoding="utf-8") as f:
    json.dump(records_cap_4_26, f, indent=4, ensure_ascii=False)

print(f"Saved {len(records_cap_4_26)} records to {output_path}")