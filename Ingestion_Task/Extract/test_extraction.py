
from Ingestion_Task.Extract.superbase import extract_table

tables = [
    "users",
    "restaurants",
    "orders",
    "order_items",
    "payments",
    "couriers"
]

total_records = 0

for table in tables:
    df = extract_table("cde_capstone_project", table)

    records = len(df)
    total_records += records

    print(f"{table}: {records:,} records")

print("-" * 40)
print(f"Total extracted: {total_records:,} records")
