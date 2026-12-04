
from pathlib import Path
from time import perf_counter
from db import engine

BASE_DIR = Path(__file__).resolve().parent
SQL_FILE = BASE_DIR / "database" / "seed_data.sql"

start = perf_counter()
connection = engine.raw_connection()

try:
    with connection.cursor() as cursor:

        cursor.execute("SELECT COUNT(*) FROM manufacturers;")

        if cursor.fetchone()[0] > 0:
            raise RuntimeError(
                "Database already contains seed data. "
                "Do not run this script twice."
            )

        print("Generating synthetic vehicle dataset...")
        print("This may take a minute or two.")

        cursor.execute(
            SQL_FILE.read_text(encoding="utf-8")
        )

    connection.commit()

    elapsed = perf_counter() - start

    print("Dataset generated successfully!")
    print(f"Elapsed time: {elapsed:.2f} seconds")

except Exception as e:
    connection.rollback()
    print(f"Data generation failed: {e}")
    raise

finally:
    connection.close()
