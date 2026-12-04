
from time import perf_counter
import queries as q

tests = [
    ("Vehicle Model Catalog", q.get_vehicle_models),
    ("Component Catalog", q.get_components),
    (
        "Maintenance Record Lookup",
        lambda: q.get_maintenance_record(1)
    ),
    (
        "Failure History",
        lambda: q.failure_history(1)
    ),
    (
        "Diagnostic History",
        lambda: q.diagnostic_history(1)
    ),
    (
        "Audit History",
        lambda: q.audit_history(20)
    ),
    (
        "Individual Record Audit",
        lambda: q.record_audit_history(1)
    ),
    (
        "Vehicle Comparison",
        lambda: q.vehicle_comparison([1, 2, 3])
    ),
    (
        "Vehicle ID Bounds",
        q.get_vehicle_id_bounds
    )
]

passed = 0

for name, function in tests:

    try:

        start = perf_counter()
        result = function()
        elapsed = (perf_counter() - start) * 1000

        print(
            f"[PASS] {name:<30} "
            f"{len(result):>5} rows | "
            f"{elapsed:>8.2f} ms"
        )

        passed += 1

    except Exception as e:

        print(f"[FAIL] {name}: {e}")

print("\n" + "=" * 60)
print(f"Passed: {passed}/{len(tests)}")
failed = len(tests) - passed
print(f"Failed: {failed}/{len(tests)}")
print("=" * 60)

if failed:
    raise SystemExit(1)
