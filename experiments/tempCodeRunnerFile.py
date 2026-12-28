
# for table in tables:
#     table_top = table.bbox[1]

#     above_lines = [
#         line["text"]
#         for line in lines
#         if line["bottom"] <= table_top
#     ]

#     college = None
#     course = None
#     status = None

#     for text in reversed(above_lines):

#         if course is None and re.match(course_pattern, text):
#             course = text

#         elif college is None and re.match(college_pattern, text):
#             college = text

#         elif status is None and text.startswith("Status:"):
#             status = text

#     seat_allocation = above_lines[-1] if above_lines else None

#     print("\nNew Table")
#     print("College:", college)
#     print("Course:", course)
#     print("Status:", status)
#     print("Seat Allocation:", seat_allocation)
#     print("Table:", table.extract())