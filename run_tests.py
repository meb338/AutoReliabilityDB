
import subprocess
import sys
from time import perf_counter

tests = [
    "test_connection.py",
    "test_queries.py",
    "test_transactions.py",
    "test_extended_queries.py",
    "test_crud.py",
    "test_validation.py",
    "health_check.py"
]

results = []

start = perf_counter()

for test in tests:

    print("\n" + "=" * 70, flush=True)
    print(f"RUNNING: {test}", flush=True)
    print("=" * 70, flush=True)

    test_start = perf_counter()

    result = subprocess.run([
        sys.executable,
        test
    ])

    elapsed = perf_counter() - test_start

    results.append({
        "name": test,
        "passed": result.returncode == 0,
        "seconds": elapsed
    })

print("\n" + "=" * 70)
print("COMPLETE SYSTEM TEST SUMMARY")
print("=" * 70)

for result in results:

    status = "PASS" if result["passed"] else "FAIL"

    print(
        f"[{status}] "
        f"{result['name']:<30} "
        f"{result['seconds']:>8.2f}s"
    )

passed = sum(r["passed"] for r in results)

print("-" * 70)
print(f"Test suites passed: {passed}/{len(results)}")
print(f"Total time: {perf_counter() - start:.2f}s")
print("=" * 70)

if passed != len(results):
    raise SystemExit(1)
