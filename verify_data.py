
from sqlalchemy import text
from db import engine

tables = [
    "manufacturers",
    "vehicle_models",
    "vehicles",
    "components",
    "maintenance_schedules",
    "maintenance_records",
    "failure_records",
    "diagnostic_reports",
    "maintenance_audit"
]

total = 0

with engine.connect() as conn:

    print("=" * 55)
    print("AUTORELIABILITYDB DATASET SUMMARY")
    print("=" * 55)

    for table in tables:

        count = conn.execute(
            text(f"SELECT COUNT(*) FROM {table}")
        ).scalar()

        total += count

        print(f"{table:<28} {count:>12,}")

    print("-" * 55)
    print(f"{'TOTAL RECORDS':<28} {total:>12,}")

    size = conn.execute(text("""
        SELECT pg_size_pretty(
            pg_database_size(current_database())
        );
    """)).scalar()

    print(f"Database size: {size}")

    print("\nSAMPLE VEHICLES")
    print("-" * 55)

    result = conn.execute(text("""
        SELECT
            m.name,
            vm.model_name,
            vm.model_year,
            v.current_mileage
        FROM vehicles v
        JOIN vehicle_models vm
            ON v.model_id = vm.model_id
        JOIN manufacturers m
            ON vm.manufacturer_id = m.manufacturer_id
        LIMIT 10;
    """))

    for row in result:
        print(
            f"{row[2]} {row[0]} {row[1]}"
            f" | {row[3]:,} miles"
        )
