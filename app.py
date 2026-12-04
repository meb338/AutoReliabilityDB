
from pathlib import Path
from datetime import date
import extended_pages as ep
import streamlit as st
import pandas as pd
import plotly.express as px
import queries as q
from auth import require_login
from transactions import add_maintenance

require_login()

st.set_page_config(
    page_title="AutoReliabilityDB",
    page_icon="🚗",
    layout="wide"
)


st.markdown("""
<style>
    .block-container {
        padding-top: 2rem;
    }

    [data-testid="stMetric"] {
        border: 1px solid #80808044;
        border-radius: 10px;
        padding: 15px;
    }
</style>
""", unsafe_allow_html=True)


st.sidebar.title("🚗 AutoReliabilityDB")
st.sidebar.caption(
    "Vehicle Maintenance & Reliability Analytics"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Vehicle Explorer",
        "Vehicle Registration",
        "Vehicle Comparison",
        "Maintenance Manager",
        "Edit Maintenance Records",
        "Failure Manager",
        "Reliability Analytics",
        "Diagnostic Explorer",
        "Diagnostic Manager",
        "Audit History",
        "Database Performance",
        "Database Architecture"
    ]
)

st.sidebar.divider()
st.sidebar.caption("CSDS 341 Final Project")
st.sidebar.caption("PostgreSQL 18 | Python | Streamlit")
st.sidebar.info("All vehicle data is synthetic.")


def show_table(df):
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )


def vehicle_selector(key):

    bounds = q.get_vehicle_id_bounds().iloc[0]

    minimum = int(bounds.minimum_id)
    maximum = int(bounds.maximum_id)

    default = int(
        st.session_state.get(
            "selected_vehicle", minimum
        )
    )

    return int(st.number_input(
        "Vehicle ID",
        min_value=minimum,
        max_value=maximum,
        value=max(minimum, min(default, maximum)),
        step=1,
        key=key
    ))


# ==========================================
# PAGE 1: DASHBOARD
# ==========================================

if page == "Dashboard":

    st.title("Vehicle Fleet Dashboard")

    st.caption(
        "Explore simulated vehicle maintenance, "
        "mechanical failures, and diagnostic records."
    )

    summary = q.dashboard_summary().iloc[0]

    a, b, c, d = st.columns(4)

    a.metric(
        "Vehicles",
        f"{int(summary.total_vehicles):,}"
    )

    b.metric(
        "Vehicle Models",
        f"{int(summary.total_models):,}"
    )

    c.metric(
        "Maintenance Records",
        f"{int(summary.maintenance_records):,}"
    )

    d.metric(
        "Failure Records",
        f"{int(summary.failure_records):,}"
    )

    a, b, c = st.columns(3)

    a.metric(
        "Diagnostic Reports",
        f"{int(summary.diagnostic_reports):,}"
    )

    b.metric(
        "Average Repair Cost",
        f"${summary.average_repair_cost:,.2f}"
    )

    c.metric(
        "Average Service Cost",
        f"${summary.average_service_cost:,.2f}"
    )

    st.divider()

    left, right = st.columns(2)

    with left:

        st.subheader("Most Common Recorded Failures")

        failures = q.common_failures().head(10)

        fig = px.bar(
            failures,
            x="failure_count",
            y="component",
            orientation="h",
            color="failure_count",
            color_continuous_scale="Blues",
            labels={
                "failure_count": "Recorded Failures",
                "component": "Component"
            }
        )

        fig.update_layout(
            yaxis={"categoryorder": "total ascending"},
            coloraxis_showscale=False
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with right:

        st.subheader("Maintenance Cost by Manufacturer")

        costs = q.manufacturer_costs()

        fig = px.bar(
            costs,
            x="manufacturer",
            y="cost_per_vehicle",
            color="cost_per_vehicle",
            color_continuous_scale="Teal",
            labels={
                "manufacturer": "Manufacturer",
                "cost_per_vehicle": "Cost per Vehicle ($)"
            }
        )

        fig.update_layout(
            coloraxis_showscale=False
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.warning(
        "These statistics describe a simulated dataset "
        "and are not real-world reliability estimates."
    )


# ==========================================
# PAGE 2: VEHICLE EXPLORER
# ==========================================

elif page == "Vehicle Explorer":

    st.title("Vehicle Explorer")

    a, b, c = st.columns(3)

    make = a.text_input(
        "Manufacturer",
        placeholder="Chevrolet"
    )

    model = b.text_input(
        "Model",
        placeholder="Colorado"
    )

    year = c.selectbox(
        "Model Year",
        ["All"] + list(range(2020, 2009, -1))
    )

    results = q.search_vehicles(
        make,
        model,
        None if year == "All" else int(year)
    )

    st.caption(
        f"Showing {len(results):,} matching vehicles "
        "(maximum 500)."
    )

    show_table(results)

    if not results.empty:

        selected = st.selectbox(
            "Select a vehicle",
            results["vehicle_id"].tolist(),
            format_func=lambda vid: (
                f"Vehicle #{vid} — "
                + results.loc[
                    results.vehicle_id == vid,
                    "model_name"
                ].iloc[0]
            )
        )

        st.session_state["selected_vehicle"] = int(
            selected
        )

        details = q.ownership_cost(
            int(selected)
        ).iloc[0]

        st.divider()

        st.subheader(
            f"{details.model_year} "
            f"{details.manufacturer} "
            f"{details.model_name}"
        )

        a, b, c, d = st.columns(4)

        a.metric(
            "Current Mileage",
            f"{int(details.current_mileage):,}"
        )

        b.metric(
            "Maintenance Cost",
            f"${details.maintenance_cost:,.2f}"
        )

        c.metric(
            "Repair Cost",
            f"${details.repair_cost:,.2f}"
        )

        d.metric(
            "Total Recorded Cost",
            f"${details.total_cost:,.2f}"
        )

        st.subheader("Maintenance History")

        show_table(
            q.maintenance_history(int(selected))
        )


# ==========================================
# PAGE 3: MAINTENANCE MANAGER
# ==========================================

elif page == "Maintenance Manager":

    st.title("Maintenance Manager")

    vehicle_id = vehicle_selector("maintenance_id")

    details = q.ownership_cost(vehicle_id)

    if details.empty:

        st.error("Vehicle not found.")
        st.stop()

    vehicle = details.iloc[0]

    st.subheader(
        f"{vehicle.model_year} "
        f"{vehicle.manufacturer} "
        f"{vehicle.model_name}"
    )

    st.metric(
        "Current Mileage",
        f"{int(vehicle.current_mileage):,} miles"
    )

    recommendations = q.overdue_maintenance(
        vehicle_id
    )

    a, b, c = st.columns(3)

    a.metric(
        "Due Services",
        int(
            recommendations["status"]
            .isin(["Due", "Due - No Record"])
            .sum()
        )
    )

    b.metric(
        "Due Soon",
        int(
            (recommendations.status == "Due Soon")
            .sum()
        )
    )

    c.metric(
        "Up to Date",
        int(
            (recommendations.status == "Up to Date")
            .sum()
        )
    )

    tab1, tab2, tab3 = st.tabs([
        "Service Recommendations",
        "Maintenance History",
        "Record New Service"
    ])

    with tab1:

        st.caption(
            "Recommendations use illustrative "
            "service intervals."
        )

        def status_color(value):

            if value in ["Due", "Due - No Record"]:
                return "color: #ef4444"

            if value == "Due Soon":
                return "color: #f59e0b"

            if value == "Up to Date":
                return "color: #22c55e"

            return ""

        display = recommendations[[
            "component",
            "service_type",
            "last_service_mileage",
            "next_service_mileage",
            "miles_remaining",
            "next_service_date",
            "estimated_cost",
            "status"
        ]]

        st.dataframe(
            display.style.map(
                status_color,
                subset=["status"]
            ),
            use_container_width=True,
            hide_index=True
        )

    with tab2:

        show_table(
            q.maintenance_history(vehicle_id)
        )

    with tab3:

        components = q.run_query("""
            SELECT component_id, name
            FROM components
            ORDER BY name
        """)

        component_map = dict(zip(
            components.component_id,
            components.name
        ))

        with st.form("maintenance_form"):

            component_id = st.selectbox(
                "Component",
                list(component_map.keys()),
                format_func=lambda x: component_map[x]
            )

            service_type = st.selectbox(
                "Service Type",
                [
                    "Oil Change",
                    "Replacement",
                    "Tire Rotation",
                    "Fluid Replacement",
                    "Coolant Flush",
                    "Inspection",
                    "Repair"
                ]
            )

            service_date = st.date_input(
                "Service Date",
                value=date.today(),
                max_value=date.today()
            )

            mileage = st.number_input(
                "Service Mileage",
                min_value=0,
                value=int(vehicle.current_mileage),
                step=100
            )

            cost = st.number_input(
                "Service Cost ($)",
                min_value=0.0,
                value=65.0,
                step=5.0
            )

            notes = st.text_area("Service Notes")

            submitted = st.form_submit_button(
                "Save Maintenance Record",
                type="primary"
            )

        if submitted:

            try:

                record_id = add_maintenance(
                    vehicle_id=vehicle_id,
                    component_id=int(component_id),
                    service_date=service_date,
                    mileage=int(mileage),
                    service_type=service_type,
                    cost=float(cost),
                    notes=notes
                )

                st.success(
                    f"Maintenance record #{record_id} "
                    "committed successfully."
                )

                st.info(
                    "Database triggers automatically "
                    "update mileage when necessary "
                    "and create an audit record."
                )

                audit = q.run_query("""
                    SELECT
                        audit_id,
                        record_id,
                        operation,
                        changed_at
                    FROM maintenance_audit
                    WHERE record_id = :record_id
                    ORDER BY audit_id DESC
                """, {"record_id": record_id})

                st.subheader("Generated Audit Record")

                show_table(audit)

                if st.button("Refresh Vehicle Data"):
                    st.rerun()

            except Exception as e:

                st.error(
                    f"Transaction rolled back: {e}"
                )


# ==========================================
# PAGE 4: RELIABILITY ANALYTICS
# ==========================================

elif page == "Reliability Analytics":

    st.title("Reliability Analytics")

    st.warning(
        "All results are simulated. Rankings do not "
        "represent actual manufacturer reliability."
    )

    tab1, tab2, tab3, tab4 = st.tabs([
        "Model Rankings",
        "Component Failures",
        "Mileage Distribution",
        "Repeated Failures"
    ])

    with tab1:

        rankings = q.reliability_rankings()

        manufacturer = st.selectbox(
            "Filter Manufacturer",
            ["All"] + sorted(
                rankings.manufacturer.unique().tolist()
            )
        )

        if manufacturer != "All":

            rankings = rankings[
                rankings.manufacturer == manufacturer
            ]

        st.caption(
            "Rankings use recorded failures per "
            "vehicle, with at least 20 vehicles "
            "per model group."
        )

        show_table(rankings)

    with tab2:

        failures = q.common_failures()

        show_table(failures)

        st.subheader("Average Mileage at Failure")

        mileage = q.failure_mileage()

        fig = px.bar(
            mileage.head(15),
            x="average_failure_mileage",
            y="component",
            orientation="h",
            labels={
                "average_failure_mileage":
                    "Average Failure Mileage",
                "component": "Component"
            }
        )

        fig.update_layout(
            yaxis={"categoryorder": "total descending"}
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with tab3:

        mileage = q.mileage_risk()

        component = st.selectbox(
            "Select Component",
            sorted(
                mileage.component.unique().tolist()
            )
        )

        filtered = mileage[
            mileage.component == component
        ].copy()

        filtered["mileage_range"] = (
            filtered.mileage_start.astype(str)
            + " - "
            + filtered.mileage_end.astype(str)
        )

        fig = px.bar(
            filtered,
            x="mileage_range",
            y="failure_count",
            labels={
                "mileage_range": "Mileage Range",
                "failure_count": "Recorded Failures"
            }
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.caption(
            "Event counts by mileage range, "
            "not failure probabilities."
        )

    with tab4:

        show_table(q.repeated_failures())


# ==========================================
# PAGE 5: DIAGNOSTIC EXPLORER
# ==========================================

elif page == "Diagnostic Explorer":

    st.title("JSONB Diagnostic Explorer")

    st.caption(
        "Search semi-structured OBD-II diagnostic "
        "reports stored in PostgreSQL JSONB."
    )

    codes = {
        "P0300": "Random or multiple cylinder misfire",
        "P0420": "Catalyst system efficiency",
        "P0171": "System too lean",
        "P0455": "Large EVAP system leak",
        "P0128": "Coolant temperature below threshold",
        "P0301": "Cylinder 1 misfire",
        "P0442": "Small EVAP system leak",
        "P0401": "Insufficient EGR flow",
        "P0101": "Mass airflow sensor range",
        "P0562": "System voltage low"
    }

    code = st.selectbox(
        "Diagnostic Trouble Code",
        list(codes.keys()),
        format_func=lambda c: f"{c} — {codes[c]}"
    )

    results = q.diagnostic_search(code)

    total = q.run_query("""
        SELECT COUNT(*) AS matches
        FROM diagnostic_reports
        WHERE diagnostic_data @>
            jsonb_build_object(
                'dtc_code',
                CAST(:code AS text)
            )
    """, {"code": code}).iloc[0]["matches"]

    a, b = st.columns(2)

    a.metric("Matching Reports", f"{int(total):,}")
    b.metric("Displayed Reports", len(results))

    show_table(results)

    if not results.empty:

        report_id = st.selectbox(
            "Inspect Raw JSON Document",
            results.report_id.tolist()
        )

        document = q.run_query("""
            SELECT diagnostic_data
            FROM diagnostic_reports
            WHERE report_id = :report_id
        """, {"report_id": int(report_id)})

        st.json(
            document.iloc[0]["diagnostic_data"]
        )

    with st.expander("JSONB SQL Query"):

        st.code("""
SELECT *
FROM diagnostic_reports
WHERE diagnostic_data @>
    '{"dtc_code": "P0300"}'::jsonb;
        """, language="sql")

        st.code("""
CREATE INDEX idx_diagnostics_json
ON diagnostic_reports
USING GIN (diagnostic_data jsonb_path_ops);
        """, language="sql")


# ==========================================
# PAGE 6: DATABASE PERFORMANCE
# ==========================================

elif page == "Database Performance":

    st.title("Database Performance Laboratory")

    st.caption(
        "Measured PostgreSQL query performance "
        "before and after workload-driven indexing."
    )

    base_dir = Path(__file__).resolve().parent

    benchmark_file = (
        base_dir / "results" / "benchmarks.csv"
    )

    if not benchmark_file.exists():

        st.error(
            "Benchmark results not found. "
            "Run python benchmark.py first."
        )

        st.stop()

    benchmarks = pd.read_csv(benchmark_file)

    labels = {
        "maintenance_lookup":
            "B-tree Lookup",
        "maintenance_mileage_range":
            "Composite B-tree",
        "jsonb_diagnostic_search":
            "JSONB GIN",
        "failure_history":
            "Covering Index"
    }

    benchmarks["label"] = (
        benchmarks.experiment.map(labels)
    )

    a, b, c = st.columns(3)

    a.metric(
        "Maximum Speedup",
        f"{benchmarks.speedup.max():,.2f}x"
    )

    b.metric(
        "Optimized Experiments",
        int((benchmarks.speedup > 1).sum())
    )

    c.metric(
        "Runs per Configuration",
        int(benchmarks.repetitions.iloc[0])
    )

    st.subheader("Before vs. After Indexing")

    log_scale = st.checkbox(
        "Use logarithmic scale",
        value=True
    )

    plot_data = benchmarks.melt(
        id_vars=["label"],
        value_vars=[
            "baseline_median_ms",
            "optimized_median_ms"
        ],
        var_name="configuration",
        value_name="execution_time_ms"
    )

    plot_data["configuration"] = (
        plot_data.configuration.map({
            "baseline_median_ms": "Baseline",
            "optimized_median_ms": "Optimized"
        })
    )

    fig = px.bar(
        plot_data,
        x="label",
        y="execution_time_ms",
        color="configuration",
        barmode="group",
        log_y=log_scale,
        labels={
            "label": "Index Strategy",
            "execution_time_ms":
                "Median Execution Time (ms)",
            "configuration": "Configuration"
        },
        color_discrete_map={
            "Baseline": "#94a3b8",
            "Optimized": "#22c55e"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader("Detailed Experimental Results")

    show_table(benchmarks[[
        "label",
        "baseline_median_ms",
        "optimized_median_ms",
        "speedup",
        "improvement_percent",
        "index_size_kb",
        "baseline_buffers",
        "optimized_buffers"
    ]].round(4))

    st.subheader("Execution Plan Comparison")

    experiment = st.selectbox(
        "Select Experiment",
        benchmarks.experiment.tolist(),
        format_func=lambda x: labels.get(x, x)
    )

    selected = benchmarks[
        benchmarks.experiment == experiment
    ].iloc[0]

    left, right = st.columns(2)

    left.metric(
        "Baseline Execution",
        f"{selected.baseline_median_ms:.4f} ms"
    )

    right.metric(
        "Optimized Execution",
        f"{selected.optimized_median_ms:.4f} ms"
    )

    left.write(
        f"**Scan:** {selected.baseline_scan}"
    )

    right.write(
        f"**Scan:** {selected.optimized_scan}"
    )

    for column, stage in [
        (left, "baseline"),
        (right, "optimized")
    ]:

        plan_file = (
            base_dir
            / "results"
            / "query_plans"
            / f"{experiment}_{stage}.json"
        )

        if plan_file.exists():

            with column.expander(
                f"{stage.title()} Execution Plan"
            ):

                st.code(
                    plan_file.read_text(
                        encoding="utf-8"
                    ),
                    language="json"
                )

    st.download_button(
        "Download Benchmark Results",
        benchmarks.to_csv(index=False),
        file_name="benchmarks.csv",
        mime="text/csv"
    )

    st.info(
        "Methodology: three warm-up runs and 20 "
        "measured executions per configuration "
        "using EXPLAIN ANALYZE with buffer statistics. "
        "Results reflect isolated, warm-cache queries."
    )
elif page == "Vehicle Registration":

    ep.vehicle_registration()


elif page == "Vehicle Comparison":

    ep.vehicle_comparison()


elif page == "Edit Maintenance Records":

    ep.manage_maintenance_records()


elif page == "Failure Manager":

    ep.failure_manager()


elif page == "Diagnostic Manager":

    ep.diagnostic_manager()


elif page == "Audit History":

    ep.audit_explorer()


elif page == "Database Architecture":

    ep.database_architecture()