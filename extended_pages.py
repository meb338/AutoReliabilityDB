
from datetime import date
import re

import streamlit as st
import pandas as pd
import plotly.express as px
from health_check import run_health_checks
import queries as q
import transactions as tx


SERVICE_TYPES = [
    "Oil Change",
    "Replacement",
    "Tire Rotation",
    "Fluid Replacement",
    "Coolant Flush",
    "Inspection",
    "Repair"
]


def show_table(df):
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )


def select_vehicle(key):

    bounds = q.get_vehicle_id_bounds().iloc[0]

    minimum = int(bounds.minimum_id)
    maximum = int(bounds.maximum_id)

    default = int(
        st.session_state.get(
            "selected_vehicle", minimum
        )
    )

    default = max(minimum, min(default, maximum))

    vehicle_id = int(st.number_input(
        "Vehicle ID",
        min_value=minimum,
        max_value=maximum,
        value=default,
        step=1,
        key=key
    ))

    details = q.ownership_cost(vehicle_id)

    if details.empty:
        st.error("Vehicle not found.")
        st.stop()

    vehicle = details.iloc[0]

    st.caption(
        f"{vehicle.model_year} "
        f"{vehicle.manufacturer} "
        f"{vehicle.model_name} | "
        f"{int(vehicle.current_mileage):,} miles"
    )

    return vehicle_id, vehicle


def component_options():

    components = q.get_components()

    return {
        int(row.component_id): row.name
        for row in components.itertuples()
    }


# ==========================================
# VEHICLE REGISTRATION
# ==========================================

def vehicle_registration():

    st.title("Vehicle Registration")

    st.caption(
        "Register an individual vehicle using "
        "an existing model configuration."
    )

    models = q.get_vehicle_models()

    manufacturer = st.selectbox(
        "Manufacturer",
        sorted(models.manufacturer.unique())
    )

    filtered = models[
        models.manufacturer == manufacturer
    ]

    model_name = st.selectbox(
        "Model",
        sorted(filtered.model_name.unique())
    )

    filtered = filtered[
        filtered.model_name == model_name
    ]

    model_year = st.selectbox(
        "Model Year",
        sorted(
            filtered.model_year.unique(),
            reverse=True
        )
    )

    filtered = filtered[
        filtered.model_year == model_year
    ]

    configurations = {
        int(row.model_id): row.engine
        for row in filtered.itertuples()
    }

    model_id = st.selectbox(
        "Engine Configuration",
        list(configurations),
        format_func=lambda x: configurations[x]
    )

    with st.form("register_vehicle_form"):

        vin = st.text_input(
            "Vehicle Identification Number",
            max_chars=17,
            help="Enter a 17-character test VIN."
        )

        mileage = st.number_input(
            "Current Mileage",
            min_value=0,
            value=60000,
            step=1000
        )

        purchase_date = st.date_input(
            "Purchase Date",
            value=date.today(),
            max_value=date.today()
        )

        submitted = st.form_submit_button(
            "Register Vehicle",
            type="primary"
        )

    if submitted:

        vin = vin.strip().upper()

        if not re.fullmatch(
            r"[A-HJ-NPR-Z0-9]{17}", vin
        ):
            st.error(
                "VIN must contain 17 valid characters "
                "and cannot contain I, O, or Q."
            )
            return

        try:

            vehicle_id = tx.register_vehicle(
                model_id=int(model_id),
                vin=vin,
                current_mileage=int(mileage),
                purchase_date=purchase_date
            )

        except Exception as e:

            st.error(f"Registration failed: {e}")
            return

        st.session_state[
            "selected_vehicle"
        ] = vehicle_id

        st.success(
            f"Vehicle #{vehicle_id} registered successfully."
        )


# ==========================================
# MAINTENANCE RECORD MANAGEMENT
# ==========================================

def manage_maintenance_records():

    st.title("Edit Maintenance Records")

    vehicle_id, vehicle = select_vehicle(
        "edit_maintenance_vehicle"
    )

    history = q.maintenance_history(vehicle_id)

    show_table(history)

    if history.empty:
        st.info("No maintenance records found.")
        return

    record_id = st.selectbox(
        "Select Maintenance Record",
        history.record_id.tolist(),
        format_func=lambda rid: (
            f"#{rid} — "
            + history.loc[
                history.record_id == rid,
                "service_type"
            ].iloc[0]
        )
    )

    record = q.get_maintenance_record(
        int(record_id)
    ).iloc[0]

    components = component_options()
    component_ids = list(components)

    tab1, tab2, tab3 = st.tabs([
        "Edit Record",
        "Delete Record",
        "Audit History"
    ])

    with tab1:

        with st.form(f"edit_record_{record_id}"):

            component_id = st.selectbox(
                "Component",
                component_ids,
                index=component_ids.index(
                    int(record.component_id)
                ),
                format_func=lambda x: components[x]
            )

            service_type = st.text_input(
                "Service Type",
                value=record.service_type
            )

            service_date = st.date_input(
                "Service Date",
                value=pd.Timestamp(
                    record.service_date
                ).date(),
                max_value=date.today()
            )

            mileage = st.number_input(
                "Mileage",
                min_value=0,
                value=int(record.mileage)
            )

            cost = st.number_input(
                "Service Cost ($)",
                min_value=0.0,
                value=float(record.cost)
            )

            notes = st.text_area(
                "Notes",
                value=record.notes or ""
            )

            submitted = st.form_submit_button(
                "Update Record",
                type="primary"
            )

        if submitted:

            try:

                tx.update_maintenance(
                    record_id=int(record_id),
                    component_id=int(component_id),
                    service_date=service_date,
                    mileage=int(mileage),
                    service_type=service_type,
                    cost=float(cost),
                    notes=notes
                )

            except Exception as e:

                st.error(f"Update failed: {e}")

            else:

                st.success(
                    f"Record #{record_id} updated."
                )

                show_table(
                    q.record_audit_history(
                        int(record_id)
                    )
                )

    with tab2:

        st.warning(
            "Deleting a maintenance record is permanent. "
            "The audit history will be retained."
        )

        confirmed = st.checkbox(
            "Confirm record deletion",
            key=f"confirm_delete_{record_id}"
        )

        if st.button(
            "Delete Record",
            disabled=not confirmed
        ):

            try:

                tx.delete_maintenance(
                    int(record_id)
                )

            except Exception as e:

                st.error(f"Deletion failed: {e}")

            else:

                st.success(
                    f"Record #{record_id} deleted."
                )

                show_table(
                    q.record_audit_history(
                        int(record_id)
                    )
                )

                st.stop()

    with tab3:

        show_table(
            q.record_audit_history(
                int(record_id)
            )
        )


# ==========================================
# FAILURE MANAGEMENT
# ==========================================

def failure_manager():

    st.title("Mechanical Failure Manager")

    vehicle_id, vehicle = select_vehicle(
        "failure_vehicle"
    )

    tab1, tab2 = st.tabs([
        "Failure History",
        "Record New Failure"
    ])

    with tab1:

        history = q.failure_history(vehicle_id)

        a, b, c = st.columns(3)

        a.metric("Recorded Failures", len(history))

        b.metric(
            "Total Repair Cost",
            f"${history.repair_cost.sum():,.2f}"
        )

        c.metric(
            "Severe Failures",
            int(
                (history.severity == "Severe").sum()
            )
        )

        show_table(history)

    with tab2:

        components = component_options()

        with st.form("new_failure_form"):

            component_id = st.selectbox(
                "Failed Component",
                list(components),
                format_func=lambda x: components[x]
            )

            failure_date = st.date_input(
                "Failure Date",
                value=date.today(),
                max_value=date.today()
            )

            mileage = st.number_input(
                "Mileage at Failure",
                min_value=0,
                value=int(vehicle.current_mileage)
            )

            severity = st.selectbox(
                "Severity",
                ["Minor", "Moderate", "Severe"]
            )

            cost = st.number_input(
                "Repair Cost ($)",
                min_value=0.0,
                value=250.0
            )

            description = st.text_area(
                "Failure Description"
            )

            submitted = st.form_submit_button(
                "Record Failure",
                type="primary"
            )

        if submitted:

            try:

                failure_id = tx.add_failure(
                    vehicle_id=vehicle_id,
                    component_id=int(component_id),
                    failure_date=failure_date,
                    mileage=int(mileage),
                    severity=severity,
                    repair_cost=float(cost),
                    description=description
                )

            except Exception as e:

                st.error(f"Insert failed: {e}")

            else:

                st.success(
                    f"Failure #{failure_id} recorded."
                )


# ==========================================
# DIAGNOSTIC MANAGEMENT
# ==========================================

def diagnostic_manager():

    st.title("Diagnostic Report Manager")

    vehicle_id, vehicle = select_vehicle(
        "diagnostic_vehicle"
    )

    tab1, tab2 = st.tabs([
        "Diagnostic History",
        "New Diagnostic Report"
    ])

    with tab1:

        history = q.diagnostic_history(vehicle_id)

        show_table(
            history.drop(
                columns=["diagnostic_data"]
            )
        )

        if not history.empty:

            report_id = st.selectbox(
                "Inspect JSONB Report",
                history.report_id.tolist()
            )

            document = history.loc[
                history.report_id == report_id,
                "diagnostic_data"
            ].iloc[0]

            st.json(document)

    with tab2:

        with st.form("diagnostic_form"):

            code = st.text_input(
                "Diagnostic Trouble Code",
                value="P0300",
                max_chars=5
            )

            report_date = st.date_input(
                "Report Date",
                value=date.today(),
                max_value=date.today()
            )

            mileage = st.number_input(
                "Current Mileage",
                min_value=0,
                value=int(vehicle.current_mileage)
            )

            check_engine = st.checkbox(
                "Check Engine Light",
                value=True
            )

            voltage = st.number_input(
                "Battery Voltage",
                min_value=0.0,
                max_value=30.0,
                value=12.6
            )

            temperature = st.number_input(
                "Coolant Temperature (°C)",
                min_value=-40.0,
                max_value=200.0,
                value=90.0
            )

            notes = st.text_area(
                "Diagnostic Notes"
            )

            submitted = st.form_submit_button(
                "Save JSONB Report",
                type="primary"
            )

        if submitted:

            code = code.strip().upper()

            if not re.fullmatch(
                r"[PBCU][0-3][0-9A-F]{3}", code
            ):
                st.error(
                    "Invalid diagnostic code format."
                )
                return

            document = {
                "dtc_code": code,
                "check_engine_light": check_engine,
                "sensor_readings": {
                    "battery_voltage": float(voltage),
                    "coolant_temperature_c":
                        float(temperature)
                },
                "scanner_type": "OBD-II",
                "source": "manual_demo_entry",
                "notes": notes
            }

            try:

                report_id = tx.add_diagnostic(
                    vehicle_id=vehicle_id,
                    report_date=report_date,
                    mileage=int(mileage),
                    diagnostic_data=document
                )

            except Exception as e:

                st.error(f"Insert failed: {e}")

            else:

                st.success(
                    f"Diagnostic #{report_id} saved."
                )

                st.json(document)


# ==========================================
# VEHICLE COMPARISON
# ==========================================

def vehicle_comparison():

    st.title("Vehicle Comparison")

    st.caption(
        "Compare recorded maintenance costs, "
        "failure events, and diagnostic histories."
    )

    bounds = q.get_vehicle_id_bounds().iloc[0]

    maximum = int(bounds.maximum_id)

    count = st.slider(
        "Number of Vehicles",
        min_value=2,
        max_value=4,
        value=2
    )

    columns = st.columns(count)

    vehicle_ids = []

    for i, column in enumerate(columns):

        vehicle_ids.append(
            int(column.number_input(
                f"Vehicle {i + 1} ID",
                min_value=1,
                max_value=maximum,
                value=i + 1,
                key=f"comparison_{i}"
            ))
        )

    if len(set(vehicle_ids)) != count:

        st.warning(
            "Please select distinct vehicles."
        )
        return

    results = q.vehicle_comparison(vehicle_ids)

    if len(results) != count:

        st.error(
            "One or more vehicles were not found."
        )
        return

    results["vehicle"] = (
        results.model_year.astype(str)
        + " "
        + results.manufacturer
        + " "
        + results.model_name
        + " (#"
        + results.vehicle_id.astype(str)
        + ")"
    )

    for column, row in zip(
        columns, results.itertuples()
    ):

        with column:

            st.subheader(row.vehicle)

            st.metric(
                "Mileage",
                f"{row.current_mileage:,}"
            )

            st.metric(
                "Recorded Cost",
                f"${row.total_cost:,.2f}"
            )

            st.metric(
                "Failure Events",
                int(row.failure_count)
            )

    cost_data = results.melt(
        id_vars=["vehicle"],
        value_vars=[
            "maintenance_cost",
            "repair_cost"
        ],
        var_name="cost_type",
        value_name="cost"
    )

    fig = px.bar(
        cost_data,
        x="vehicle",
        y="cost",
        color="cost_type",
        barmode="stack",
        title="Recorded Maintenance and Repair Costs",
        labels={
            "vehicle": "Vehicle",
            "cost": "Recorded Cost ($)",
            "cost_type": "Cost Type"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    fig = px.bar(
        results,
        x="vehicle",
        y="recorded_cost_per_1000_miles",
        color="vehicle",
        title="Recorded Cost per 1,000 Miles"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    show_table(results)

    st.warning(
        "Comparisons describe simulated records, "
        "not actual vehicle reliability."
    )


# ==========================================
# AUDIT HISTORY
# ==========================================

def audit_explorer():

    st.title("Maintenance Audit History")

    st.caption(
        "Database-generated history of INSERT, "
        "UPDATE, and DELETE operations."
    )

    record_id = st.number_input(
        "Filter by Record ID (0 = All)",
        min_value=0,
        value=0
    )

    limit = st.selectbox(
        "Maximum Recent Records",
        [25, 50, 100, 250, 500]
    )

    if record_id:

        records = q.record_audit_history(
            int(record_id)
        )

    else:

        records = q.audit_history(limit)

    operation = st.selectbox(
        "Operation",
        ["All", "INSERT", "UPDATE", "DELETE"]
    )

    if operation != "All":

        records = records[
            records.operation == operation
        ]

    show_table(
        records.drop(
            columns=["old_data", "new_data"]
        )
    )

    if records.empty:

        st.info("No matching audit records.")
        return

    audit_id = st.selectbox(
        "Inspect Audit Record",
        records.audit_id.tolist()
    )

    selected = records.loc[
        records.audit_id == audit_id
    ].iloc[0]

    left, right = st.columns(2)

    with left:

        st.subheader("Previous State")

        if selected.old_data is None:
            st.caption("No previous state.")
        else:
            st.json(selected.old_data)

    with right:

        st.subheader("New State")

        if selected.new_data is None:
            st.caption("No new state.")
        else:
            st.json(selected.new_data)


# ==========================================
# DATABASE ARCHITECTURE
# ==========================================

def database_architecture():

    st.title("Database Architecture")

    st.caption(
        "Live PostgreSQL schema and storage information."
    )

    st.subheader("Entity Relationships")

    st.graphviz_chart("""
        digraph Schema {

            rankdir=TB;

            node [
                shape=box,
                style=rounded
            ];

            manufacturers -> vehicle_models;
            vehicle_models -> vehicles;
            vehicle_models -> maintenance_schedules;

            vehicles -> maintenance_records;
            vehicles -> failure_records;
            vehicles -> diagnostic_reports;

            components -> maintenance_records;
            components -> failure_records;
            components -> maintenance_schedules;

            maintenance_records -> maintenance_audit [
                style=dashed,
                label="audit trigger"
            ];
        }
    """)

    st.caption(
        "Solid arrows represent parent-to-child "
        "foreign key relationships. The dashed arrow "
        "represents trigger-generated audit history."
    )

    st.subheader("Table Storage")

    tables = q.run_query("""
        SELECT
            relname AS table_name,
            n_live_tup AS estimated_rows,
            pg_size_pretty(
                pg_relation_size(relid)
            ) AS table_size,
            pg_size_pretty(
                pg_indexes_size(relid)
            ) AS index_size,
            pg_size_pretty(
                pg_total_relation_size(relid)
            ) AS total_size
        FROM pg_stat_user_tables
        ORDER BY
            pg_total_relation_size(relid) DESC
    """)

    show_table(tables)

    st.subheader("Database Indexes")

    indexes = q.run_query("""
        SELECT
            tablename AS table_name,
            indexname AS index_name,
            indexdef AS definition
        FROM pg_indexes
        WHERE schemaname = 'public'
        ORDER BY tablename, indexname
    """)

    show_table(indexes)

    st.subheader("Database Triggers")

    triggers = q.run_query("""
        SELECT DISTINCT
            trigger_name,
            event_object_table AS table_name,
            action_timing,
            event_manipulation
        FROM information_schema.triggers
        WHERE trigger_schema = 'public'
        ORDER BY trigger_name, event_manipulation
    """)

    show_table(triggers)

    st.subheader("Table Column Definitions")

    table_name = st.selectbox(
        "Inspect Table",
        tables.table_name.tolist()
    )

    columns = q.run_query("""
        SELECT
            column_name,
            data_type,
            is_nullable,
            column_default
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = :table_name
        ORDER BY ordinal_position
    """, {"table_name": table_name})

    show_table(columns)

    st.divider()

    st.subheader("Database Health Monitoring")

    st.caption(
        "Execute live integrity and "
        "database configuration checks."
    )

    if st.button(
        "Run System Health Check",
        type="primary"
    ):

        with st.spinner(
            "Checking database integrity..."
        ):

            results = run_health_checks()

        passed = sum(
            r["passed"] for r in results
        )

        failed = len(results) - passed

        a, b, c = st.columns(3)

        a.metric("Total Checks", len(results))
        b.metric("Passed", passed)
        c.metric("Failed", failed)

        st.progress(passed / len(results))

        for result in results:

            if result["passed"]:

                st.success(result["check"])

            else:

                st.error(result["check"])

                if result["error"]:
                    st.code(result["error"])

        if failed == 0:

            st.success(
                "All database health checks passed."
            )
