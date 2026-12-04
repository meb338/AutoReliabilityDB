# AutoReliabilityDB

AutoReliabilityDB is a Python and PostgreSQL teaching project for exploring synthetic vehicle maintenance, mechanical-failure, and OBD-II diagnostic data. It combines a relational schema, SQL analytics, workload-driven indexes, audit triggers, transaction handling, a Streamlit interface, and a small set of benchmark experiments.

## Project Objectives

- Model manufacturers, vehicle configurations, individual vehicles, components, schedules, maintenance, failures, diagnostics, and maintenance audit history.
- Demonstrate relational constraints, joins, aggregation, transactions, triggers, and JSONB querying.
- Explore maintenance history, simulated reliability measures, ownership costs, diagnostic reports, and query plans through a web application.
- Compare selected query plans and timings before and after creating workload-specific indexes.

All vehicle data is synthetic. The results are educational examples, not evidence about real vehicles or manufacturers.

## Technologies and Architecture

- PostgreSQL for relational storage, constraints, JSONB, PL/pgSQL triggers, and query plans.
- Python with SQLAlchemy and psycopg2 for database access and transaction handling.
- Streamlit for the application interface; pandas and Plotly for tabular and chart views; Graphviz for the schema diagram.
- `python-dotenv` loads local configuration from `.env`.

`db.py` constructs a SQLAlchemy engine from environment variables. `init_db.py` installs the schema and trigger definitions. `seed_db.py` loads the synthetic data, and `apply_indexes.py` applies the project indexes. `queries.py` contains parameterized SQL that returns pandas DataFrames. `transactions.py` validates and commits writes using SQLAlchemy transaction contexts. `app.py` provides login and page navigation; `extended_pages.py` implements additional workflows. Database triggers raise vehicle mileage when higher-mileage events are recorded and write snapshots of maintenance changes to the audit table.

## Repository Structure

```text
AutoReliabilityDB/
├── .env.example
├── .gitignore
├── .streamlit/config.toml
├── README.md
├── app.py
├── apply_indexes.py
├── auth.py
├── backups/                         # Local backups; ignored by Git
├── benchmark.py
├── database/
│   ├── additional_indexes.sql
│   ├── indexes.sql
│   ├── schema.sql
│   ├── seed_data.sql
│   └── triggers.sql
├── db.py
├── extended_pages.py
├── health_check.py
├── init_db.py
├── queries.py
├── requirements.txt
├── results/
│   ├── benchmarks.csv
│   ├── test_results.txt             # Created when the test instructions are run
│   └── query_plans/
│       ├── failure_history_{baseline,optimized}.json
│       ├── jsonb_diagnostic_search_{baseline,optimized}.json
│       ├── maintenance_lookup_{baseline,optimized}.json
│       └── maintenance_mileage_range_{baseline,optimized}.json
├── run_tests.py
├── seed_db.py
├── test_connection.py
├── test_crud.py
├── test_extended_queries.py
├── test_queries.py
├── test_restore.py
├── test_transactions.py
├── test_validation.py
├── transactions.py
├── validation.py
├── verify_data.py
└── verify_db.py
```

The local `.venv/`, Python caches, `.env`, and backup files are not submission source. Benchmark CSV and saved query-plan JSON files are intentional project evidence and are not ignored.

## Prerequisites

- Windows 10/11 with PowerShell.
- Python compatible with the pinned packages in `requirements.txt`.
- PostgreSQL server and the PostgreSQL command-line tools (`psql`, `createuser`, `createdb`, `pg_dump`, and `pg_restore`) available on `PATH`.
- A local PostgreSQL role permitted to create objects in the project database.

The application sidebar identifies PostgreSQL 18, but the project does not pin the server version or Python version. Use the same PostgreSQL major version for consistent benchmark and restore behavior where possible.

## Database Setup

Open PowerShell and create a database role. `createuser --pwprompt` prompts for the role password rather than putting it in command history:

```powershell
createuser --host localhost --port 5432 --username postgres --login --pwprompt autoreliability_user
createdb --host localhost --port 5432 --username postgres --owner autoreliability_user auto_reliability
```

These commands may prompt for the PostgreSQL administrator password. Use a fresh, empty database: the schema initialization is not an idempotent migration, and the seed script refuses to run when manufacturer rows already exist.

## Windows Installation

From the project directory, create a virtual environment and install the pinned dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell activation is restricted by local policy, you can invoke the environment's interpreter directly instead of changing policy:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Environment Configuration

Create a local `.env` from the placeholder template, then edit it locally. Do not commit `.env` or replace the placeholders in `.env.example` with real credentials.

```powershell
Copy-Item .env.example .env
notepad .env
```

Required application settings:

| Variable | Purpose | Default |
|---|---|---|
| `DB_USER` | PostgreSQL login role | None; required |
| `DB_PASSWORD` | PostgreSQL login password | None; required |
| `DB_NAME` | PostgreSQL database name | None; required |
| `DB_HOST` | PostgreSQL server host | `localhost` |
| `DB_PORT` | PostgreSQL server port | `5432` |
| `APP_PASSWORD` | Password for the Streamlit login gate | None; required |

The database settings are read by `db.py`; `APP_PASSWORD` is read by `auth.py`. The `.env` file is loaded by the application and is excluded from Git.

## Initialize and Run

With the virtual environment active and `.env` configured, run these commands from the project root, in order:

```powershell
python init_db.py
python seed_db.py
python apply_indexes.py
streamlit run app.py
```

The first three commands create the schema and triggers, generate data, and apply the project indexes. The seed SQL calls PostgreSQL `setseed(0.42)` and uses SQL `random()` functions; this is intended to make the generation reproducible but does not guarantee byte-for-byte identical data across PostgreSQL versions and execution environments.

The seed SQL defines 20 manufacturers, 385 model/year configurations, 50 components, 20,000 vehicles, 3,080 maintenance schedules, 200,000 maintenance events, 100,000 failure events, and 50,000 diagnostic reports. The maintenance audit trigger is expected to create one audit row per seeded maintenance insert. These are counts implied by the SQL; run `python verify_data.py` to query counts in your configured database.

## Application Pages

The sidebar exposes 13 pages:

1. **Dashboard:** fleet counts, average maintenance/repair costs, common failures, and manufacturer cost summaries.
2. **Vehicle Explorer:** search by manufacturer, model, and optional year; inspect a vehicle's recorded costs and maintenance history.
3. **Vehicle Registration:** register a vehicle using an existing model configuration.
4. **Vehicle Comparison:** compare two to four vehicles using recorded events, costs, and cost per 1,000 miles.
5. **Maintenance Manager:** view schedule recommendations and history; add a maintenance record.
6. **Edit Maintenance Records:** update or delete service records and inspect their audit trail.
7. **Failure Manager:** inspect and add vehicle failure records.
8. **Reliability Analytics:** view model rankings, component failures, failure mileage, mileage buckets, and repeated failures.
9. **Diagnostic Explorer:** search reports by diagnostic trouble code and inspect JSONB documents.
10. **Diagnostic Manager:** inspect and add diagnostic reports.
11. **Audit History:** filter maintenance audit events and inspect old/new row snapshots.
12. **Database Performance:** view benchmark summaries and saved execution plans.
13. **Database Architecture:** inspect relationships and live table, index, trigger, column, and health-check information.

The login is an application-level password gate, not per-user database authorization. All displayed reliability statistics are based on synthetic records.

## Automated Tests

Run the aggregate test suite from the project root with the configured database:

```powershell
python run_tests.py
```

The runner invokes connection, query, transaction, extended-query, CRUD, validation, and database health checks. Some tests insert and then remove temporary rows, so run them against a disposable or backed-up development database. The runner does not invoke `test_restore.py`; that script requires a separately restored database named `auto_reliability_restore`.

To save the real console output while preserving the process exit status in PowerShell:

```powershell
cmd /c ".venv\Scripts\python.exe run_tests.py > results\test_results.txt 2>&1"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
```

Other useful checks are `python test_validation.py`, `python health_check.py`, and `python verify_data.py`. The saved `results/test_results.txt`, when generated, is an execution record and should only be described as a pass if its output reports all suites passing.

## Benchmark Reproduction

Run from the project root with the project database populated:

```powershell
python benchmark.py
```

**Warning:** benchmarking modifies the configured database's indexes. It drops and creates experiment indexes, analyzes tables, and restores a final index configuration. It also overwrites `results/benchmarks.csv` and the corresponding baseline/optimized JSON plan files under `results/query_plans/`. Back up any result files you need before running it. This project’s saved benchmark results are part of the submission evidence; do not rerun merely to launch the application.

The script performs three warm-up runs and 20 measured `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` runs per configuration. It records median/mean timings, standard deviation, shared-buffer counts, scan types, speedup, improvement percentage, and index size. The script does not record hardware or complete PostgreSQL configuration, so results should be treated as observations from the original run rather than portable performance guarantees.

## Backup and Restoration

The repository does not include an automated backup script. The following commands use PostgreSQL's custom dump format. Create the backup directory and run them from the project root. PostgreSQL tools do not automatically read the application's `.env`; provide the connection arguments appropriate to your local server. `pg_dump` will prompt for the database password when needed.

```powershell
New-Item -ItemType Directory -Force backups
pg_dump --host localhost --port 5432 --username autoreliability_user --format=custom --file backups/auto_reliability.dump --dbname auto_reliability
```

Restore into a **new, empty database**. The first command prompts for the owner role's password if required; `pg_restore` prompts for the database login password if required.

```powershell
createdb --host localhost --port 5432 --username postgres --owner autoreliability_user auto_reliability_restore
pg_restore --host localhost --port 5432 --username autoreliability_user --no-owner --exit-on-error --dbname auto_reliability_restore backups/auto_reliability.dump
```

`python test_restore.py` compares row counts for the nine tables and counts of indexes, triggers, constraints, and functions between the configured `DB_NAME` database and `auto_reliability_restore`. It does not perform the restore, compare all row contents, or check sequence values. The test only verifies a restore after the commands above have succeeded.

Database dumps and the entire `backups/` directory are intentionally excluded from Git. Keep backups in an appropriate secure location; do not commit them.

## Known Limitations

- Dataset values are synthetic and must not be used as real-world reliability evidence.
- Reliability rankings use failures per vehicle without normalizing for age, mileage exposure, or usage.
- Mileage-bucket query results are event counts, not failure probabilities.
- The mileage triggers only raise `vehicles.current_mileage`; deleting or lowering an event does not recalculate it downward, and moving an event does not recompute the old vehicle's mileage.
- Database constraints do not enforce the full application-level VIN/date/diagnostic validation rules.
- The JSONB database constraint checks only that a document is an object; expected keys and value formats are enforced in the Python write path.
- The audit log records snapshots and operation timestamps, but not the user or session responsible.
- The schema initializer is not a migration framework and should be run against a fresh database.
- Benchmark outcomes depend on the machine, PostgreSQL version/configuration, cache state, and data. The experiment overwrites stored benchmark evidence.
- The restore checker compares object counts and table row counts, not full database equivalence.

## GitHub Submission Notes

Before publishing, confirm `.env` is not staged, retain `.env.example` with placeholders, and review `git status` for local database dumps or other generated files. `.gitignore` excludes environment files, virtual environments, caches, and backups while leaving `results/benchmarks.csv` and `results/query_plans/*.json` available for submission. No GitHub URL is configured in this project workspace.