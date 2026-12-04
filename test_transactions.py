
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from db import engine
from transactions import add_maintenance
from datetime import date


def snapshot():
    with engine.connect() as conn:
        return tuple(conn.execute(text("""
            SELECT
                (SELECT COUNT(*)
                 FROM maintenance_records),
                (SELECT COUNT(*)
                 FROM maintenance_audit),
                (SELECT current_mileage
                 FROM vehicles
                 WHERE vehicle_id = 1)
        """)).one())


def insert_record(conn, mileage, cost):
    return conn.execute(text("""
        INSERT INTO maintenance_records (
            vehicle_id,
            component_id,
            service_date,
            mileage,
            service_type,
            cost,
            notes
        )
        VALUES (
            1,
            1,
            CURRENT_DATE,
            :mileage,
            'Oil Change',
            :cost,
            'Transaction test'
        )
        RETURNING record_id
    """), {
        "mileage": mileage,
        "cost": cost
    }).scalar_one()


passed = 0
failed = 0


def check(name, condition):
    global passed, failed

    if condition:
        print(f"[PASS] {name}")
        passed += 1
    else:
        print(f"[FAIL] {name}")
        failed += 1


original = snapshot()
original_mileage = original[2]

print("=" * 60)
print("TRANSACTION AND INTEGRITY TESTS")
print("=" * 60)


# Test 1: Successful commit
record_id = add_maintenance(
    vehicle_id=1,
    component_id=1,
    service_date=date.today(),
    mileage=original_mileage + 100,
    service_type="Oil Change",
    cost=65,
    notes="Temporary commit test"
)

after_commit = snapshot()

check(
    "Successful transaction commit",
    after_commit[0] == original[0] + 1
)


# Test 2: Automatic mileage trigger
check(
    "Automatic mileage update",
    after_commit[2] == original_mileage + 100
)


# Test 3: Automatic audit trigger
with engine.connect() as conn:
    audit_count = conn.execute(text("""
        SELECT COUNT(*)
        FROM maintenance_audit
        WHERE record_id = :record_id
          AND operation = 'INSERT'
    """), {
        "record_id": record_id
    }).scalar()

check(
    "Automatic audit record creation",
    audit_count == 1
)


# Test 4: Negative cost constraint
before_invalid = snapshot()
rejected = False

try:
    with engine.begin() as conn:
        insert_record(
            conn,
            original_mileage + 200,
            -50
        )
except IntegrityError:
    rejected = True

check(
    "Negative repair/service cost rejected",
    rejected and snapshot() == before_invalid
)


# Test 5: Multi-operation rollback
before_rollback = snapshot()
rejected = False

try:
    with engine.begin() as conn:

        # Valid first operation
        insert_record(
            conn,
            original_mileage + 500,
            100
        )

        # Invalid second operation
        insert_record(
            conn,
            original_mileage + 600,
            -100
        )

except IntegrityError:
    rejected = True

check(
    "Complete rollback of failed transaction",
    rejected and snapshot() == before_rollback
)


# Test 6: Foreign key integrity
rejected = False

try:
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO maintenance_records (
                vehicle_id,
                component_id,
                service_date,
                mileage,
                service_type,
                cost
            )
            VALUES (
                -1, 1, CURRENT_DATE,
                1000, 'Oil Change', 65
            )
        """))
except IntegrityError:
    rejected = True

check(
    "Invalid vehicle foreign key rejected",
    rejected
)


# Restore the original synthetic dataset
with engine.begin() as conn:

    conn.execute(text("""
        DELETE FROM maintenance_records
        WHERE record_id = :record_id
    """), {"record_id": record_id})

    conn.execute(text("""
        DELETE FROM maintenance_audit
        WHERE record_id = :record_id
    """), {"record_id": record_id})

    conn.execute(text("""
        UPDATE vehicles
        SET current_mileage = :mileage
        WHERE vehicle_id = 1
    """), {"mileage": original_mileage})


check(
    "Original dataset restored",
    snapshot() == original
)

print("\n" + "=" * 60)
print("TEST SUMMARY")
print("=" * 60)
print(f"Passed: {passed}/{passed + failed}")
print(f"Failed: {failed}/{passed + failed}")

if failed:
    raise SystemExit(1)
