
import pandas as pd
from sqlalchemy import text
from db import engine


def run_query(sql, params=None):
    with engine.connect() as conn:
        return pd.read_sql(
            text(sql),
            conn,
            params=params or {}
        )


# Q1: Search vehicles by make, model, and year
def search_vehicles(make="", model="", year=None):
    return run_query("""
        SELECT
            v.vehicle_id,
            v.vin,
            m.name AS manufacturer,
            vm.model_name,
            vm.model_year,
            vm.engine,
            v.current_mileage
        FROM vehicles v
        JOIN vehicle_models vm
            ON v.model_id = vm.model_id
        JOIN manufacturers m
            ON vm.manufacturer_id = m.manufacturer_id
        WHERE m.name ILIKE :make
          AND vm.model_name ILIKE :model
          AND (
              CAST(:year AS INTEGER) IS NULL
              OR vm.model_year = :year
          )
        ORDER BY vm.model_year DESC, v.vehicle_id
        LIMIT 500
    """, {
        "make": f"%{make}%",
        "model": f"%{model}%",
        "year": year
    })


# Q2: Most frequently failing components
def common_failures():
    return run_query("""
        SELECT
            c.name AS component,
            c.category,
            COUNT(*) AS failure_count,
            ROUND(AVG(f.repair_cost), 2)
                AS average_repair_cost
        FROM failure_records f
        JOIN components c
            ON f.component_id = c.component_id
        GROUP BY c.component_id, c.name, c.category
        ORDER BY failure_count DESC
    """)


# Q3: Average mileage at component failure
def failure_mileage():
    return run_query("""
        SELECT
            c.name AS component,
            COUNT(*) AS failure_count,
            ROUND(AVG(f.mileage))
                AS average_failure_mileage,
            MIN(f.mileage) AS minimum_mileage,
            MAX(f.mileage) AS maximum_mileage
        FROM failure_records f
        JOIN components c
            ON f.component_id = c.component_id
        GROUP BY c.component_id, c.name
        HAVING COUNT(*) >= 10
        ORDER BY average_failure_mileage
    """)


# Q4: Maintenance costs by manufacturer
def manufacturer_costs():
    return run_query("""
        SELECT
            m.name AS manufacturer,
            COUNT(DISTINCT v.vehicle_id)
                AS vehicles_with_service,
            COUNT(mr.record_id) AS service_count,
            ROUND(AVG(mr.cost), 2)
                AS average_service_cost,
            ROUND(SUM(mr.cost), 2)
                AS total_maintenance_cost,
            ROUND(
                SUM(mr.cost) /
                COUNT(DISTINCT v.vehicle_id), 2
            ) AS cost_per_vehicle
        FROM maintenance_records mr
        JOIN vehicles v
            ON mr.vehicle_id = v.vehicle_id
        JOIN vehicle_models vm
            ON v.model_id = vm.model_id
        JOIN manufacturers m
            ON vm.manufacturer_id = m.manufacturer_id
        GROUP BY m.manufacturer_id, m.name
        ORDER BY cost_per_vehicle DESC
    """)


# Q5: Maintenance recommendations

def overdue_maintenance(vehicle_id):
    return run_query("""
        WITH latest_service AS (
            SELECT DISTINCT ON (
                component_id, service_type
            )
                component_id,
                service_type,
                mileage AS last_service_mileage,
                service_date AS last_service_date
            FROM maintenance_records
            WHERE vehicle_id = :vehicle_id
            ORDER BY
                component_id,
                service_type,
                service_date DESC,
                mileage DESC,
                record_id DESC
        ),
        service_status AS (
            SELECT
                c.name AS component,
                ms.service_type,
                v.current_mileage,
                ls.last_service_mileage,
                ls.last_service_date,
                ms.interval_miles,
                ms.interval_months,
                COALESCE(
                    ls.last_service_mileage, 0
                ) + ms.interval_miles
                    AS next_service_mileage,
                (
                    COALESCE(
                        ls.last_service_date,
                        v.purchase_date
                    ) + make_interval(
                        months => ms.interval_months
                    )
                )::date AS next_service_date,
                ms.estimated_cost
            FROM vehicles v
            JOIN maintenance_schedules ms
                ON v.model_id = ms.model_id
            JOIN components c
                ON ms.component_id = c.component_id
            LEFT JOIN latest_service ls
                ON ms.component_id = ls.component_id
               AND ms.service_type = ls.service_type
            WHERE v.vehicle_id = :vehicle_id
        ),
        evaluated AS (
            SELECT *,
                next_service_mileage - current_mileage
                    AS miles_remaining,
                next_service_date - CURRENT_DATE
                    AS days_remaining
            FROM service_status
        )
        SELECT *,
            CASE
                WHEN miles_remaining <= 0
                  OR days_remaining <= 0
                THEN
                    CASE
                        WHEN last_service_date IS NULL
                            THEN 'Due - No Record'
                        ELSE 'Due'
                    END
                WHEN miles_remaining <= 1000
                  OR days_remaining <= 30
                    THEN 'Due Soon'
                WHEN last_service_date IS NULL
                    THEN 'No Recorded Service'
                ELSE 'Up to Date'
            END AS status
        FROM evaluated
        ORDER BY
            CASE
                WHEN miles_remaining <= 0
                  OR days_remaining <= 0 THEN 1
                WHEN miles_remaining <= 1000
                  OR days_remaining <= 30 THEN 2
                ELSE 3
            END,
            miles_remaining
    """, {"vehicle_id": vehicle_id})


# Q6: Simulated vehicle reliability rankings
def reliability_rankings():
    return run_query("""
        WITH model_statistics AS (
            SELECT
                m.name AS manufacturer,
                vm.model_name,
                vm.model_year,
                COUNT(DISTINCT v.vehicle_id)
                    AS vehicle_count,
                COUNT(f.failure_id)
                    AS total_failures,
                ROUND(
                    COUNT(f.failure_id)::numeric /
                    COUNT(DISTINCT v.vehicle_id),
                    3
                ) AS failures_per_vehicle,
                ROUND(
                    COALESCE(SUM(f.repair_cost), 0) /
                    COUNT(DISTINCT v.vehicle_id),
                    2
                ) AS repair_cost_per_vehicle
            FROM vehicle_models vm
            JOIN manufacturers m
                ON vm.manufacturer_id =
                   m.manufacturer_id
            JOIN vehicles v
                ON vm.model_id = v.model_id
            LEFT JOIN failure_records f
                ON v.vehicle_id = f.vehicle_id
            GROUP BY
                m.name,
                vm.model_name,
                vm.model_year
            HAVING COUNT(DISTINCT v.vehicle_id) >= 20
        )
        SELECT *,
            DENSE_RANK() OVER (
                ORDER BY failures_per_vehicle
            ) AS reliability_rank
        FROM model_statistics
        ORDER BY reliability_rank
    """)


# Q7: Recorded service and repair costs
def ownership_cost(vehicle_id):
    return run_query("""
        WITH maintenance AS (
            SELECT
                COALESCE(SUM(cost), 0)
                    AS maintenance_cost,
                COUNT(*) AS maintenance_count
            FROM maintenance_records
            WHERE vehicle_id = :vehicle_id
        ),
        repairs AS (
            SELECT
                COALESCE(SUM(repair_cost), 0)
                    AS repair_cost,
                COUNT(*) AS failure_count
            FROM failure_records
            WHERE vehicle_id = :vehicle_id
        )
        SELECT
            v.vehicle_id,
            m.name AS manufacturer,
            vm.model_name,
            vm.model_year,
            v.current_mileage,
            maintenance.maintenance_count,
            repairs.failure_count,
            maintenance.maintenance_cost,
            repairs.repair_cost,
            maintenance.maintenance_cost +
                repairs.repair_cost AS total_cost
        FROM vehicles v
        JOIN vehicle_models vm
            ON v.model_id = vm.model_id
        JOIN manufacturers m
            ON vm.manufacturer_id = m.manufacturer_id
        CROSS JOIN maintenance
        CROSS JOIN repairs
        WHERE v.vehicle_id = :vehicle_id
    """, {"vehicle_id": vehicle_id})


# Q8: Repeated component failures
def repeated_failures():
    return run_query("""
        SELECT
            v.vehicle_id,
            m.name AS manufacturer,
            vm.model_name,
            vm.model_year,
            c.name AS component,
            COUNT(*) AS failure_count,
            ROUND(SUM(f.repair_cost), 2)
                AS total_repair_cost
        FROM failure_records f
        JOIN vehicles v
            ON f.vehicle_id = v.vehicle_id
        JOIN vehicle_models vm
            ON v.model_id = vm.model_id
        JOIN manufacturers m
            ON vm.manufacturer_id = m.manufacturer_id
        JOIN components c
            ON f.component_id = c.component_id
        GROUP BY
            v.vehicle_id,
            m.name,
            vm.model_name,
            vm.model_year,
            c.name
        HAVING COUNT(*) >= 2
        ORDER BY failure_count DESC,
                 total_repair_cost DESC
        LIMIT 500
    """)


# Q9: Search JSONB diagnostic reports
def diagnostic_search(code):
    return run_query("""
        SELECT
            d.report_id,
            d.vehicle_id,
            m.name AS manufacturer,
            vm.model_name,
            vm.model_year,
            d.report_date,
            d.mileage,
            d.diagnostic_data ->> 'dtc_code'
                AS diagnostic_code,
            d.diagnostic_data
                -> 'sensor_readings'
                ->> 'battery_voltage'
                AS battery_voltage,
            d.diagnostic_data
                -> 'sensor_readings'
                ->> 'coolant_temperature_c'
                AS coolant_temperature
        FROM diagnostic_reports d
        JOIN vehicles v
            ON d.vehicle_id = v.vehicle_id
        JOIN vehicle_models vm
            ON v.model_id = vm.model_id
        JOIN manufacturers m
            ON vm.manufacturer_id = m.manufacturer_id
        WHERE d.diagnostic_data @>
            jsonb_build_object('dtc_code', :code)
        ORDER BY d.report_date DESC
        LIMIT 500
    """, {"code": code.upper()})


# Q10: Failure distribution by mileage range
def mileage_risk():
    return run_query("""
        WITH mileage_buckets AS (
            SELECT
                c.name AS component,
                (f.mileage / 25000) * 25000
                    AS mileage_start,
                f.repair_cost
            FROM failure_records f
            JOIN components c
                ON f.component_id = c.component_id
        )
        SELECT
            component,
            mileage_start,
            mileage_start + 24999 AS mileage_end,
            COUNT(*) AS failure_count,
            ROUND(AVG(repair_cost), 2)
                AS average_repair_cost
        FROM mileage_buckets
        GROUP BY component, mileage_start
        ORDER BY component, mileage_start
    """)


# Supporting query: Maintenance history
def maintenance_history(vehicle_id):
    return run_query("""
        SELECT
            mr.record_id,
            c.name AS component,
            mr.service_type,
            mr.service_date,
            mr.mileage,
            mr.cost,
            mr.notes
        FROM maintenance_records mr
        JOIN components c
            ON mr.component_id = c.component_id
        WHERE mr.vehicle_id = :vehicle_id
        ORDER BY mr.service_date DESC
    """, {"vehicle_id": vehicle_id})


# Supporting query: Dashboard statistics
def dashboard_summary():
    return run_query("""
        SELECT
            (SELECT COUNT(*) FROM vehicles)
                AS total_vehicles,
            (SELECT COUNT(*) FROM vehicle_models)
                AS total_models,
            (SELECT COUNT(*) FROM maintenance_records)
                AS maintenance_records,
            (SELECT COUNT(*) FROM failure_records)
                AS failure_records,
            (SELECT COUNT(*) FROM diagnostic_reports)
                AS diagnostic_reports,
            (
                SELECT ROUND(AVG(repair_cost), 2)
                FROM failure_records
            ) AS average_repair_cost,
            (
                SELECT ROUND(AVG(cost), 2)
                FROM maintenance_records
            ) AS average_service_cost
    """)

def get_vehicle_models():
    return run_query("""
        SELECT
            vm.model_id,
            m.name AS manufacturer,
            vm.model_name,
            vm.model_year,
            vm.engine,
            vm.vehicle_type
        FROM vehicle_models vm
        JOIN manufacturers m
            ON vm.manufacturer_id = m.manufacturer_id
        ORDER BY
            m.name,
            vm.model_name,
            vm.model_year DESC
    """)


def get_components():
    return run_query("""
        SELECT
            component_id,
            name,
            category
        FROM components
        ORDER BY name
    """)


def get_maintenance_record(record_id):
    return run_query("""
        SELECT *
        FROM maintenance_records
        WHERE record_id = :record_id
    """, {"record_id": record_id})


def failure_history(vehicle_id):
    return run_query("""
        SELECT
            f.failure_id,
            c.name AS component,
            c.category,
            f.failure_date,
            f.mileage,
            f.severity,
            f.repair_cost,
            f.description
        FROM failure_records f
        JOIN components c
            ON f.component_id = c.component_id
        WHERE f.vehicle_id = :vehicle_id
        ORDER BY f.failure_date DESC
    """, {"vehicle_id": vehicle_id})


def diagnostic_history(vehicle_id):
    return run_query("""
        SELECT
            report_id,
            report_date,
            mileage,
            diagnostic_data ->> 'dtc_code'
                AS diagnostic_code,
            diagnostic_data
        FROM diagnostic_reports
        WHERE vehicle_id = :vehicle_id
        ORDER BY report_date DESC
    """, {"vehicle_id": vehicle_id})


def audit_history(limit=100):
    return run_query("""
        SELECT
            audit_id,
            record_id,
            operation,
            changed_at,
            old_data,
            new_data
        FROM maintenance_audit
        ORDER BY audit_id DESC
        LIMIT :limit
    """, {"limit": limit})


def record_audit_history(record_id):
    return run_query("""
        SELECT
            audit_id,
            record_id,
            operation,
            changed_at,
            old_data,
            new_data
        FROM maintenance_audit
        WHERE record_id = :record_id
        ORDER BY audit_id DESC
    """, {"record_id": record_id})


def vehicle_comparison(vehicle_ids):

    return run_query("""
        WITH maintenance AS (
            SELECT
                vehicle_id,
                COUNT(*) AS service_count,
                SUM(cost) AS maintenance_cost
            FROM maintenance_records
            WHERE vehicle_id = ANY(:vehicle_ids)
            GROUP BY vehicle_id
        ),
        failures AS (
            SELECT
                vehicle_id,
                COUNT(*) AS failure_count,
                SUM(repair_cost) AS repair_cost
            FROM failure_records
            WHERE vehicle_id = ANY(:vehicle_ids)
            GROUP BY vehicle_id
        ),
        diagnostics AS (
            SELECT
                vehicle_id,
                COUNT(*) AS diagnostic_count
            FROM diagnostic_reports
            WHERE vehicle_id = ANY(:vehicle_ids)
            GROUP BY vehicle_id
        )
        SELECT
            v.vehicle_id,
            m.name AS manufacturer,
            vm.model_name,
            vm.model_year,
            vm.engine,
            v.current_mileage,
            COALESCE(mt.service_count, 0)
                AS service_count,
            COALESCE(f.failure_count, 0)
                AS failure_count,
            COALESCE(d.diagnostic_count, 0)
                AS diagnostic_count,
            COALESCE(mt.maintenance_cost, 0)
                AS maintenance_cost,
            COALESCE(f.repair_cost, 0)
                AS repair_cost,
            COALESCE(mt.maintenance_cost, 0)
                + COALESCE(f.repair_cost, 0)
                AS total_cost,
            ROUND(
                (
                    COALESCE(mt.maintenance_cost, 0)
                    + COALESCE(f.repair_cost, 0)
                ) * 1000
                / NULLIF(v.current_mileage, 0),
                2
            ) AS recorded_cost_per_1000_miles
        FROM vehicles v
        JOIN vehicle_models vm
            ON v.model_id = vm.model_id
        JOIN manufacturers m
            ON vm.manufacturer_id = m.manufacturer_id
        LEFT JOIN maintenance mt
            ON v.vehicle_id = mt.vehicle_id
        LEFT JOIN failures f
            ON v.vehicle_id = f.vehicle_id
        LEFT JOIN diagnostics d
            ON v.vehicle_id = d.vehicle_id
        WHERE v.vehicle_id = ANY(:vehicle_ids)
        ORDER BY v.vehicle_id
    """, {
        "vehicle_ids": [
            int(v) for v in vehicle_ids
        ]
    })


def get_vehicle_id_bounds():
    return run_query("""
        SELECT
            MIN(vehicle_id) AS minimum_id,
            MAX(vehicle_id) AS maximum_id
        FROM vehicles
    """)
