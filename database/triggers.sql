
BEGIN;

-- Automatically update vehicle mileage
CREATE OR REPLACE FUNCTION update_vehicle_mileage()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE vehicles
    SET current_mileage = NEW.mileage
    WHERE vehicle_id = NEW.vehicle_id
      AND current_mileage < NEW.mileage;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;


CREATE TRIGGER trg_maintenance_mileage
AFTER INSERT OR UPDATE ON maintenance_records
FOR EACH ROW
EXECUTE FUNCTION update_vehicle_mileage();


CREATE TRIGGER trg_failure_mileage
AFTER INSERT OR UPDATE ON failure_records
FOR EACH ROW
EXECUTE FUNCTION update_vehicle_mileage();


CREATE TRIGGER trg_diagnostic_mileage
AFTER INSERT OR UPDATE ON diagnostic_reports
FOR EACH ROW
EXECUTE FUNCTION update_vehicle_mileage();


-- Maintain a history of maintenance record changes
CREATE OR REPLACE FUNCTION audit_maintenance_changes()
RETURNS TRIGGER AS $$
BEGIN

    IF TG_OP = 'INSERT' THEN

        INSERT INTO maintenance_audit (
            record_id,
            operation,
            new_data
        )
        VALUES (
            NEW.record_id,
            TG_OP,
            to_jsonb(NEW)
        );

        RETURN NEW;

    ELSIF TG_OP = 'UPDATE' THEN

        INSERT INTO maintenance_audit (
            record_id,
            operation,
            old_data,
            new_data
        )
        VALUES (
            NEW.record_id,
            TG_OP,
            to_jsonb(OLD),
            to_jsonb(NEW)
        );

        RETURN NEW;

    ELSIF TG_OP = 'DELETE' THEN

        INSERT INTO maintenance_audit (
            record_id,
            operation,
            old_data
        )
        VALUES (
            OLD.record_id,
            TG_OP,
            to_jsonb(OLD)
        );

        RETURN OLD;

    END IF;

    RETURN NULL;
END;
$$ LANGUAGE plpgsql;


CREATE TRIGGER trg_maintenance_audit
AFTER INSERT OR UPDATE OR DELETE
ON maintenance_records
FOR EACH ROW
EXECUTE FUNCTION audit_maintenance_changes();

COMMIT;
