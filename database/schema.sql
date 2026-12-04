
BEGIN;

-- 1. Vehicle manufacturers
CREATE TABLE manufacturers (
    manufacturer_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    country VARCHAR(100) NOT NULL
);

-- 2. Vehicle model configurations
CREATE TABLE vehicle_models (
    model_id SERIAL PRIMARY KEY,
    manufacturer_id INTEGER NOT NULL
        REFERENCES manufacturers(manufacturer_id),
    model_name VARCHAR(100) NOT NULL,
    model_year INTEGER NOT NULL
        CHECK (model_year BETWEEN 1980 AND 2030),
    engine VARCHAR(100) NOT NULL,
    vehicle_type VARCHAR(50) NOT NULL,
    UNIQUE (manufacturer_id, model_name, model_year, engine)
);

-- 3. Individual vehicles
CREATE TABLE vehicles (
    vehicle_id SERIAL PRIMARY KEY,
    model_id INTEGER NOT NULL
        REFERENCES vehicle_models(model_id),
    vin VARCHAR(17) NOT NULL UNIQUE,
    current_mileage INTEGER NOT NULL
        CHECK (current_mileage >= 0),
    purchase_date DATE NOT NULL
);

-- 4. Mechanical components
CREATE TABLE components (
    component_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    category VARCHAR(100) NOT NULL
);

-- 5. Maintenance history
CREATE TABLE maintenance_records (
    record_id SERIAL PRIMARY KEY,
    vehicle_id INTEGER NOT NULL
        REFERENCES vehicles(vehicle_id),
    component_id INTEGER NOT NULL
        REFERENCES components(component_id),
    service_date DATE NOT NULL,
    mileage INTEGER NOT NULL
        CHECK (mileage >= 0),
    service_type VARCHAR(100) NOT NULL,
    cost NUMERIC(10, 2) NOT NULL
        CHECK (cost >= 0),
    notes TEXT
);

-- 6. Mechanical failure history
CREATE TABLE failure_records (
    failure_id SERIAL PRIMARY KEY,
    vehicle_id INTEGER NOT NULL
        REFERENCES vehicles(vehicle_id),
    component_id INTEGER NOT NULL
        REFERENCES components(component_id),
    failure_date DATE NOT NULL,
    mileage INTEGER NOT NULL
        CHECK (mileage >= 0),
    severity VARCHAR(20) NOT NULL
        CHECK (severity IN ('Minor', 'Moderate', 'Severe')),
    repair_cost NUMERIC(10, 2) NOT NULL
        CHECK (repair_cost >= 0),
    description TEXT
);

-- 7. Recommended maintenance schedules
CREATE TABLE maintenance_schedules (
    schedule_id SERIAL PRIMARY KEY,
    model_id INTEGER NOT NULL
        REFERENCES vehicle_models(model_id),
    component_id INTEGER NOT NULL
        REFERENCES components(component_id),
    service_type VARCHAR(100) NOT NULL,
    interval_miles INTEGER NOT NULL
        CHECK (interval_miles > 0),
    interval_months INTEGER NOT NULL
        CHECK (interval_months > 0),
    estimated_cost NUMERIC(10, 2) NOT NULL
        CHECK (estimated_cost >= 0),
    UNIQUE (model_id, component_id, service_type)
);

-- 8. Semi-structured diagnostic reports
CREATE TABLE diagnostic_reports (
    report_id SERIAL PRIMARY KEY,
    vehicle_id INTEGER NOT NULL
        REFERENCES vehicles(vehicle_id),
    report_date DATE NOT NULL,
    mileage INTEGER NOT NULL
        CHECK (mileage >= 0),
    diagnostic_data JSONB NOT NULL
        CHECK (jsonb_typeof(diagnostic_data) = 'object')
);

-- 9. Maintenance audit history
CREATE TABLE maintenance_audit (
    audit_id SERIAL PRIMARY KEY,
    record_id INTEGER NOT NULL,
    operation VARCHAR(10) NOT NULL
        CHECK (operation IN ('INSERT', 'UPDATE', 'DELETE')),
    old_data JSONB,
    new_data JSONB,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

COMMIT;
