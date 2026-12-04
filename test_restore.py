
from sqlalchemy import create_engine, text
from db import engine

restore_engine = create_engine(
    engine.url.set(
        database="auto_reliability_restore"
    )
)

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

passed = 0
total = 0

print("=" * 75)
print("DATABASE BACKUP AND RESTORATION TEST")
print("=" * 75)

with engine.connect() as original:
    with restore_engine.connect() as restored:

        for table in tables:

            query = text(
                f"SELECT COUNT(*) FROM {table}"
            )

            original_count = original.execute(
                query
            ).scalar()

            restored_count = restored.execute(
                query
            ).scalar()

            match = original_count == restored_count

            passed += int(match)
            total += 1

            status = "PASS" if match else "FAIL"

            print(
                f"[{status}] {table:<25} "
                f"{original_count:>10,} | "
                f"{restored_count:>10,}"
            )

        objects = {
            "Indexes": """
                SELECT COUNT(*)
                FROM pg_indexes
                WHERE schemaname = 'public'
            """,
            "Triggers": """
                SELECT COUNT(*)
                FROM pg_trigger
                WHERE NOT tgisinternal
            """,
            "Constraints": """
                SELECT COUNT(*)
                FROM pg_constraint
                WHERE connamespace = (
                    SELECT oid
                    FROM pg_namespace
                    WHERE nspname = 'public'
                )
            """,
            "Functions": """
                SELECT COUNT(*)
                FROM pg_proc
                WHERE pronamespace = (
                    SELECT oid
                    FROM pg_namespace
                    WHERE nspname = 'public'
                )
            """
        }

        for name, sql in objects.items():

            a = original.execute(text(sql)).scalar()
            b = restored.execute(text(sql)).scalar()

            match = a == b
            passed += int(match)
            total += 1

            status = "PASS" if match else "FAIL"

            print(
                f"[{status}] {name:<25} "
                f"{a:>10,} | {b:>10,}"
            )

restore_engine.dispose()

print("=" * 75)
print(f"Passed: {passed}/{total}")
print(f"Failed: {total - passed}/{total}")
print("=" * 75)

if passed != total:
    raise SystemExit(1)
