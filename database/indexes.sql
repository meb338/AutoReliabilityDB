BEGIN;

CREATE INDEX IF NOT EXISTS idx_maintenance_vehicle_mileage
ON maintenance_records(vehicle_id, mileage);

CREATE INDEX IF NOT EXISTS idx_diagnostics_json
ON diagnostic_reports
USING GIN (diagnostic_data jsonb_path_ops);

CREATE INDEX IF NOT EXISTS idx_failure_covering
ON failure_records(vehicle_id)
INCLUDE (component_id, mileage, repair_cost);

CREATE INDEX IF NOT EXISTS idx_diagnostic_vehicle_date
ON diagnostic_reports(vehicle_id, report_date DESC);

CREATE INDEX IF NOT EXISTS idx_audit_record
ON maintenance_audit(record_id, audit_id DESC);

CREATE INDEX IF NOT EXISTS idx_vehicle_model
ON vehicles(model_id);

CREATE INDEX IF NOT EXISTS idx_failure_vehicle_date
ON failure_records(vehicle_id, failure_date DESC);

COMMIT;

ANALYZE;