
BEGIN;

-- Reproducible random generation
SELECT setseed(0.42);

-- ==========================================
-- 1. MANUFACTURERS
-- ==========================================

INSERT INTO manufacturers (name, country)
VALUES
    ('Chevrolet', 'United States'),
    ('Ford', 'United States'),
    ('Toyota', 'Japan'),
    ('Honda', 'Japan'),
    ('Hyundai', 'South Korea'),
    ('Kia', 'South Korea'),
    ('Nissan', 'Japan'),
    ('BMW', 'Germany'),
    ('Mercedes-Benz', 'Germany'),
    ('Volkswagen', 'Germany'),
    ('Subaru', 'Japan'),
    ('Mazda', 'Japan'),
    ('GMC', 'United States'),
    ('Jeep', 'United States'),
    ('Ram', 'United States'),
    ('Audi', 'Germany'),
    ('Lexus', 'Japan'),
    ('Dodge', 'United States'),
    ('Buick', 'United States'),
    ('Volvo', 'Sweden');

-- ==========================================
-- 2. VEHICLE MODELS
-- ==========================================

WITH model_catalog (
    manufacturer, model_name, engine, vehicle_type
) AS (
    VALUES
        ('Chevrolet', 'Colorado', '3.6L V6', 'Truck'),
        ('Chevrolet', 'Tahoe', '5.3L V8', 'SUV'),
        ('Chevrolet', 'Silverado', '5.3L V8', 'Truck'),
        ('Chevrolet', 'Malibu', '2.5L I4', 'Sedan'),
        ('Ford', 'F-150', '5.0L V8', 'Truck'),
        ('Ford', 'Explorer', '3.5L V6', 'SUV'),
        ('Ford', 'Fusion', '2.5L I4', 'Sedan'),
        ('Toyota', 'Camry', '2.5L I4', 'Sedan'),
        ('Toyota', 'Corolla', '1.8L I4', 'Sedan'),
        ('Toyota', 'RAV4', '2.5L I4', 'SUV'),
        ('Toyota', 'Tacoma', '2.7L I4', 'Truck'),
        ('Honda', 'Civic', '1.8L I4', 'Sedan'),
        ('Honda', 'Accord', '2.4L I4', 'Sedan'),
        ('Honda', 'CR-V', '2.4L I4', 'SUV'),
        ('Hyundai', 'Sonata', '2.4L I4', 'Sedan'),
        ('Hyundai', 'Elantra', '2.0L I4', 'Sedan'),
        ('Hyundai', 'Santa Fe', '2.4L I4', 'SUV'),
        ('Kia', 'Optima', '2.4L I4', 'Sedan'),
        ('Kia', 'Sorento', '2.4L I4', 'SUV'),
        ('Nissan', 'Altima', '2.5L I4', 'Sedan'),
        ('Nissan', 'Rogue', '2.5L I4', 'SUV'),
        ('BMW', '328i', '2.0L Turbo', 'Sedan'),
        ('Mercedes-Benz', 'C300', '2.0L Turbo', 'Sedan'),
        ('Volkswagen', 'Jetta', '2.0L I4', 'Sedan'),
        ('Subaru', 'Outback', '2.5L H4', 'SUV'),
        ('Subaru', 'Forester', '2.5L H4', 'SUV'),
        ('Mazda', 'Mazda3', '2.0L I4', 'Sedan'),
        ('GMC', 'Sierra', '5.3L V8', 'Truck'),
        ('Jeep', 'Grand Cherokee', '3.6L V6', 'SUV'),
        ('Ram', '1500', '5.7L V8', 'Truck'),
        ('Audi', 'A4', '2.0L Turbo', 'Sedan'),
        ('Lexus', 'ES 350', '3.5L V6', 'Sedan'),
        ('Dodge', 'Charger', '3.6L V6', 'Sedan'),
        ('Buick', 'Enclave', '3.6L V6', 'SUV'),
        ('Volvo', 'XC60', '2.0L Turbo', 'SUV')
)
INSERT INTO vehicle_models (
    manufacturer_id,
    model_name,
    model_year,
    engine,
    vehicle_type
)
SELECT
    m.manufacturer_id,
    c.model_name,
    y.model_year,
    c.engine,
    c.vehicle_type
FROM model_catalog c
JOIN manufacturers m
    ON m.name = c.manufacturer
CROSS JOIN generate_series(2010, 2020)
    AS y(model_year)
ORDER BY m.manufacturer_id, c.model_name, y.model_year;

-- ==========================================
-- 3. MECHANICAL COMPONENTS
-- ==========================================

INSERT INTO components (name, category)
VALUES
    ('Engine Oil', 'Engine'),
    ('Oil Filter', 'Engine'),
    ('Air Filter', 'Engine'),
    ('Spark Plugs', 'Engine'),
    ('Timing Chain', 'Engine'),
    ('Fuel Pump', 'Fuel System'),
    ('Fuel Injectors', 'Fuel System'),
    ('Water Pump', 'Cooling'),
    ('Radiator', 'Cooling'),
    ('Thermostat', 'Cooling'),
    ('Coolant', 'Cooling'),
    ('Battery', 'Electrical'),
    ('Alternator', 'Electrical'),
    ('Starter Motor', 'Electrical'),
    ('Oxygen Sensor', 'Electrical'),
    ('Wheel Speed Sensor', 'Electrical'),
    ('Brake Pads', 'Braking'),
    ('Brake Rotors', 'Braking'),
    ('Brake Caliper', 'Braking'),
    ('Brake Fluid', 'Braking'),
    ('ABS Module', 'Braking'),
    ('Wheel Bearing', 'Suspension'),
    ('Ball Joint', 'Suspension'),
    ('Control Arm', 'Suspension'),
    ('Tie Rod', 'Steering'),
    ('Shock Absorber', 'Suspension'),
    ('Strut Assembly', 'Suspension'),
    ('Sway Bar Link', 'Suspension'),
    ('Power Steering Pump', 'Steering'),
    ('Steering Rack', 'Steering'),
    ('Transmission Fluid', 'Transmission'),
    ('Transmission Assembly', 'Transmission'),
    ('Torque Converter', 'Transmission'),
    ('CV Axle', 'Drivetrain'),
    ('Differential', 'Drivetrain'),
    ('Transfer Case', 'Drivetrain'),
    ('Drive Shaft', 'Drivetrain'),
    ('Tires', 'Wheels'),
    ('TPMS Sensor', 'Wheels'),
    ('Catalytic Converter', 'Exhaust'),
    ('Exhaust Manifold', 'Exhaust'),
    ('Muffler', 'Exhaust'),
    ('AC Compressor', 'HVAC'),
    ('Blower Motor', 'HVAC'),
    ('Cabin Air Filter', 'HVAC'),
    ('Serpentine Belt', 'Engine'),
    ('Head Gasket', 'Engine'),
    ('Engine Mount', 'Engine'),
    ('Ignition Coil', 'Engine'),
    ('Throttle Body', 'Engine');

-- ==========================================
-- 4. INDIVIDUAL VEHICLES
-- ==========================================

WITH generated AS MATERIALIZED (
    SELECT
        g,
        1 + floor(
            random() * (SELECT COUNT(*) FROM vehicle_models)
        )::integer AS model_id,
        4000 + floor(random() * 16000)::integer
            AS annual_mileage
    FROM generate_series(1, 20000) AS g
)
INSERT INTO vehicles (
    model_id,
    vin,
    current_mileage,
    purchase_date
)
SELECT
    g.model_id,
    'SIM' || LPAD(g.g::text, 14, '0'),
    (2026 - vm.model_year) * g.annual_mileage,
    make_date(vm.model_year, 7, 1)
FROM generated g
JOIN vehicle_models vm
    ON vm.model_id = g.model_id;

-- ==========================================
-- 5. MAINTENANCE SCHEDULES
-- ==========================================

WITH service_catalog (
    component_name,
    service_type,
    interval_miles,
    interval_months,
    estimated_cost
) AS (
    VALUES
        ('Engine Oil', 'Oil Change', 5000, 6, 65),
        ('Air Filter', 'Replacement', 15000, 18, 35),
        ('Cabin Air Filter', 'Replacement', 15000, 12, 40),
        ('Tires', 'Tire Rotation', 7500, 6, 30),
        ('Brake Fluid', 'Fluid Replacement', 30000, 36, 110),
        ('Coolant', 'Coolant Flush', 60000, 60, 150),
        ('Transmission Fluid', 'Fluid Replacement', 60000, 60, 250),
        ('Spark Plugs', 'Replacement', 100000, 84, 200)
)
INSERT INTO maintenance_schedules (
    model_id,
    component_id,
    service_type,
    interval_miles,
    interval_months,
    estimated_cost
)
SELECT
    vm.model_id,
    c.component_id,
    s.service_type,
    s.interval_miles,
    s.interval_months,
    s.estimated_cost
FROM vehicle_models vm
CROSS JOIN service_catalog s
JOIN components c
    ON c.name = s.component_name;

-- ==========================================
-- 6. MAINTENANCE RECORDS
-- ==========================================

WITH generated AS MATERIALIZED (
    SELECT
        v.vehicle_id,
        v.model_id,
        v.current_mileage,
        v.purchase_date,
        random() AS progress,
        0.75 + random() * 0.5 AS cost_multiplier,
        1 + floor(random() * 8)::integer AS service_number
    FROM vehicles v
    CROSS JOIN generate_series(1, 10)
),
numbered_schedules AS (
    SELECT *,
        ROW_NUMBER() OVER (
            PARTITION BY model_id
            ORDER BY schedule_id
        ) AS service_number
    FROM maintenance_schedules
)
INSERT INTO maintenance_records (
    vehicle_id,
    component_id,
    service_date,
    mileage,
    service_type,
    cost,
    notes
)
SELECT
    g.vehicle_id,
    s.component_id,
    g.purchase_date +
        floor(
            (DATE '2026-11-30' - g.purchase_date)
            * g.progress
        )::integer,
    floor(g.current_mileage * g.progress)::integer,
    s.service_type,
    ROUND(
        (s.estimated_cost * g.cost_multiplier)::numeric,
        2
    ),
    'Simulated scheduled maintenance'
FROM generated g
JOIN numbered_schedules s
    ON s.model_id = g.model_id
    AND s.service_number = g.service_number;

-- ==========================================
-- 7. MECHANICAL FAILURE RECORDS
-- ==========================================

WITH generated AS MATERIALIZED (
    SELECT
        1 + floor(random() * 20000)::integer
            AS vehicle_id,
        1 + floor(random() * 50)::integer
            AS component_id,
        0.2 + random() * 0.8 AS progress,
        random() AS severity_score,
        random() AS cost_score
    FROM generate_series(1, 100000)
)
INSERT INTO failure_records (
    vehicle_id,
    component_id,
    failure_date,
    mileage,
    severity,
    repair_cost,
    description
)
SELECT
    g.vehicle_id,
    g.component_id,
    v.purchase_date +
        floor(
            (DATE '2026-11-30' - v.purchase_date)
            * g.progress
        )::integer,
    floor(v.current_mileage * g.progress)::integer,
    CASE
        WHEN g.severity_score < 0.45 THEN 'Minor'
        WHEN g.severity_score < 0.85 THEN 'Moderate'
        ELSE 'Severe'
    END,
    ROUND(
        (
            CASE
                WHEN g.severity_score < 0.45
                    THEN 50 + g.cost_score * 250
                WHEN g.severity_score < 0.85
                    THEN 300 + g.cost_score * 700
                ELSE 1000 + g.cost_score * 3500
            END
        )::numeric,
        2
    ),
    'Simulated component failure: ' || c.name
FROM generated g
JOIN vehicles v
    ON v.vehicle_id = g.vehicle_id
JOIN components c
    ON c.component_id = g.component_id;

-- ==========================================
-- 8. JSONB DIAGNOSTIC REPORTS
-- ==========================================

WITH generated AS MATERIALIZED (
    SELECT
        1 + floor(random() * 20000)::integer
            AS vehicle_id,
        1 + floor(random() * 10)::integer
            AS code_index,
        random() AS progress,
        random() AS sensor_value
    FROM generate_series(1, 50000)
)
INSERT INTO diagnostic_reports (
    vehicle_id,
    report_date,
    mileage,
    diagnostic_data
)
SELECT
    g.vehicle_id,
    v.purchase_date +
        floor(
            (DATE '2026-11-30' - v.purchase_date)
            * g.progress
        )::integer,
    floor(v.current_mileage * g.progress)::integer,
    jsonb_build_object(
        'dtc_code',
        (ARRAY[
            'P0300', 'P0420', 'P0171', 'P0455',
            'P0128', 'P0301', 'P0442', 'P0401',
            'P0101', 'P0562'
        ])[g.code_index],
        'check_engine_light', true,
        'sensor_readings', jsonb_build_object(
            'battery_voltage',
            ROUND((11.5 + g.sensor_value * 3)::numeric, 2),
            'coolant_temperature_c',
            ROUND((75 + g.sensor_value * 35)::numeric, 1)
        ),
        'source', 'synthetic',
        'scanner_type', 'OBD-II'
    )
FROM generated g
JOIN vehicles v
    ON v.vehicle_id = g.vehicle_id;

COMMIT;

ANALYZE;
