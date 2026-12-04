
from datetime import date
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from db import engine
import transactions as tx
import queries as q


passed = 0
failed = 0
vehicle_id = None
record_id = None


def check(name, condition):
    global passed, failed

    if condition:
        passed += 1
        print(f"[PASS] {name}")
    else:
        failed += 1
        print(f"[FAIL] {name}")


print("=" * 65)
print("EXTENDED CRUD INTEGRATION TESTS")
print("=" * 65)

try:

    vin = "TST" + uuid4().hex[:14].upper()

    # 1. Register a vehicle
    vehicle_id = tx.register_vehicle(
        model_id=1,
        vin=vin,
        current_mileage=60000,
        purchase_date=date.today()
    )

    details = q.ownership_cost(vehicle_id)

    check(
        "Vehicle registration",
        len(details) == 1
    )

    # 2. Reject duplicate VIN
    rejected = False

    try:
        tx.register_vehicle(
            model_id=1,
            vin=vin,
            current_mileage=60000,
            purchase_date=date.today()
        )
    except IntegrityError:
        rejected = True

    check("Duplicate VIN rejected", rejected)

    # 3. Create maintenance record
    record_id = tx.add_maintenance(
        vehicle_id=vehicle_id,
        component_id=1,
        service_date=date.today(),
        mileage=61000,
        service_type="Oil Change",
        cost=65,
        notes="CRUD test"
    )

    record = q.get_maintenance_record(record_id)

    check(
        "Maintenance record created",
        len(record) == 1
    )

    # 4. Update maintenance record
    tx.update_maintenance(
        record_id=record_id,
        component_id=1,
        service_date=date.today(),
        mileage=62000,
        service_type="Oil Change",
        cost=75,
        notes="Updated CRUD test"
    )

    updated = q.get_maintenance_record(
        record_id
    ).iloc[0]

    check(
        "Maintenance record updated",
        float(updated.cost) == 75
        and int(updated.mileage) == 62000
    )

    # 5. Verify audit values
    audit = q.record_audit_history(record_id)

    update = audit[
        audit.operation == "UPDATE"
    ].iloc[0]

    check(
        "Audit preserves previous values",
        float(update.old_data["cost"]) == 65
    )

    check(
        "Audit preserves updated values",
        float(update.new_data["cost"]) == 75
    )

    # 6. Verify mileage trigger
    vehicle = q.ownership_cost(
        vehicle_id
    ).iloc[0]

    check(
        "Update trigger adjusts mileage",
        int(vehicle.current_mileage) == 62000
    )

    # 7. Record failure
    failure_id = tx.add_failure(
        vehicle_id=vehicle_id,
        component_id=12,
        failure_date=date.today(),
        mileage=63000,
        severity="Moderate",
        repair_cost=200,
        description="Test battery failure"
    )

    history = q.failure_history(vehicle_id)

    check(
        "Failure record created",
        failure_id in history.failure_id.values
    )

    # 8. Record JSONB diagnostics
    report_id = tx.add_diagnostic(
        vehicle_id=vehicle_id,
        report_date=date.today(),
        mileage=64000,
        diagnostic_data={
            "dtc_code": "P0562",
            "source": "automated_test",
            "sensor_readings": {
                "battery_voltage": 11.5
            }
        }
    )

    diagnostics = q.diagnostic_history(vehicle_id)

    check(
        "JSONB diagnostic created",
        report_id in diagnostics.report_id.values
    )

    check(
        "JSONB nested values preserved",
        diagnostics.iloc[0]
        .diagnostic_data["sensor_readings"]
        ["battery_voltage"] == 11.5
    )

    # 9. Verify aggregate calculations
    costs = q.ownership_cost(vehicle_id).iloc[0]

    check(
        "Ownership cost aggregation correct",
        float(costs.total_cost) == 275
    )

    # 10. Verify service recommendation
    recommendations = q.overdue_maintenance(
        vehicle_id
    )

    oil = recommendations[
        recommendations.component == "Engine Oil"
    ].iloc[0]

    check(
        "Next oil change mileage correct",
        int(oil.next_service_mileage) == 67000
    )

    # 11. Delete maintenance record
    tx.delete_maintenance(record_id)

    check(
        "Maintenance record deleted",
        q.get_maintenance_record(record_id).empty
    )

    # 12. Verify complete audit history
    audit = q.record_audit_history(record_id)

    check(
        "Complete CRUD audit history retained",
        set(audit.operation) == {
            "INSERT", "UPDATE", "DELETE"
        }
    )

    check(
        "Deletion preserves previous record",
        audit.iloc[0].old_data is not None
        and audit.iloc[0].new_data is None
    )

finally:

    # Remove only records created by this test.
    if vehicle_id is not None:

        with engine.begin() as conn:

            for table in [
                "maintenance_records",
                "failure_records",
                "diagnostic_reports"
            ]:

                conn.execute(text(f"""
                    DELETE FROM {table}
                    WHERE vehicle_id = :vehicle_id
                """), {"vehicle_id": vehicle_id})

            if record_id is not None:

                conn.execute(text("""
                    DELETE FROM maintenance_audit
                    WHERE record_id = :record_id
                """), {"record_id": record_id})

            conn.execute(text("""
                DELETE FROM vehicles
                WHERE vehicle_id = :vehicle_id
            """), {"vehicle_id": vehicle_id})

        print("\nTemporary test data removed.")

print("\n" + "=" * 65)
print("TEST SUMMARY")
print("=" * 65)
print(f"Passed: {passed}/{passed + failed}")
print(f"Failed: {failed}/{passed + failed}")

if failed:
    raise SystemExit(1)
