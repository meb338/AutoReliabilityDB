
import json
import statistics
from pathlib import Path

import pandas as pd
from sqlalchemy import text
from db import engine


RESULTS_DIR = Path("results")
PLANS_DIR = RESULTS_DIR / "query_plans"

RESULTS_DIR.mkdir(exist_ok=True)
PLANS_DIR.mkdir(exist_ok=True)

REPETITIONS = 20
WARMUP_RUNS = 3


EXPERIMENTS = [
    {
        "name": "maintenance_lookup",
        "table": "maintenance_records",
        "index_name": "idx_maintenance_vehicle",
        "index_sql": """
            CREATE INDEX idx_maintenance_vehicle
            ON maintenance_records(vehicle_id)
        """,
        "query": """
            SELECT *
            FROM maintenance_records
            WHERE vehicle_id = 1
        """
    },
    {
        "name": "maintenance_mileage_range",
        "table": "maintenance_records",
        "index_name": "idx_maintenance_vehicle_mileage",
        "index_sql": """
            CREATE INDEX idx_maintenance_vehicle_mileage
            ON maintenance_records(vehicle_id, mileage)
        """,
        "query": """
            SELECT *
            FROM maintenance_records
            WHERE vehicle_id = 1
              AND mileage BETWEEN 20000 AND 150000
            ORDER BY mileage
        """
    },
    {
        "name": "jsonb_diagnostic_search",
        "table": "diagnostic_reports",
        "index_name": "idx_diagnostics_json",
        "index_sql": """
            CREATE INDEX idx_diagnostics_json
            ON diagnostic_reports
            USING GIN (diagnostic_data jsonb_path_ops)
        """,
        "query": """
            SELECT *
            FROM diagnostic_reports
            WHERE diagnostic_data @>
                '{"dtc_code": "P0300"}'::jsonb
        """
    },
    {
        "name": "failure_history",
        "table": "failure_records",
        "index_name": "idx_failure_covering",
        "index_sql": """
            CREATE INDEX idx_failure_covering
            ON failure_records(vehicle_id)
            INCLUDE (
                component_id,
                mileage,
                repair_cost
            )
        """,
        "query": """
            SELECT
                component_id,
                mileage,
                repair_cost
            FROM failure_records
            WHERE vehicle_id = 1
        """
    }
]


def explain(conn, query):

    sql = (
        "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) "
        + query
    )

    result = conn.exec_driver_sql(sql).scalar()

    if isinstance(result, str):
        result = json.loads(result)

    return result[0]


def get_scan_types(plan):

    scans = []

    node_type = plan.get("Node Type", "")

    if "Scan" in node_type:
        scans.append(node_type)

    for child in plan.get("Plans", []):
        scans.extend(get_scan_types(child))

    return scans


def benchmark(conn, experiment, stage):

    query = experiment["query"]

    for _ in range(WARMUP_RUNS):
        explain(conn, query)

    execution_times = []
    buffer_counts = []
    scan_types = set()

    for _ in range(REPETITIONS):

        result = explain(conn, query)

        execution_times.append(
            result["Execution Time"]
        )

        plan = result["Plan"]

        buffers = (
            plan.get("Shared Hit Blocks", 0)
            + plan.get("Shared Read Blocks", 0)
        )

        buffer_counts.append(buffers)

        scan_types.update(get_scan_types(plan))

    plan_file = PLANS_DIR / (
        f"{experiment['name']}_{stage}.json"
    )

    plan_file.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8"
    )

    return {
        "mean_ms": statistics.mean(execution_times),
        "median_ms": statistics.median(execution_times),
        "std_ms": statistics.stdev(execution_times),
        "median_buffers": statistics.median(
            buffer_counts
        ),
        "scan_types": ", ".join(sorted(scan_types))
    }


def drop_experiment_indexes(conn):

    for experiment in EXPERIMENTS:

        index_name = experiment["index_name"]

        conn.execute(text(
            f"DROP INDEX IF EXISTS {index_name}"
        ))


results = []

with engine.connect().execution_options(
    isolation_level="AUTOCOMMIT"
) as conn:

    print("Preparing benchmark environment...")

    drop_experiment_indexes(conn)

    # Update statistics and visibility information.
    conn.execute(text("VACUUM ANALYZE"))

    for experiment in EXPERIMENTS:

        print("\n" + "=" * 65)
        print(experiment["name"].upper())
        print("=" * 65)

        # Isolate each experiment.
        drop_experiment_indexes(conn)

        print("Measuring baseline...")

        baseline = benchmark(
            conn, experiment, "baseline"
        )

        print(
            f"Baseline median: "
            f"{baseline['median_ms']:.4f} ms"
        )

        print("Creating index...")

        conn.execute(text(
            experiment["index_sql"]
        ))

        conn.execute(text(
            f"ANALYZE {experiment['table']}"
        ))

        print("Measuring optimized query...")

        optimized = benchmark(
            conn, experiment, "optimized"
        )

        print(
            f"Optimized median: "
            f"{optimized['median_ms']:.4f} ms"
        )

        index_bytes = conn.execute(text("""
            SELECT pg_relation_size(
                CAST(:name AS regclass)
            )
        """), {
            "name": experiment["index_name"]
        }).scalar()

        baseline_ms = baseline["median_ms"]
        optimized_ms = optimized["median_ms"]

        speedup = (
            baseline_ms / optimized_ms
            if optimized_ms > 0
            else None
        )

        improvement = (
            (baseline_ms - optimized_ms)
            / baseline_ms * 100
            if baseline_ms > 0
            else None
        )

        results.append({
            "experiment": experiment["name"],
            "index": experiment["index_name"],
            "baseline_median_ms": baseline_ms,
            "optimized_median_ms": optimized_ms,
            "baseline_mean_ms": baseline["mean_ms"],
            "optimized_mean_ms": optimized["mean_ms"],
            "baseline_std_ms": baseline["std_ms"],
            "optimized_std_ms": optimized["std_ms"],
            "baseline_buffers": baseline[
                "median_buffers"
            ],
            "optimized_buffers": optimized[
                "median_buffers"
            ],
            "baseline_scan": baseline["scan_types"],
            "optimized_scan": optimized["scan_types"],
            "speedup": speedup,
            "improvement_percent": improvement,
            "index_size_kb": index_bytes / 1024,
            "repetitions": REPETITIONS
        })

        print(f"Speedup: {speedup:.2f}x")
        print(f"Improvement: {improvement:.2f}%")
        print(
            f"Baseline scan: "
            f"{baseline['scan_types']}"
        )
        print(
            f"Optimized scan: "
            f"{optimized['scan_types']}"
        )
        print(
            f"Index size: "
            f"{index_bytes / 1024:.2f} KB"
        )

    # Restore a consistent final index configuration.
    drop_experiment_indexes(conn)

    # The composite index can also support lookups
    # on vehicle_id, so omit the redundant single index.
    for experiment in EXPERIMENTS[1:]:
        conn.execute(text(
            experiment["index_sql"]
        ))

    conn.execute(text("ANALYZE"))


df = pd.DataFrame(results)

output_file = RESULTS_DIR / "benchmarks.csv"

df.to_csv(output_file, index=False)

print("\n" + "=" * 65)
print("FINAL BENCHMARK RESULTS")
print("=" * 65)

print(df[[
    "experiment",
    "baseline_median_ms",
    "optimized_median_ms",
    "speedup",
    "improvement_percent",
    "index_size_kb"
]].round(4).to_string(index=False))

print(f"\nResults saved to {output_file}")
print(f"Query plans saved to {PLANS_DIR}")
