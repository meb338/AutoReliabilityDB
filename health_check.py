
from db import engine
from sqlalchemy import text

checks = {
    "Database connectivity": """
        SELECT 1
    """,

    "Nine required tables": """
        SELECT COUNT(*) = 9
        FROM information_schema.tables
        WHERE table_schema = 'public'
          AND table_name IN (
            'manufacturers',
            'vehicle_models',
            'vehicles',
            'components',
            'maintenance_records',
            'failure_records',
            'maintenance_schedules',
            'diagnostic_reports',
            'maintenance_audit'
          )
    """,

    "No orphaned maintenance records": """
        SELECT NOT EXISTS (
            SELECT 1
            FROM maintenance_records m
            LEFT JOIN vehicles v
                ON m.vehicle_id = v.vehicle_id
            WHERE v.vehicle_id IS NULL
        )
    """,

    "No orphaned failure records": """
        SELECT NOT EXISTS (
            SELECT 1
            FROM failure_records f
            LEFT JOIN vehicles v
                ON f.vehicle_id = v.vehicle_id
            WHERE v.vehicle_id IS NULL
        )
    """,

    "No orphaned diagnostic reports": """
        SELECT NOT EXISTS (
            SELECT 1
            FROM diagnostic_reports d
            LEFT JOIN vehicles v
                ON d.vehicle_id = v.vehicle_id
            WHERE v.vehicle_id IS NULL
        )
    """,

    "No negative maintenance costs": """
        SELECT NOT EXISTS (
            SELECT 1
            FROM maintenance_records
            WHERE cost < 0
        )
    """,

    "No negative repair costs": """
        SELECT NOT EXISTS (
            SELECT 1
            FROM failure_records
            WHERE repair_cost < 0
        )
    """,

    "No duplicate VINs": """
        SELECT NOT EXISTS (
            SELECT vin
            FROM vehicles
            GROUP BY vin
            HAVING COUNT(*) > 1
        )
    """,

    "Valid JSONB documents": """
        SELECT NOT EXISTS (
            SELECT 1
            FROM diagnostic_reports
            WHERE diagnostic_data IS NULL
               OR jsonb_typeof(diagnostic_data)
                  <> 'object'
        )
    """,

    "Four required triggers enabled": """
        SELECT COUNT(*) = 4
        FROM pg_trigger
        WHERE NOT tgisinternal
          AND tgenabled IN ('O', 'A')
          AND tgname IN (
            'trg_maintenance_mileage',
            'trg_failure_mileage',
            'trg_diagnostic_mileage',
            'trg_maintenance_audit'
          )
    """,

    "Seven required indexes present": """
        SELECT COUNT(*) = 7
        FROM pg_indexes
        WHERE schemaname = 'public'
          AND indexname IN (
            'idx_maintenance_vehicle_mileage',
            'idx_diagnostics_json',
            'idx_failure_covering',
            'idx_diagnostic_vehicle_date',
            'idx_audit_record',
            'idx_vehicle_model',
            'idx_failure_vehicle_date'
          )
    """,

    "Vehicle mileage consistency": """
        SELECT NOT EXISTS (
            SELECT 1
            FROM vehicles v
            JOIN (
                SELECT vehicle_id, mileage
                FROM maintenance_records

                UNION ALL

                SELECT vehicle_id, mileage
                FROM failure_records

                UNION ALL

                SELECT vehicle_id, mileage
                FROM diagnostic_reports
            ) events
                ON v.vehicle_id = events.vehicle_id
            WHERE events.mileage > v.current_mileage
        )
    """,

    "Maintenance records have audit history": """
        SELECT NOT EXISTS (
            SELECT 1
            FROM maintenance_records m
            WHERE NOT EXISTS (
                SELECT 1
                FROM maintenance_audit a
                WHERE a.record_id = m.record_id
                  AND a.operation = 'INSERT'
            )
        )
    """
}


def run_health_checks():

    results = []

    for name, sql in checks.items():

        try:

            with engine.connect() as conn:

                result = conn.execute(
                    text(sql)
                ).scalar()

            results.append({
                "check": name,
                "passed": bool(result),
                "error": None
            })

        except Exception as e:

            results.append({
                "check": name,
                "passed": False,
                "error": str(e)
            })

    return results


if __name__ == "__main__":

    print("=" * 70)
    print("AUTORELIABILITYDB SYSTEM HEALTH CHECK")
    print("=" * 70)

    results = run_health_checks()

    for result in results:

        status = (
            "PASS"
            if result["passed"]
            else "FAIL"
        )

        print(
            f"[{status}] {result['check']}"
        )

        if result["error"]:
            print(result["error"])

    passed = sum(
        r["passed"] for r in results
    )

    print("=" * 70)
    print(f"Passed: {passed}/{len(results)}")
    print(f"Failed: {len(results) - passed}")
    print("=" * 70)

    if passed != len(results):
        raise SystemExit(1)
