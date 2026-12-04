
from time import perf_counter
import queries as q

tests = [
    (
        "Q1 - Vehicle Search",
        lambda: q.search_vehicles(
            "Chevrolet", "Colorado", 2015
        )
    ),
    (
        "Q2 - Common Failures",
        q.common_failures
    ),
    (
        "Q3 - Failure Mileage",
        q.failure_mileage
    ),
    (
        "Q4 - Manufacturer Costs",
        q.manufacturer_costs
    ),
    (
        "Q5 - Maintenance Recommendations",
        lambda: q.overdue_maintenance(1)
    ),
    (
        "Q6 - Reliability Rankings",
        q.reliability_rankings
    ),
    (
        "Q7 - Ownership Costs",
        lambda: q.ownership_cost(1)
    ),
    (
        "Q8 - Repeated Failures",
        q.repeated_failures
    ),
    (
        "Q9 - JSONB Diagnostic Search",
        lambda: q.diagnostic_search("P0300")
    ),
    (
        "Q10 - Mileage Distribution",
        q.mileage_risk
    ),
    (
        "Maintenance History",
        lambda: q.maintenance_history(1)
    ),
    (
        "Dashboard Summary",
        q.dashboard_summary
    )
]

passed = 0
failed = 0

for name, function in tests:

    print("\n" + "=" * 70)
    print(name)
    print("=" * 70)

    try:
        start = perf_counter()
        result = function()
        elapsed = (perf_counter() - start) * 1000

        print("Status: PASS")
        print(f"Rows returned: {len(result):,}")
        print(f"Runtime: {elapsed:.2f} ms")
        print()

        print(result.head(3).to_string(index=False))

        passed += 1

    except Exception as e:
        print("Status: FAIL")
        print(str(e))

        failed += 1

print("\n" + "=" * 70)
print("TEST SUMMARY")
print("=" * 70)
print(f"Passed: {passed}/{len(tests)}")
print(f"Failed: {failed}/{len(tests)}")

if failed:
    raise SystemExit(1)
