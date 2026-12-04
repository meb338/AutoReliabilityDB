
from sqlalchemy import text
from db import engine
import validation as val

def add_maintenance(
    vehicle_id,
    component_id,
    service_date,
    mileage,
    service_type,
    cost,
    notes=""
):
    mileage = val.validate_mileage(mileage)
    cost = val.validate_cost(cost)
    service_date = val.validate_date(service_date)
    service_type = val.validate_service_type(service_type)
    with engine.begin() as conn:

        record_id = conn.execute(text("""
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
                :vehicle_id,
                :component_id,
                :service_date,
                :mileage,
                :service_type,
                :cost,
                :notes
            )
            RETURNING record_id
        """), {
            "vehicle_id": vehicle_id,
            "component_id": component_id,
            "service_date": service_date,
            "mileage": mileage,
            "service_type": service_type,
            "cost": cost,
            "notes": notes
        }).scalar_one()

    return record_id

def update_maintenance(
    record_id,
    component_id,
    service_date,
    mileage,
    service_type,
    cost,
    notes=""
):
    mileage = val.validate_mileage(mileage)
    cost = val.validate_cost(cost)
    service_date = val.validate_date(service_date)
    service_type = val.validate_service_type(service_type)
    with engine.begin() as conn:

        updated_id = conn.execute(text("""
            UPDATE maintenance_records
            SET
                component_id = :component_id,
                service_date = :service_date,
                mileage = :mileage,
                service_type = :service_type,
                cost = :cost,
                notes = :notes
            WHERE record_id = :record_id
            RETURNING record_id
        """), {
            "record_id": record_id,
            "component_id": component_id,
            "service_date": service_date,
            "mileage": mileage,
            "service_type": service_type,
            "cost": cost,
            "notes": notes
        }).scalar_one_or_none()

        if updated_id is None:
            raise ValueError(
                "Maintenance record not found."
            )

    return updated_id


def delete_maintenance(record_id):

    with engine.begin() as conn:

        deleted_id = conn.execute(text("""
            DELETE FROM maintenance_records
            WHERE record_id = :record_id
            RETURNING record_id
        """), {
            "record_id": record_id
        }).scalar_one_or_none()

        if deleted_id is None:
            raise ValueError(
                "Maintenance record not found."
            )

    return deleted_id


def register_vehicle(
    model_id,
    vin,
    current_mileage,
    purchase_date
):
    vin = val.validate_vin(vin)
    current_mileage = val.validate_mileage(current_mileage)
    purchase_date = val.validate_date(purchase_date)
    with engine.begin() as conn:

        vehicle_id = conn.execute(text("""
            INSERT INTO vehicles (
                model_id,
                vin,
                current_mileage,
                purchase_date
            )
            VALUES (
                :model_id,
                :vin,
                :current_mileage,
                :purchase_date
            )
            RETURNING vehicle_id
        """), {
            "model_id": model_id,
            "vin": vin.upper().strip(),
            "current_mileage": current_mileage,
            "purchase_date": purchase_date
        }).scalar_one()

    return vehicle_id


def add_failure(
    vehicle_id,
    component_id,
    failure_date,
    mileage,
    severity,
    repair_cost,
    description=""
):
    mileage = val.validate_mileage(mileage)
    repair_cost = val.validate_cost(repair_cost)
    failure_date = val.validate_date(failure_date)
    severity = val.validate_severity(severity)
    with engine.begin() as conn:

        failure_id = conn.execute(text("""
            INSERT INTO failure_records (
                vehicle_id,
                component_id,
                failure_date,
                mileage,
                severity,
                repair_cost,
                description
            )
            VALUES (
                :vehicle_id,
                :component_id,
                :failure_date,
                :mileage,
                :severity,
                :repair_cost,
                :description
            )
            RETURNING failure_id
        """), {
            "vehicle_id": vehicle_id,
            "component_id": component_id,
            "failure_date": failure_date,
            "mileage": mileage,
            "severity": severity,
            "repair_cost": repair_cost,
            "description": description
        }).scalar_one()

    return failure_id


def add_diagnostic(
    vehicle_id,
    report_date,
    mileage,
    diagnostic_data
):
    mileage = val.validate_mileage(mileage)
    report_date = val.validate_date(report_date)
    diagnostic_data = val.validate_diagnostic(diagnostic_data)
    import json

    with engine.begin() as conn:

        report_id = conn.execute(text("""
            INSERT INTO diagnostic_reports (
                vehicle_id,
                report_date,
                mileage,
                diagnostic_data
            )
            VALUES (
                :vehicle_id,
                :report_date,
                :mileage,
                CAST(:diagnostic_data AS JSONB)
            )
            RETURNING report_id
        """), {
            "vehicle_id": vehicle_id,
            "report_date": report_date,
            "mileage": mileage,
            "diagnostic_data": json.dumps(
                diagnostic_data
            )
        }).scalar_one()

    return report_id
